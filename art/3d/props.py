"""Boats, creatures, gadgets and everything Jimmy holds. Modelled in game units (x along the screen, z up, -y towards the viewer).
usage: props.py OUT visitors|items [part parts] ; env ONLY=name,name Q=.5 SPPX=4"""
import sys,os,json; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import bpy,numpy as np; from sdf import *; from shot import setup,clear,sun; from mathutils import Vector
U=.05; sin,cos,pi=np.sin,np.cos,np.pi; L=lin
class G(SDF):
    """An SDF grid in game units with a few extra shapes."""
    def __init__(s,x0,x1,y0,y1,z0,z1,res=None): r=res or max(((x1-x0)*(y1-y0)*(z1-z0)/2.2e6)**(1/3),.10); super().__init__((x0,y0,z0),(x1,y1,z1),r)
    def box(s,c,h,col=None,r=.4,R=None,k=.15,op='add'):
        c=V(*c); h=V(*h); m=np.linalg.norm(h)+r if R is not None else h+r; sl,g=s._box(c-m,c+m,k+.5); p=[g[i]-c[i] for i in range(3)]
        if R is not None: Q=np.asarray(R).T; p=[Q[i][0]*p[0]+Q[i][1]*p[1]+Q[i][2]*p[2] for i in range(3)]
        r=min(r,*h); q=[np.abs(p[i])-(h[i]-r) for i in range(3)]; s._mix(sl,np.sqrt(sum(np.maximum(a,0)**2 for a in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-r,None if col is None else np.asarray(col),k,op); return s
    def cyl(s,a,b,ra,rb,col=None,k=.15,op='add'):
        """A flat-ended cylinder or cone frustum (cone() has round ends)."""
        a=V(*a); b=V(*b); m=max(ra,rb); sl,g=s._box(np.minimum(a,b)-m,np.maximum(a,b)+m,k+.5); ln=np.linalg.norm(b-a); d=(b-a)/ln; q=[g[i]-a[i] for i in range(3)]; t=sum(q[i]*d[i] for i in range(3)); rr=np.sqrt(np.maximum(sum(q[i]**2 for i in range(3))-t*t,0)); s._mix(sl,np.maximum(rr-(ra+(rb-ra)*np.clip(t/ln,0,1)),np.maximum(-t,t-ln)),col,k,op); return s
    def hull(s,x0,x1,w,top,draft,col,stripe=None,rise=3,deep=3,inner=None):
        def f(x,y,z,t=0.):
            u=np.clip((x-x0)/(x1-x0),0,1); ww=w*np.where(u<.35,.80+.20*u/.35,np.sqrt(np.clip(1-((u-.35)/.655)**2.3,0,1)))*(.62+.38*np.clip((z+draft)/(top+draft),0,1.3)); return np.maximum.reduce([np.abs(y)-ww+t,-z-draft+t,(x0+t)-x,x-(x1-t*1.5)])*.8
        zt=lambda x:top+rise*np.clip((x-x0)/(x1-x0),0,1)**3; s.field(lambda x,y,z:np.maximum(f(x,y,z),z-zt(x)),col,.2)
        if stripe is not None: s.field(lambda x,y,z:np.abs(z-zt(x)+1.6)-.9,stripe,.15,'paint')
        if deep: s.field(lambda x,y,z:np.maximum(f(x,y,z,1.3),top-deep-z),inner if inner is not None else col*.55,.2,'sub')
        return s
    def disp(s,f):
        """Push the surface in or out by a small pattern (inwards where f is positive); space far from the surface is left alone."""
        g=np.meshgrid(*[(s.lo[k]+s.res*np.arange(s.n[k])).astype(np.float32) for k in range(3)],indexing='ij',sparse=True); s.d+=(f(*g)*np.clip(1.6-1.7*np.abs(s.d),0,1)).astype(np.float32); return s
    def out(s,mat='toy',blur=.5):
        o=s.mesh(mat,MAT[mat],blur); o.data.transform(__import__('mathutils').Matrix.Scale(U,4)); return o
def worn(s,base,ro,n):
    """Life at sea: grime where parts meet, paint rubbed light on the edges, a damp dark band near the water, uneven shine."""
    k=dict(skin=.45,fab=.6,cloth=.5,wet=.8).get(n,1.); g=s.n('NewGeometry').outputs; nn=s.noise(9,5); cav=s.math('MULTIPLY',s.ramp(s.n('AmbientOcclusion',{'Distance':.22},samples=6).outputs['AO'],.30,.88,1,0),s.ramp(nn,.25,.65,.55,1.)); base=s.mix(s.math('MULTIPLY',cav,.62*k),base,s.mix(1.,base,(.34,.27,.24),'MULTIPLY'))
    if n not in('skin','cloth','fab'): e=s.math('MULTIPLY',s.ramp(g['Pointiness'],.525,.60),s.ramp(s.noise(17,5),.42,.62)); base=s.mix(s.math('MULTIPLY',e,.42),base,s.mix(.55,base,(.86,.84,.78)))
    if n in('toy','matte','wet','metal'): z=s.n('SeparateXYZ',{0:g['Position']}).outputs[2]; w=s.ramp(s.math('ADD',z,s.math('MULTIPLY',nn,.10)),.06,.17,1,0); base=s.mix(s.math('MULTIPLY',w,.38),base,s.mix(1.,base,(.52,.60,.50),'MULTIPLY'))
    return base,s.ramp(s.noise(6,5),.30,.72,ro*.78,min(1.,ro*1.28))
def mats():
    M={}
    def m(n,ro,coat=0,bump=.12,sc=14,**kw):
        s=N(n); c=s.attr('Col').outputs['Color']; c=s.n('HueSaturation',{'Saturation':1.08,'Value':.82,'Color':c}).outputs[0]; base=s.mix(s.ramp(s.noise(3.5,5),.45,.72,0,.28),c,s.mix(1.,c,(.60,.56,.55),'MULTIPLY')); base,ro=worn(s,base,ro,n); s.p(Base_Color=base,Roughness=ro,Coat_Weight=coat,**kw); s.bump(s.noise(sc,4),bump,.01); M[n]=s.m; return s
    m('toy',.42,.25); m('matte',.85,bump=.3); m('fab',.92,bump=.35,sc=30,Sheen_Weight=.2); m('cloth',.5,.12,bump=.1,sc=40,Sheen_Weight=.15); m('metal',.32,.3,Metallic=.55); m('wet',.16,.6); m('skin',.5,Subsurface_Weight=.3,Subsurface_Radius=(.05,.02,.01),Subsurface_Scale=.4)
    s=N('wood'); c=s.attr('Col').outputs['Color']; g=s.noise(1.,5,s.n('Mapping',{'Vector':s.n('NewGeometry').outputs['Position'],'Scale':(3,22,22)}).outputs[0],.65); b_,r_=worn(s,s.mix(s.ramp(g,.40,.66,0,.7),c,s.mix(1.,c,(.42,.36,.32),'MULTIPLY')),.72,'wood'); s.p(Base_Color=b_,Roughness=r_); s.bump(g,.6,.018); M['wood']=s.m
    for n,e in(('glow',3.),('glowsoft',.55),('fire',.75)): s=N(n); c=s.attr('Col').outputs['Color']; s.p(Base_Color=c,Emission_Color=c,Emission_Strength=e,Roughness=.5); M[n]=s.m
    s=N('ice'); s.p(Base_Color=tuple(L('#d8f1fb')),Roughness=.25,Subsurface_Weight=.5,Subsurface_Radius=(.1,.3,.5),Subsurface_Scale=.6,Coat_Weight=.5); s.bump(s.noise(5,5),.5,.05); M['ice']=s.m
    s=N('glass'); s.p(Base_Color=(.75,.92,1,1),Roughness=.04,Transmission_Weight=1.,IOR=1.08,Coat_Weight=1.); M['glass']=s.m
    s=N('foam'); q=s.n('TexCoord').outputs['Object']; r=s.n('VectorMath',{0:q},operation='LENGTH').outputs[1]; n=s.noise(3.2,5,s.n('NewGeometry').outputs['Position'],.65); a=s.math('MULTIPLY',s.ramp(s.math('ADD',r,s.math('MULTIPLY',n,.5)),1.02,1.30,1,0),s.ramp(n,.30,.62,.35,.95)); mix=s.n('MixShader',{0:a,1:s.n('BsdfTransparent').outputs[0],2:s.n('BsdfDiffuse',{0:s.mix(s.ramp(n,.42,.58),(.10,.33,.42,1),(.93,.97,.97,1))}).outputs[0]}); s.t.links.new(mix.outputs[0],s.out.inputs[0]); M['foam']=s.m
    return M
def foam(x,a,b=None):
    b=b or a*.42; t=np.linspace(0,2*pi,48,endpoint=False); v=[(0,0,0)]+[(cos(i),sin(i),0) for i in t]; j=0. if TT is None else TT*2*pi; v=[v[0]]+[(X*(1+.07*sin(3*i+j)+.05*sin(7*i-j)),Y_*(1+.10*sin(4*i-j)+.06*sin(9*i+j)),0) for i,(X,Y_,_) in zip(t,v[1:])]; o=mkmesh('foam',v,[(0,i+1,(i+1)%48+1) for i in range(48)],MAT['foam']); o.scale=(a*U,b*U,1); o.location=(x*U,0,.012)
FACES=['#dc9a72','#8a5a3c','#c98a5e','#5f3d2a','#f0bd98']
def nz(x,y,z,f=1.,s=0.):
    """Cheap smooth 3D noise, about -1..1."""
    a,b,c=x*f+s,y*f+s*1.7,z*f+s*2.3; return (sin(a*1.7+1.3*sin(b*1.1+c*.7))*sin(b*1.9+1.1*sin(c*1.3+a*.6))*sin(c*1.6+1.2*sin(a*.9+b*1.4)+1.)+.5*sin(a*3.7+2*sin(b*2.3))*sin(b*3.3+2*sin(c*2.9))*sin(c*3.9+2*sin(a*2.6)))*.9
def unit(v): v=V(*v); return v/np.linalg.norm(v)
def frame(d,n): d=unit(d); n=V(*n); n=n-d*(n@d); n=unit(n if n@n>1e-6 else np.cross(d,(.3,.9,.2))); return np.stack([d,np.cross(n,d),n],1)          # columns: along, across, up
def feather(S,a,b,w,col,n=(0,0,1),th=.35,k=.05): a=V(*a); b=V(*b); S.ell((a+b)/2,(np.linalg.norm(b-a)/2,w,th),col,k=k,R=frame(b-a,n))
def eye2(S,p,r,look,lid,up=(0,0,1),iris='#5a3a1e',shut=.25):
    """A rounded eye with an iris, a glint and a lid that hugs the top of it."""
    p=V(*p); d=unit(look); S.ell(p,(r,)*3,L('#f8f5ea'),k=.04); S.ell(p+d*r*.50,(r*.66,)*3,L(iris),k=.02); S.ell(p+d*r*.66,(r*.52,)*3,L('#0a090b'),k=.02); g=unit(V(*up)-d*(d@V(*up))); S.ell(p+d*r*.96+(g*.36-np.cross(d,g)*.26)*r,(r*.20,)*3,L('#ffffff'),k=.02)
    S.ell(p+g*r*(.62-shut)-d*r*.30,(r*1.14,)*3,lid,k=r*.16)
def scales(S,C,D,f=1.,z0=None): S.field(lambda x,y,z:.20-np.abs(((x*f+.5*(np.floor(z*f*1.3)%2))%1)-.5)*.55+np.abs((z*f*1.3)%1-.35)*-.25+.02,D,.09,'paint')
def wing(S,q,f,span,chord,cols,root=(2,3.6,2),n=11,sweep=9.):
    """A feathered wing: a bone curve with three rows of overlapping feathers. cols: (coverts, secondaries, tips)."""
    B=lambda s:V(root[0]-sweep*max(s,0)**1.7,q*(root[1]+span*s),root[2]+span*(.55*f*s+.16*sin(s*pi)-.12*s*s*(1-f*.3))); up=lambda s:unit(np.cross(B(s+.02)-B(s-.02),(1,0,0))*q)
    for i in range(n):
        s=(i+.4)/n; b=B(s); d=unit(V(-1,q*(.05+1.35*s**2.2),(B(min(s+.05,1))[2]-b[2])/span*12*s)); l=chord*(1.05-.25*s if s<.7 else .88+.9*(s-.7)); feather(S,b+V(.6,0,-.25),b+d*l+V(0,0,-.25),chord*.17,L(cols[2] if s>.72 else cols[1])*(1 if i%2 else .93),up(s),.32)
    for i in range(n+3): s=(i+.3)/(n+3)*.93; b=B(s); feather(S,b+V(1.2,0,.25),b+V(-chord*.55,q*chord*.45*s,.15),chord*.15,L(cols[1])*(1.06 if i%2 else 1),up(s),.42)
    for i in range(n+3): s=(i+.6)/(n+3)*.93; b=B(s); feather(S,b+V(1.7,0,.55),b+V(-chord*.22,q*chord*.25*s,.5),chord*.14,L(cols[0])*(1.05 if i%2 else .97),up(s),.5)
    S.path([B(s) for s in np.linspace(0,.96,10)],np.linspace(1.7,.6,10),L(cols[0]),.5)
def plume(S,c,r,cols,seed,n=60,R=None,ln=2.6):
    """Short body feathers laid over an ellipsoid, all combed towards the tail (-x)."""
    g=np.random.default_rng(seed); R=np.eye(3) if R is None else R
    for i in range(n):
        u=g.uniform(-.85,.75); a=g.uniform(0,2*pi); w=np.sqrt(1-u*u); p=V(u,cos(a)*w,sin(a)*w); nrm=unit(p/V(*r)); P=V(*c)+R@(p*V(*r)); N_=R@nrm; d=R@V(-1,0,0); d=unit(d-N_*(d@N_)); col=cols(p) if callable(cols) else cols; feather(S,P+d*-.4,P+d*ln+N_*.10,ln*.36,col*g.uniform(.94,1.05),N_,.30,.12)
def fishy(S,c,R,k,C,D):
    """A fish: c centre, R turns local (x forward, y across, z up) into place, k size."""
    H=lambda x,y,z:V(*c)+R@(V(x,y,z)*k); B=L('#f1f3ea'); P=[H(x,0,z) for x,z in((-9.5,.2),(-7,.1),(-4,0),(0,0),(4,0),(7,-.1),(9.6,-.4))]
    for x,rz in((-8,1.1),(-6,1.9),(-3.4,3.0),(-.4,3.8),(2.8,3.9),(5.6,3.2),(7.8,2.2),(9.2,1.3)): S.ell(H(x,0,0),(2.4*k,rz*.62*k,rz*k),C,k=1.1*k,R=R)
    loc=lambda x,y,z:[R[0][i]*(x-c[0])/k+R[1][i]*(y-c[1])/k+R[2][i]*(z-c[2])/k for i in range(3)]
    def belly(x,y,z): a,b,q=loc(x,y,z); return q+.7+.15*sin(a)
    def back(x,y,z): a,b,q=loc(x,y,z); return -(q-1.7)
    def sc(x,y,z): a,b,q=loc(x,y,z); r=np.floor(q*1.15); u=((a*.95+.5*(r%2))%1)-.5; w=(q*1.15)%1-.5; return np.where((a<5)&(a>-8.4),np.abs(np.hypot(u,w*.9)-.47)-.10,9)
    S.field(back,D,1.1*k,'paint'); S.field(belly,B,.9*k,'paint'); S.field(lambda x,y,z:sc(x,y,z)*k,D*.85,.10*k,'paint')
    for s in(-1,1): [S.path([H(-8.8,0,0),H(-11.4,0,s*(1.8+.5*i)),H(-14.4+.9*i,0,s*(4.6-1.1*i))],[.85*k,.62*k,.2*k],D*(1.2-.1*i),.3*k) for i in range(4)]
    for i in range(7): S.path([H(3-i*1.15,0,3.0-.10*i),H(1.4-i*1.35,0,5.7-.42*i)],[.42*k,.17*k],D*(1.25 if i%2 else 1.05),.28*k)
    for i in range(4): S.path([H(-2.6-i*.8,0,-2.6+.2*i),H(-4.4-i*.8,0,-4.5+.4*i)],[.4*k,.16*k],D*1.2,.25*k)
    for q in(-1,1):
        [S.path([H(3.0,q*2.3,-.7),H(.4-.3*i,q*3.4,-1.1-.75*i)],[.45*k,.18*k],D*(1.35-.1*i),.25*k) for i in range(4)]; S.path([H(4.9,q*1.4,2.2),H(4.2,q*2.35,.4),H(4.8,q*1.7,-1.9)],[.18*k]*3,D*.55,.12*k,'sub')
        eye2(S,H(6.9,q*1.45,.75),1.05*k,R@V(.18,q,.05),C*.85,up=R@V(0,0,1),iris='#d8b13a',shut=-.02)
    S.path([H(9.6,-1.0,-.7),H(10.6,0,-.45),H(9.6,1.0,-.7)],[.35*k]*3,L('#d9907c'),.15*k)
def coir(S,seed=0,f=1.,amt=.34,D='#3f2611',LT='#a87a45'):
    """Coconut husk: rough fibres running round the shell, with lighter and darker strands."""
    fb=lambda x,y,z:sin((np.arctan2(z,x)*9+z*.5)*f+1.3*nz(x,y,z,.35*f,seed)*3)*.38+.75*nz(x*1.2,y*1.2,z*1.2,f*1.5,seed); S.disp(lambda x,y,z:amt*(fb(x,y,z)*.5+.35*np.abs(nz(x,y,z,f*2.2,seed+3)))); S.field(lambda x,y,z:-(fb(x,y,z)-.35)*.5,L(LT),.8,'paint'); S.field(lambda x,y,z:(fb(x,y,z)+.75)*.5,L(D),.6,'paint'); return S
def tuft(S,c,r,n,col,seed=1,d=(0,0,1)): g=np.random.default_rng(seed); [S.path(bez([V(*c)+g.normal(0,.35,3)*r,V(*c)+V(*d)*r*.9+g.normal(0,.45,3)*r,V(*c)+V(*d)*r*1.5+g.normal(0,1.0,3)*r],5),[.24*r,.22*r,.18*r,.12*r,.05*r],col*g.uniform(.8,1.3),.08*r) for _ in range(n)]
def steam(t,x,z,h=13): 
    F=G(x-6,x+6,-6,4,z-1,z+h+3,.16); 
    for q,ph in((-1.9,0),(1.1,.5)): n=16; F.path([V(x+q+(.3+1.5*i/n)*sin(t*2*pi-i*.62+ph),-1,z+i*h/n) for i in range(n)],[.16+.62*sin((i+.6)/n*pi) for i in range(n)],W,.25)
    F.out('ice')
def ports(S,xs,y,z,r=1.1,col='#14283a',rim='#c9cfd4'): [(S.path([(x+r*cos(b),y if np.isscalar(y) else y(x),z+r*sin(b)) for b in np.linspace(0,2*pi,15)],[r*.28]*15,L(rim),.05),S.ell((x,(y if np.isscalar(y) else y(x))+.1,z),(r*.9,.5,r*.9),L(col),k=.04)) for x in xs]
def rail(S,pts,h=3.,n=1,col='#e8ecef',r=.22):
    P=[V(*p) for p in pts]; [S.path([p,p+V(0,0,h)],[r,r],L(col),.05) for p in P]; [S.path([p+V(0,0,h*(j+1)/n) for p in P],[r]*len(P),L(col),.05) for j in range(n)]
def deckhouse(S,c,h,col,glass=True,y=None,n=6,rnd=1.2):
    """A cabin with a band of dark windows broken by pillars and streaked with reflections."""
    x,_,z=c; S.box(c,h,col,rnd); 
    if glass: S.field(lambda X,Y,Z:np.where(np.abs(Z-z-.1*h[2])<h[2]*1.0,np.maximum(np.maximum(np.abs(X-x)-h[0]*.90,np.abs(Z-z-.12*h[2])-h[2]*.44),np.where(Y<-h[1]*.8,-9,9)),9),L('#14283a'),.14,'paint'); S.field(lambda X,Y,Z:np.where((np.abs(X-x)<h[0]*.9)&(np.abs(Z-z-.12*h[2])<h[2]*.44)&(Y<-h[1]*.8),np.minimum(np.abs(((X-x+h[0]*.9)%(1.8*h[0]/n))-.9*h[0]/n)*-1+.9*h[0]/n-.28,9),9),col,.1,'paint'); S.field(lambda X,Y,Z:np.where((np.abs(X-x)<h[0]*.88)&(np.abs(Z-z-.12*h[2])<h[2]*.38)&(Y<-h[1]*.8),np.abs(((X-x-(Z-z)*.6)%(3.6*h[0]/n))-1.8*h[0]/n)-.35,9),L('#8fc3da'),.2,'paint')
def warshipm(S,k,A,B,x0,x1): S.field(lambda x,y,z:np.where(np.abs(y)>2,np.minimum(np.abs(((x+3)%(9*k))-4.5*k)-.09*k,np.abs((z%(4.4*k))-2.2*k)-.07*k),9),A*.80,.09*k,'paint'); S.field(lambda x,y,z:-(nz(x*.5,0*y,z*.18,.55/k,2)*1.6-1.0)*k+np.where(z<11*k,0,9),L('#9a6a4a'),.5*k,'paint')
def turret(S,x,z,d,k,A,B): S.box((x,0,z),(6*k,5*k,3*k),B,1.4*k); S.box((x+d*3.6*k,0,z+.4*k),(4*k,4*k,2.2*k),B,1.2*k); S.cyl((x,0,z-4.6*k),(x,0,z-2.6*k),5.6*k,5.6*k,A,.2*k); [S.path([(x+d*6*k,y*k,z+.6*k),(x+d*18*k,y*k,z+3.2*k)],[.95*k,.72*k],A*.9,.1*k) for y in(-2,2)]; [S.cyl((x+d*17*k,y*k,z+3.0*k),(x+d*19*k,y*k,z+3.4*k),1.0*k,1.0*k,A*.7,.1*k) for y in(-2,2)]
def rocketbody(S,x0,x1,x2,r,band): 
    S.path([(x0,0,0),(x1,0,0)],[r,r],L('#e6eaed'),.3); S.path(bez([(x1,0,0),((x1*1.2+x2*.8)/2,0,0),(x2,0,0)],9),[r*q for q in(1,.96,.88,.77,.64,.49,.34,.19,.05)],RED,r*.1); S.field(lambda x,y,z:-(x-x1-r*.1),RED,.1,'paint'); [S.field(lambda x,y,z:np.abs(x-b)-r*.05,L('#7d8791'),r*.04,'paint') for b in np.linspace(x0+r*.8,x1-r*.6,5)]; S.field(lambda x,y,z:np.where(np.abs(x-band)<r*1.0,(((x-band)/r+(np.floor(np.arctan2(z,-y)*4/pi)%2)*1.0)%2)-1.0,9),L('#22252b'),.1,'paint')
    S.cyl((x0+r*.2,0,0),(x0-r*.9,0,0),r*.8,r*1.0,L('#3a3f47'),r*.05)
    for a in(-pi/4,pi/4,3*pi/4,-3*pi/4): d=V(0,cos(a),sin(a)); [S.path([V(x0+r*(.2+1.5*u),0,0)+d*r*.8,V(x0-r*(1.4-1.2*u),0,0)+d*r*2.35],[r*.17,r*.13],RED*(1-.0*u),r*.12) for u in np.linspace(0,1,7)]
TT=None      # where we are in the loop, 0 to 1, for crews, sails and flags; None for a model with one picture
def man(S,x,y,z,shirt,h=17.,hat=None,skin=0,hair='#2a1c14',arms=((.6,1.2),(-.3,.4)),legs=False,face=1,beard=None,vest=None):
    """A small cartoon person, waist at z (feet at z when legs). arms: (shoulder, elbow) angles from straight down, forwards positive."""
    w_=0. if TT is None else TT*2*pi+x*.37; bob=0. if TT is None else 1.; arms=tuple((a+bob*q_*.13*sin(w_+i*2.),e+bob*q_*.22*sin(w_-.6+i*2.)) for i,((a,e),q_) in enumerate(zip(arms,(1.,.7)))); x=x+bob*.22*sin(w_)*face*(not legs)
    k=h/17.; sk=L(FACES[skin%5]); sh=L(shirt); b=z+(7*k if legs else 0); P=lambda a,l:V(sin(a)*face,-.10,-cos(a))*l*k; tn=bob*.42*sin(w_+1.); f=unit((cos(.6435+tn)*face,-sin(.6435+tn),0)); r=V(-f[1],f[0],0); u=V(0,0,1); H=lambda a,b_,c_:c+(f*a+r*b_+u*c_)*k; Rh=np.stack([f,r,u],1); LP=sk*.72+L('#b23a34')*.28
    if legs:
        for q in(-1,1): hp=V(x+q*1.1*k,y+q*k,b); kn=V(x+(q*1.5+.4*face)*k,y+q*k,b-3.6*k); an=V(x+q*1.6*k,y+q*k,z+1.1*k); S.path([hp,kn],[1.8*k,1.35*k],L('#33415a'),.25); S.path([kn,an],[1.35*k,1.1*k],L('#33415a'),.2); S.path([an+V(-.4*face*k,0,-.2*k),an+V(2.2*face*k,-.3*k,-.4*k)],[1.05*k,.95*k],L('#4a2c18'),.15)
    S.path([(x,y,b),(x-.15*face*k,y,b+3.4*k),(x,y,b+6.3*k)],[2.7*k,2.9*k,2.5*k],sh,.3); S.ell((x,y,b+5.9*k),V(2.5,3.7,1.7)*k,sh,k=.8*k)
    if vest:
        S.ell((x+.1*face*k,y,b+3.6*k),V(3.35,3.75,3.5)*k,L(vest),k=.25); S.field(lambda X,Y,Z:np.maximum(np.maximum(np.abs(Z-b-3.2*k)-.38*k,np.abs(X-x)-3.7*k),np.abs(Y-y)-4*k),L('#f2f2ea'),.08,'paint')
    c=V(x+(.35+bob*.35*sin(w_-.5))*face*k,y-.1*k,b+(12.2+bob*.22*cos(2*w_))*k); S.cone((x,y,b+6.6*k),c,1.25*k,1.3*k,sk,.3*k); S.path([(x+1.35*k*cos(a),y+1.35*k*sin(a),b+7.4*k) for a in np.linspace(0,2*pi,13)],[.42*k]*13,sh*.86,.12*k)                          # neck and collar
    S.ell(H(-.1,0,.7),V(3.15,3.05,3.3)*k,sk,k=.3*k,R=Rh); S.ell(H(.55,0,-1.5),V(2.55,2.5,2.1)*k,sk,k=1.1*k,R=Rh)                                                                          # skull, jaw
    for q in(-1,1): S.ell(H(-.3,q*3.05,-.1),V(.75,.45,1.0)*k,sk*.94,k=.2*k,R=Rh); S.ell(H(2.15,q*1.7,-1.0),V(1.0,.9,.8)*k,sk*.85+L('#d8503c')*.13,k=.7*k,R=Rh)                                 # ears, cheeks
    S.ell(H(3.25,0,-.25),V(1.05,.95,.9)*k,sk*.88+L('#d8503c')*.12,k=.35*k,R=Rh)
    for q in(-1,1): eye2(S,H(2.42,q*1.18,.95),.88*k,f+r*q*.10+V(0,-.15,0),sk*.93,shut=-.10); S.path([H(3.0,q*.55,2.25),H(2.85,q*1.35,2.5),H(2.2,q*2.0,2.15)],[.26*k,.33*k,.2*k],L(hair if hair else '#3a2a1c')*.8,.08*k)
    S.path([H(2.35,-1.25,-1.75),H(2.98,-.45,-2.12),H(2.98,.45,-2.12),H(2.35,1.25,-1.75)],[.17*k,.24*k,.24*k,.17*k],LP*.45,.12*k)
    if beard: S.path([H(.2,-2.9,-.6),H(1.4,-2.2,-2.6),H(2.3,0,-3.5),H(1.4,2.2,-2.6),H(.2,2.9,-.6)],[.7*k,1.15*k,1.4*k,1.15*k,.7*k],L(beard),.5*k); S.path([H(3.1,-1.3,-1.35),H(3.45,0,-1.1),H(3.1,1.3,-1.35)],[.34*k,.5*k,.34*k],L(beard),.2*k)
    if hair:
        hc=L(hair); S.ell(H(-1.15,0,1.35),V(3.0,3.35,3.05)*k,hc,k=.25*k,R=Rh); g=np.random.default_rng(int(abs(x*7+z*3))+5)
        for i in range(13): a=g.uniform(-2.2,2.2); e=g.uniform(.15,1.2); S.ell(H(-1.0-2.4*cos(a)*cos(e),2.7*sin(a)*cos(e),1.4+2.7*sin(e)),(1.0*k,.9*k,.8*k),hc*g.uniform(.8,1.35),k=.35*k)
        if not hat: S.path([H(1.5,-2.0,3.0),H(1.9,-.4,3.5),H(1.5,1.6,3.2)],[.85*k,.95*k,.8*k],hc*1.15,.35*k)
    if hat:
        hc=L(hat); S.field(lambda X,Y,Z:np.maximum((np.sqrt((((X-H(-.25,0,0)[0])*f[0]+(Y-H(-.25,0,0)[1])*f[1])/(3.45*k))**2+(((X-H(-.25,0,0)[0])*r[0]+(Y-H(-.25,0,0)[1])*r[1])/(3.4*k))**2+((Z-c[2]-1.75*k)/(2.75*k))**2)-1)*2.6*k,c[2]+1.75*k-Z),hc,.1*k)
        S.ell(H(2.9,0,2.0),V(2.3,2.35,.36)*k,hc*.75,k=.18*k,R=Rh); S.path([H(-.25+3.45*cos(a),3.4*sin(a),1.95) for a in np.linspace(0,2*pi,17)],[.26*k]*17,hc*.7,.06*k); S.ell(H(-.25,0,4.45),(.45*k,)*3,hc*.8,k=.1*k)
    for q,(a,e) in zip((-1,1),arms):
        s0=V(x,y+q*3.1*k,b+6.1*k); s1=s0+P(a,3.9); s2=s1+P(e,3.7); m=s1*.55+s2*.45; S.path([s0,s1],[1.4*k,1.2*k],sh,.35*k); S.cone(s1,m,1.2*k,1.12*k,sh,.15*k); S.path([m,s2],[.88*k,.72*k],sk,.1*k); d=unit(s2-s1); S.ell(s2+d*.55*k,V(1.15,1.0,1.1)*k,sk,k=.25*k); S.path([s2+d*.4*k+V(0,-.8,.3)*k,s2+d*1.3*k+V(0,-1.0,.9)*k],[.42*k,.36*k],sk,.15*k)
def eye(S,p,r,look=(.35,-.8,.1)): p=V(*p); d=V(*look); d/=np.linalg.norm(d); S.ell(p,(r,)*3,L('#f7f5ee'),k=.05); S.ell(p+d*r*.62,(r*.58,)*3,L('#0c0b0c'),k=.03)
W=L('#f6f4ec'); BLK=L('#1a1b20'); RED=L('#c8202c'); WOOD=L('#a5743f'); DK=L('#6b4423')
def pole(S,a,b,r=.55,col=DK): S.cone(a,b,r,r*.8,col,.1)
def sail(S,pts,bulge,col,th=.35):
    """A triangular or square sail between points in the x-z plane, bellied towards the viewer."""
    if TT is not None: bulge=bulge*(1+.20*sin(TT*2*pi+pts[0][0]*.1))
    P=[V(*p) for p in pts]; A=np.array([[p[0],p[2]] for p in P]); c=A.mean(0); R=np.linalg.norm(A-c,axis=1).max(); y0=P[0][1]
    def f(x,y,z):
        d=None
        for i in range(len(A)):
            a=A[i]; e=A[(i+1)%len(A)]-a; n=np.array([e[1],-e[0]])/np.linalg.norm(e)
            if (c-a)@n>0: n=-n
            q=(x-a[0])*n[0]+(z-a[1])*n[1]; d=q if d is None else np.maximum(d,q)
        r=np.clip(1-((x-c[0])**2+(z-c[1])**2)/R**2,0,1); return np.maximum(d,np.abs(y-y0+bulge*r)-th)*.8
    S.field(f,col,.08)
# ---------------------------------------------------------------- boats
def sailboat(t):
    S=G(-36,40,-12,12,-5,10,.2); S.hull(-31,35,8.5,6,4,W,RED,3); S.field(lambda x,y,z:np.where(z<2.4,np.abs(z-1.2)-.35,9),L('#22387e'),.08,'paint'); S.path([(-31,-7.0,6.3),(-10,-8.6,6.3),(12,-7.6,6.6),(28,-3.4,7.8),(34.6,0,8.9)],[.5]*5,L('#b87a3c'),.15); [S.ell((x,-6.4,6.7),(.5,.4,.7),L('#c9cfd4'),k=.05) for x in(-26,-6,16)]; S.out('wet',.4); K=G(-32,38,-9,8,2,72,.36); pole(K,(0,0,4),(0,0,68),.8,L('#9a6a38')); pole(K,(0,0,11),(-27,0,12),.62,L('#9a6a38')); K.box((-8,0,6.6),(8,5.4,.8),L('#c08a4c'),.3); K.box((9,0,8.2),(8,4.4,2.6),L('#f1ead8'),1); [K.ell((6+i*4,-4.3,8.8),(1.1,.5,.9),L('#17303f'),k=.05) for i in range(3)]; K.out('wood')
    F=G(-32,40,-9,6,8,76,.34); sail(F,[(1.5,0,64),(1.5,0,11),(34,0,9.6)],5,L('#fbf8ee')); sail(F,[(-1.5,0,62),(-1.5,0,13.6),(-26,0,14.4)],4,L('#f3b43c')); F.field(lambda x,y,z:np.where(np.abs(x)>1.2,np.abs(((z+.10*np.abs(x))%8.5)-4.25)-.13,9),L('#b9a883'),.10,'paint'); F.field(lambda x,y,z:np.where(x<-1,np.maximum(np.abs(z-24)-3.0,-9),9),L('#e2603a'),.1,'paint'); a=t*2*pi; sail(F,[(0,0,74),(0,0,69.5),(9,0,71.8)],.8,RED); F.out('fab',.4); [rope((0,0,67),p,.13,'#6b6258') for p in((35,0,9),(-31,0,7))]; M=G(-28,-6,-9,8,3,34,.2); man(M,-16,-3.6,5.4,'#2f6fb0',16,'#f6f4ec',vest='#ff7a2a',arms=((.5,1.7),(1.1,1.6))); M.out('matte',.35); foam(0,42,11)
def rowboat(t):
    a=t*2*pi; S=G(-28,30,-11,11,-5,12,.2); S.hull(-22,24,7.5,6,3,WOOD,L('#3a7d57'),2.5); S.field(lambda x,y,z:np.abs((z*.9)%1.8-.9)-.07,WOOD*.45,.07,'paint'); S.path(bez([(-22,-6.2,6.2),(2,-9.6,6),(22,-3.6,8.0)],12),[.55]*12,L('#7a4f28'),.15); [S.box((x,0,3.6),(1.5,6.4,.4),L('#c79a5c'),.2) for x in(-14,-2,11)]; S.out('wood',.4); M=G(-15,16,-14,14,1,28,.2); man(M,-2+1.6*cos(a),0,4,'#2d7d46',17.5,'#e0c040',arms=((1.05+.45*cos(a),1.5),)*2,beard='#b9b4ac'); M.out('matte',.35); O=G(-30,32,-26,22,-4,16,.3)
    for q in(-1,1): h=V(6+cos(a)*3.4,q*5,9.4); e=V(-2-cos(a)*14,q*19,1.5+3*sin(a)); O.cone(h,e,.55,.5,L('#c79a5c'),.1); d=unit(e-h); feather(O,e-d*1,e+d*6.5,1.5,L('#e8e2d0'),(0,.3,1),.42); O.ell(e+d*5.4,(1.0,1.35,.5),RED,k=.2); O.ell(h+(e-h)*.33,(.9,.9,.9),L('#8d949a'),k=.1)
    O.out('wood',.4); foam(0,30,10); foam(-2-cos(a)*18,5,2.4)
def jetski(t):
    S=G(-24,28,-10,10,-4,20,.2); S.field(lambda x,y,z:(lambda u:np.maximum.reduce([np.abs(y)-6.2*np.sqrt(np.clip(1-np.clip(u,0,1)**2.6,0,1))*(.62+.38*np.clip((z+3)/6,0,1.2)),-(z+3)+3.2*np.clip(u-.55,0,1)**1.2*3,z-(5+2.2*np.clip(u,0,1)),-(x+18),x-24]))((x-2)/22)*.7,W,.8); S.field(lambda x,y,z:np.where(z>-1,np.abs(z-2.3-.09*np.maximum(x,0))-1.1,9),L('#e2322f'),.12,'paint'); S.field(lambda x,y,z:np.where(z>-1,np.abs(z-.5-.09*np.maximum(x,0))-.28,9),L('#22252b'),.1,'paint')
    S.path(bez([(-15,0,6.4),(-6,0,8.6),(2,0,7.6)],8),[2.2,2.6,2.8,2.8,2.7,2.5,2.2,1.7],L('#22252b'),.7); S.path(bez([(20,0,5.6),(12,0,8.6),(8,0,12.4)],8),[1.4,2.4,3.0,3.1,2.8,2.4,2.0,1.6],L('#e2322f'),1); S.path([(9.4,-1.6,12.6),(11.6,0,14.4),(9.4,1.6,12.6)],[.5,.7,.5],L('#9fd4ec'),.3); S.cone((7.6,-4.6,12.6),(7.6,4.6,12.6),.6,.6,BLK,.2); [S.path([(8,q*3.6,12.8),(9.4,q*5.4,14.2)],[.3,.8],L('#c9cfd4'),.1) for q in(-1,1)]; S.out('wet',.35); M=G(-16,14,-9,9,6,30,.19); man(M,-4,0,8.8,'#ff7b2a',16.5,None,hair='#22252b',vest='#22387e',arms=((1.0,1.5),)*2); M.out('matte',.35); F=G(-50,-6,-12,12,-1,20,.26); g=np.random.default_rng(int(t*8)+3)
    for i in range(150): u=g.random()**.8; F.ell((-15-u*32,g.normal(0,1.6+u*3.2),1.2+12*sin(u*pi*.9)*g.random()**1.3),(g.uniform(.3,1.7)*(1.2-u),)*3,W,k=.5)
    F.out('matte'); foam(-6,34,10); foam(-30,17,7)
def yacht(t):
    S=G(-56,62,-14,14,-5,36,.34); S.hull(-52,58,11,9,4,W,L('#1d4f8a'),3,0); S.field(lambda x,y,z:np.where(z<2,np.abs(z-.6)-.3,9),L('#1d4f8a'),.1,'paint'); S.path(bez([(-52,-9.2,9.2),(4,-13,9),(56,-3,12)],14),[.5]*14,L('#b87a3c'),.1); ports(S,np.arange(-36,30,8),lambda x:-10.6+.004*max(x+10,0)**1.7*.4,4.6,1.0); deckhouse(S,(-1,0,13),(31,8,3.6),W,n=9); deckhouse(S,(1,0,20),(17,6.5,3),W,n=5); S.box((-6,0,24),(9,5.4,.5),W,.4); pole(S,(-8,0,24),(-10,0,33),.6,W); S.cone((-14,0,31),(-6,0,31),.55,.55,W,.1); S.ell((-9.6,0,33.6),(1.5,1.5,1.2),L('#e8ecef'),k=.1); rail(S,[(24+5*i,-9+1.35*i,10.6+.30*i) for i in range(7)],3); S.box((-46,-4,10.2),(4,3,1.0),L('#e0405f'),.5); S.out('wet',.35); M=G(-52,-22,-10,9,7,30,.2); man(M,-38,-4,9,'#e0405f',14,'#f6f4ec',vest=None,arms=((1.3,2.3),(.4,.8))); M.out('matte',.35); foam(0,68,14); foam(-56,14,6)
def pirate(t):
    S=G(-50,60,-17,17,-6,40,.3); D=L('#6b3d1e'); S.hull(-42,46,12,11,5,L('#6e4020'),L('#c9a23a'),7,3); S.field(lambda x,y,z:np.where(z<8.4+7*np.clip((x+42)/88,0,1)**3,np.abs(((z-5*np.clip((x+42)/88,0,1)**3)%2.6)-1.3)-.12,9),L('#2f1a0c'),.10,'paint'); S.field(lambda x,y,z:np.where(z<10,np.maximum(np.abs(((x+6*(np.floor((z-5*np.clip((x+42)/88,0,1)**3)/2.6)%2))%14)-7)-.12,-9),9),L('#2f1a0c'),.08,'paint')
    S.box((-34,0,17),(9.4,10.4,7.4),D,.5); S.box((-34,0,25),(10.6,11.4,.8),L('#c9a23a'),.4); S.box((-34,0,16),(9.8,10.8,.5),L('#c9a23a'),.3); [S.box((x,-10.4,20.4),(2.2,.8,2.7),L('#c9a23a'),.4) for x in(-39.4,-34,-28.6)]; rail(S,[(-43,-10.6,25.6),(-38.6,-10.6,25.6),(-34.2,-10.6,25.6),(-29.8,-10.6,25.6),(-25.4,-10.6,25.6)],3.4,1,'#c9a23a',.4); S.path(bez([(43,0,15),(51,0,19),(60,0,25)],6),[1.4,1.3,1.1,.9,.7,.5],D,.4); S.path(bez([(44,-1,13),(50,-1,13),(52,-1,19),(48,-1,20)],10),[1.5,1.5,1.4,1.3,1.2,1.1,1,.8,.6,.4],L('#c9a23a'),.4); S.ell((52,-1,16),(1.9,1.9,1.9),L('#c9a23a'),k=.4)
    for x in(-20,-6,8,22): z=6.2+3.2*((x+42)/88)**3; S.box((x,-11.8,z),(3.0,1.0,2.7),L('#c9322a'),.3); S.box((x,-12.4,z),(2.3,1.0,2.0),L('#17100a'),.2); S.cyl((x,-11,z),(x,-15,z+.3),1.35,1.5,L('#2b2d33'),.15); S.cyl((x,-14.6,z+.3),(x,-15.6,z+.3),.85,.85,None,.1,op='sub')
    S.out('wood',.4); GL_=G(-42,-26,-13,-9,16,25,.2); [GL_.box((x,-10.9,20.4),(1.6,.5,2.1),L('#ffc860'),.2) for x in(-39.4,-34,-28.6)]; GL_.out('glowsoft',.3); K=G(-38,40,-4,4,8,90,.36); [pole(K,(x,0,10),(x,0,h),1.2) for x,h in((-14,78),(15,86))]
    for x,h in((-14,76),(15,82)): K.cone((x-18,-.6,h-10),(x+18,-.6,h-10),.85,.85,D,.1); K.cone((x-18.6,-.6,h-43),(x+18.6,-.6,h-43),.75,.75,D,.1)
    K.cyl((15,0,75.4),(15,0,79),2.7,3.6,D,.3); K.cyl((15,0,76.6),(15,0,80),2.1,3.0,None,.1,op='sub'); K.out('wood',.4); [rope(p,q,.16,'#4a3a2a') for p,q in(((15,0,80),(58,0,24)),((-14,0,74),(15,0,80)),((-14,0,74),(-42,0,27)))]; [rope((x+d,-9.8,11.5),(x+d*.12,-1.2,h),.13,'#4a3a2a') for x,h in((-14,60),(15,66)) for d in(-7,-3.5,0,3.5,7)]; F=G(-38,40,-11,5,24,90,.3)
    for x,h in((-14,76),(15,82)): sail(F,[(x-16.4,-1,h-10.6),(x+16.4,-1,h-10.6),(x+18,-1,h-42),(x-18,-1,h-42)],6.4,L('#2a2830')); 
    F.field(lambda x,y,z:np.where(z<71.6,np.abs(((x+22)%6.6)-3.3)-.13,9),L('#48454f'),.1,'paint'); [F.path([(x+s*(16.8+.0*z),-1.2,z-1.4),(x+s*(16.8),-1.4,z+1.2)],[.5,.5],L('#d9c39a'),.1) for x,h in((-14,76),(15,82)) for s in(-1,1) for z in(h-10.6,h-42)]; c=V(15,-7.7,57); BN=L('#f4efdf')
    F.ell(c+V(0,0,3),(5.4,1.5,5.0),BN,k=.2); F.box(c-V(0,0,2.2),(2.9,1.2,2.2),BN,.7,k=.8); [F.ell(c+V(q*2.1,-1.5,2.6),(1.6,1.2,1.75),BLK,k=.1) for q in(-1,1)]; F.path([c+V(0,-1.7,.6),c+V(0,-1.6,-.4)],[.3,.6],BLK,.05); [F.path([c+V(q*1.0,-1.4,-1.7),c+V(q*1.0,-1.3,-3.8)],[.17]*2,BLK,.03) for q in(-1.6,-.5,.5,1.6)]
    for q in(-1,1): F.path([c+V(-8*q,.4,-9.6),c+V(8*q,.4,-4.4)],[.95,.95],BN,.1); [F.ell(c+V(s*8.3*q,.3,(-9.8 if s<0 else -4.2)+e),(1.15,.9,1.15),BN,k=.25) for s in(-1,1) for e in(-.8,.8)]
    sail(F,[(16,0,87),(16,0,80.6),(28,0,84+1.2*sin(t*2*pi))],1.2,L('#c9322a')); F.out('fab',.35); M=G(-38,34,-10,9,12,44,.24); man(M,-32,-4,26,'#c9322a',14,None,hair='#1a1412',beard='#1a1412',arms=((1.4,2.3),(.3,.9))); H=V(-31.8,-4.1,26+10+2.4); M.path([H+V(-4.6,0,.4),H+V(0,0,2.2),H+V(4.6,0,.4)],[.8,1.6,.8],BLK,.4); M.ell(H+V(0,0,1.8),(3.2,2.6,1.8),BLK,k=.5); M.ell(H+V(1.2,-2.4,2.0),(.7,.4,.7),W,k=.05); man(M,28,-3,13,'#e8e2d0',13,'#c9322a',2,arms=((2.3,2.7),(.4,.7))); M.out('matte',.35); foam(2,58,15)
def kayak(t):
    a=t*2*pi; Y=L('#f2b820'); S=G(-33,33,-7,7,-3,9,.17); S.field(lambda x,y,z:(np.sqrt((x/30)**2+(y/4.4)**2+((z-1.2-1.7*(x/28)**2)/2.9)**2)-1)*2.4,Y,.3); S.field(lambda x,y,z:np.abs(z-1.6-1.7*(x/28)**2)-.42,L('#d23a34'),.12,'paint'); S.ell((0,0,4),(6.4,3,1.7),BLK,k=.2,op='sub'); S.path([(6.4*cos(b),2.9*sin(b),3.9) for b in np.linspace(0,2*pi,31)],[.42]*31,BLK,.1); [S.path([(q*(11+i*2.2),-1.6,3.9+.1*i),(q*(13.2+i*2.2),1.6,3.9+.1*i)],[.16]*2,L('#22252b'),.04) for q in(-1,1) for i in range(3)]; [S.ell((q*29.6,0,2.9),(.9,.5,.9),L('#22252b'),k=.2) for q in(-1,1)]; S.out('wet',.35)
    p=V(6.6,-1.6,12.6); d=unit(V(cos(a)*.75,-.55,.55*sin(a))); M=G(-10,14,-13,11,2,28,.19); man(M,0,0,3,'#d23a34',17,'#3a7ad0',vest='#22252b',arms=((1.0+.3*sin(a),1.75),(1.0-.3*sin(a),1.75))); M.out('matte',.35); P=G(-20,34,-24,20,-5,30,.27); P.cone(p-d*17,p+d*17,.46,.46,L('#22252b'),.1)
    for q in(-1,1): e=p+q*d*17; feather(P,e,e+q*d*7.4,1.9,W,(.5*q,.3,1),.42); P.path([e+q*d*.8,e+q*d*6.4],[.4,.16],RED,.12)
    P.out('wet',.35); foam(0,35,8)
def surfer(t):
    F=G(-52,18,-14,14,-2,34); F.field(lambda x,y,z:np.maximum(np.maximum(z-26*np.exp(-((x+20)/19)**2)*(1-.25*(y/12)**2),-(z+1)),np.abs(y)-12)*.55,L('#2f9dbb'),.4); F.ell((-5,0,16),(15,16,12),None,k=2,op='sub'); g=np.random.default_rng(2)
    for i in range(90): x=g.uniform(-46,-6); F.ell((x,g.uniform(-11,6),26*np.exp(-((x+20)/19)**2)+g.normal(0,1)),(g.uniform(1,2.6),)*3,W,k=.8)
    F.out('wet'); S=G(-20,26,-10,10,2,42); R=rot((0,1,0),-12); S.ell((2,0,6),(20,4.6,1.1),L('#ff6a3a'),k=.1,R=R); S.ell((2,-.4,6.6),(17,1.4,1.0),W,k=.1,R=R); man(S,0,0,8,'#1f6fb0',19,legs=True,hair='#e2b950',arms=((1.6,1.4),(-1.5,-1.6))); S.out(); foam(-8,46,10)
def swimmer(t):      # front crawl, in a red cap
    S=G(-14,18,-10,10,-5,16,.14); a=-2*pi*t; man(S,0,0,-7.9,FACES[4],19,hat='#e2322f',skin=4,hair=None,arms=((a,a+.35+.5*sin(a)),(a+pi,a+pi+.35-.5*sin(a)))); S.out('skin' if 'skin' in MAT else 'toy',.3); foam(1,11,5); foam(-9,8,3.4)
def bigyacht(t):
    S=G(-84,90,-20,20,-7,62,.46); S.hull(-74,80,15,13,5,L('#1e2a44'),L('#d9b24a'),5,0); S.field(lambda x,y,z:np.where(z<2.5,z-.9,9),L('#8f2a22'),.12,'paint'); ports(S,np.arange(-58,42,9),lambda x:-14.6+.0016*max(x+16,0)**1.8,6.6,1.25,rim='#d9b24a'); deckhouse(S,(-4,0,18),(50,11.5,4.8),W,n=12); S.box((-6,0,23.2),(54,12.4,.6),W,.4); deckhouse(S,(-4,0,27.6),(35,9.5,4),W,n=9); S.box((-6,0,32),(38,10.2,.5),W,.4); deckhouse(S,(0,0,35.6),(20,7,3.2),W,n=6); S.box((-2,0,39.2),(20,7.4,.45),W,.3)
    rail(S,[(-58+6.5*i,-12.2,23.4) for i in range(5)],3); rail(S,[(48+5*i,-10+1.45*i,15+.42*i) for i in range(7)],3.2); rail(S,[(-42+5*i,-10,32.2) for i in range(4)],2.6); pole(S,(-6,0,39),(-8,0,55),.9,W); S.cone((-14,0,51),(-2,0,51),.6,.6,W,.1); S.ell((-7.4,0,46),(3.2,3.2,3.2),W,k=.1); S.ell((-14,0,42.4),(2.3,2.3,2.3),W,k=.1)
    S.cyl((-60,0,13),(-60,0,20),4.4,4.0,W,.4); S.ell((-60,0,24.4),(8.4,3.2,3.4),L('#e2322f'),k=.4); S.ell((-54.6,-.6,25),(4,2.9,2.5),L('#14283a'),k=.2); S.path([(-67,0,25),(-76,0,27),(-77.4,0,30)],[1.5,.8,.5],L('#e2322f'),.4); S.cone((-60,0,27),(-60,0,29.4),.4,.4,BLK,.05); S.box((-60,0,29.6),(12,.6,.22),BLK*1.6,.15); S.box((-60,0,29.6),(.6,11,.22),BLK*1.6,.15); S.path([(-66,-2.6,20.6),(-54,-2.6,20.6)],[.35]*2,BLK,.1); S.out('wet',.35)
    M=G(-40,72,-13,9,10,48,.3); man(M,58,-1,15,'#f1ead8',14,'#f6f4ec',2); man(M,-31,-6.4,32.6,'#e0405f',12.5,skin=0,hair='#e2b950',arms=((1.4,2.4),(.3,.8))); man(M,-38,-6.8,32.6,'#2f6fb0',12.5,skin=1,arms=((1.2,2.2),(.4,.7)),face=1); M.out('matte',.35); foam(2,92,18); foam(-78,16,8)
def warship(t,big=0):
    S=G(-84,90,-18,18,-6,64,.45); A=L('#8291a0'); B=L('#a7b3be'); S.hull(-74,80,13,11,5,A,L('#4e5963'),5,0); S.field(lambda x,y,z:z-.4,L('#8f2a22'),.15,'paint'); S.box((-6,0,17),(28,9,6),B,.8); deckhouse(S,(-2,0,27),(13,7,4.6),B,n=6,rnd=.6); S.box((-2,0,32.2),(14.5,8,.6),A,.3); S.box((-12,-2,24),(5,5,2),A,.5); warshipm(S,1,A,B,-74,80); ports(S,np.arange(-60,48,7.5),lambda x:-12.6+.0016*max(x+12,0)**1.8,5.4,.85,rim='#59656f'); ports(S,np.arange(-28,20,6),-9.0,18,.8,rim='#59656f'); pole(S,(-2,0,32),(-2,0,58),1.0,A); [S.cone((-2-w,0,z),(-2+w,0,z),.45,.45,A,.1) for w,z in((8,49),(6,54))]; S.box((-2+0,0,45),(5.6*abs(cos(t*pi))+.7,.7,1.8),B,.3); [S.path([(-2+q*3.4,0,32),(-2,0,46)],[.4,.35],A,.1) for q in(-1,1)]
    S.cyl((-22,0,22),(-24,0,35),4.4,3.6,A,.4); S.cyl((-23.6,0,31.4),(-24.2,0,35.6),3.85,3.8,L('#22252b'),.2); S.cyl((-24,0,34.4),(-24.4,0,37),3,3,None,.2,op='sub'); [turret(S,x,z,d,1,A,B) for x,z,d in((40,16.5,1),(59,17.5,1),(-54,16.5,-1))]; rail(S,[(68-0+2.2*i,-6+1.4*i,15.6) for i in range(4)],2.6,1,'#c9d1d8',.2); rail(S,[(-72+5*i,-10.4,11.4) for i in range(3)],2.6,1,'#c9d1d8',.2); S.path([(66,-6.6,11),(66.4,-7.0,7.4)],[.5,.5],L('#2b3036'),.05); [S.path([(66.4,-7.0,7.0),(66.4+q*1.7,-7,8.2)],[.5,.25],L('#2b3036'),.1) for q in(-1,1)]; [S.ell((x,-9.6,20.6),(4,1.5,1.4),W,k=.2) for x in(-22,8)]; S.out('metal',.4); foam(2,94,17); foam(80,12,6)
def hms(t):
    S=G(-126,140,-26,26,-9,112,.68); A=L('#7c8a98'); B=L('#a5b1bc'); S.hull(-112,126,18,22,7,A,L('#4a545e'),8,0); S.field(lambda x,y,z:z-1,L('#8f2a22'),.2,'paint'); S.box((14,0,34),(30,13,12),B,1.0); deckhouse(S,(10,0,52),(20,10,7),B,n=8,rnd=.8); S.box((10,0,59.6),(22,11.4,.8),A,.4); deckhouse(S,(10,0,66),(13,8,5),B,n=5,rnd=.8); S.box((10,0,71.6),(14.6,9,.7),A,.3); S.box((-58,0,29),(26,12,7),B,1.0); warshipm(S,1.9,A,B,-112,126); ports(S,np.arange(-98,96,10.5),lambda x:-17.4+.0011*max(x+20,0)**1.85,13.4,1.45,rim='#59656f'); ports(S,np.arange(-12,44,9),-13.0,35,1.4,rim='#59656f'); ports(S,np.arange(-80,-34,9),-12.0,29,1.3,rim='#59656f')
    for x in(-68,-44): S.cyl((x,0,34),(x-2,0,60),7,5.8,A,.6); S.cyl((x-1.7,0,53.6),(x-2.2,0,61),6.1,6.0,L('#22252b'),.2); S.cyl((x-2,0,59),(x-2.4,0,63),4.8,4.8,None,.2,op='sub'); S.cyl((x-1.4,0,49.6),(x-1.6,0,51.6),6.4,6.3,W,.1)
    for x,h in((10,106),(-54,88)):
        z0=71 if x>0 else 36; pole(S,(x,0,z0),(x,0,h),1.4,A); [S.path([(x+q*5,0,z0),(x,0,z0+(h-z0)*.7)],[.7,.55],A,.2) for q in(-1,1)]; [S.cone((x-w,0,h-d),(x+w,0,h-d),.7,.7,A,.1) for w,d in((11,10),(7.5,17))]; S.box((x,0,h-4),(8*abs(cos(t*pi))+.8,.9,2.2),B,.3); [S.cone((x+q*w*.95,0,h-d),(x+q*w*.95,0,h-d+3.6),.35,.25,A,.1) for w,d in((11,10),(7.5,17)) for q in(-1,1)]
    [turret(S,x,z,d,1.75,A,B) for x,z,d in((66,32,1),(93,30.5,1),(-94,30,-1))]; rail(S,[(106+3.6*i,-8.6+1.6*i,28.6+.4*i) for i in range(5)],4.6,2,'#c9d1d8',.35); rail(S,[(-34+7*i,-12.4,22.4) for i in range(3)],4.4,2,'#c9d1d8',.35); [(S.ell((x,-14.4,42.5),(6,2.4,2.3),W,k=.3),S.box((x,-14.6,43.6),(5.6,2.2,.5),L('#ff8a2a'),.3)) for x in(-6,30)]; S.path([(104,-9.4,20),(104.6,-10.4,13)],[.8,.8],L('#2b3036'),.05); [S.path([(104.6,-10.4,12.4),(104.6+q*2.8,-10.4,14.6)],[.8,.4],L('#2b3036'),.1) for q in(-1,1)]; S.out('metal',.4)
    F=G(-126,-100,-4,4,24,54,.22); pole(F,(-108,0,24),(-110,0,52),.6); w_=lambda x:.7*sin((x+110)*.5+t*2*pi); F.field(lambda x,y,z:np.maximum.reduce([np.abs(y-w_(x))-.35,np.abs(z-46-.05*(x+110))-4.6,x+110,-(x+125)]),L('#22387e'),.1); fz=lambda x,z:(x+117.4,z-46-.05*(x+110)); onf=lambda x,z,d:np.where(x<-110.4,d,9)
    F.field(lambda x,y,z:onf(x,z,np.minimum(np.abs(fz(x,z)[1]*7.4-fz(x,z)[0]*4.6),np.abs(fz(x,z)[1]*7.4+fz(x,z)[0]*4.6))/8.7-.85),W,.08,'paint'); F.field(lambda x,y,z:onf(x,z,np.minimum(np.abs(fz(x,z)[1]*7.4-fz(x,z)[0]*4.6),np.abs(fz(x,z)[1]*7.4+fz(x,z)[0]*4.6))/8.7-.30),RED,.07,'paint'); F.field(lambda x,y,z:onf(x,z,np.minimum(np.abs(fz(x,z)[0]),np.abs(fz(x,z)[1]))-1.45),W,.08,'paint'); F.field(lambda x,y,z:onf(x,z,np.minimum(np.abs(fz(x,z)[0]),np.abs(fz(x,z)[1]))-.85),RED,.08,'paint'); F.out('fab',.3)
    M=G(-34,46,-16,2,44,86,.3); man(M,2,-7.4,72.4,'#22387e',13,'#f6f4ec',arms=((2.4,2.8),(.3,.6))); man(M,17,-7.0,72.4,'#f6f4ec',13,'#f6f4ec',2); M.out('matte',.35); foam(4,140,24); foam(126,18,8); return dict(label=dict(t='HMS ENORMOUS',x=66,y=-6.0,size=7.0,w=70,col='#eef2f5'))
def narcosub(t):
    S=G(-46,46,-9,9,-4,24,.24); C=L('#2f7f78'); S.field(lambda x,y,z:(np.sqrt((x/43)**2+(y/7.4)**2+((z+1.2)/6.6)**2)-1)*5.4,C,.3); S.field(lambda x,y,z:np.where(z<5.2,np.minimum(np.abs(((x+2)%9)-4.5)-.09,np.abs(z-2.4)-.08),9),C*.45,.08,'paint'); S.field(lambda x,y,z:-(nz(x,y,z,.28,6)*1.6-.95),L('#a8623a'),.4,'paint'); S.field(lambda x,y,z:-(nz(x,y,z,.22,2)*1.6-.75),C*1.35,.8,'paint'); [S.ell((x+dx,-(7.3*np.sqrt(max(1-(x/43)**2-(3.9/6.6)**2*0-.15,0))),z),(.28,.28,.28),L('#c9cfd4')*.7,k=.05) for x in np.arange(-30,34,9) for dx in(2.0,3.0) for z in(1.0,)]
    S.box((-1,0,7.4),(8,4.2,3.4),C*.95,1.0); S.box((-1,0,10.9),(6.2,3.4,.5),L('#59656f'),.3); S.box((3.6,-4.0,8.4),(3.0,.6,1.3),L('#14283a'),.3); S.path([(1.4,-4.4,7.4),(5.6,-4.4,9.4)],[.25,.15],L('#8fc3da'),.05); S.path([(-6.4,0,10),(-6.4,0,19),(-3.0,0,19.6)],[.8,.8,.95],L('#59656f'),.25); S.ell((-2.2,0,19.6),(.5,.8,.8),L('#8fd0ff'),k=.05); S.path([(-10,2,4),(-11.6,2,13),(-13.4,2,14.2)],[.7,.7,.6],L('#59656f'),.2); S.path([(-24,-4.8,3.4),(-17,-5.6,4.0)],[.8,.8],L('#d9743f'),.2); S.path([(-24,-5.6,3.0),(-23,-5.8,5.2)],[.45,.45],W,.05)
    [S.box((14+i*5.6,-1.4,4.7-.22*i*i*.6),(2.3,2.6,1.6),L(['#c9a06a','#b98a52','#c9a06a'][i]),.4,rot((0,0,1),8*(i-1))) for i in range(3)]; [S.path([(14+i*5.6,-4.0,3.4-.2*i),(14+i*5.6,-3.6,6.5-.3*i),(14+i*5.6,1.6,6.4-.3*i)],[.22]*3,L('#e0cfa2'),.05) for i in range(3)]; g=np.random.default_rng(3); [S.path([(x,-6.9,1.6),(x+g.normal(0,.5),-7.3,-.8)],[.35,.2],L('#4f7a35'),.1) for x in g.uniform(-26,26,12)]; S.out('wet',.35); M=G(-9,9,-6,6,8,26,.17); man(M,.6,0,10.2,'#3a3f47',12.5,None,2,hair='#1a1412',beard='#1a1412',arms=((1.2,2.3),(.9,2.0))); M.out('matte',.3); foam(0,48,9)
def taxboat(t):
    S=G(-40,44,-13,13,-5,32,.3); A=L('#7d8894'); S.hull(-32,36,9,9,3,A,L('#d9a72e'),4); S.field(lambda x,y,z:np.where(np.abs(((x+z*1.0)%7)-3.5)<1.75,np.abs(z-6.2-4*np.clip((x+32)/68,0,1)**3)-1.1,9),L('#22252b'),.1,'paint'); C=L('#aab3bc'); S.box((-14,0,16),(8.6,6.4,8),C,.8); S.box((-14,0,25),(10,7.6,1.3),L('#4a5560'),.5); S.box((-12.6,-6.2,17.6),(5.4,.9,3.2),None,.4,op='sub'); S.box((-12.6,-6.0,17.6),(5.4,.5,3.2),L('#17303f'),.4); S.path([(-16.4,-6.6,15.2),(-12.4,-6.6,20.2)],[.45,.3],L('#8fc3da'),.1); S.path([(-18,-6.6,14.4),(-7.2,-6.6,14.4),(-7.2,-6.6,20.8),(-18,-6.6,20.8),(-18,-6.6,14.4)],[.35]*5,L('#4a5560'),.08); pole(S,(-18,0,26),(-18,0,31),.35,L('#c9cfd4')); S.ell((-10,0,27.4),(1.5,1.5,1.5),L('#ffb52e'),k=.1); [S.cyl((x,-9.2,3.4),(x,-7.6,3.6),2.1,2.1,L('#1d1e22'),.4) for x in(-24,-4,14)]; S.path([(20,-7.0,12.4),(32,-3.4,15.2),(35.4,0,16.2)],[.32]*3,L('#c9cfd4'),.06); [S.path([(x,y,8.6),(x,y,z)],[.28,.28],L('#c9cfd4'),.06) for x,y,z in((20,-7,12.4),(32,-3.4,15.2))]; S.out('wet',.4)
    M=G(-4,26,-11,9,6,38,.2); man(M,10,-1,8.4,'#23272f',19,'#1a1b20',beard=None,hair='#3a2a1c',arms=((.9,2.0),(.9,1.9))); M.path([(10.4,-3.4,14.8),(10.8,-3.6,12)],[.7,.3],L('#c8202c'),.05); M.box((18.4,-4.6,17.6),(.45,2.7,3.8),L('#b98552'),.3,rot((0,0,1),30)@rot((0,1,0),-14)); M.box((17.9,-4.7,17.5),(.3,2.3,3.2),W,.1,rot((0,0,1),30)@rot((0,1,0),-14)); M.box((17.8,-5,21),(.5,.9,.5),L('#8d949a'),.1,rot((0,0,1),30)); M.out('matte',.35); foam(1,42,12)
def protestboat(t):
    S=G(-34,38,-11,11,-5,12,.21); GR=L('#2f8a4a'); S.hull(-29,33,8,6,4,W,GR,3); S.field(lambda x,y,z:np.where(z<2,np.abs(z-.8)-.3,9),GR,.08,'paint'); S.path(bez([(-29,-6.4,6.3),(4,-10,6.2),(31,-2.6,9)],12),[.5]*12,L('#b87a3c'),.12); [S.box((x,0,4),(1.6,6.6,.4),L('#c79a5c'),.2) for x in(-20,4)]
    for q in range(3): b=pi/2+q*2*pi/3; S.path([(-20+1.9*cos(b),-7.6,3.0+1.9*sin(b)),(-20+1.9*cos(b+2*pi/3),-7.6,3.0+1.9*sin(b+2*pi/3))],[.42,.42],GR,.08)
    S.out('wet',.35); K=G(-34,38,-6,5,3,72,.3); pole(K,(-8,0,4),(-8,0,68),.85,L('#8a6232')); pole(K,(-8,0,11),(11,0,11.6),.5,L('#8a6232')); pole(K,(17.6,-2.6,8),(17.6,-3,46),.65,L('#a5793f')); K.out('wood',.4); F=G(-12,40,-8,5,8,72,.26); sail(F,[(-6.8,0,65),(-6.8,0,12.6),(9.4,0,12.6)],3.4,L('#a9dcb0')); F.field(lambda x,y,z:np.where(x<9,np.abs((z%7.5)-3.75)-.12,9),L('#6fae7c'),.1,'paint'); sail(F,[(-8,0,70),(-8,0,66),(0,0,68+sin(t*2*pi))],.6,GR)
    F.box((17.6,-3.6,53),(17.6,.5,6.8),L('#fbf8ee'),.4); F.field(lambda x,y,z:np.where(z>45,np.abs(np.maximum(np.abs(x-17.6)-16.4,np.abs(z-53)-5.6))-.35,9),GR,.1,'paint'); F.out('fab',.35); M=G(4,30,-12,8,3,36,.19); man(M,15.6,-.6,4.4,'#e8b63a',18.5,None,hair='#7a4a28',beard='#8a5a34',arms=((1.0,2.5),(1.4,2.0))); M.path([(15.6+3.5*cos(b),-.8+3.4*sin(b),19.4+.3*sin(b*3)) for b in np.linspace(0,2*pi,25)],[.45]*25,GR,.1); M.out('matte',.35); foam(1,38,10)
def raft(t):
    a=t*2*pi; S=G(-32,32,-17,15,-4,6,.24); g=np.random.default_rng(2)
    for i in range(7): y=-12+i*4; x0=-27+3*g.random(); x1=27-3*g.random(); c=L('#a5743f')*g.uniform(.72,1.1); S.cone((x0,y,.6),(x1,y,.6),2.2,2.0,c,.12); [S.cyl((x+q*.05,y,.6),(x+q*.7,y,.6),1.75,1.7,L('#e0b87c'),.1) for x,q in((x0-1.9,-1),(x1+1.7,1))]
    for x in(-19,0,19): S.cone((x,-14.6,2.9),(x,14.2,2.9),1.0,.95,L('#7a5230'),.12); [S.path([(x+1.2*cos(b),-12+i*4,2.6+1.4*sin(b)) for b in np.linspace(-.5,pi+.5,7)],[.35]*7,L('#e0cfa2'),.06) for i in range(7)]
    S.out('wood',.35); K=G(-18,20,-6,6,2,62,.32); pole(K,(-12,0,2),(-12,0,59),1.15,L('#7a5230')); pole(K,(-13,-.6,55),(13,-.6,52),.6,L('#8a6232')); K.path([(-12+1.6*cos(b),1.6*sin(b),54.4+.05*b) for b in np.linspace(0,6*pi,40)],[.4]*40,L('#e0cfa2'),.06); K.out('wood',.4); F=G(-14,18,-8,4,20,60,.26); sail(F,[(-11,-.6,54.4),(12.6,-.6,51.6),(14+sin(a),-.6,27),(-11,-.6,30)],3.6,L('#efe8d4')); F.field(lambda x,y,z:np.abs((x%6)-3)-.16,L('#c9bd9c'),.12,'paint'); F.field(lambda x,y,z:nz(x,y,z,.22,4)*-1.6+1.2,L('#d9ceb0'),1,'paint')
    for x,z,w,h,c in((3.4,42,3.6,3.6,'#c9834a'),(-5.6,34,2.6,2.2,'#6f8fae')): F.field(lambda X,Y,Z:np.maximum(np.abs(X-x)-w,np.abs(Z-z)-h),L(c),.08,'paint'); F.field(lambda X,Y,Z:np.where((np.abs((X+Z)%1.6-.8)<.42),np.abs(np.maximum(np.abs(X-x)-w+.5,np.abs(Z-z)-h+.5))-.12,9),W,.06,'paint')
    F.out('fab',.35); M=G(2,30,-10,10,2,30,.2); man(M,14,-2,4.4,'#c8843c',18.5,'#2a6bd0',hair='#3a2416',beard='#4a2f1c',arms=((.7,1.4),(.3,.9))); M.path([(14.4,-3.6,4.9),(19.4,-4.4,8.2),(22,-4.6,3.9)],[1.9,1.6,1.3],L('#4f6a86'),.3); M.path([(22,-4.6,3.6),(24.2,-4.8,3.7)],[1.1,.9],L(FACES[0]),.2); M.out('matte',.35); foam(0,34,15)
def tinyboat(t):
    S=G(-14,14,-7,7,-4,5,.13); C=L('#8a5a30'); S.field(lambda x,y,z:np.maximum((np.sqrt((x/11)**2+(y/5.4)**2+((z-3)/5.4)**2)-1)*4.4,z-3),C,.2); coir(S,3,1.2,.22); S.ell((0,0,3.4),(9.6,4.4,3),L('#f1e7cf'),k=.2,op='sub'); S.path([(10.4*cos(b),4.9*sin(b),2.8) for b in np.linspace(0,2*pi,31)],[.42]*31,L('#e9dcc0'),.12); S.out('matte',.3); P=G(-4,4,-4,4,0,32,.13); P.path([(0,0,1),(.2,0,16),(0,0,31)],[.5,.42,.3],L('#8a6232'),.1); P.path([(0,0,20.0),(1.4,0,21.4)],[.25,.15],L('#8a6232'),.1); P.out('wood',.3)
    F=G(-2,15,-6,3,4,32,.13); g=L('#5fb048'); F.field(lambda x,y,z:np.maximum(np.abs(y+2.2*sin(np.clip((x)/13,0,1)*pi)*.8)-.22,((x/12.6)+np.abs((z-17)/13.2)**1.7-1)*5),g,.05); F.field(lambda x,y,z:np.where(x<0,9,np.abs(z-17-.02*x)-.24),L('#c9e58a'),.1,'paint'); F.field(lambda x,y,z:np.abs(((np.abs(z-17)-x*.7)%2.6)-1.3)-.10,L('#c9e58a'),.12,'paint'); F.out('wet',.3); foam(0,16,7)
def passenger(p,x,y,z,yaw=0.,roll=0.,wave=0.):
    """One person sitting in the boat, seen from the waist up and modelled facing the viewer, then turned by yaw degrees towards the bow (+x)."""
    k=p.get('k',1.)*1.2; sk=L(p['skin'])*1.5+V(.026,.013,.008); hc=L(p.get('hair','#17110d')); st=p['style']; w=p.get('w',1.); sh=L(p['shirt']); H=V(0,-.3,11.2); lo,hi=(-7,-6,-1.5),(7,6,21); objs=[]
    T_=G(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2],.125)                                          # clothes
    T_.cone((0,0,-.6),(0,0,5.4),3.2*w,2.8*w,sh,.4); T_.ell((0,0,5.9),(3.9*w,2.3,1.7),sh,k=.9); T_.cone((0,-.1,6.6),(0,-.2,7.7),1.75,1.5,sh*.85,.4)
    arm=p.get('arm','lap'); A={'lap':((3.9,-1.0,2.6),(1.5,-3.6,1.4)),'hug':((4.0,-1.6,3.0),(.4,-4.0,3.4)),'side':((4.7,-.6,2.4),(5.0,-2.6,.8)),'wave':((5.6,-.8,7.6),(5.2+.9*wave,-1.4,11.6))}
    hands=[]
    for q in(-1,1):
        e,h=[V(q*c[0],c[1],c[2]) for c in A['wave' if arm=='wave' and q==1 else 'lap' if arm=='wave' else arm]]; s0=V(q*3.5*w,0,5.7); T_.path([s0,e,h],[1.35,1.15,.95],sh,.35); hands.append((q,h,(h-e)/np.linalg.norm(h-e)))
    if p.get('print'): pc=L(p['print']); T_.field(lambda x,y,z:.35-np.abs(sin(x*1.6+sin(z*1.3))*cos(z*1.5+y)),pc,.12,'paint')
    if p.get('vest'):
        c=L(p['vest']); f=lambda x,y,z:np.sqrt((x/(4.0*w))**2+((y+.1)/3.5)**2)*3.6-3.6
        T_.field(lambda x,y,z:np.maximum.reduce([f(x,y,z),np.abs(z-3.4)-3.4,np.where(y<0,(1.0+.28*np.clip(z-2.4,0,9))*(z>2.4)-np.abs(x),-9)-.15])*.8,c,.3)      # foam jacket, open at the neck
        for zz in(1.3,4.1): T_.field(lambda x,y,z:np.maximum(np.abs(z-zz)-.42,f(x,y,z)-.25),L('#23262c'),.12,'paint')
        T_.field(lambda x,y,z:np.maximum(np.abs(z-5.6)-.3,np.maximum(f(x,y,z)-.25,1.7-np.abs(x))),L('#eef0ea'),.12,'paint'); [T_.box((0,-3.75,zz),(.75,.3,.5),L('#23262c'),.15) for zz in(1.3,)]
    objs.append(T_.out('fab',.4))
    S=G(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2],.105)                                           # head and hands
    fem=p.get('fem'); jw=.88 if fem else 1.; S.cone((0,.1,6.2),H,1.35,1.5,sk,.5); S.ell(H,(3.25,3.2,3.55),sk,k=.4); S.ell(H+V(0,-.75,-1.75),(2.55*jw,2.25,2.05),sk,k=1.1)
    for q in(-1,1):
        S.ell(H+V(q*3.2,.2,-.1),(.55,.8,1.05),sk,k=.25); S.ell(H+V(q*3.55,-.05,-.1),(.25,.4,.6),sk*.7,k=.15,op='sub'); S.ell(H+V(q*1.55,-2.35,-1.0),(1.0,.75,.8),sk*1.06,k=.7)
        S.ell(H+V(q*1.32,-3.0,.55),(1.0,.75,.85),sk*.86,k=.3,op='sub')
    for q in(-1,1): S.ell(H+V(q*1.3,-2.62,1.0),(.98,.86,.50),sk*.86,k=.12); S.ell(H+V(q*1.3,-2.60,-.12),(.92,.80,.36),sk*.95,k=.2)
    S.ell(H+V(0,-3.15,.25),(.42,.6,1.0),sk,k=.5); S.ell(H+V(0,-3.55,-.42),(.74,.62,.56),sk*1.05,k=.35); [S.ell(H+V(q*.62,-3.25,-.52),(.42,.45,.38),sk,k=.25) for q in(-1,1)]
    sm=p.get('smile',.35); lip=sk*.62+L('#a04a44')*.30 if not fem else sk*.5+L('#a83f45')*.42; S.path(bez([(-1.15,-3.02,H[2]-1.75+sm),(-.4,-3.5,H[2]-2.12),(.4,-3.5,H[2]-2.12),(1.15,-3.02,H[2]-1.75+sm)],12),[.1]+[.24]*10+[.1],lip,.12); S.path(bez([(-1.1,-3.2,H[2]-1.72+sm),(0,-3.85,H[2]-2.18),(1.1,-3.2,H[2]-1.72+sm)],10),[.075]*10,sk*.25,.05,'sub')
    for q,h,d in hands:
        S.ell(h+d*.6,(.95,.85,1.0),sk,k=.3); [S.cone(h+d*1.0+V(o*.42,0,0),h+d*2.1+V(o*.62,-.1,0),.32,.27,sk*.98,.2) for o in(-1.2,-.4,.4,1.2)]
    objs.append(S.out('skin',.45))
    E=G(-4,4,-5,0,8,15,.09)
    for q in(-1,1):                                                                          # dark brown eyes under relaxed lids
        c=H+V(q*1.3,-2.62,.5); d=V(p.get('look',.1),-.95,-.02); d/=np.linalg.norm(d); E.ell(c,(.74,.70,.70),L('#e9e0d2'),k=.05); E.ell(c+d*.30,(.50,.50,.50),L('#2a1508'),k=.04); E.ell(c+d*.46,(.36,.36,.36),L('#0a0605'),k=.03); E.ell(c+d*.76+V(.13,0,.17),(.09,.06,.09),L('#ffffff'),k=.01)
    objs.append(E.out('wet',.25)); B=G(lo[0],hi[0],lo[1],hi[1],lo[2],hi[2],.115)                # hair, brows, lids and hats
    for q in(-1,1): B.path(bez([(q*.55,-3.35,H[2]+1.62),(q*1.4,-3.42,H[2]+2.0),(q*2.35,-2.75,H[2]+1.55)],7),[.17 if fem else .27]*6+[.1],hc,.1)
    bump=lambda x,y,z:.10*sin(x*5.1+1)*sin(y*5.3)*sin(z*5.2+2); line=lambda x,y,z:(1.75-.95*np.clip(y+3.2,0,4.3))-(z-H[2])                                    # hairline: high in front, low behind
    def cap(r,c=(0,.15,.35),col=hc,ln=line): B.field(lambda x,y,z:np.maximum((np.sqrt(((x-c[0])/r[0])**2+((y-H[1]-c[1])/r[1])**2+((z-H[2]-c[2])/r[2])**2)-1)*min(r)+bump(x,y,z),ln(x,y,z)*.7),col,.2)
    g=np.random.default_rng(p.get('seed',1))
    if st in('crop','bun','braids','locs','fade'): cap((3.38,3.38,3.5) if st=='fade' else (3.6,3.6,3.75))
    if st=='afro': cap((5.0,4.8,4.9),(0,.9,1.7),ln=lambda x,y,z:(1.9-.95*np.clip(y+3.2,0,3.9))-(z-H[2]))
    if st=='puffs': cap((3.45,3.45,3.55)); [B.field(lambda x,y,z:np.sqrt((x-q*3.1)**2+(y-.4)**2+(z-H[2]-3.2)**2)-1.95+bump(x,y,z),hc,.2) for q in(-1,1)]; [B.ell((q*2.5,.2,H[2]+2.5),(.75,.75,.75),L(p['bead']),k=.1) for q in(-1,1)]
    if st=='bun': B.field(lambda x,y,z:np.sqrt((x/1.1)**2+((y-1.0)/1.1)**2+(z-H[2]-4.7)**2)-1.8+bump(x,y,z),hc,.4)
    if st in('braids','locs'):
        n=13; ln=p.get('len',6.2)
        for i in range(n):
            a=-2.15+4.3*i/(n-1); d=V(sin(a),cos(a),0); s=3.5; e=H+V(d[0]*4.0,d[1]*3.4+.4,-ln+.7*g.random()); B.path(bez([H+V(d[0]*2.2,d[1]*2.2,2.9),H+V(d[0]*4.1,d[1]*4.0,1.2),H+V(d[0]*4.2,d[1]*3.8,-2),e],9),[.5]*8+[.38],hc,.08)
            if p.get('bead') and i%2==0: B.ell(e+V(0,0,.1),(.56,.56,.5),L(p['bead']),k=.05)
    if st=='wrap':
        c1,c2=L(p['wrap'][0]),L(p['wrap'][1]); fr=lambda x,y,z:(1.55-.75*np.clip(y+3.2,0,4.6))-(z-H[2]); B.field(lambda x,y,z:np.maximum((np.sqrt((x/3.85)**2+((y-.2)/3.85)**2+((z-H[2]-1.0)/4.1)**2)-1)*3.8+.12*sin((z*1.4+x*.8)*2.2),fr(x,y,z)*.8),c1,.15)
        B.ell((.9,-2.0,H[2]+4.5),(1.9,1.3,1.25),c1,k=.4,R=rot((0,1,0),18)); B.ell((-1.2,-1.8,H[2]+4.7),(1.5,1.1,1.1),c1,k=.35,R=rot((0,1,0),-22)); B.field(lambda x,y,z:np.maximum(np.maximum(.25-np.abs(sin((z*1.4+x*.8)*1.1)),-.0+(np.abs(sin((z*1.4+x*.8)*1.1))-.55)),fr(x,y,z)),c2,.1,'paint')
    if st=='cap':
        c=L(p['wrap'][0]); cap((3.45,3.45,3.5)); B.field(lambda x,y,z:np.maximum((np.sqrt((x/3.75)**2+((y-.1)/3.8)**2+((z-H[2]-.9)/3.7)**2)-1)*3.7,1.75-(z-H[2])),c,.1); B.field(lambda x,y,z:np.maximum((np.sqrt((x/2.7)**2+((y+3.9)/2.6)**2)-1)*2.6,np.abs(z-H[2]-1.85+.06*x*x)-.2),c*.75,.12)
    if st=='bald': B.field(lambda x,y,z:np.maximum((np.sqrt((x/3.45)**2+((y-.1)/3.42)**2+((z-H[2])/3.6)**2)-1)*3.4+bump(x,y,z),np.maximum(z-H[2]-.9,-(y+.5))),hc,.15)
    if p.get('beard'):
        bl=p['beard']; bc=hc; B.field(lambda x,y,z:np.maximum.reduce([(np.sqrt((x/2.95)**2+((y+1.0)/2.75)**2+((z-H[2]+1.7)/(2.2+bl))**2)-1)*2.7+bump(x,y,z),(z-H[2]+.95)-.16*x*x*.9,-(np.sqrt((x/1.45)**2+((z-H[2]+1.75)/.72)**2)-1),y+.2]),bc,.15); B.path(bez([(-1.35,-3.25,H[2]-1.45),(0,-3.95,H[2]-.95),(1.35,-3.25,H[2]-1.45)],9),[.18]+[.27]*7+[.18],bc,.1)
    objs.append(B.out('matte',.35))
    if p.get('glasses') or p.get('earring'):
        J=G(-5,5,-5.4,1,7.5,14,.085); gc=L('#22252b')
        if p.get('glasses'):
            for q in(-1,1): t_=np.linspace(0,2*pi,25); J.path([(q*1.36+1.12*cos(a),-3.62-.02*abs(cos(a)),H[2]+.55+1.0*sin(a)) for a in t_],[.13]*25,gc,.03); J.cone((q*2.45,-3.55,H[2]+.7),(q*3.3,-.2,H[2]+.6),.12,.12,gc)
            J.cone((-.3,-3.75,H[2]+.7),(.3,-3.75,H[2]+.7),.12,.12,gc)
        if p.get('earring'): [J.ell((q*3.45,-.1,H[2]-1.5),(.32,.32,.55),L('#f2b632'),k=.05) for q in(-1,1)]
        objs.append(J.out('metal' if p.get('earring') else 'toy',.3))
    M_=__import__('mathutils').Matrix; m=M_.Translation(Vector((x,y,z))*U)@M_.Rotation(np.radians(yaw),4,'Z')@M_.Rotation(np.radians(roll),4,'Y')@M_.Scale(k,4)
    for o in objs: o.matrix_world=m
ORA,ORB,ORC='#ff7414','#ffa21a','#ee4a22'
# A boatful of individuals: old, young, families and friends. x, y, z, yaw and then who they are.
ABOARD=[(-23,5.6,9.6,24,dict(skin='#5a3420',style='bald',hair='#d9d6cf',beard=.9,glasses=1,shirt='#3d5a80',vest=ORB,seed=1,look=.15)),
 (-12,5.8,10.2,14,dict(skin='#7b4a2c',style='wrap',wrap=('#e8a91d','#1d7a5a'),shirt='#1d7a5a',vest=ORA,fem=1,earring=1,smile=.5,seed=2)),
 (-.5,5.4,10.6,30,dict(skin='#3f2417',style='fade',shirt='#efe9da',vest=ORC,smile=.55,w=1.12,k=1.05,seed=3,look=.3)),
 (10.5,5.6,9.9,-6,dict(skin='#8a5533',style='afro',shirt='#7a3fa0',vest=ORB,fem=1,earring=1,smile=.6,seed=4,look=-.2)),
 (21,5.2,9.6,34,dict(skin='#4d2c1b',style='locs',len=5.4,shirt='#2f8f9d',vest=ORA,beard=.15,seed=5,look=.3)),
 (-17.5,-1.8,4.6,30,dict(skin='#6a3f26',style='braids',bead='#f2c53a',shirt='#d8457a',vest=ORC,fem=1,smile=.6,seed=6,k=.93)),
 (-6.4,-2.2,4.4,8,dict(skin='#4a2a1a',style='wrap',wrap=('#b5278a','#f3c22f'),shirt='#5b2c83',print='#f3c22f',vest=None,fem=1,arm='hug',smile=.45,w=1.12,seed=7)),
 (4.8,-2.2,4.8,24,dict(skin='#7a4a2e',style='crop',hair='#8d8a86',beard=.3,shirt='#c9b48a',vest=ORB,seed=8,smile=.4,look=.2)),
 (15.6,-2.0,4.6,16,dict(skin='#573220',style='cap',wrap=('#2456a8',),shirt='#d9dde2',vest=ORA,seed=9,smile=.5,k=.96)),
 (26.5,-1.0,5.0,42,dict(skin='#69402a',style='puffs',bead='#ff5a7a',shirt='#ffd23a',vest=ORC,fem=1,arm='wave',smile=.75,seed=10,k=.74)),
 (-6.0,-6.0,4.9,18,dict(skin='#5c3521',style='fade',shirt='#38a169',vest=None,smile=.6,seed=11,k=.52,look=.2))]     # a small child on a lap
def dinghy(t):
    """An overloaded inflatable: patched rubber tubes, a grab rope, an outboard and eleven passengers plus the helmsman."""
    a=t*2*pi; S=G(-50,52,-17,17,-4,26,.21); K=L('#3f4854'); K2=L('#77828f'); tube=lambda q:[(-38,q*9.6,4.4),(-10,q*10.2,4.0),(14,q*10.0,4.2),(29,q*7.6,5.8),(39,q*3.6,8.6),(43,0,9.8)]
    for q in(-1,1):
        P=bez(tube(q)[:3],12)+bez([tube(q)[2],(26,q*9.6,4.6),(38,q*6.4,8.2),(43,0,10)],14)[1:]; S.path(P,[4.8]*(len(P)-6)+[4.7,4.6,4.4,4.2,4.0,3.9],K,.25); S.cone((-38,q*9.6,4.4),(-45,q*9.6,4.8),4.7,1.5,K*.8,.4)
    S.box((-37,0,6),(1.3,8,5),L('#5b4632'),.4); S.box((-8,0,2.4),(28,7,1.),L('#8a6a45'),.4)
    S.field(lambda x,y,z:np.maximum(np.abs(z-(4.1+.0042*np.clip(x-14,0,99)**2))-.62,-(np.abs(y)-9)+np.clip(x-16,0,99)*.5),L('#e2761f'),.15,'paint')                     # rubbing strip
    for x0 in(-30,-15,0,13): S.field(lambda x,y,z:np.abs(x-x0)-.28,K2*.7,.12,'paint')                                                                             # glued seams
    S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(x+22.4)-2.3,np.abs(z-6.6)-1.3),y),L('#59708a'),.2,'paint'); S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(x-6.4)-1.6,np.abs(z-7.2)-1.1),y),L('#6b7682'),.2,'paint')                                        # puncture patches
    S.out('toy',.5); R=G(-46,50,-17,8,0,20,.17)
    for i in range(8): x0=-32+i*6.3; R.path(bez([(x0,-14.6,6.4),(x0+3.1,-15.5,3.2),(x0+6.3,-14.5,6.4)],8),[.34]*8,L('#efe7cf'),.05); R.ell((x0,-14.5,6.5),(.75,.5,.75),L('#20242a'),k=.1)
    R.path(bez([(43,-2,13),(47,-4,8),(45,-6,2),(47,-5,.5)],10),[.42]*10,L('#d8c79c'),.05); R.cone((30,-10.2,10),(33.5,-8.6,11.4),.6,.6,L('#20242a'),.1); R.cyl((-30,-13.0,8.2),(-30,-13.8,9.0),.9,.8,L('#c9ced4'),.1); R.out('matte',.35)
    M=G(-56,-34,-7,7,-4,24,.17); Z=.25*sin(a*3); M.box((-43.6,0,14+Z),(3.6,3.0,3.4),L('#2b3038'),1.4); M.box((-43.6,0,17.6+Z),(3.3,2.7,.8),L('#c9372c'),.6,k=.3); M.box((-43.6,-3.05,14+Z),(2.4,.2,.7),L('#e9ecef'),.1); M.box((-43.8,0,6),(1.3,1.5,6.5),L('#3a4049'),.5); M.cone((-40.4,0,13.4),(-33,-1.6,14.2),.55,.55,L('#1c1f24'),.2); M.out('toy',.4)
    C=G(-34,38,-13,3,3,16,.17); C.box((33,-3.5,11),(2.6,1.6,2.8),L('#d23a2e'),.7); C.box((33,-3.5,14),(1.2,.5,.5),L('#d23a2e'),.2); C.box((-29.5,-7.2,10),(3.2,2.0,2.5),L('#2d5f8f'),1.1); C.path([(-31,-9.3,10),(-29.5,-9.6,12.8),(-28,-9.3,10)],[.3]*3,L('#1d3f61'),.1); C.out('fab',.4)
    passenger(dict(skin='#4a2a1a',style='cap',wrap=('#b8322a',),shirt='#4b5f3a',vest=ORB,arm='side',smile=.3,seed=12),-32.5,2.0,9.2+.4*sin(a+1),36,1.5*sin(a))
    for i,(x,y,z,yaw,p) in enumerate(ABOARD): passenger(p,x*1.03,y,z+(1.0 if y>3 else -.6)+.55*sin(a+i*1.9),yaw,2.4*sin(a+i*1.3),wave=sin(a*2))
    foam(1,54,15)
def trawler(t):
    S=G(-40,46,-13,13,-4,38,.3); S.hull(-32,36,9,10,3,L('#3f8cc4'),W,5); S.field(lambda x,y,z:z-.6,L('#8f2a22'),.12,'paint'); S.field(lambda x,y,z:-(nz(x,y*0,z,.35,3)*1.5-.95)+np.where(z<8,0,9),L('#a8623a'),.5,'paint'); S.path(bez([(-32,-7.6,10.4),(4,-11.4,10.2),(33,-3.6,14)],14),[.55]*14,L('#b87a3c'),.12); C=L('#f4ecd8'); S.box((9,0,17),(8.5,6.5,8),C,.8); S.field(lambda x,y,z:np.where((y<-5.6)&(y>-7.4)&(np.abs(x-9)<8.4)&(z>10),np.abs((x%2.1)-1.05)-.06,9),C*.72,.06,'paint'); S.box((9,0,26),(10.5,8,1.5),L('#c8452e'),.6); S.box((14,-6.6,19.6),(3.4,1.0,2.8),None,.4,op='sub'); S.box((14,-6.2,19.6),(3.4,.4,2.8),L('#17303f'),.4); S.path([(12,-6.8,17.8),(15.4,-6.8,21.6)],[.4,.25],L('#8fc3da'),.1); S.path([(10.6,-6.7,16.8),(17.4,-6.7,16.8),(17.4,-6.7,22.4),(10.6,-6.7,22.4),(10.6,-6.7,16.8)],[.35]*5,L('#c8452e'),.08)
    S.path([(4.2+2.2*cos(b),-6.7,19+2.2*sin(b)) for b in np.linspace(0,2*pi,21)],[.5]*21,L('#d9a24a'),.08); S.ell((4.2,-6.6,19),(2,.4,2),L('#17303f'),k=.05); S.cyl((15,2,27),(15,2,33),1.7,1.5,L('#2f3a44'),.2); S.cyl((15,2,30.4),(15,2,31.8),1.8,1.75,L('#e2b33a'),.1); S.path([(-20+4*cos(b),-10.4,5.4+0+2.6*sin(b)) for b in np.linspace(0,2*pi,25)],[.9]*25,L('#f0f0ea'),.1); S.field(lambda x,y,z:np.where((y<-9)&(np.abs(x+20)<6),-np.cos(4*np.arctan2(z-5.4,x+20))*2+.6,9),RED,.12,'paint'); [S.cyl((x,-9.8,5),(x,-8.8,5),1.8,1.8,L('#1d1e22'),.4) for x in(-6,24)]
    g=np.random.default_rng(3); [S.ell((-22+g.normal(0,4),g.normal(0,3),9+g.random()*3),(2.0,.8,.9),L(['#8fb4c8','#c3d3da','#6f93ad'][i%3]),k=.15,R=rot((0,0,1),g.uniform(0,180))) for i in range(18)]; S.out('wet',.35); K=G(-32,2,-5,5,6,54,.28); pole(K,(-9,0,8),(-9,0,50),1.0); K.cone((-9,0,42),(-29,0,24),.8,.65,DK,.1); K.cyl((-9,0,50),(-9,0,51.6),1.0,1.0,L('#ffd98a'),.2); K.out('wood',.4); [rope(p,q,.14,'#5f564c') for p,q in(((-9,0,49),(-29,0,24)),((-9,0,49),(8,0,28)),((-9,0,49),(35,0,15)))]
    N_=G(-37,-19,-7,7,3,26,.16); a=t*2*pi                                                                                                                                                            # the net, hung to dry
    for i in range(9): u=i/8*2*pi; N_.path(bez([(-29,0,24),(-28.4+5.4*cos(u),3.6*sin(u),19),(-28.6+3.6*cos(u+1),2.6*sin(u+1),9.6)],9),[.15]*9,L('#e9dcae'),.04); N_.path(bez([(-29,0,24),(-28.4+5.4*cos(u),3.6*sin(u),19),(-28.6+3.6*cos(u-1),2.6*sin(u-1),9.6)],9),[.15]*9,L('#e9dcae'),.04)
    [N_.ell((-28.6+3.8*cos(b),2.7*sin(b),9.4),(.8,.8,.8),L('#ff8a2a'),k=.1) for b in np.linspace(0,2*pi,8)[:-1]]; N_.out('fab',.25); M=G(-14,34,-11,10,6,34,.2); man(M,-3,-3.4,8.6,'#e8b63a',17,'#e8b63a',2,beard='#d9d4c8',hair='#b9b4ac'); man(M,24.6,-1.6,9.6,'#d9743f',17,None,1,arms=((1.2,1.9),(.2,.7))); M.out('matte',.35); foam(1,42,12)
def trawlerisle(t):   # cunningly disguised as an island
    trawler(t); S=G(-44,50,-17,9,2,74,.45); SA=L('#f0d29a'); S.ell((2,-8,7),(38,7,15),SA,k=2.5); S.box((2,-8,-4),(60,12,9),SA,.1,op='sub'); pts=[(7,-9,16),(8,-9,34),(13,-9,56)]; S.path(pts,[2.6,2.2,1.6],L('#a9764a'),.6)
    for i in range(7):
        a=i/7*2*pi+.3; dx,dy=cos(a),sin(a)*.55; S.path([(13,-9,56),(13+dx*13,-9+dy*8,62),(13+dx*26,-9+dy*13,50)],[1.7,3.3,.5],L('#58a83e') if i%2 else L('#6fbc48'),.6)
    S.out('matte')
def bus(t):
    S=G(-60,60,-19,19,-4,5,.35); g=np.random.default_rng(3)
    for i in range(9): z=.5+.35*(i%2); S.cone((-54+2*g.random(),-14.4+3.6*i,z),(54-2*g.random(),-14.4+3.6*i,z),2.0,1.9,WOOD*(.72+.09*(i%4)),.15)
    for x in(-44,0,44): S.box((x,0,3.0),(1.8,16.4,.7),WOOD*.7,.3); S.path([(x+1.1*cos(b),-14.6,1+2.5*sin(b)) for b in np.linspace(0,2*pi,13)],[.45]*13,L('#e0cfa2'),.1)
    S.out('wood'); B=G(-50,51,-15,15,2,60,.33); GL=L('#17303f'); CR=L('#f6e9c4'); B.box((0,0,30),(46,11,24.5),RED,3.4); B.box((0,0,31.8),(46.25,11.25,3.9),RED*.78,3.2); [B.field(lambda x,y,z:np.abs(z-zz)-.32,CR,.08,'paint') for zz in(27.4,36.2)]; B.field(lambda x,y,z:-(z-52.6),RED*1.12,.3,'paint'); B.field(lambda x,y,z:z-9.4,L('#6e0f16'),.3,'paint')
    pane=lambda x0,z0,w,h:B.field(lambda x,y,z:np.where(y<-9,np.maximum(np.abs(x-x0)-w,np.abs(z-z0)-h),9),GL,.12,'paint')
    def win(x0,z0,w,h): B.box((x0,-11.4,z0),(w,.9,h),None,.8,op='sub',k=.2); pane(x0,z0,w+.1,h+.1); B.path([(x0-w,-11,z0-h),(x0+w,-11,z0-h),(x0+w,-11,z0+h),(x0-w,-11,z0+h),(x0-w,-11,z0-h)],[.32]*5,L('#c9b98a'),.08); B.field(lambda x,y,z:np.where(y<-9,np.maximum(np.maximum(np.abs(x-x0)-w+.5,np.abs(z-z0)-h+.5),np.minimum(np.abs(x-x0+w*.35-(z-z0)*.55)-.9,np.abs(x-x0-w*.10-(z-z0)*.55)-.35)),9),L('#7fb4cc'),.25,'paint'); B.path([(x0-w+.3,-10.9,z0+h*.35),(x0+w-.3,-10.9,z0+h*.35)],[.22,.22],L('#c9b98a'),.05)
    [win(-38+i*13.4,43.6,5.5,4.6) for i in range(6)]; [win(-38+i*13.4,20.6,5.5,4.4) for i in range(5)]
    B.box((36.4,-11.5,17.4),(5.2,1.0,9.6),GL*.7,.8,op='sub',k=.2); pane(36.4,17.4,5.3,9.7); B.path([(31.2,-11,7.6),(41.6,-11,7.6)],[.5,.5],L('#c9b98a'),.1); B.path([(36.2,-10.6,9),(36.2,-10.6,26.6)],[.38,.38],L('#f2c02c'),.08)
    for z0,h in((43.6,5),(19.8,6)): B.field(lambda x,y,z:np.where(x>45,np.maximum(np.abs(y)-8.6,np.abs(z-z0)-h),9),GL,.15,'paint')
    for x in(-27,27):
        B.cyl((x,-13,9),(x,-7,9),7.7,7.7,None,.3,op='sub'); B.cyl((x,-12.2,8.4),(x,-7.5,8.4),6.4,6.4,L('#1b1c20'),.7); B.cyl((x,-12.7,8.4),(x,-11.4,8.4),3.6,3.6,L('#b9c0c6'),.2); B.cyl((x,-13,8.4),(x,-12,8.4),1.3,1.3,RED,.15); [B.ell((x+2.5*cos(b),-12.8,8.4+2.5*sin(b)),(.36,)*3,L('#59616b'),k=.05) for b in np.linspace(0,2*pi,9)[:-1]]
    [B.ell((46.2,y,11.4),(1.1,1.7,1.7),L('#fff2c0'),k=.1) for y in(-7.4,7.4)]; B.path([(46.4,-9.8,7.2),(46.8,0,7.2),(46.4,9.8,7.2)],[.9]*3,L('#b9c0c6'),.1); g=np.random.default_rng(5)
    for x0,z0,h,c in((-37,40.6,0,0),(-24.8,40.6,1,4),(2.4,40.6,2,1),(15.4,40.6,0,2),(-10.8,17.4,1,3),(15,17.4,2,0)): sk=L(FACES[c]); B.ell((x0,-10.4,z0+1.6),(2.0,.7,2.4),sk,k=.1); B.ell((x0,-10.3,z0+3.3),(2.2,.7,1.5),L(['#2a1c14','#b9b4ac','#7a4a28'][h]),k=.15); B.ell((x0,-10.3,z0-2.4),(3.2,.7,2.2),L(['#2f6fb0','#e8b63a','#3a7d57'][h]),k=.1); [B.ell((x0+q*.75,-11.05,z0+1.9),(.3,.2,.36),BLK,k=.03) for q in(-1,1)]
    B.out('wet',.35); foam(0,66,19); return dict(label=dict(t='350 COCONUTS A WEEK',x=0,y=-32.0,size=6.0,w=80,col='#fff3cf'))
def castaway(t):
    S=G(-9,12,-7,7,-1,26); man(S,0,0,0,'#c8843c',19,'#2a6bd0',legs=True,arms=((2.6,2.9),(.3,.3))); S.out()
def crew(t): castaway(t)
# ---------------------------------------------------------------- creatures
def whale(t):
    S=G(-60,60,-22,22,-13,34,.36); C=L('#2f6489'); D=L('#1d4663'); B=L('#c9dbe2'); S.path(bez([(-52,0,7),(-36,0,0),(-12,0,3),(14,0,3),(46,0,1.5)],16),[1.8,3.2,5.2,7.4,9.4,11.2,12.6,13.6,14.2,14.4,14.2,13.6,12.6,11,8.6,5.6],C,.9)
    S.field(lambda x,y,z:-(z-11-.10*np.maximum(x,0)),D,5,'paint'); S.field(lambda x,y,z:z-1.2-.09*np.maximum(x,-5)+.9*sin(x*.3),B,1.6,'paint')                                                                          # dark back, pale belly
    S.field(lambda x,y,z:np.maximum(np.maximum(.30-np.abs(((np.arctan2(z+1,-y)*13)%1.9)-.95)-.10,np.abs(x-24)-21),z-1.6-.07*x)*1.,B*.42,.25,'paint')                                                                           # throat pleats
    S.field(lambda x,y,z:nz(x,y,z,.24,3)*-3+2.5,D*.8,1.2,'paint'); S.path(bez([(49,-2,3.4),(41,-11,5.0),(28,-14.8,4.6),(19,-15.2,.8)],14),[.42]*14,L('#0f2c40'),.35,'sub'); S.path(bez([(49,-2,4.1),(41,-11,5.8),(28,-14.8,5.5),(19,-15.2,1.7)],14),[.55]*14,C*1.25,.6)
    for q in(-1,1): S.path(bez([(-50,q*1,8),(-55,q*7,10),(-60,q*15,14)],9),[2.6,3.2,3.4,3.2,2.8,2.3,1.7,1.0,.4],C*.9,1.2); S.path([(14,q*12,-6),(5,q*19,-9),(-4,q*22,-10)],[3.2,2.4,.8],C*.85,1.2)
    S.path([(-22,0,12),(-28,0,17),(-32,0,18)],[2.6,1.5,.4],D,1.4); [S.ell((22+q*1.4,-1.4,17.8),(1.6,.8,.6),L('#0f2c40'),k=.4,op='sub') for q in(-1,1)]; g=np.random.default_rng(8)
    for i in range(26): a=g.uniform(.2,1.3); x=g.uniform(26,42); rr=14.0-.034*(x-14)**2*.62; S.ell((x,-rr*cos(a)*.98,2.6+rr*sin(a)*.98),(g.uniform(.35,.75),)*3,L('#d9d2bd'),k=.15)
    eye2(S,(20.5,-13.9,8.2),1.7,(.45,-.88,.05),C*.85,shut=.18); S.out('wet'); u=t*10
    if u<4:
        F=G(4,44,-12,12,14,58); g=np.random.default_rng(4); k=(u+1)/4
        for i in range(150): v=g.random(); a=(g.random()-.5)*1.6*v; F.ell((22+sin(a)*26*v,g.normal(0,2.6*v+.3),17+30*k*(v*1.6-v*v*.75)+g.normal(0,.5)),(1.35*(1-.55*v)*g.uniform(.4,1.3),)*3,W,k=.45)
        F.out('matte')
    foam(0,54,19); foam(-54,9,5)
def dolphin(t):
    S=G(-30,33,-11,11,-11,21,.2); C=L('#5f86a3'); D=L('#33566f'); B=L('#e8eff1'); S.path(bez([(-21,0,-3),(-9,0,7.5),(8,0,7),(18.5,0,1)],14),[1.3,2.2,3.2,4.1,4.9,5.5,5.9,6.1,6.1,5.9,5.5,5,4.4,3.6],C,.8); S.path([(18,0,.4),(22,0,-1),(26.4,0,-2.4)],[2.3,1.55,1.05],C,1.4); S.field(lambda x,y,z:-(z-(6.6-.012*x*x+.05*x)),D,1.8,'paint'); S.field(lambda x,y,z:z-(1.2-.018*(x-3)**2)+.4*sin(x*.5),B,.9,'paint')
    S.path(bez([(26.4,-1.05,-2.3),(22,-2.3,-1.4),(18,-4.0,-.9),(15.6,-4.8,.6)],9),[.22]*9,D*.5,.15,'sub'); S.path(bez([(0,0,11.5),(-3,0,15.6),(-7.5,0,17.6),(-8.6,0,17.4)],8),[2.8,2.5,2.1,1.7,1.3,.9,.6,.3],D,1.2); S.path(bez([(9,-4.6,1),(5,-7,-3),(0,-8.4,-7)],7),[1.9,1.8,1.6,1.3,1.,.7,.3],D,.8)
    for q in(-1,1): S.path(bez([(-20,0,-2.6),(-25,q*3.4,-5),(-29,q*7.6,-6.4)],7),[1.7,1.9,1.8,1.5,1.1,.7,.3],D,.7)
    S.path(bez([(17.4,-3.9,2.4),(12,-5.4,3.2),(4,-6.0,3.6)],7),[.4,.45,.4,.35,.3,.2,.1],D,.3,'paint'); eye2(S,(17.2,-3.35,2.5),1.0,(.35,-.93,.05),C*.8,shut=.2); g=np.random.default_rng(3)
    for i in range(26): u=g.random(); S.ell((-14+g.normal(0,9),g.normal(0,3),-9+g.random()*3),(g.uniform(.2,.6),)*3,W,k=.1)
    S.out('wet')
def shark(t):
    S=G(-26,24,-8,8,-3,27,.16); C=L('#566f80'); S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(y)-1.7*np.maximum(1-z/26,0)**.8-.12,-z-2),np.maximum(x-(11.5-.95*z+.006*z*z),-(x+6.6+.16*z-.012*(z-9)**2*(z<9)-2.1*np.exp(-((z-3)/3.)**2))))*.7,C,.5); S.ell((-1,0,-1.2),(16,5,2.8),C*.9,k=1.6); S.path(bez([(-17,0,-2),(-18.6,0,4),(-23,0,10)],6),[1.9,1.6,1.3,1.,.7,.3],C*.85,.4)
    S.field(lambda x,y,z:-(nz(x,y,z,.5,2)*2-1.0),C*.72,.8,'paint'); S.field(lambda x,y,z:-(z-16)*.5,C*.7,5,'paint')
    for a,z in((8.6,3.6),(3.2,9.6),(-3.6,14.5)): S.path([(a-.3*z-1.4,-2.2,z),(a-.3*z+2.2,-2.1,z+1.1)],[.16,.16],L('#c5d2d8'),.1,'paint')
    S.ell((-8.3,0,13.6),(2.1,4,1.25),None,k=.35,op='sub'); S.out('wet'); foam(-3,22,7); foam(8,9,4)
def bigshark(t):
    S=G(-78,72,-28,28,-30,48,.62); C=L('#5a7688'); D=L('#33505f'); B=L('#eceee6'); S.path(bez([(-56,0,2),(-24,0,4),(24,0,3),(60,0,3)],14),[3.4,6,9,11.6,13.8,15.6,16.8,17.4,17.4,16.6,15,12.4,8.8,3.6],C,1.5)
    S.field(lambda x,y,z:-(z-10-.03*x),D,5,'paint'); S.field(lambda x,y,z:z+1.0-.02*np.maximum(x,-20)+1.1*sin(x*.24)+.5*sin(x*.71),B,.9,'paint'); S.field(lambda x,y,z:np.maximum(-(nz(x,y,z,.13,4)*2.2-1.1),-z),D*.8,1,'paint')
    S.path(bez([(6,0,17),(-2,0,30),(-16,0,41),(-18,0,40)],8),[9,8,6.6,5.2,3.8,2.6,1.5,.5],D,2); S.path(bez([(-54,0,3),(-62,0,18),(-76,0,32)],7),[5,4.6,4,3.2,2.4,1.6,.6],D,1.6); S.path(bez([(-54,0,2),(-62,0,-8),(-70,0,-17)],6),[4.4,3.6,2.8,2,1.3,.5],D,1.6); S.path([(-34,0,10),(-39,0,15),(-42,0,15.6)],[2.6,1.5,.4],D,1)
    for q in(-1,1): S.path(bez([(18,q*13,-5),(8,q*21,-14),(-6,q*26,-24)],7),[6,5.4,4.6,3.7,2.8,1.8,.6],D,1.5)
    J=bez([(63,-1.5,-2.2),(54,-8.6,-4.4),(42,-12.6,-5.2),(32,-14.4,-2.0)],14); K=bez([(56,-1.5,-9.6),(50,-7.6,-11.6),(41,-11.6,-10.6),(32,-14.4,-3.4)],14)
    for a,b in zip(J,K): S.ell((a+b)/2+V(0,1.6,0),(1.7,5.4,max(np.linalg.norm(a-b)/2-.2,.4)),L('#7a1f27'),k=.7,op='sub')
    S.path(J+V(0,-.1,.9),[.9]*14,C*.9,.8); S.path(K+V(0,-.1,-.9),[.9]*14,B*.92,.8); T_=np.linspace(.03,.86,14)
    for i,u in enumerate(T_): j=u*13; a=J[int(j)]*(1-j%1)+J[min(int(j)+1,13)]*(j%1); b=K[int(j)]*(1-j%1)+K[min(int(j)+1,13)]*(j%1); l=min(3.4,np.linalg.norm(a-b)*.52); S.cone(a+V(0,.3,.5),a+V(0,.2,-l),.95,.12,W,.05); S.cone(b+V(.7,.3,-.5),b+V(.7,.2,l*.8),.85,.12,W*.95,.05)
    for i in range(5): S.path(bez([(25-i*3.4,-15.9,7),(22.6-i*3.4,-17.4,2),(24-i*3.4,-16.2,-5)],6),[.45]*6,D*.35,.3,'sub')
    [S.ell((61-1.6*i,-3.6-1.3*i,4.6+.8*(i%2)),(.35,.35,.35),D*.4,k=.1) for i in range(4)]; S.path([(57,-5.4,1.6),(59,-4.8,2.0)],[.5,.3],D*.3,.2,'sub'); eye2(S,(45,-11.2,6.2),2.5,(.55,-.80,.02),D,iris='#d8b13a',shut=.30); S.path(bez([(39,-13.2,8.4),(45,-12.6,9.6),(51,-9.4,7.2)],6),[1,1.4,1.5,1.4,1.1,.6],D,.6); S.out('wet')
def tentacle(t):
    a=t*2*pi; S=G(-17,26,-10,10,-3,56,.2); C=L('#8c3f96'); P=bez([(0,0,-3),(-10,0,16),(-2+4*sin(a),0,36),(10+5*sin(a),0,49),(20+5*sin(a),0,43),(15+5*sin(a),0,33),(10+4*sin(a),0,36)],30); rr=np.linspace(6.4,.7,30); S.path(P,rr,C,.5); S.field(lambda x,y,z:-(nz(x,y,z,.42,1)*2-.55),L('#5c2270'),.7,'paint'); S.field(lambda x,y,z:-(nz(x,y,z,.9,6)*2-1.3),L('#e08bd0'),.4,'paint'); S.disp(lambda x,y,z:.20*nz(x,y,z,.9,2))
    for i in range(1,28):
        d=unit(P[min(i+1,29)]-P[i-1]); n=V(d[2],0,-d[0])
        for q in(-1,1): c=P[i]+n*rr[i]*.62+V(0,q*rr[i]*.40-rr[i]*.52,0); o=unit(c-P[i]); w=rr[i]*.33; S.ell(c+o*rr[i]*.12,(w,w,w*.6),L('#f6c9e6'),k=.12,R=frame(np.cross(o,d),o)); S.ell(c+o*(rr[i]*.12+w*.55),(w*.5,w*.5,w*.5),L('#a34f98'),k=.1,op='sub',R=frame(np.cross(o,d),o))
    S.out('wet'); foam(0,18,8)
def turtle(t):
    a=t*2*pi; S=G(-26,29,-19,19,-5,18,.18); g=L('#5f9c4c'); g2=L('#c9d58a')
    for x,q,fr in((9,-1,1),(9,1,1),(-10,-1,0),(-10,1,0)):
        d=sin(a+(0 if fr else 2)); 
        if fr: S.path(bez([(x,q*7,2),(x+3,q*12,1.5+2.6*d),(x-5,q*18,.6+4.6*d)],8),[2.2,2.6,2.8,2.7,2.4,1.9,1.3,.6],g,.6)
        else: S.path(bez([(x,q*6,1.6),(x-5,q*9,1+d),(x-10,q*11,.4+2*d)],6),[2,2.2,2.1,1.7,1.2,.6],g,.6)
    S.path([(11,0,3),(16,0,5),(19,0,6.4)],[3,2.7,2.7],g,.6); S.ell((20.5,0,7),(4.3,3.5,3.5),g,k=.8); S.ell((24.2,0,5.8),(1.6,1.9,1.5),g*1.1,k=.8); S.path([(-14,0,1.6),(-19,0,.6)],[1.5,.3],g,.5)
    S.field(lambda x,y,z:.16-(np.abs(((x*.62+sin(y*.7)*.8)%1.6)-.8)+np.abs(((y*.62+z*.5+sin(x*.8)*.6)%1.6)-.8))*.32+.18,g2,.10,'paint')                                                                                                                      # pale lines between skin scales
    S.ell((0,0,2.4),(15,11,3),L('#d6bf72'),k=.4); C=G(-18,18,-14,14,-2,16,.16); K=L('#a87a3a'); C.field(lambda x,y,z:np.maximum((np.sqrt((x/14.8)**2+(y/11)**2+((z-3)/8)**2)-1)*8,2.6-z),K,.3); cen=[(0,0),(7.2,0),(-7.2,0),(3.6,6.2),(3.6,-6.2),(-3.6,6.2),(-3.6,-6.2),(11,5),(11,-5),(-11,5),(-11,-5),(13.6,0),(-13.6,0)]
    def cell(x,y): d=np.stack([np.hypot(x-p,(y-q)*1.12) for p,q in cen]); d.sort(0); return d
    def scute(x,y,z): d=cell(x,y); return d[1]-d[0]
    C.disp(lambda x,y,z:-.55*np.clip(scute(x,y,z)/2.2,0,1)); C.field(lambda x,y,z:.55-scute(x,y,z)*.5,L('#3a2610'),.18,'paint'); C.field(lambda x,y,z:np.maximum(cell(x,y)[0]-1.4+.7*nz(x,y,z,1.5),0*x-1),L('#5a3a18'),.9,'paint'); [C.ell((14.6*cos(b),10.9*sin(b),2.9),(2.0,1.7,1.0),L('#94702f'),k=.25) for b in np.linspace(0,2*pi,23)[:-1]]; C.out('wet')
    for q in(-1,1): eye2(S,(21.9,q*2.5-.5,8.3),1.15,(.6,-.8+.2*q,.05),g*.85,shut=.22)
    S.path(bez([(25.6,-.5,5.2),(23.8,-2.2,4.7),(21.6,-3.1,5.4)],6),[.18]*6,L('#22381a'),.12); S.out('wet'); foam(0,24,12)
def duck(t):
    S=G(-24,30,-14,14,-3,34,.2); Y=L('#ffc91f'); a=.3*sin(t*2*pi); S.path(bez([(-15,0,8),(-6,0,4),(9,0,6)],8),[6,8,9.4,10.2,10.6,10.4,9.6,8],Y,1.5); S.path(bez([(-13,0,10),(-19,0,13),(-22.6,0,18.6)],7),[5.4,4.6,3.8,3,2.2,1.5,.7],Y,2.5); S.cone((7,0,10),(9.4,0,18),6.2,5.6,Y,2.4); S.ell((10,0,21.6),(8,7.5,7.8),Y,k=1.2); [S.path(bez([(7+i,0,28.6),(5.4+i,0,31.6),(2.6+i*1.4,0,32.4-.5*i)],5),[1.3,1.1,.9,.6,.3],Y,.5) for i in range(3)]
    OR=L('#ff7d12'); S.ell((18.6,0,20.4),(5.2,4.2,1.6),OR,k=.5); S.ell((17.8,0,18.6),(4.0,3.5,1.1),OR*.85,k=.3); S.path([(22.8,-1.6,19.4),(20,-3.6,19.2),(16.6,-3.9,19.0)],[.2]*3,L('#8a3a08'),.12); [S.ell((21.2,q*1.2,21.6),(.5,.3,.25),L('#8a3a08'),k=.1) for q in(-1,1)]
    for q in(-1,1): [S.path(bez([(5-i*1.2,q*9.4,11.4-i*2.3),(-3-i,q*11.6,11.0-i*2.4),(-11.5+i*1.4,q*10,12.6-i*2.5)],8),[1.6,1.9,2,2,1.9,1.7,1.2,.5],Y*(.97-.04*i),.5) for i in range(3)]; eye2(S,(14.6,q*4.9-.7,24.2),2.0,(.55,-.82+.25*q,.05),Y*.92,iris='#3b6fb0',shut=-.02); S.ell((13.6,q*6.2-.3,20.6),(1.5,1.0,1.1),L('#ff9a4a'),k=.7)
    S.out('wet',.35); foam(0,25,12)
def flamingo(t):
    S=G(-26,28,-15,15,-3,46); K=L('#ff6fb4'); th=np.linspace(0,2*pi,40); S.path([(-1+16*cos(a),9*sin(a),3.5) for a in th],[4.8]*40,K,.4); S.path(bez([(13,0,5),(24,0,16),(6,0,28),(14,0,38),(17,0,38)],14),[4]+[3]*12+[3.6],K,.6); S.ell((16,0,38),(4.6,3.6,3.8),K,k=.6); S.path([(19,0,38),(23,0,36.6)],[2,1.6],W,.3); S.path([(23,0,36.6),(24.4,0,33.6)],[1.6,.7],BLK,.3)
    for q in(-1,1): eye(S,(17.6,q*3.-.3,39.4),1.)
    for q in(-1,1): S.path([(-15,q*4,7),(-22,q*6,12)],[3,1.2],K,1)
    S.out('wet'); foam(0,25,12)
def seal(t):
    S=G(-29,27,-13,13,-2,29,.18); C=L('#76899a'); S.path(bez([(-21,0,2.6),(-7,0,5.4),(6,0,6.4),(11,0,16)],14),[2.6,3.7,4.8,5.8,6.7,7.4,7.8,8,7.9,7.6,7.1,6.6,6.1,5.6],C,.8); S.ell((12.6,0,18.4),(6.3,5.8,5.6),C,k=1.2); S.field(lambda x,y,z:z-4-.5*np.maximum(x-2,0),L('#c3ccd0'),3,'paint'); S.field(lambda x,y,z:np.maximum(-(nz(x,y,z,.55,3)*2.2-1.0),5-z),L('#43525f'),.45,'paint')
    for q in(-1,1): S.ell((18.0,q*1.6-.3,16.5),(2.5,2.2,1.9),L('#c8d0d2'),k=.5)
    S.ell((17.4,-.3,14.8),(2,1.7,1.1),L('#b6c0c4'),k=.5); S.ell((20.0,-.3,18.0),(1.2,1.4,.95),BLK,k=.25); S.path([(20.6,-.4,17.2),(20.3,-.5,16.0)],[.16,.14],BLK,.08)
    for q in(-1,1): eye2(S,(16.4,q*3.1-.6,20.4),1.45,(.62,-.78+.25*q,.1),C*.85,iris='#1d120c',shut=.12); S.path([(15.6,q*2.2,23.1),(17,q*3.6,22.8)],[.35,.3],L('#55646f'),.2); S.path(bez([(5,q*6.4,4.4),(9,q*10,2.4),(13,q*12,.6)],7),[2.4,2.4,2.3,2.1,1.8,1.3,.6],C*.82,.6); [S.path([(11+i*.9,q*(11.2+.1*i),1.0-.1*i),(13.2+i*.7,q*(12.2-.4*i),.4)],[.4,.25],C*.55,.15) for i in range(3)]; S.path(bez([(-20,q*.6,2.4),(-24,q*3,2.4),(-28,q*5.6,2.6)],6),[1.9,2,1.9,1.6,1.1,.4],C*.8,.6)
    for q in(-1,1):
        for i in range(4): S.path(bez([(18.6,q*3.0-.3,16.8-.5*i),(20.4,q*5.4,16.8-.9*i),(20.6,q*8,15.6-1.4*i)],5),[.13,.12,.11,.09,.07],W,.02)
        [S.ell((18.9+.3*(i%2),q*(2.4+.3*i)-.4,16.9-.6*i),(.17,)*3,L('#39434b'),k=.03) for i in range(4)]
    S.out('wet')
def serpent(t):
    a=t*2*pi; S=G(-86,84,-11,11,-6,48,.36); C=L('#2f9a63'); D=L('#176143'); B=L('#e9d58a'); F=L('#f08a2c'); g_=lambda P,rr,n=None:None
    for i in range(4):
        x=-66+i*30; h=11+3*sin(a+i); P=bez([(x-15,0,-6),(x-11,0,h*1.6),(x+11,0,h*1.6),(x+15,0,-6)],18); S.path(P,[4.2+i*.45]*18,C,.4)
        for j in range(3,15): d=unit(P[j+1]-P[j-1]); n=V(-d[2],0,d[0]); r_=4.2+i*.45; S.cone(P[j]+n*(r_-.5),P[j]+n*(r_+3.4)-d*2.2,1.35,.15,F if j%2 else F*.85,.25)
    N=bez([(50,0,-6),(51,0,20),(52,0,36),(62,0,34+2*sin(a))],18); S.path(N,[6]*12+[5.8,5.6,5.4,5.2,5,5],C,.5); hz=34+2*sin(a)
    for j in range(2,16): d=unit(N[j+1]-N[j-1]); n=V(-d[2],0,d[0]); S.cone(N[j]+n*5.4,N[j]+n*9.4-d*2.4,1.6,.15,F if j%2 else F*.85,.25)
    S.ell((65,0,hz),(8.2,6,5.4),C,k=1.2); S.ell((73,-.2,hz-1),(5.6,4.4,3.4),C*1.12,k=1.2); scales(S,C,D,.52)
    S.field(lambda x,y,z:np.where((x>42)&(z<hz-7),55.0+.012*(z-14)**2-x,99),B,.8,'paint'); S.field(lambda x,y,z:np.maximum(.35-np.abs((z%2.4)-1.2)*.6,np.where((x>42)&(z<hz-7),-(x-54.8-.012*(z-14)**2),99)),B*.6,.2,'paint')                                   # belly plates down the neck
    S.path(bez([(78.4,-1.4,hz-2.2),(73,-4.8,hz-3.0),(66,-6,hz-2.0),(62.6,-5.6,hz)],9),[.32]*9,D*.35,.25); [S.cone((75.6-3*i,-4.0-.55*i,hz-2.6),(75.6-3*i,-4.2-.55*i,hz-4.6),.55,.08,W,.05) for i in range(3)]
    for q in(-1,1): eye2(S,(67.4,q*3.9-1,hz+4.6),2.4,(.6,-.78+.25*q,0),C*.85,iris='#e8b63a',shut=.25); S.path(bez([(60,q*3.4,hz+4),(57,q*5,hz+9),(52,q*6,hz+11)],6),[1.4,1.2,1,.8,.5,.2],B,.3); S.path([(58,q*5,hz),(53,q*9,hz+3),(50,q*10,hz+1)],[1.6,1.4,.3],F,.5); S.ell((77.4,q*1.5-.4,hz+1.4),(.6,.5,.5),D*.3,k=.2,op='sub')
    S.path(bez([(78,-.8,hz-2.6),(81,-1,hz-3.6),(83,-1,hz-2.6)],5),[.4,.38,.35,.3,.2],RED,.1); S.out('wet')
    for i in range(5): foam(-66+i*30-(15 if i<4 else 0),12,6); foam(-66+i*30+(15 if i<4 else 5),12,6)
def nessie(t):
    a=t*2*pi; S=G(-72,70,-15,15,-6,86,.36); C=L('#3f7f68'); D=L('#1f4d42'); B=L('#a9c08e')
    for i in range(3): x=-50+i*25; h=[9,13,17][i]+1.5*sin(a+i); S.ell((x,0,-3),(14,10,h),C,k=1.4); [S.ell((x+k_*4.2,0,-3+h*np.sqrt(1-(k_*4.2/14)**2)),(1.9,1.2,1.7),D,k=.5) for k_ in(-1.6,-.8,0,.8,1.6)]
    P=np.array(bez([(12,0,-6),(24,0,26),(26,0,54),(44+2*sin(a),0,70)],22)); rr=np.linspace(11,5.2,22); S.path(P,rr,C,.6); [S.ell(P[j]+V(-unit(P[j+1]-P[j-1])[2],0,unit(P[j+1]-P[j-1])[0])*(rr[j]+.2),(1.7,1.1,1.7),D,k=.5) for j in range(3,20,2)]
    h=V(49+2*sin(a),0,69); S.ell(h,(10,6.6,6),C,k=1.2); S.ell(h+V(8,0,-1.8),(6.6,5.4,3.9),C*1.12,k=1.2); S.field(lambda x,y,z:-(nz(x,y,z,.23,2)*2-.75),D,.7,'paint'); S.field(lambda x,y,z:np.where(z>2,-(x-np.interp(z,P[:,2],P[:,0])-np.interp(z,P[:,2],rr)*.45),99),B,1.6,'paint'); S.field(lambda x,y,z:np.maximum(.4-np.abs((z%3)-1.5)*.55,np.where((z>2)&(z<64),-(x-np.interp(z,P[:,2],P[:,0])-np.interp(z,P[:,2],rr)*.52),99)),B*.62,.25,'paint')
    S.path(bez([h+V(13.8,-1.6,-3),h+V(9,-5.2,-4.6),h+V(3,-6,-4),h+V(-.6,-6.2,-1.6)],9),[.36]*9,D*.35,.25); [S.ell(h+V(1.6,q*6.0,-2.4),(1.7,.7,1.2),C*.8+RED*.22,k=.8) for q in(-1,1)]
    for q in(-1,1): eye2(S,h+V(1.6,q*4.4-1,4.4),2.5,(.66,-.74+.25*q,0),C*.85,iris='#7a5a1e',shut=.22); S.ell(h+V(13.4,q*2-.5,.4),(.75,.7,.6),D*.3,k=.25,op='sub')
    # tam o'shanter
    S.ell(h+V(-3.4,0,7.6),(8.2,7.2,2.3),L('#b3202a'),k=.2); S.field(lambda x,y,z:np.maximum(np.minimum(np.abs(((x-h[0]+3)*.55)%4-2)-.55,np.abs((y*.55)%4-2)-.55),-(z-h[2]-5.9)),L('#1f5a34'),.1,'paint'); S.field(lambda x,y,z:np.maximum(np.minimum(np.abs(((x-h[0]+3)*.55+1)%4-2)-.14,np.abs((y*.55+1)%4-2)-.14),-(z-h[2]-5.9)),L('#f0d060'),.06,'paint'); S.path([h+V(-3.4+6*cos(b),5.4*sin(b),6.0) for b in np.linspace(0,2*pi,25)],[.9]*25,L('#22252c'),.15)
    g=np.random.default_rng(1); [S.ell(h+V(-3.4,0,11)+g.normal(0,1,3)*.8,(1.0,)*3,L('#e8b63a')*g.uniform(.85,1.1),k=.1) for _ in range(16)]; S.out('wet'); [foam(-50+25*i,17,7) for i in range(3)]; foam(16,19,9)
def parrot(t):
    f=sin(t*2*pi); S=G(-32,22,-26,26,-14,26,.19); R=L('#df2a25'); Ro=rot((0,1,0),-12); S.ell((0,0,0),(10,5,5),R,k=.4,R=Ro); plume(S,(0,0,0),(10,5,5),R,2,70,Ro); S.ell((9,0,4),(5.2,4.6,4.9),R,k=1); 
    for i,(c,l,w) in enumerate((('#2a5fd0',28,-3),('#df2a25',25,-1.2),('#df2a25',25,1.2),('#2a5fd0',28,3),('#f0b81f',18,0))): feather(S,(-7,w*.5,-1.8+.4*(i%2)),(-7-l*.74,w,-1.8-l*.22),1.25,L(c),(0,0,1),.4)
    for q in(-1,1): S.ell((10.4,q*3.0,4.2),(2.9,1.9,2.6),L('#f6efe2'),k=.3); [S.path([(9.4+i*.2,q*4.75,3.2+i*.9),(12,q*4.45,3.0+i*.8)],[.13,.10],R*.8,.05) for i in range(3)]; eye2(S,(11.2,q*3.9-.25,5.4),1.2,(.4,-.9+.3*q,0),L('#e9dcc8'),iris='#e8c33a',shut=.02)
    S.path(bez([(12.4,0,6.6),(17.6,0,6.4),(17.6,0,.6)],9),[2.2,2.4,2.4,2.2,1.9,1.5,1.1,.7,.25],L('#f0e6cf'),.25); S.field(lambda x,y,z:np.maximum(-(x-15.9+.32*(z-4)),-(x-13)),L('#231f1e'),.35,'paint'); S.path([(12.6,0,2.4),(14.8,0,1.6),(15.4,0,2.2)],[1.6,1.2,.5],L('#231f1e'),.3)
    for q in(-1,1): wing(S,q,f,19,11,('#f2b51c','#3aa14a','#2456c8'),(3,3.4,2.4),10,8); S.path([(-1,q*1.6,-4.6),(-3.6,q*1.7,-6.4)],[.8,.6],L('#4a4648'),.2)
    S.out('fab')
def gull(t,fish=False,pel=False):
    f=sin(t*2*pi); S=G(-26,36,-37,37,-17,28,.23); Ro=rot((0,1,0),-6); W2=L('#f7f6f1'); S.ell((0,0,0),(13,5.2,5),W2,k=.4,R=Ro); S.path([(6,0,1),(12,0,4)],[4.4,3.9],W2,1.4); S.ell((12.6,0,4.4),(4.9,4.2,4.2),W2,k=1); plume(S,(0,0,0),(13,5.2,5),W2,3,80,Ro,2.8)
    for i in range(7): w=(i-3)/3; feather(S,(-9,w*1.6,.4),(-20.5+abs(w)*1.6,w*5.2,.6),1.35,W2*(1 if i%2 else .95),(0,0,1),.36)
    if pel:
        S.path(bez([(15.4,0,5.0),(25,0,4.0),(35,0,.6)],9),[1.7,1.55,1.4,1.25,1.1,1,.9,.75,.5],L('#f0a52a'),.3); S.path(bez([(15,0,2.2),(22,0,-6.2),(33.5,0,.4)],12),[1.4,2.1,2.6,2.9,2.9,2.7,2.3,1.8,1.4,1,.7,.4],L('#f7c667'),.5); [S.path(bez([(16.5+i*2.4,-2.4,1.6),(18+i*2.2,-2.6,-1.6),(20.5+i*2,-2.0,-2.4)],5),[.16]*5,L('#d98e35'),.1,'paint') for i in range(5)]; S.ell((9.5,0,8.0),(2.6,1.2,1.4),W2*.95,k=.5)
    else: S.path(bez([(15.6,0,4.6),(20.6,0,4.5),(22,0,2.2)],8),[1.7,1.6,1.45,1.3,1.1,.85,.6,.25],L('#f2b02c'),.25); S.ell((20,-.7,3.0),(.75,.5,.45),L('#d8301f'),k=.2); S.path([(16.4,-1.35,3.7),(19.4,-1.1,3.5)],[.13,.10],L('#8a5a14'),.06)
    for q in(-1,1): wing(S,q,f,30,11.5,('#a9b6c2','#8f9fae','#2a2d33'),(3.4,3.6,2),14,11); eye2(S,(14.3,q*3.05-.35,5.8),.98,(.5,-.85+.3*q,0),W2*.92,iris='#e6b52c',shut=.10); S.path([(-5,q*1.8,-3.6),(-11,q*2,-4)],[.7,.5],L('#e89a3c'),.2)
    S.out('fab')
def pelican(t): gull(t,pel=True)
def butterfly(t):
    f=abs(sin(t*pi)); S=G(-9,9,-10,10,-7,10,.08); O=L('#ff8a1a')
    for q in(-1,1):
        R=rot((1,0,0),q*(20+60*f))
        for p,r,c in(((1.7,q*3.9,1.5),(3.5,3.9,.32),O),((-2.6,q*3.1,-.4),(2.7,3.0,.32),L('#ffb52e'))):
            S.ell(R@V(*p),r,L('#1c1512'),k=.05,R=R); S.ell(R@(V(*p)-V(.1,q*.25,0)),(r[0]*.80,r[1]*.80,r[2]*1.35),c,k=.05,R=R)
            for a in(-.9,-.35,.2,.75): d=V(sin(a)*r[0],q*cos(a)*r[1],0); S.path([R@(V(*p)-V(0,q*r[1]*.8,0)),R@(V(*p)+d*.86)],[.10,.09],L('#1c1512'),.04,'paint'); [S.ell(R@(V(*p)+V(sin(a+.2)*r[0],q*cos(a+.2)*r[1],s_)*V(.90,.90,1)),(.20,.20,.16),W,k=.03) for s_ in(-.28,.28)]
    S.path([(-3.8,0,-.3),(-1,0,0),(1.4,0,.3),(3,0,.8)],[.4,.6,.8,.75],L('#241a16'),.2); [S.path([(3.2,q*.3,1),(4.6,q*.8,2.8),(5.8,q*1.1,4.2)],[.12,.10,.10],BLK,.05) for q in(-1,1)]; [S.ell((5.9,q*1.1,4.3),(.24,)*3,BLK,k=.05) for q in(-1,1)]; S.out('fab')
def leap(t): S=G(-16,13,-6,6,-7,8,.10); fishy(S,(0,0,0),np.eye(3),.92,L('#7fb6d6'),L('#2f668c')); S.out('wet')
def mermaid(t):
    a=t*2*pi; S=G(-31,39,-16,16,-4,47,.40); R_=L('#7c858d'); S.ell((-2,2,-1),(24,12,8),R_,k=.5); S.ell((-8,2,3),(14,10,7),R_*1.12,k=1); S.disp(lambda x,y,z:.8*nz(x,y,z,.22,1)+.25*nz(x,y,z,.8,2)); S.field(lambda x,y,z:z-1.6+nz(x,y,z,.5)*1.2,L('#4f7a4a'),.8,'paint'); S.out('matte'); T=G(-24,42,-15,13,4,55,.24); g=L('#1f9a78'); s=L('#e6a883'); H=L('#b5311f'); g2=L('#0f5f5a')
    P=bez([(-7,-2,14),(4,-6,13),(14,-7,10),(24,-7,5),(29,-7,6+2*sin(a))],18); T.path(P,np.linspace(5.4,1.8,18),g,.5); T.field(lambda x,y,z:np.abs(np.hypot(((x*.62+.5*(np.floor((z+y*.4)*.8)%2))%1)-.5,(((z+y*.4)*.8)%1)-.5)-.46)-.09,g2,.10,'paint'); T.field(lambda x,y,z:-(nz(x,y,z,.35,2)*2-1.0),L('#7fe0b0'),.5,'paint')
    for q in(-1,1): [T.path(bez([P[-1],P[-1]+V(4,q*(1.4+i*.9),4+2*sin(a)),P[-1]+V(10-i*1.3,q*(3+i*1.7),7-i*1.5+3*sin(a))],6),[1.3,1.3,1.2,1.,.7,.25],g*(1.5-.15*i),.3) for i in range(4)]
    [T.path([P[0]+V(-3.8*cos(b),4.6*sin(b)-0,2.6+.5*cos(b*6)),P[0]+V(-4.1*cos(b),5*sin(b),.4)],[.9,.6],g*1.5,.3) for b in np.linspace(0,2*pi,15)]
    T.path(bez([(-7,-2,13),(-5.6,-2,20),(-6.4,-2,27)],8),[4.9,4.5,3.9,3.6,3.7,4.,4.1,3.6],s,1); T.ell((-6.2,-2,27.6),(3.2,4.6,1.7),s,k=1); T.path([(-6,-2,28),(-5.4,-2,33.6)],[1.55,1.4],s,.5); T.ell((-2.2,-2,19.6),(.5,.45,.55),s*.6,k=.4,op='sub')
    for q in(-1,1):
        c=V(-2.9,-2+q*2.3,25.2); T.ell(c,(2.3,2.3,2.2),L('#ef8fb0'),k=.3); [T.path([c+V(1.2,0,-1.9),c+V(2.35,sin(b)*1.7,cos(b)*1.8)],[.18,.14],L('#c95f88'),.12,'paint') for b in(-1.1,-.55,0,.55,1.1)]
    T.path(bez([(-2.6,-4.6,26.6),(-5,-6.4,28.6),(-7.6,-4.4,29.6)],6),[.3]*6,L('#ef8fb0'),.1); c=V(-4.6,-2.2,37.4); f=unit((.74,-.67,0)); r=V(-f[1],f[0],0); Rh=np.stack([f,r,V(0,0,1)],1); Q=lambda x,y,z:c+f*x+r*y+V(0,0,z)
    T.ell(Q(0,0,.5),(4.1,3.9,4.2),s,k=.3,R=Rh); T.ell(Q(.9,0,-1.9),(3.1,3.0,2.7),s,k=1.4,R=Rh); T.ell(Q(4.2,0,-.5),(.8,.72,.7),s*.94+RED*.05,k=.5,R=Rh)
    for q in(-1,1): T.ell(Q(2.9,q*2.1,-1.3),(1.1,1,.9),s*.85+RED*.13,k=.9,R=Rh); eye2(T,Q(3.35,q*1.5,.85),1.12,f+V(0,-.1,0),s*.93,iris='#2f8a5a',shut=.0); T.path([Q(3.9,q*.7,1.6),Q(3.8,q*1.6,2.0),Q(3.0,q*2.6,1.5)],[.14,.2,.16],BLK,.05); T.path([Q(3.9,q*.6,2.8),Q(3.6,q*1.7,3.2),Q(2.7,q*2.5,2.7)],[.2,.26,.12],H*.7,.08)
    T.path([Q(3.4,-1.1,-2.2),Q(3.95,-.3,-2.5),Q(3.95,.3,-2.5),Q(3.4,1.1,-2.2)],[.24,.42,.42,.24],L('#c2283a'),.15); T.ell(Q(-1.0,0,1.8),(4.1,4.4,4.0),H,k=.3,R=Rh)
    for i in range(30):
        b=-2.55+i*.176; d=-f*cos(b)+r*sin(b); T.path(bez([Q(.4,0,5.4),c+d*4.4+V(0,0,2.4),c+d*4.7+V(-1.2+.8*sin(i*2.1),0,-6),c+d*4.1+V(-3.2+1.4*sin(i*1.3),0,-15-2.4*(i%3))],11),[.8,1.1,1.25,1.25,1.2,1.15,1.05,.9,.75,.5,.15],H*(.75+.22*((i*7)%4)),.12)
    for q in(-1,1): T.path(bez([Q(1.4,0,5.2),Q(3.0,q*2.6,3.9),Q(1.7,q*4.3,0),Q(1.2,q*4.4,-5)],9),[.8,1.1,1.2,1.15,1.05,.9,.7,.45,.15],H*1.15,.2)
    for i in range(5): b=i*2*pi/5; T.ell(Q(.6,3.6+.9*cos(b),3.9+.9*sin(b)),(.55,.75,.75),L('#fff2d8'),k=.1)
    T.ell(Q(1.1,3.7,3.9),(.5,.5,.5),L('#f2b02c'),k=.08); w=.5*sin(a); e=V(3+4*sin(w),-8,40); T.path([V(-4.6,-6,27.8),V(-.6,-7.8,29.8),V(1,-8,33),e],[1.35,1.2,1.05,.75],s,.3); T.ell(e+V(.2,0,1.3),(1.1,.55,1.2),s,k=.3); [T.path([e+V(-.9+.62*i,0,1.8),e+V(-1.5+1.05*i+sin(w),-.1,4.3-.3*abs(i-1.4))],[.36,.27],s,.1) for i in range(4)]; T.path([e+V(.9,-.1,.8),e+V(2.3,-.4,2.2)],[.38,.28],s,.1)
    T.path([(-6,2,27.6),(-9,3,21),(-12,1,15)],[1.3,1.1,.8],s,.3); T.ell((-12.4,.6,14),(1.4,1.1,.7),s,k=.3); T.out('skin'); foam(0,30,14)
# ---------------------------------------------------------------- floating things
def lifering(t):
    S=G(-13,13,-7,7,-2,22); th=np.linspace(0,2*pi,41); R=rot((1,0,0),-18); S.path([R@V(9*cos(a),0,9*sin(a))+V(0,0,9) for a in th],[3]*41,W,.2); S.field(lambda x,y,z:-(np.cos(4*np.arctan2(z-9,x))-.30)*2,RED,.2,'paint'); S.out('toy'); foam(0,13,5)
def crate(t):
    S=G(-15,15,-12,12,-3,24); R=rot((0,1,0),7)@rot((0,0,1),18)
    S.box((0,0,8),(9.4,9.4,9.4),WOOD*.6,.3,R)
    for f in range(4):
        Q=R@rot((0,0,1),90*f)
        for i in range(4): S.box(V(0,0,8)+Q@V(0,-9.8,-7.2+4.8*i),(10,.8,2.1),WOOD*(.9+.09*((i+f)%3)),.3,Q)
        for x in(-8.4,8.4): S.box(V(0,0,8)+Q@V(x,-10.8,0),(1.6,.6,9.8),WOOD*.75,.2,Q)
    for i in range(4): S.box(V(0,0,8)+R@V(0,-7.2+4.8*i,9.8),(10,2.1,.8),WOOD*(.95+.07*(i%2)),.3,R)
    S.out('wood'); foam(0,17,8)
def chest(t):
    S=G(-18,18,-13,13,-1,27,.17); D=L('#7a4420'); S.box((0,0,7),(13,8.4,7),D,.5); S.field(lambda x,y,z:np.maximum(np.maximum(np.sqrt(y*y+(z-13.4)**2*1.4)-9,np.abs(x)-13),-(z-14.0)),D*1.12,.15); S.field(lambda x,y,z:np.where(z<13.6,np.abs((z%4.6)-2.3)-.13,np.abs(((np.arctan2(z-13.4,-y)*3.6)%1.6)-.8)*3-.2),D*.28,.09,'paint'); S.disp(lambda x,y,z:.10*nz(x*.25,y,z,1.2,2)); S.out('wood',.35); B=G(-18,18,-13,13,-1,27,.17); Y=L('#d9a62e')
    for x in(-10,10): B.box((x,-8.5,7),(1.5,.5,7),Y,.2); B.path([(x,-9.1*cos(a),13.6+7.75*sin(a)) for a in np.linspace(0,pi,20)],[.55]*20,Y,.1); [B.path([(x+q*.95,-9.1*cos(a),13.6+7.75*sin(a)) for a in np.linspace(0,pi,20)],[.5]*20,Y,.1) for q in(-1,1)]; [B.ell((x,-9.05,z),(.62,.4,.62),Y*1.2,k=.08) for z in(2,5.4,8.8,12.2)]; [B.ell((x,-9.7*cos(a),13.6+8.4*sin(a)),(.6,.6,.6),Y*1.2,k=.08) for a in(.3,.75,1.2)]
    [B.box((q*12.4,-8.4,z),(1.1,.6,1.1),Y,.2) for q in(-1,1) for z in(1.1,12.6)]; B.box((0,-8.7,.8),(13.3,.5,.8),Y,.2); B.box((0,-8.7,13.2),(13.2,.5,.55),Y,.2); B.box((0,-9.4,12.6),(2.8,.7,3.6),Y,.7); B.ell((0,-10.1,13.4),(.75,.4,.75),BLK,k=.05); B.path([(0,-10.1,13),(0,-10.1,11.4)],[.32,.42],BLK,.05); [B.ell((q*2,-10.0,z),(.35,.3,.35),Y*1.3,k=.05) for q in(-1,1) for z in(10,15.2)]; B.path(bez([(-4,-9.6,8.4),(0,-10.4,5.6),(4,-9.6,8.4)],9),[.5]*9,Y,.1); B.out('metal',.3)
def iceberg(t):
    S=G(-48,48,-24,24,-6,46,.42); g=np.random.default_rng(6)
    for c,r in(((0,0,0),(42,18,17)),((21,2,14),(16,12,27)),((-13,0,10),(18,13,19)),((34,-3,1),(11,9,12)),((-30,-4,0),(12,9,13))):                # each block of ice: an egg cut by random flat planes
        N_=[unit(V(g.normal(0,1),(-abs(g.normal(0,1)) if q%3 else g.normal(0,1)),g.normal(0,.7)+.15)) for q in range(16)]; h=g.uniform(.72,.93,16)
        S.field(lambda x,y,z:np.maximum.reduce([(np.sqrt(((x-c[0])/r[0])**2+((y-c[1])/r[1])**2+((z-c[2])/r[2])**2)-1)*min(r)]+[((x-c[0])/r[0]*n[0]+(y-c[1])/r[1]*n[1]+(z-c[2])/r[2]*n[2]-e)*min(r) for n,e in zip(N_,h)]),None,.8)
    S.box((-8,-3,36.6),(9,14,8),None,1.5,op='sub',k=1.2); S.disp(lambda x,y,z:.35*nz(x,y,z,.5,1)); [S.path(bez([(x0,-24,z0),(x0+dx*.5,-18,z0*.5),(x0+dx,-22,-2)],7),[.8,1.1,1.0,1.1,.9,.8,.5],None,.5,'sub') for x0,z0,dx in((14,32,-7),(-24,17,8),(30,16,4))]; S.out('ice')
    N_=G(-30,42,-20,14,16,46,.5); [N_.ell(c,r,L('#fbfdff'),k=1.4) for c,r in(((-8,-2,28.0),(12,9,1.7)),((-17,-3,25.6),(6,7,1.8)),((20,0,40.2),(7,6,2.0)),((1,-4,27),(6,7,1.5)))]; N_.disp(lambda x,y,z:.4*nz(x,y,z,.7,4)); N_.out('matte')
    P=G(-26,9,-12,8,24,60,.2); b=V(-8,-4,29); BK=L('#1c2027'); P.path([b+V(0,0,2.6),b+V(0,0,7),b+V(.4,0,12)],[4.3,4.9,3.4],BK,.8); P.ell(b+V(1.0,-1.9,6.4),(3.9,3.5,6.4),W,k=.25); P.ell(b+V(.6,-.4,16),(4.1,3.9,4),BK,k=.8)
    for q in(-1,1): P.ell(b+V(1.4+q*1.75,-2.5+q*.35,16.2),(1.75,1.6,2.0),W,k=.35); eye2(P,b+V(1.5+q*1.65,-3.7+q*.5,17),.95,(.35,-.92,0),BK,iris='#3a2410',shut=-.1); P.path([b+V(3.6*q-.2,.2,14.4),b+V(3.5*q+.6,-1.9,13.2)],[.9,.7],L('#f2b02c'),.5)
    P.path(bez([b+V(1.6,-3.9,15.2),b+V(3.4,-6.0,15.2),b+V(4.0,-6.6,14.2)],6),[1.05,.95,.8,.6,.42,.2],L('#f0962a'),.2); P.path([b+V(2,-4.6,14.5),b+V(3.3,-5.7,14.1)],[.6,.3],L('#c96f1a'),.15)
    P.path(bez([b+V(4,-2.4,10),b+V(9,-5,12),b+V(12.4,-5,18)],8),[1.4,1.7,1.8,1.7,1.5,1.2,.9,.4],BK,.4); P.path(bez([b+V(-3.8,0,10),b+V(-7,-1,7),b+V(-7.6,-1,2.8)],7),[1.4,1.7,1.7,1.5,1.2,.8,.3],BK,.4); [[P.path([b+V(1+q*2.4,-2.6,.3),b+V(1+q*2.4+a,-5.4,-.1)],[.9,.55],L('#f0962a'),.3) for a in(-1.3,0,1.3)] for q in(-1,1)]
    P.path([b+V(4.4*cos(a)+.4,4.1*sin(a)-.4,12.4) for a in np.linspace(0,2*pi,25)],[.95]*25,RED,.2); P.path(bez([b+V(-1.6,-4.3,12.2),b+V(-2.6,-5.6,9),b+V(-2.2,-5.3,6.6)],6),[.9,1.05,1.05,1.05,1.05,1.0],RED,.2); P.field(lambda x,y,z:np.where((x<b[0]-.4)&(y<b[1]-3.6)&(z<b[2]+11.5),.3-np.abs(((z*.7)%1)-.5)*1.2,9),W,.1,'paint'); P.out('fab',.35); foam(0,54,20)
def beachball(t):
    S=G(-10,10,-10,10,-1,18,.13); a0=t*pi*2/3; R=rot((0,1,0),np.degrees(a0))@rot((1,0,0),24); K=[L(c) for c in('#e2322f','#f6f4ec','#2f6fd0','#f6f4ec','#ffc42a','#f6f4ec')]
    S.ell((0,0,8),(8,8,8),W,k=.1); Q=R.T
    for i in(0,2,4): S.field(lambda x,y,z:np.abs((np.arctan2(Q[1][0]*x+Q[1][1]*y+Q[1][2]*(z-8),Q[0][0]*x+Q[0][1]*y+Q[0][2]*(z-8))-i*pi/3+pi)%(2*pi)-pi)*6-pi/6*6,K[i],.12,'paint')
    S.out('wet')
def balloon(t):
    S=G(-11,11,-10,10,-28,22,.16); S.ell((0,0,9),(8.6,8.4,10.4),L('#e8283a'),k=.2); S.cone((0,0,-2.4),(0,0,-.2),1.5,.6,L('#e8283a'),.5); S.path(bez([(0,0,-2),(3,0,-12),(-3,0,-18),(0,0,-27)],14),[.25]*14,W,.05); S.out('wet')
def env(z,P):
    """A smooth curve through (z, radius) points, for lathe-turned shapes."""
    from scipy.interpolate import PchipInterpolator
    zs,rs=zip(*P); return PchipInterpolator(zs,rs)(np.clip(z,zs[0],zs[-1]))
def lathe(name,P,n,m,colour,bulge=None,mat='cloth',axis='z',cap=False):
    """A turned shell with n points along and m around. colour(t,a,s) and bulge(t,a) work on arrays."""
    t=np.linspace(0,1,n); s0=P[0][0]+(P[-1][0]-P[0][0])*(1-np.cos(pi*t))/2 if cap else P[0][0]+(P[-1][0]-P[0][0])*t; a=np.linspace(0,2*pi,m,endpoint=False); S_,A=np.meshgrid(s0,a,indexing='ij'); r=env(S_,P)*(1+(bulge(S_,A) if bulge else 0))
    p=np.stack([r*cos(A),r*sin(A),S_],-1) if axis=='z' else np.stack([S_,r*cos(A),r*sin(A)],-1); i=np.arange((n-1)*m).reshape(n-1,m); j=np.roll(i,-1,1); f=np.stack([i,j,j+m,i+m],-1).reshape(-1,4)
    o=mkmesh(name,p.reshape(-1,3)*U,f if axis=='z' else f,MAT[mat],colour(S_,A).reshape(-1,3)); return o
def rope(a,b,r=.16,col='#d9c39a',sag=0,name='rope'):
    """Many thin round lines at once would be slow as a distance field, so each is a small tube."""
    a=V(*a); b=V(*b); n=10 if sag else 2; q=[a+(b-a)*t-V(0,0,sag*4*t*(1-t)) for t in np.linspace(0,1,n)]; d=(b-a)/np.linalg.norm(b-a); u=np.cross(d,V(.3,.9,.2)); u/=np.linalg.norm(u); w=np.cross(d,u); v=[p+(u*cos(k*pi/3)+w*sin(k*pi/3))*r for p in q for k in range(6)]
    f=[(i*6+k,i*6+(k+1)%6,i*6+6+(k+1)%6,i*6+6+k) for i in range(n-1) for k in range(6)]; return mkmesh(name,np.array(v)*U,f,MAT['matte'],np.tile(L(col),(len(v),1)))
def pick(cols,i): return np.array([L(c) for c in cols])[i]
def hotair(t):
    N=20; P=[(z+6,r) for z,r in((27,5.2),(30,7.6),(36,13.6),(44,21.5),(53,28.4),(62,32.2),(70,33),(78,31.2),(86,26.4),(92,20.6),(97,13.4),(100,6.6),(101.2,.1))]; g=lambda a:a*N/(2*pi)
    def bulge(z,a): u=g(a)%1; return .055*np.sqrt(np.clip(4*u*(1-u),0,1))-.03+.006*sin(z*1.9)*np.exp(-((u-.5)/.3)**2)
    def col(z,a):
        z=z-6; i=np.floor(g(a)+1e-6).astype(int)%N; u=g(a)%1; c=pick(['#d9301f','#f08a16','#ffc928','#f08a16'],i%4); band=np.abs(z-67); zig=6.2+3.2*np.abs(2*u-1)
        c=np.where((band<zig+1.5)[...,None],L('#fff3da'),c); c=np.where((band<zig)[...,None],L('#17365f'),c); st=np.hypot((u-.5)*9.6,(z-67))   # a row of suns round the middle
        c=np.where((st<3.1+.7*cos(8*np.arctan2(z-67,(u-.5)*9.6)))[...,None],L('#ffd23a'),c); c=np.where((z>95.5)[...,None],L('#a81f1a'),c); c=np.where((z<33.5)[...,None],L('#7a1712'),c); e=np.minimum(u,1-u)
        c=np.where((e<.035)[...,None],c*.5,c); return c*np.where(np.abs(z%9-4.5)<.14,.72,1.)[...,None]
    o=lathe('env',P,300,N*24,col,bulge); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.012; so.offset=-1
    lathe('scoop',[(29.2,6.0),(31.2,5.7),(33.3,5.4)],20,120,lambda z,a:np.where((np.floor(a*10/pi)%2>0)[...,None],L('#d9301f'),L('#fff3da')),lambda z,a:.03*cos(20*a))
    B=G(-10,10,-9,9,-2,20,.11); dark=L('#6d4320'); w=L('#b57a3c')                                       # wicker basket, woven
    def bask(x,y,z,q=0): k=1+.045*(z-4); return np.maximum((np.power(np.abs(x/(7.1*k-q))**5+np.abs(y/(6.1*k-q))**5,.2)-1)*6,np.abs(z-4.6)-5.2)
    B.field(lambda x,y,z:bask(x,y,z)-.24*sin(np.arctan2(y,x)*30)*sin(z*3.1),w,.1); B.field(lambda x,y,z:sin(np.arctan2(y,x)*30)*sin(z*3.1)*.6+.25,dark,.5,'paint'); B.field(lambda x,y,z:np.maximum(bask(x,y,z,.9),1-z),dark*.4,.1,'sub')
    def rim(z0,r,c,o_=0.): B.field(lambda x,y,z:np.sqrt((np.power(np.abs(x/((7.1+o_)*(1+.045*(z0-4))))**5+np.abs(y/((6.1+o_)*(1+.045*(z0-4))))**5,.2)-1)**2*36+(z-z0)**2)-r,L(c),.1)
    rim(9.9,.85,'#4a2a16'); rim(-.4,.7,'#4a2a16'); B.out('wood',.4)
    H=G(-13,13,-9,9,-4,22,.13)
    for x,y in((-9.2,-3),(9.2,-3),(-4.6,-7.4),(4.4,-7.4)): H.ell((x,y,3.4),(1.5,1.5,2.2),L('#c9a56a'),k=.4); H.cone((x,y,5.2),(x,y,6.4),.6,.35,L('#8a6a3a'),.2)       # sandbags
    man(H,-3.4,-1,5.6,'#2d6d9d',11,'#e8dcc0',arms=((.4,.9),(2.5,2.9))); man(H,3.6,-.6,5.6,'#c2452e',10.4,None,1,'#3a2416',arms=((2.2,2.7),(.7,1.7)),face=1); H.out('toy')
    M=G(-8,8,-7,7,18,26,.12); [M.cone((x*.42,0,21),(x*.42,0,23.6),.95,.95,L('#cfd5dc'),.1) for x in(-5,5)]; M.box((0,0,20.9),(5.8,.5,.4),L('#9aa3ad'),.2); [M.cone((x*5.6,y*4.6,20.7),(x*5.6,-y*4.6,20.7),.32,.32,L('#9aa3ad')) for x,y in((-1,1),(1,1))]; [M.cone((-5.6,y*4.6,20.7),(5.6,y*4.6,20.7),.32,.32,L('#9aa3ad')) for y in(-1,1)]; M.out('metal')
    F=G(-5,5,-4,4,22,36,.12); fl=[1,1.25,.85,1.12][int(round(t*4))%4]
    for q in(-1,1): F.cone((q*2.1,0,23.6),(q*1.7+.3*sin(t*2*pi),0,23.6+6.4*fl),1.15,.15,L('#ff5a08'),.4); F.cone((q*2.1,-.5,23.6),(q*1.9,-.5,23.6+3.4*fl),.8,.1,L('#ffb52a'),.2)
    F.out('fire'); la=bpy.data.lights.new('burn','POINT'); la.energy=14*fl; la.color=(1,.55,.2); la.shadow_soft_size=.2; lo=bpy.data.objects.new('burn',la); lo.location=(0,0,29*U); bpy.context.collection.objects.link(lo)
    for x in(-1,1):
        for y in(-1,1): rope((x*6.6,y*5.7,9.8),(x*5.6,y*4.6,20.7),.34,'#5a3a20')
    for i in range(16): a=(i+.5)/16*2*pi; rope((5.6*np.clip(1.35*cos(a),-1,1),4.6*np.clip(1.35*sin(a),-1,1),20.9),(5.9*cos(a),5.9*sin(a),31 if i%2 else 30),.1,'#3a3530')
    for x in(-1,1): rope((x*7.2,-5.6,9.6),(x*2.2,-6.4,9.4),.2,'#e9dcc0',2.6)
def hotair2(t):
    """A patchwork balloon: billowing panels between load tapes, a wicker basket with two passengers, and a burner that fires in bursts."""
    fire=(.75,1.,.9,.6,0,0,0,0)[int(round(t*8))%8]; GN=20; R0,ZC,RM,ZM=31.,57.,7.,23.; a_=np.arctan2(RM,ZC-ZM); phi=np.arcsin(R0/np.hypot(RM,ZC-ZM))-a_; ln=(R0*cos(phi)-RM)/sin(phi); arc=R0*(pi/2+phi); NV,NT=640,GN*40
    v_=np.linspace(0,1,NV); d=v_*(ln+arc); g=np.maximum(d-ln,0)/R0-phi; r=np.where(d<ln,RM+d*sin(phi),R0*cos(g)); z=np.where(d<ln,ZM+d*cos(phi),ZC+R0*sin(g)); nr=np.where(d<ln,cos(phi),cos(g)); nz=np.where(d<ln,-sin(phi),sin(g))
    th=np.arange(NT)*2*pi/NT+.11; T,VV=np.meshgrid(th,v_); u=(T-.11)*GN/(2*pi); fu=u%1; seam=np.minimum(fu,1-fu); puff=np.abs(sin(pi*fu))**.6; fade=np.clip(r/12,0,1)[:,None]
    bul=1.25*puff*fade+.16*puff*fade*cos(d[:,None]*2*pi/3.1); rr=np.maximum(r[:,None]+bul*nr[:,None],.02); zz=z[:,None]+bul*nz[:,None]
    PAL=[L(c) for c in('#1f3f78','#1d8c9c','#f3c33a','#f08a2c','#d8392f','#8c2f6b','#2a3f86','#1d8c9c','#f3c33a')]; q=VV*8.2+.95*np.abs((u/2)%1-.5)*2; k=np.floor(q).astype(int); C=np.array(PAL)[np.clip(k,0,8)]; e=q-k; sm=lambda x:np.clip(x,0,1)[...,None]
    w_=sm(np.minimum(e+.04,.17-e)/.05); w2=sm((e-.96)/.05); C=C*(1-w_)+L('#f7eeda')*w_; C=C*(1-w2)+L('#f7eeda')*w2; C=C*np.where((u.astype(int)%2)[...,None]==1,.90,1.); C=np.where((seam<.035)[...,None],C*.45,C); C=np.where((VV>.955)[...,None],L('#f7eeda'),C); C=np.where((VV<.022)[...,None],L('#d8392f'),C)
    v=np.stack([rr*cos(T),rr*sin(T),zz],-1).reshape(-1,3); i=np.arange(NV-1)[:,None]*NT; j=np.arange(NT)[None]; j2=(j+1)%NT; F=np.stack([i+j,i+j2,i+NT+j2,i+NT+j],-1).reshape(-1,4)
    if 'envelope' not in MAT:
        s=N('envelope'); c=s.attr('Col').outputs['Color']; s.p(Base_Color=s.mix(s.ramp(s.noise(2.2,4),.45,.75,0,.18),c,s.mix(1.,c,(.62,.60,.62),'MULTIPLY')),Roughness=.55,Sheen_Weight=.15,Emission_Color=s.mix(1.,c,(1.,.72,.40),'MULTIPLY'),Emission_Strength=s.attr('Lit').outputs['Fac']); s.bump(s.noise(9,4),.18,.02); MAT['envelope']=s.m
    lit=fire*.85*np.exp(-np.maximum(VV-.02,0)*5.5); mkmesh('envelope',v*U,F,MAT['envelope'],C.reshape(-1,3),attrs=dict(Lit=lit.ravel()))
    B=G(-10,10,-9,9,-.6,11,.10); wk=L('#b98548'); per=lambda x,y:np.where(np.abs(x)/6.4>np.abs(y)/5.6,y,x)       # woven basket
    def body(x,y,z):
        w=1+.05*(z-4)/4; qx=np.abs(x)-6.2*w+1.6; qy=np.abs(y)-5.4*w+1.6; o=np.sqrt(np.maximum(qx,0)**2+np.maximum(qy,0)**2)+np.minimum(np.maximum(qx,qy),0)-1.6; return np.maximum(np.maximum(o-.24*sin(z*pi/.85)*sin(per(x,y)*pi/1.25),np.abs(z-4.6)-4.6),-np.maximum(o+.9,1.2-z))*.8
    B.field(body,wk,.08); B.field(lambda x,y,z:.35-sin(z*pi/.85)*sin(per(x,y)*pi/1.25),wk*.52,.5,'paint'); B.field(lambda x,y,z:np.abs(z-.5)-.6,L('#5b3820'),.15,'paint')
    ring=[(6.6*np.sign(cos(a))*abs(cos(a))**.45,5.8*np.sign(sin(a))*abs(sin(a))**.45,9.3) for a in np.linspace(0,2*pi,41)]; B.path(ring,[.75]*41,L('#7a3f22'),.15); B.out('matte',.35)
    S=G(-11,11,-10,10,-1,27,.12)
    for x in(-1,1):
        for y in(-1,1): S.cone((x*6,y*5.2,9),(x*3.4,y*3,18.2),.34,.3,L('#3a2a20'),.05); S.cone((x*3.4,y*3,18.2),(x*5.1,y*4.7,24.4),.16,.16,BLK,.03); S.cone((x*3.4,y*3,18.2),(x*6.8,y*1.2,24.),.14,.14,BLK,.03); S.cone((x*3.4,y*3,18.2),(x*1.6,y*6.8,24.),.14,.14,BLK,.03)
    S.path([(-3.4,-3,18.2),(3.4,-3,18.2),(3.4,3,18.2),(-3.4,3,18.2),(-3.4,-3,18.2)],[.36]*5,L('#8a919a'),.1)
    for x in(-1.3,1.3): S.cyl((x,0,17.3),(x,0,19.3),.8,1.05,L('#c9ced4'),.1); S.cone((x,0,18.2),(3.4*np.sign(x),0,18.2),.25,.25,L('#8a919a'),.1)
    for x,c in((-4.6,'#c9a266'),(-1.6,'#b8894f'),(4.4,'#c9a266')): S.cone((x,-6.3,8.6),(x,-6.7,6.),.13,.13,BLK,.05); S.ell((x,-6.9,4.4),(1.15,.95,1.7),L(c),k=.2); S.ell((x,-6.8,6.),(.5,.5,.4),L(c)*.7,k=.15)      # sandbags
    man(S,-3.0,-1.6,7,'#c8342c',10.5,'#e8c23a',0,arms=((.5,1.2),(2.2,2.7)),face=-1); man(S,3.1,-1.2,7,'#2f7f9a',10.5,None,1,'#6b2f1a',arms=((1.2,1.9),(.5,1.)))
    S.cone((5.3,-3.6,14.4),(8.2,-3.6,14.9),.42,.6,L('#d9a93a'),.05); S.out('matte',.4)
    if fire:
        H=G(-4,4,-3,3,18,30,.10)
        for x in(-1.3,1.3): H.cone((x,0,19.5),(x*.7,0,20+6*fire),.8,.2,L('#ff6a10'),.1); H.cone((x,-.5,19.5),(x*.95,-.35,19.8+2.4*fire),.45,.12,L('#ffc23a'),.1)
        H.out('fire'); l=bpy.data.lights.new('burner','POINT'); l.energy=5*fire; l.color=(1,.62,.28); l.shadow_soft_size=.1; o=bpy.data.objects.new('burner',l); bpy.context.collection.objects.link(o); o.location=(0,-1.8*U,21*U)
def airship(t):
    P=[(-74,.1),(-72,4.2),(-66,8.8),(-54,14.6),(-38,19.6),(-18,22.6),(2,23.2),(22,21.8),(42,18),(56,13.2),(66,8),(71.5,3.6),(73,.1)]; N=16; g=lambda a:a*N/(2*pi)
    def bulge(x,a): u=g(a)%1; return .022*np.sqrt(np.clip(4*u*(1-u),0,1))-.012
    def col(x,a):
        z=sin(a); u=g(a)%1; c=np.broadcast_to(L('#efe6d2'),x.shape+(3,)).copy(); r=env(x,P); h=r*z; wave=-5.5+2.6*sin(x*.035+.6)
        k=lambda d:np.clip(.5-d/.3,0,1)[...,None]; c=c+(L('#b52a26')-c)*k(h-wave); c=c+(L('#e0a72c')-c)*k(np.abs(h-wave-1.2)-.75); c=np.where((x>60)[...,None],L('#b52a26'),c); c=np.where((np.abs(x-59.6)<.8)[...,None],L('#e0a72c'),c)
        e=np.minimum(u,1-u); s=np.where(e<.03,.62,1.)*np.where(np.abs(np.mod(x+4,16)-8)<.22,.66,1.); return c*s[...,None]
    lathe('hull',P,760,N*32,col,bulge,axis='x',cap=True)
    S=G(-92,-40,-28,28,-30,30,.24)                                                                      # tail fins with rudders
    def fin(a):
        ca,sa=cos(a),sin(a)
        def f(x,y,z): r=y*ca+z*sa; q=-y*sa+z*ca; lead=(x+46)+(r-13)*1.05; return np.maximum.reduce([np.abs(q)-(.95-.015*r),lead*.7,-(x+84-.12*(27-r)),r-27+.02*(x+70)**2*.1,6-r])*.8
        S.field(f,L('#b52a26'),.8); S.field(lambda x,y,z:np.maximum(np.abs(x+75)-.35,8-(y*ca+z*sa)),L('#3a1512'),.2,'paint'); S.field(lambda x,y,z:np.maximum.reduce([np.abs((y*ca+z*sa)-22.6)-1.1,x+76.0]),L('#e0a72c'),.2,'paint')
    [fin(a) for a in(pi/2,-pi/2,pi+.12,-.12)]; S.out('toy',.7)
    C=G(-26,32,-9,9,-39,-18,.19)                                                                        # cabin with windows
    C.field(lambda x,y,z:(np.power(np.abs((x-3)/25)**3+np.abs(y/6.6)**3+np.abs((z+28)/6.8)**3,1/3)-1)*7,L('#7a4a26'),.2); C.field(lambda x,y,z:np.maximum(z+30.6,-(z+36)),L('#e9dcc0'),.25,'paint'); C.field(lambda x,y,z:np.abs(z+30.6)-.35,L('#e0a72c'),.2,'paint')
    for i in range(7): C.box((-14+i*6,-5.4,-26.8),(2.0,3.6,2.0),L('#2a1a10'),.7,k=.1,op='sub')
    C.box((3,0,-20.5),(20,3.6,2.2),L('#5a3a20'),1.,k=.5); C.out('wood',.4)
    Wn=G(-22,32,-8,2,-32,-22,.2); [Wn.box((-14+i*6,-2.0,-26.8),(2.1,.3,2.1),L(['#ffdf94','#ffd070'][i%2]),.4) for i in range(7)]; Wn.out('glowsoft')
    H=G(-18,30,-10,4,-34,-20,.14); [man(H,-14+i*6-.5,-4.7,-32.0,c,7.2,h,i,arms=()) for i,c,h in((1,'#2d6d9d',None),(3,'#c2452e','#e8dcc0'),(5,'#22324e','#f4efe2'))]; H.out('toy')
    for i in(1,3,5): la=bpy.data.lights.new('lamp','POINT'); la.energy=1.6; la.color=(1,.82,.55); la.shadow_soft_size=.05; lo=bpy.data.objects.new('lamp',la); lo.location=((-13+i*6)*U,-7.6*U,-25.2*U); bpy.context.collection.objects.link(lo)
    M=G(-24,16,-26,-4,-34,-4,.2); ex,ey,ez=-6,-19,-17                                                      # engine pod on struts
    M.ell((ex,ey,ez),(8.2,3.9,3.9),L('#c9ced6'),k=.3); M.field(lambda x,y,z:np.abs(x-ex-2.6)-.4,L('#b52a26'),.2,'paint'); M.ell((ex+7.4,ey,ez),(1.7,2.7,2.7),L('#23262c'),k=.2); M.cone((ex-7,ey,ez),(ex-10.4,ey,ez),1.5,.5,L('#e0a72c'),.2)
    [M.cone((ex+q*4,ey+2,ez+1),(ex+q*7,-9,-20 if q<0 else -12),.5,.5,L('#5b626d'),.2) for q in(-1,1)]; [M.cone((ex-2+k*2.2,ey-3.3,ez+1.6),(ex-3+k*2.2,ey-4.4,ez+3),.55,.6,L('#3a3f47'),.2) for k in range(3)]; M.out('metal')
    D=G(-18.4,-14,-34,-4,-32,-2,.2)
    for k in range(3): a=t*2*pi/3+k*2*pi/3; d=V(0,cos(a),sin(a)); R=np.stack([V(1,0,0),d,np.cross(V(1,0,0),d)],1); D.box(V(ex-9.8,ey,ez)+d*5.2,(.35,5.4,1.25),L('#8a5a2c'),.3,R=R@rot((0,1,0),0)); D.ell(V(ex-9.8,ey,ez)+d*10.2,(.45,1.,1.),L('#ffd23a'),k=.3)
    D.out('toy',.3)
    for x in np.linspace(-18,24,8): rope((x,-3.6,-21),(x+(-2 if x<3 else 2),-12.5,-17.6-.0*x),.17,'#4a4038')
    rope((70,-1,-4),(26,-3,-24),.13,'#4a4038',3); [rope((-73,0,q*1),(-84,0,q*3.4),.25,'#4a4038') for q in(-1,1)]
    return dict(tow=[-84.,0.])
def paperplane(t):
    T_=rot((1,0,0),-24)
    S=G(-15,15,-9,9,-6,7,.12)
    for q in(-1,1): S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(z-1.8-.12*q*y)-.28,(np.abs(y)-(12-x)*.27)),np.maximum(-q*y,-x-11))*.8,W,.05); 
    S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(y)-.35,z-1.8),np.maximum(-(z+3.4)+(x+11)*.16,-x-11))*.8,W*.9,.05); S.out('matte')
# ---------------------------------------------------------------- sky and space
def ufo(t):
    S=G(-32,32,-30,30,-10,24,.34); M_=L('#aab6c2'); r=lambda x,y:np.sqrt((x/29.5)**2+(y/26.5)**2); an=lambda x,y:np.arctan2(y/26.5,x/29.5)
    S.field(lambda x,y,z:(np.maximum(z-.4-4.8*np.sqrt(np.clip(1-r(x,y)**2,0,1)),-(z-.2+5.4*np.clip(1-r(x,y)**2.2,0,1)))*.6),M_,.3); S.path([(29.3*cos(a),26.3*sin(a),.3) for a in np.linspace(0,2*pi,61)],[1.15]*61,L('#6f7d8c'),.2); S.cyl((0,0,4),(0,0,6.2),13,11.8,L('#6f7d8c'),.4); S.ell((0,0,-5.4),(11,10,3),L('#6f7d8c'),k=.6)
    S.field(lambda x,y,z:np.where(z>.8,np.minimum(np.abs(((an(x,y)*18/(2*pi))%1)-.5)*-1*r(x,y)*9.6+r(x,y)*4.8-.18,np.abs(r(x,y)-.66)*28-.16),9),L('#4e5a67'),.12,'paint'); S.field(lambda x,y,z:np.where((z>.8)&(r(x,y)>.68)&(r(x,y)<.95),.6-np.abs((((an(x,y)*18/(2*pi))+.5)%1)-.5)*4+np.abs((r(x,y)-.92)*40)-.4,9),L('#59636e'),.12,'paint')
    S.field(lambda x,y,z:np.where(z>.6,-(nz(x,y,z,.3,3)*1.5-1),9),L('#8794a2'),.8,'paint'); S.out('metal'); B=G(-32,32,-30,30,-10,22,.3)
    for i in range(12): a=i/12*2*pi+t*2*pi/12; B.ell((23.4*cos(a),21*sin(a),3.0),(1.7,1.7,1.1),L(['#ffd23a','#5affb0','#ff6a8a'][i%3]),k=.1)
    B.ell((0,0,-7.8),(6.4,6,1.6),L('#a9ffd8'),k=.1); B.out('glow'); A=G(-11,11,-14,8,3,24,.16); K=L('#7fd35a'); A.ell((0,-4,14.4),(4.9,4.2,4.4),K,k=.3); A.ell((0,-4.4,11.4),(2.8,2.7,3),K,k=1.4); A.path([(0,-3.6,9.5),(0,-3.4,4)],[1.2,2.6],K*.85,.6); [A.ell((q*2.0,-7.3,14.0),(1.7,1.0,2.2),BLK,k=.1,R=rot((0,1,0),q*24)) for q in(-1,1)]; [A.ell((q*2.0+.6,-8.2,14.9),(.4,.25,.5),W,k=.03) for q in(-1,1)]; A.path([(-1,-7.1,10.6),(0,-7.4,10.3),(1.2,-7.1,10.8)],[.2]*3,K*.35,.08); [A.path([(q*2,-4,18),(q*3.4,-4.4,20.6)],[.28,.22],K,.2) for q in(-1,1)]; [A.ell((q*3.5,-4.4,20.9),(.7,)*3,L('#ffd23a'),k=.08) for q in(-1,1)]; w=.5*sin(t*2*pi); A.path([(3,-4.4,7),(6,-6,9),(7+w,-6.4,13)],[.9,.7,.6],K,.3); [A.path([(7+w,-6.4,13),(7+w+d,-6.6,15)],[.45,.35],K,.15) for d in(-1.1,.1,1.2)]; A.out('wet')
    D=lathe('dome',[(4.6+12.6*sin(a),11.8*cos(a)) for a in np.linspace(0,pi/2,14)],60,16,lambda z,a:np.broadcast_to(L('#cfeaf5'),np.shape(z)+(3,)).copy(),mat='glass')
def mothership(t):
    S=G(-160,160,-120,120,-34,56,1.35); C=L('#5d6688'); r=lambda x,y:np.sqrt((x/152)**2+(y/112)**2); an=lambda x,y:np.arctan2(y/112,x/152); S.ell((0,0,0),(152,112,18),C,k=1); S.ell((0,0,10),(70,52,18),C*1.1,k=2); S.ell((0,0,20),(48,38,24),C*1.2,k=2); S.ell((0,0,40),(20,16,8),C,k=2)
    n=36; S.field(lambda x,y,z:np.where((r(x,y)>.48)&(z>0),(np.abs(((an(x,y)*n/(2*pi))%1)-.5)*-1+.5)*r(x,y)*24-.9,9),C*.45,.5,'paint'); S.field(lambda x,y,z:np.where(z>0,np.minimum(np.abs(r(x,y)-.63),np.minimum(np.abs(r(x,y)-.80),np.abs(r(x,y)-.92)))*120-1.0,9),C*.45,.6,'paint'); S.field(lambda x,y,z:np.where((r(x,y)>.64)&(r(x,y)<.79)&(z>0),1-2*(np.floor(an(x,y)*n/(2*pi)+.5)%3==0)+0*z,9),C*1.35,.5,'paint'); S.field(lambda x,y,z:np.where((r(x,y)>.81)&(r(x,y)<.91)&(z>0),1-2*(np.floor(an(x,y)*n/(2*pi)+.5)%4==1)+0*z,9),L('#8a4a5a'),.5,'paint')
    g=np.random.default_rng(4)
    for i in range(30): a=-pi+g.random()*pi; q=g.uniform(.5,.9); S.box((152*q*cos(a),112*q*sin(a),18*np.sqrt(1-q*q)+1.5),(g.uniform(2,6),g.uniform(2,4),g.uniform(1.5,4.5)),C*g.uniform(.9,1.4),.6,rot((0,0,1),np.degrees(a)+90))
    [S.path([(x,y,38),(x*1.05,y,38+h)],[1.4,.5],C*1.3,.4) for x,y,h in((-9,-4,15),(3,-6,11),(13,-2,17))]; S.path([(151*cos(a),111*sin(a),0) for a in np.linspace(0,2*pi,97)],[3.4]*97,C*.6,1); S.out('metal',.5); B=G(-160,160,-122,20,-30,60,1.15)
    for i in range(30): a=-pi+i/30*pi+(t*pi/30); B.ell((143*cos(a),105*sin(a),5.4),(2.8,2.8,1.9),L(['#8fd0ff','#ffe25a','#ff8fb0'][i%3]),k=.1)
    for z,rx,ry,m in((16,52,42,18),(26,46,37,14),(35,36,29,10)): [B.ell((rx*cos(a),ry*sin(a),z),(1.7,1.7,1.3),L('#ffe9a0'),k=.1) for a in np.linspace(-pi+.12,-.12,m)]
    [B.ell((x*1.05,y,38+h),(1.5,1.5,1.5),RED,k=.1) for x,y,h in((-9,-4,15),(3,-6,11),(13,-2,17))]; B.out('glow'); E_=G(-46,46,-38,38,-34,-10,.8); E_.ell((0,0,-18),(38,30,6),L('#9affc0'),k=.2); E_.out('glow')
def plane(t):
    S=G(-26,28,-34,34,-13,21,.24); Y=L('#ffc42a'); D=L('#8a5a10'); S.path(bez([(-20,0,2.4),(-6,0,1.4),(15.5,0,0)],12),[1.4,2.1,2.9,3.6,4.2,4.7,5.1,5.3,5.5,5.5,5.4,5.1],Y,.8); S.cyl((13.4,0,0),(17.6,0,0),5.5,5.1,L('#c8202c'),.7); S.cyl((16.2,0,0),(19,0,0),3.8,3.8,L('#22252b'),.3,op='sub'); [S.path([(16.6,1.2*cos(a),1.2*sin(a)),(16.8,4.2*cos(a),4.2*sin(a))],[.75,.75],L('#59616b'),.1) for a in np.linspace(0,2*pi,10)[:-1]]
    S.ell((-4,0,5.8),(4.4,2.9,2.6),L('#3a2414'),k=.4,op='sub'); S.path([(-4+4.4*cos(a),2.9*sin(a),5.0) for a in np.linspace(0,2*pi,25)],[.5]*25,L('#6b4423'),.1); S.path([(1.4,-2,6.6),(.8,-1.8,8.6),(.8,1.8,8.6),(1.4,2,6.6)],[.25]*4,L('#bcd8e6'),.1)
    S.field(lambda x,y,z:np.where((np.abs(y)<6)&(x<13),np.abs((x%4.6)-2.3)-.10,9),D,.08,'paint'); S.field(lambda x,y,z:np.where((np.abs(y)<6.2)&(x<12.8),np.abs(z-1.4+.08*x)-.8,9),L('#c8202c'),.1,'paint')
    S.path(bez([(-17,0,3),(-20.4,0,9.6),(-22.6,0,14)],6),[2.0,1.9,1.8,1.6,1.3,.8],RED,.6)
    for q in(-1,1):
        for z0,sp in((9.6,16.5),(-2.4,15)): S.field(lambda x,y,z:np.maximum(np.sqrt(((x-5)/5.4)**2+((z-z0-.16*(q*y)*.35-.35*(1-((x-5)/5.4)**2))/.95)**2)*.95-.95,np.maximum(q*y-sp+1.6*((x-5)/5.4)**2,.4-q*y)),Y,.2)
        S.field(lambda x,y,z:np.where(((z>8)|(z<1))&(q*y>6)&(np.abs(x-5)<6),.10+np.abs(((q*y)%2.7)-1.35)*1-.2,9),D,.08,'paint'); S.field(lambda x,y,z:np.where((z>8)&(q*y>12.8),-1.,9),L('#c8202c'),.12,'paint')
        for x0 in(2.2,8): S.cone((x0,q*12,-1.6),(x0,q*12.4,10.2),.42,.42,DK,.1)
        S.path([(2.2,q*12,-1.4),(8,q*12.4,10)],[.13,.13],L('#8d949a'),.04); S.path([(8,q*12,-1.4),(2.2,q*12.4,10)],[.13,.13],L('#8d949a'),.04); S.cone((4,q*2.6,4.6),(4.4,q*3.6,9.8),.38,.38,DK,.1); S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(z-3)-.4,np.abs(x+18.6)-3+.12*q*y),np.maximum(q*y-8,-q*y))*.8,RED,.2)
        S.path([(6,q*2.6,-3.6),(8,q*4.4,-8.6)],[.5,.5],DK,.1); S.cyl((8,q*4.0,-8.8),(8,q*5.6,-8.8),3.1,3.1,L('#1d1e22'),.3); S.cyl((8,q*3.8,-8.8),(8,q*5.8,-8.8),1.5,1.5,L('#c9cfd4'),.1)
    man(S,-4.2,-.2,3.0,'#7a4a28',10.5,None,hair='#6b4423'); S.path([(-1.4,-3.0,11.5),(.4,-2.2,11.6)],[.6,.6],L('#2a2d33'),.1); S.path(bez([(-5,-.4,8.8),(-9,-1.6,10.4+1.6*sin(t*2*pi)),(-12,-1.4,6.4-1.6*sin(t*2*pi+1)),(-17,-1.4,9.6+1.4*sin(t*2*pi+2))],14),[.6,.7,.75,.75,.75,.75,.75,.75,.75,.75,.75,.75,.7,.5],W,.1); S.cone((17,0,0),(20.4,0,0),1.7,.9,L('#e2b33a'),.2); a=t*pi; R=rot((1,0,0),np.degrees(a)); [S.box(V(19.4,0,0)+R@V(0,0,q*6),(.35,1.05,5.6),L('#8a5a2a'),.3,R) for q in(-1,1)]; [S.box(V(19.4,0,0)+R@V(0,0,q*10.6),(.4,1.1,1),L('#f0d060'),.3,R) for q in(-1,1)]; S.out('toy',.4)
# ---------------------------------------------------------------- small and far away: on the horizon, or in the air
def liner(t):
    S=G(-94,100,-20,20,-7,66,.5); B=L('#1d4f8a'); S.hull(-84,92,15,12,4,W,B,5,0); S.field(lambda x,y,z:np.where(z<2,z-.8,9),L('#8f2a22'),.12,'paint'); ports(S,np.arange(-68,60,6.4),lambda x:-13.6+.0014*max(x+12,0)**1.8,6.8,.9)
    for x,z,h,n in((-4,18.2,64,26),(-6,24.4,58,24),(-8,30.6,50,20),(-4,36.6,38,15)): deckhouse(S,(x,0,z),(h,11.6-(z-18)*.12,2.7),W,n=n,rnd=.6); S.box((x-1,0,z+3.1),(h+2.4,12.4-(z-18)*.12,.35),W,.25)
    deckhouse(S,(30,0,42),(9,8,2.6),W,n=5); S.box((-16,0,41),(16,6,1.6),L('#d9dfe4'),.5)
    F=lambda x,y,z:np.maximum(np.maximum(np.abs(x+20+.35*(z-48))-6.2,np.abs(y)-3.6),np.abs(z-48)-7); S.field(F,B,.8); S.field(lambda x,y,z:np.where((np.abs(x+20)<14)&(z>42),np.abs(z-50.4)-1.0,9),W,.1,'paint'); S.field(lambda x,y,z:np.where((np.abs(x+20)<14)&(z>42),53.4-z,9),L('#20242b'),.1,'paint')
    [S.ell((x,-12.6,21.6),(4.0,1.5,1.35),L('#f0803a'),k=.2) for x in np.arange(-52,44,12)]; pole(S,(28,0,44),(26,0,56),.8,W); S.cone((21,0,51),(32,0,51),.45,.45,W,.1); S.ell((20,0,44.4),(2.4,2.4,2.4),W,k=.1); rail(S,[(62+4.4*i,-9.4+1.5*i,13.6+.5*i) for i in range(6)],2.8); S.out('wet',.35); foam(4,104,18); foam(-86,16,8)
def cargo(t):
    S=G(-86,94,-18,18,-7,62,.46); S.hull(-76,84,12,11,5,L('#3a4454'),L('#59616b'),5,0); S.field(lambda x,y,z:np.where(z<3.2,z-2.6,9),L('#9c2f27'),.12,'paint'); S.box((-56,0,20),(10,10,9),W,.6); deckhouse(S,(-55,0,32),(11,10.4,3.4),W,n=7,rnd=.5); S.box((-55,0,36),(12.4,11.6,.4),W,.2); [S.field(lambda x,y,z,q=q:np.where(y<-9,np.maximum(np.abs(((x+66)%4)-2)-.8,np.maximum(np.abs(x+56)-8.6,np.abs(z-q)-.8)),9),L('#14283a'),.1,'paint') for q in(15,20,25)]
    S.cyl((-62,0,36),(-62.6,0,47),4,3.6,L('#c8362c'),.4); S.field(lambda x,y,z:np.where((np.abs(x+62)<6)&(z>38),np.abs(z-43)-1,9),W,.1,'paint'); S.cyl((-62.6,0,45.6),(-62.8,0,48),3.7,3.6,L('#22252b'),.2); pole(S,(-50,0,36),(-50,0,50),.7,W); S.cone((-55,0,45),(-45,0,45),.4,.4,W,.1); S.out('wet',.35)
    g=np.random.default_rng(4); C=['#d98a2b','#2f6fb0','#c23a30','#3f8f5a','#8a929b','#d8b23a']; F=G(-44,72,-12,12,10,42,.36)
    for i in range(8):
        for j in range(int([3,4,4,3,4,4,3,2][i])): F.box((-34+i*13.2,0,15.4+j*6),(6.2,9.6,2.8),L(C[int(g.integers(6))]),.2)
    F.field(lambda x,y,z:np.where(y<-9.0,np.abs(((x+.4)%1.65)-.82)-.16,9),L('#2a2f36'),.45,'paint'); F.out('toy',.35); P=G(68,86,-6,6,12,40,.3); pole(P,(76,0,14),(76,0,34),.8,W); P.out('toy'); foam(2,96,16); foam(-78,14,8)
def drone(t):
    S=G(-24,24,-15,12,-10,11,.13); C=L('#3a4048'); S.box((0,0,0),(8.2,5.2,2.9),C,1.6); S.box((1.0,0,2.7),(5.4,3.4,.9),L('#e8ecef'),.7); S.field(lambda x,y,z:np.where(y<-3,np.abs(z+.4)-.35,9),L('#f0a02a'),.1,'paint')
    for x in(-1,1):
        for y in(-1,1): S.path(bez([(x*6,y*3.4,.6),(x*12,y*6,1.8),(x*17,y*7.4,2.2)],6),[1.1,1.0,.9,.8,.8,.8],C,.4); S.cyl((x*17,y*7.4,1.2),(x*17,y*7.4,4.6),1.5,1.3,L('#59616b'),.2); S.path(bez([(x*17,y*7.4,1),(x*17.6,y*7.8,-3.4),(x*18,y*8,-6)],5),[.5]*5,C,.1)
    S.ell((4.4,-5.2,-2.6),(2,2,2),L('#20242b'),k=.3); S.ell((4.6,-6.9,-2.6),(1.1,.6,1.1),L('#7fc3e6'),k=.05); S.out('wet',.35); F=G(-27,27,-17,17,3.6,6.6,.2)
    for i,(x,y) in enumerate(((-1,-1),(1,-1),(-1,1),(1,1))): F.box((x*17,y*7.4,5.1),(8.4,.75,.2),L('#33383f'),.15,rot((0,0,1),25+i*40+360*t*(1 if i%3 else -1)))
    F.out('metal')
def kiteart(t):      # the game adds the string and the tail
    S=G(-14,14,-6,5,-22,18,.13); D=lambda x,z:np.abs(x)/11-1+np.where(z>4,(z-4)/11.5,(4-z)/23.); b=lambda x,z:-1.8*np.clip(1-np.maximum(D(x,z)+1,0),0,1)
    for q,(sx,sz,c) in enumerate(((1,1,'#ffd23a'),(-1,1,'#e2322f'),(1,-1,'#e2322f'),(-1,-1,'#2f7fd0'))): S.field(lambda x,y,z,sx=sx,sz=sz:np.maximum(np.maximum(D(x,z)*6.,np.abs(y-b(x,z))-.3),np.maximum(-sx*x,-sz*(z-4)))*.8,L(c),.04)
    S.path([(0,-.4+b(0,z)*.9,z) for z in np.linspace(-18.6,15.2,12)],[.34]*12,L('#7a5230'),.1); S.path([(x,-.4+b(x,4)*.9,4) for x in np.linspace(-10.8,10.8,9)],[.3]*9,L('#7a5230'),.1); S.out('cloth',.35)
def heli(t):
    S=G(-39,28,-12,12,-14,21,.21); C=L('#2468b8'); LB=L('#f2f4f4'); S.ell((2,0,0),(13,8.6,8.8),C,k=.6); S.path(bez([(-7,0,3.6),(-20,0,4.6),(-33,0,6)],8),[4.2,3.4,2.7,2.2,1.9,1.7,1.5,1.3],C,1.6); S.path(bez([(-31,0,6),(-34,0,10),(-36.6,0,14)],6),[1.9,1.8,1.6,1.4,1.1,.7],L('#e2322f'),.6); S.path([(-33,0,5),(-35.6,0,.6)],[1.3,.6],L('#e2322f'),.5); [S.path([(-27,q*1,5),(-28.6,q*6,5.2)],[1.2,.7],L('#e2322f'),.4) for q in(-1,1)]
    S.field(lambda x,y,z:np.maximum(np.abs(z+2.4-.10*x)-1.3,x-13.6),LB,.12,'paint'); S.field(lambda x,y,z:np.maximum(np.abs(z+4.4-.10*x)-.35,x-13.6),L('#e2322f'),.1,'paint'); S.field(lambda x,y,z:np.where(y<-3,np.abs(np.maximum(np.abs(x-1.0)-3.4,np.abs(z-.6)-5.6))-.13,9),C*.45,.08,'paint'); S.box((3.4,-8.6,-.8),(.9,.35,.3),L('#dfe4e8'),.1); S.ell((-2,0,8.4),(6.4,3.6,2.4),C*.9,k=1); S.path([(-9.4,-1.6,8.2),(-12.4,-1.8,8.0)],[1.0,.9],L('#59616b'),.2); S.cyl((-1,0,9),(-1,0,13.4),1.0,.8,L('#59616b'),.3); S.ell((-1,0,13.9),(2,2,.9),L('#3a4048'),k=.2)
    W_=lambda x,y,z:np.minimum(np.maximum(np.maximum(-(x-6.6-.10*z),-(z+3.2)),-1),np.where(y<0,np.maximum(np.abs(x-1.0)-2.7,np.maximum(-(z-1.0),z-5.2)),9)); S.field(W_,L('#16344a'),.15,'paint'); S.field(lambda x,y,z:np.where(x>6.8,np.abs(y)-.32,9),C*.8,.1,'paint'); S.field(lambda x,y,z:np.where(x>7,np.maximum(np.abs(z-4.6+.35*(x-9))-.5,y+1.4),9),L('#9fd4ec'),.4,'paint')
    for q in(-1,1): S.path(bez([(-10,q*6.4,-11.6),(12,q*6.4,-11.9),(16.6,q*6.4,-8.6)],10),[.75]*10,L('#3a4048'),.2); [S.path(bez([(x,q*4,-6.6),(x+.6,q*6,-8.4),(x,q*6.4,-11.4)],5),[.6]*5,L('#59616b'),.2) for x in(-4.5,7)]
    S.ell((14.8,-1,-3.6),(.9,.9,.8),L('#fff2b0'),k=.1); S.out('wet',.4); a=t*pi; F=G(-36,34,-34,34,12,17,.42)
    for b in(0,pi/2): R=rot((0,0,1),20+np.degrees(a+b)); F.box((-1,0,14.4),(30 if b==0 else 30,1.25,.28),L('#33383f'),.25,R); [F.box(V(-1,0,14.4)+R@V(q*27.4,0,0),(1.8,1.3,.32),L('#f0d060'),.25,R) for q in(-1,1)]
    F.out('metal'); T=G(-42,-29,-4,-1,6,21,.14); [T.box((-35.6,-2.4,13.4),(5.2,.2,.62),L('#33383f'),.15,rot((0,1,0),40+90*j+np.degrees(a)*2)) for j in(0,1)]; T.ell((-35.6,-2.5,13.4),(.9,.6,.9),L('#c9cfd4'),k=.1); T.out('metal')
def satellite(t):
    S=G(-24,24,-10,8,-8,14,.13); GD=L('#d9a62e'); S.box((0,0,0),(3.9,3.4,4.6),GD,.35); S.field(lambda x,y,z:sin(x*2.3+sin(z*1.9)*1.4)*sin(z*2.1+sin(x*1.3)*1.7)*.5+.18,GD*.62,.35,'paint'); S.box((0,-3.5,-1.6),(2.6,.3,1.5),L('#dfe3e6'),.2); S.cyl((0,0,4.4),(0,0,6),1.0,.8,L('#c3c8cc'),.1)
    for q in(-1,1): S.cone((q*3.6,0,0),(q*7.2,0,0),.5,.5,L('#c3c8cc')); [S.cone((q*7,0,0),(q*8,0,z),.28,.28,L('#c3c8cc')) for z in(-2.6,2.6)]
    S.out('metal',.35); P=G(-24,24,-3,3,-5,5,.1)
    for q in(-1,1): P.box((q*14.8,0,0),(7.1,.35,3.9),L('#1c3f8f'),.15); P.field(lambda x,y,z:np.where(np.abs(x-q*14.8)<7.3,np.minimum(1.183-np.abs((x-q*14.8+7.1)%2.366-1.183)-.09,np.minimum(1.3-np.abs((z+3.9)%2.6-1.3)-.09,9)),9),L('#c9d3dd'),.06,'paint')
    P.out('wet',.3); D=G(-6,6,-7,6,4,14,.12); D.field(lambda x,y,z:np.maximum(np.abs(np.sqrt(x**2+(y+1.6)**2+(z-12)**2)-5.2)-.25,z-9.6+.35*y),L('#eef0ee'),.1); D.cone((0,-1.2,7),(0,-2.6,11),.18,.18,L('#8d949a')); D.ell((0,-2.7,11.2),(.6,.6,.6),L('#c9372c'),k=.05); D.out('toy',.35); X=G(-2,2,-5,-2,-7,-4,.08); X.ell((0,-3.6,-5.0),(.8,.6,.6),L('#ff4030') if t<.5 else L('#7a1a14'),k=.05); X.out('glow' if t<.5 else 'toy',.3)
def jet(t):
    S=G(-32,32,-26,26,-8,17,.23); C=L('#8795a3'); D=L('#667482'); S.path(bez([(-24,0,.2),(-4,0,.6),(12,0,.2),(30,0,-1)],16),[3.0,3.4,3.7,3.9,4,4,3.9,3.8,3.6,3.3,3,2.5,2,1.5,.9,.25],C,.6); [S.path([(8,q*3.6,-.8),(-4,q*4.2,-.6),(-20,q*2.6,-.2)],[1.7,2.4,1.9],C,.8) for q in(-1,1)]; [S.ell((9.6,q*3.7,-.8),(1.4,1.1,1.5),L('#15181d'),k=.2,op='sub') for q in(-1,1)]
    S.ell((9,0,3.3),(6.6,2.0,2.5),L('#14283a'),k=.3); S.path([(10.6,-1.9,3.4),(10.0,0,5.9),(10.6,1.9,3.4)],[.25]*3,C,.1); S.field(lambda x,y,z:np.where(z>3.2,np.maximum(np.abs(x-6.5)-2.2,np.abs(z-5.0+.05*x)-.28),9),L('#bfe2f2'),.25,'paint')
    for q in(-1,1):
        S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(z)-.62+.018*q*y,-q*y),np.maximum((x-(7-.85*q*y))*.76,np.maximum(-(x+13+.05*q*y),q*y-20.5))),C,.4); S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(z)-.45,-q*y),np.maximum((x+17+.7*q*y)*.8,np.maximum(-(x+27),q*y-10))),C,.3); S.path(bez([(-17,q*3,3),(-21,q*4.4,8),(-25.4,q*5.6,13)],7),[2,1.9,1.7,1.5,1.2,.9,.5],C,.5); S.path([(-6,q*20.6,0),(3,q*20.6,0),(6.4,q*20.6,0)],[.55,.55,.12],L('#eef0f0'),.1); [S.path([(x0-4,q*y0,-1.5),(x0+3,q*y0,-1.5),(x0+5.4,q*y0,-1.5)],[.6,.6,.12],W,.1) for x0,y0 in((-2,10),(-5,15))]
        S.field(lambda x,y,z:np.where(z>.2,np.minimum(np.hypot(x+6,y-q*12)-2.5,9),9),L('#22387e'),.1,'paint'); S.field(lambda x,y,z:np.where(z>.2,np.hypot(x+6,y-q*12)-1.7,9),W,.1,'paint'); S.field(lambda x,y,z:np.where(z>.2,np.hypot(x+6,y-q*12)-.9,9),RED,.1,'paint')
    S.field(lambda x,y,z:np.minimum(np.where(np.abs(x+8)<13,np.abs(((x+.5*np.abs(y))%5.2)-2.6)-.07,9),np.abs(((np.abs(y))%6.4)-3.2)-.07+(np.abs(x+4)>9)*9),D*.7,.06,'paint'); S.field(lambda x,y,z:np.minimum(x+23.4,9),L('#3a3f47'),.6,'paint'); S.path([(30,0,-1),(32,0,-1)],[.2,.12],D,.05); S.out('metal',.4); F=G(-50,-21,-6,6,-6,6,.2); e=6*(t%.5>.24); F.cone((-23,0,.2),(-37-e,0,0),2.6,.4,L('#ff8a2a'),.2); F.cone((-23,0,.2),(-31-e*.6,0,0),1.8,.4,L('#ffe9a0'),.2); F.out('glow')
def airliner(t):
    S=G(-46,46,-42,42,-14,24,.33); U_=L('#2a6bd0'); S.path(bez([(-38,0,3.0),(-26,0,0),(-10,0,0),(28,0,0),(40,0,-1.2)],20),[1.0,2.2,3.4,4.5,5.2,5.6,5.7,5.7,5.7,5.7,5.7,5.7,5.7,5.7,5.7,5.5,5.1,4.4,3.3,1.7],W,.8); S.field(lambda x,y,z:np.where(np.abs(y)<6.2,z+1.4+.0*x,9),L('#d3dae0'),.5,'paint'); S.field(lambda x,y,z:np.where(np.abs(y)<6.2,np.abs(z+.9)-.55,9),U_,.1,'paint'); S.field(lambda x,y,z:np.where(np.abs(y)<6.2,np.abs(z+2.0)-.16,9),L('#e2322f'),.08,'paint'); S.field(lambda x,y,z:np.where((np.abs(y)<6.2)&(z>-1),x+27+.5*z,9),U_,.2,'paint')
    [S.box((x,-5.5,1.9),(.55,.5,.80),L('#14283a'),.35) for x in np.arange(-22,29,2.5) if abs(x-10.5)>1.4]; [S.field(lambda x,y,z:np.where(y<-3,np.abs(np.maximum(np.abs(x-xd)-1.0,np.abs(z-1.2)-2.3))-.09,9),L('#8d99a5'),.07,'paint') for xd in(29.4,10.5,-24.6)]; S.field(lambda x,y,z:np.maximum(np.maximum(-(x-33.2),x-36.6),np.maximum(-(z-1.4+.10*(x-33)),z-3.4))+np.where(np.abs(((np.abs(y))%2.2)-1.1)>.95,1,0),L('#14283a'),.08,'paint')
    for q in(-1,1):
        S.path(bez([(6,q*4,-2.6),(-6,q*20,-1),(-15,q*38,1.6)],10),[2.9,2.7,2.5,2.2,2.0,1.7,1.5,1.2,1.0,.7],L('#cdd5dc'),1.0); S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(z+2.4-.095*q*y)-.42,3-q*y),np.maximum(x-(9.4-.62*q*y),np.maximum(-(x+7+.27*q*y),q*y-39)))*.8,L('#cdd5dc'),.4); S.path([(-15.5,q*38.4,1.6),(-17.6,q*39.4,6)],[1,.4],U_,.4); S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(z-2.4-.05*q*y)-.3,-q*y),np.maximum(x-(-28-.55*q*y),np.maximum(-(x+36.5+.25*q*y),q*y-14)))*.8,L('#cdd5dc'),.4)
        c=V(3,q*14.5,-4.6); S.cyl(c+V(4.6,0,0),c-V(4.4,0,0),2.7,1.8,U_,.6); S.cyl(c+V(3.4,0,0),c+V(6,0,0),2.05,2.1,L('#1d2126'),.1,op='sub'); S.path([c+V(4.5,2.45*cos(a),2.45*sin(a)) for a in np.linspace(0,2*pi,21)],[.32]*21,L('#e8ecef'),.05); S.cone(c+V(3.0,0,0),c+V(4.4,0,0),.9,.2,L('#c9cfd4'),.05); S.path([c+V(0,0,2),c+V(-2.4,0,3.4)],[.9,.9],L('#cdd5dc'),.4)
    S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(y)-.62+.02*z,3-z),np.maximum(x-(-27.6-.62*(z-4)),np.maximum(-(x+38+.30*(z-4)),z-21)))*.8,U_,.6); S.field(lambda x,y,z:np.where(z>8,np.hypot(x+37.4,z-14.4)-2.6,9),L('#ffd23a'),.1,'paint'); S.out('wet',.4); F=G(-26,2,-20,-9,-10,1,.24); g=np.random.default_rng(int(t*4)); F.path([(-2,-14.5,-4.6),(-8,-14.5+g.normal(0,.4),-4.2),(-17-g.random()*4,-14.5,-3.2)],[1.7,2.3,.4],L('#ff7a1a'),.4); F.path([(-2,-14.8,-4.6),(-10,-14.8,-4)],[1.4,.4],L('#ffe07a'),.3); F.out('glow')
def wreck(t):
    S=G(-26,24,-9,9,-3,44,.2); R=rot((0,1,0),-16); U_=L('#2a6bd0'); c=V(-4,0,14); Q=lambda x,y,z:c+R@V(x,y,z); S.field(lambda x,y,z:(lambda a,b:np.maximum(np.maximum(np.abs(y)-1.5+.03*(b+14),b-18+.12*a),np.maximum(a-7.2+.10*(b+14),-(a+7.4-.12*(b+14))))*.85)(R.T[0][0]*(x-c[0])+R.T[0][2]*(z-c[2]),R.T[2][0]*(x-c[0])+R.T[2][2]*(z-c[2])),W,.3)
    lo=lambda x,z:(R.T[0][0]*(x-c[0])+R.T[0][2]*(z-c[2]),R.T[2][0]*(x-c[0])+R.T[2][2]*(z-c[2])); S.field(lambda x,y,z:np.where(z>7,np.minimum(-(lo(x,z)[1]-3.4),99),9),U_,.15,'paint'); S.field(lambda x,y,z:np.hypot(lo(x,z)[0]+.4,lo(x,z)[1]-10)-3.2,L('#ffd23a'),.1,'paint'); S.field(lambda x,y,z:np.where(z>5,np.minimum(np.abs(lo(x,z)[0]+4.2)-.10,np.abs(((lo(x,z)[1])%5.4)-2.7)-.08),9),L('#5f6b77'),.08,'paint')
    S.path(bez([(0,0,1),(9,0,3.4),(18,0,4.2)],8),[5.2,5.1,4.8,4.4,4,3.6,3.2,2.9],W,1); S.ell((21,0,4.6),(4.2,4,4.2),None,k=.3,op='sub'); S.field(lambda x,y,z:np.where((z<9)&(x>-2),np.abs(z-3.4)-.7,9),U_,.1,'paint'); [S.ell((4+3.2*i,-4.6+.22*i,5.2),(.75,.7,.85),L('#14283a'),k=.05) for i in range(4)]; g=np.random.default_rng(2)
    [S.cone((17,2.6*cos(b),4.4+2.6*sin(b)),(18.6+g.random()*2.4,3.0*cos(b),4.4+3.0*sin(b)),.5,.1,L('#aeb8c0'),.1) for b in np.linspace(0,2*pi,12)[:-1]]; S.field(lambda x,y,z:z-1.0-1.0*nz(x,y,z,.6),L('#5b7a4a'),.7,'paint'); [S.path([(-3+3*i,-4.9+.5*(i>1),1.4),(-3.4+3*i,-5.1+.5*(i>1),-1.5)],[.5,.3],L('#4f7a35'),.1) for i in range(5)]; S.out('wet',.4); foam(2,22,9)
def booster(t):
    S=G(-15,15,-13,13,-4,52,.2); S.cyl((0,0,4),(0,0,42),4.7,4.7,L('#f2f3f2'),.3); S.field(lambda x,y,z:np.abs(z-20)-.10,L('#8d949a'),.08,'paint'); S.field(lambda x,y,z:np.where(z<37.4,np.abs(z-31)-.10,9),L('#8d949a'),.08,'paint'); S.field(lambda x,y,z:-(z-37.6),L('#1d1f24'),.15,'paint'); S.field(lambda x,y,z:z-13+4*nz(x,y,z*.35,.45),L('#4a4642'),4,'paint'); S.cyl((0,0,42),(0,0,45),4.5,4.2,L('#1d1f24'),.2); S.cyl((0,0,1.6),(0,0,5),5.0,4.8,L('#2b2d33'),.3); [S.cone((2.9*cos(a),2.9*sin(a),-.6),(2.9*cos(a),2.9*sin(a),2.4),1.25,.7,L('#59616b'),.1) for a in np.linspace(0,2*pi,8)[:-1]]
    for a in(-2.2,-.95,.3,1.75): d=V(cos(a),sin(a),0); S.path([d*4.6+V(0,0,15),d*8.4+V(0,0,6),d*12+V(0,0,-1.6)],[.7,.9,.8],L('#1d1f24'),.2); S.path([d*4.8+V(0,0,5.4),d*10.6+V(0,0,1)],[.55,.45],L('#59616b'),.1); S.cyl(d*12.2+V(0,0,-2.4),d*12.2+V(0,0,-1.6),1.9,1.6,L('#1d1f24'),.2)
    for q in(-1,1): S.box((q*7,-.6,40),(2.6,.45,2.0),L('#59616b'),.2); [S.box((q*7+dx,-1.1,40),(.28,.3,1.8),L('#22252b'),.05) for dx in(-1.6,-.5,.6,1.7)]
    S.out('toy',.35); F=G(-7,7,-7,7,-22,1,.2); l=4*(t<.5); F.cone((0,0,-1),(0,0,-12-l),3.0,.4,L('#ff8a2a'),.3); F.cone((0,0,-1),(0,0,-7-l*.6),2.2,.4,L('#ffe9a0'),.2); F.out('glow')
def leader(t):
    S=G(-50,42,-14,14,-15,15,.24); rocketbody(S,-30,22,40,5.4,12); S.path(bez([(-7,0,5.2),(0,0,7.6),(6,0,5.6)],8),[1.2,2,2.4,2.4,2.4,2.2,1.6,1],L('#8a5a2a'),.4); S.out('toy',.35); a=t*2*pi; M=G(-14,20,-12,10,3,38,.2); man(M,0,-.6,6.4,'#2b2f36',24,None,hair='#0c0b0c',arms=((2.4+.4*sin(a),2.7+.5*sin(a)),(1.2,1.7))); M.path([(2,-3.6,7.4),(6,-6.0,6)],[2.3,1.9],L('#2b2f36'),.4); M.box((-.6,-.7,28.4),(4.2,4.0,3.0),L('#0c0b0c'),1.2,rot((0,1,0),-8)); [M.ell((3.0+.2*i,-4.6,16.6-2.6*i),(.45,.35,.45),L('#e2b33a'),k=.05) for i in range(3)]; M.box((-1.6,-4.7,15.6),(1.4,.4,.7),RED,.1); M.out('matte',.35); F=G(-62,-34,-7,7,-7,7,.24); l=6*(t<.5); F.cone((-35.4,0,0),(-49-l,0,0),4.6,.4,L('#ff8a2a'),.3); F.cone((-35.4,0,0),(-43-l*.6,0,0),3.2,.4,L('#ffe9a0'),.2); F.out('glow')
def missile(t):
    S=G(-19,17,-8,8,-8,8,.12); rocketbody(S,-9,8,15,2.5,4); S.out('toy',.3); F=G(-28,-9,-4,4,-4,4,.12); l=3*(t<.5); F.cone((-11.4,0,0),(-19-l,0,0),2.0,.2,L('#ff8a2a'),.2); F.cone((-11.4,0,0),(-15.6-l*.6,0,0),1.4,.2,L('#ffe9a0'),.1); F.out('glow')
def rockball(S,c,r,seed,col):
    g=np.random.default_rng(seed); S.ell(c,(r,r*.95,r*.92),col,k=.3)
    for i in range(12): n=g.normal(0,1,3); n/=np.linalg.norm(n); S.ell(V(*c)+n*r*1.05,(r*g.uniform(.2,.4),)*3,col*.7,k=.6,op='sub')
def meteor(t):
    S=G(-14,14,-13,13,-13,13); rockball(S,(0,0,0),10,5,L('#54423a')); S.out('matte'); F=G(-76,12,-15,15,-15,15,.6); g=np.random.default_rng(int(t*4))
    for i in range(38): u=g.random()**1.4; F.path([(-2,g.normal(0,4),g.normal(0,5)),(-18-u*20,g.normal(0,3),g.normal(0,4)),(-34-u*38,g.normal(0,2),g.normal(0,3))],[5.5,3.4,.5],L('#ff4a08') if i%3 else L('#ffc21a'),.5)
    F.ell((4,0,0),(12,12.4,12.4),None,k=.6,op='sub'); F.out('fire')
def rock(t):
    S=G(-26,26,-19,19,-3,26,.24); rockball(S,(0,0,5),16,8,L('#5a4a42')); g=np.random.default_rng(4); [S.ell(V(0,0,5)+unit(V(*(g.normal(0,1,3)*V(1,1,.7)))-V(0,.7,0))*16.4,(g.uniform(2.2,5),)*3,L('#3a2e29'),k=.8,op='sub') for _ in range(16)]; S.disp(lambda x,y,z:.9*nz(x,y,z,.28,1)+.35*nz(x,y,z,.8,2)+.12*nz(x,y,z,2.1,3)); S.field(lambda x,y,z:-(nz(x,y,z,.5,6)*1.5-.7),L('#7d6a5e'),.6,'paint'); S.field(lambda x,y,z:z-1.4+nz(x,y,z,.5),L('#2a211e'),1.2,'paint'); S.out('matte',.3)
    F=G(-24,24,-20,4,0,26,.2); 
    def cr(x,y,z): r=np.sqrt(x*x+(y/.95)**2+((z-5)/.92)**2); n1=np.abs(nz(x,y,z,.24,9)); return np.maximum(np.abs(r-15.4+.9*nz(x,y,z,.28,1))-1.0,(n1-.008-.022*np.clip(nz(x,y,z,.5,4),0,1))*9)
    F.field(cr,L('#ff5a10'),.1); F.out('glow',.3)
def fallsat(t):
    a=t*2*pi; R=rot((0,1,0),np.degrees(a)); Ri=R.T; S=G(-28,28,-9,9,-28,28,.24); lo=lambda x,z:(Ri[0][0]*x+Ri[0][2]*z,Ri[2][0]*x+Ri[2][2]*z); GD=L('#d9a62e'); S.box((0,0,0),(6,5,6),GD,.6,R); S.field(lambda x,y,z:np.where(np.maximum(np.abs(lo(x,z)[0]),np.abs(lo(x,z)[1]))<6.3,nz(lo(x,z)[0],y,lo(x,z)[1],.5,2)*1.2,9),GD*.6,.4,'paint'); S.box(R@V(0,-5.1,-1.6),(3.4,.3,1.7),L('#dfe3e6'),.2,R)
    for q in(-1,1): S.box(R@V(q*17,0,0),(9,.5,4.6),L('#1c3f8f'),.2,R); S.cone(R@V(q*5,0,0),R@V(q*9,0,0),.6,.6,L('#c3c8cc'),.1); S.field(lambda x,y,z:np.where(np.abs(np.abs(lo(x,z)[0])-17)<9.2,np.minimum(np.abs(((np.abs(lo(x,z)[0])-8)%3)-1.5)*-1+1.38,np.abs(((lo(x,z)[1]+4.6)%3.07)-1.535)*-1+1.42),9),L('#c9d3dd'),.07,'paint')
    S.cone(R@V(0,0,6),R@V(0,0,9),.7,.5,L('#c3c8cc'),.1); S.field(lambda x,y,z:np.maximum(np.abs(np.sqrt(lo(x,z)[0]**2+y**2+(lo(x,z)[1]-14)**2)-5)-.35,lo(x,z)[1]-11.6),L('#eef0ee'),.1); S.out('metal',.4)
def sleigh(t):
    a=t*2*pi; S=G(-24,16,-10,10,-10,18,.2); Y=L('#e2b33a'); S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(y)-6-.10*(z-1),-(z+3.4-.012*(x+2)**2)),np.maximum(z-(5.2+.022*np.abs(x+3)**2*(x<-3)+.034*np.clip(x-2,0,20)**2),np.maximum(-(x+17.5+.2*(z-2)),x-11-.35*(z-2))))*.7,RED,.6); S.ell((-3,0,8.4),(11,4.8,6),L('#7a1018'),k=.4,op='sub'); [S.path([(x,-6.4-.08*(z+1),z) for x,z in p],[.42]*len(p),Y,.1) for p in([(-17,4),(-16.6,-1.4),(-8,-2.6),(3,-2.6),(9.4,-.6),(12,4)],[(-12,3.4),(-9,1.4),(-5,1.6),(-3,3.4),(-1,1.6),(3,1.4),(6,3.6)])]; [S.ell((x,-6.7,.2),(.55,.4,.55),Y,k=.05) for x in np.arange(-14,9,3.2)]
    [S.path(bez([(-17,q*5.6,-7.4),(8,q*5.6,-8),(17,q*5.6,-7),(16.4,q*5.6,-.6),(13.4,q*5.6,-1.4)],16),[.72]*16,Y,.15) for q in(-1,1)]; [S.path([(x,q*5.4,-3),(x-1.6,q*5.6,-7.4)],[.5,.5],Y,.2) for x in(-11,5) for q in(-1,1)]; S.out('wet',.35); K=G(-26,0,-10,9,2,28,.2); BR=L('#7a4a22'); K.ell((-12.6,0,11.4),(6.6,5.8,7),BR,k=.3); K.disp(lambda x,y,z:.35*nz(x,y,z,.7,2)); K.path([(-12.6+2.4*cos(b),2.2*sin(b),17.6) for b in np.linspace(0,2*pi,17)],[.55]*17,Y,.1); K.ell((-12.4,0,19.6),(3,2.7,1.7),BR,k=.4)
    for c,h,col in(((-15.6,-2.6,20.6),(1.8,1.6,1.8),'#2f7d46'),((-10.6,-2.2,21.2),(1.5,1.5,2.3),'#2a6bd0'),((-13,1.6,21.6),(1.7,1.7,1.7),'#f0b81f')): R=rot((0,1,0),c[0]*9); K.box(c,h,L(col),.2,R); K.box(c,(h[0]*.24,h[1]*1.06,h[2]*1.05),W,.1,R); K.box(c,(h[0]*1.05,h[1]*1.06,h[2]*.22),W,.1,R)
    K.out('fab',.35); M=G(-11,14,-9,9,2,32,.19); man(M,-1.4,0,4,'#c81c22',19,None,hair='#f4f2ec',beard='#fbf9f2',arms=((1.2,1.6),(1.1+.2*sin(a),1.7))); h=V(-1.2,-.2,17.6+2.4); M.path(bez([h+V(.3,0,.6),h+V(-.6,0,5.6),h+V(-6.4,-.4,4.4),h+V(-7.4,-.8,.8)],10),[3.5,3.1,2.6,2.2,1.8,1.5,1.2,1,.8,.6],L('#c81c22'),.4); M.path([h+V(3.7*cos(b),3.6*sin(b),.2) for b in np.linspace(0,2*pi,25)],[.95]*25,W,.15); M.ell(h+V(-7.6,-.8,.2),(1.3,)*3,W,k=.1); M.box((-1,0,5.6),(3.1,3.4,.7),BLK,.3); M.out('fab',.35)
    for i in range(3):
        x=28+i*20; h=1.5*sin(a+i*2); D=G(x-13,x+18,-8,8,-10,27,.19); B=L('#8a5a30'); D.path(bez([(x-7,0,3.4+h),(x,0,2.4+h),(x+6,0,4+h)],7),[2.9,3.3,3.4,3.3,3.3,3.4,2.9],B,.5); D.field(lambda X,Y,Z:Z-1.3-h,L('#d9bd94'),1.0,'paint'); D.path(bez([(x+6,0,5+h),(x+9,0,8+h),(x+10,0,12+h)],6),[2.6,2.2,1.9,1.8,1.7,1.7],B,.8); D.ell((x+9,0,7.6+h),(1.7,2.2,2.6),L('#e6d3b0'),k=.6); D.path([(x+10,0,13+h),(x+13.6,0,12.1+h),(x+15,0,11.8+h)],[2.2,1.45,1.25],B,.6); D.ell((x+16.1,0,12+h),(1.15,)*3,RED if i==2 else BLK,k=.1); D.ell((x-10.2,0,5.4+h),(1.6,.9,1.0),W*.95,k=.4); D.path([(x+8.6+2.4*cos(b)*.6,2.3*sin(b),9.2+h+1.0*cos(b)) for b in np.linspace(0,2*pi,17)],[.42]*17,RED,.1); D.ell((x+9.8,-1.6,7.8+h),(.7,.7,.7),Y,k=.05)
        for q in(-1,1):
            eye2(D,(x+11.4,q*1.75-.2,13.7+h),.72,(.5,-.85+.4*q,0),B*.9,shut=.05); feather(D,(x+8.8,q*1.6,14+h),(x+6.6,q*4.0,15+h),.75,B*.85,(1,0,1),.35); D.path(bez([(x+9.4,q*.9,14.6+h),(x+7,q*3,18.5+h),(x+8.6,q*4.6,23+h)],8),[.55,.52,.5,.45,.4,.34,.27,.15],L('#e6cfa0'),.15); [D.path([(x+u,q*v,w+h),(x+u+e,q*(v+.5),w+f+h)],[.38,.14],L('#e6cfa0'),.15) for u,v,w,e,f in((8,2.2,17,2.6,1.6),(7.4,3.2,19.4,-2.4,1.8),(7.9,3.9,21.2,2.6,1.4))]
            for lx,ph in((6,0),(-6,2)): l=.75*sin(a+ph+q+i); k0=V(x+lx+3.8*sin(l),q*1.8,-2.6+h); k1=k0+V(3.6*sin(l*1.3-.35),0,-3.7); D.path([(x+lx,q*1.8,2+h),k0],[1.45,.85],B,.35); D.path([k0,k1],[.75,.5],B*.92,.15); D.ell(k1+V(.25,0,-.3),(.85,.62,.6),L('#241a14'),k=.1)
        D.out('fab',.35); rope((x+7,-1.6,8.6+h),((x+20)-6,-1.8,5.6+1.5*sin(a+(i+1)*2)) if i<2 else (x+7.2,-1.6,8.4+h),.24,'#7a4a22',0); 
        if i==0: rope((14,-3,6),(x+7,-1.8,8.4+h),.26,'#7a4a22',1.4)
# ---------------------------------------------------------------- weather, water and island props
def spout(t):
    a=t*2*pi; S=G(-50,50,-42,42,-2,140,.92); C=L('#8fb4c4'); R_=lambda z:3.2+.055*z+.0011*z*z; X_=lambda z:7*sin(z*.028+.6)+2*sin(z*.05-a)
    S.path([(X_(z),0,z) for z in np.linspace(0,132,34)],[R_(z)*.82 for z in np.linspace(0,132,34)],C*.8,1.5)
    for k in range(7): S.path([(X_(z)+cos(-z*(.13-.0005*z)+a*1+k*2*pi/7)*R_(z),sin(-z*(.13-.0005*z)+a+k*2*pi/7)*R_(z),z+k%2) for z in np.linspace(0,134,60)],[(.9+z*.020)*(1+.25*sin(z*.4+k)) for z in np.linspace(0,134,60)],C*(.86+.09*(k%4)),1.6)
    S.field(lambda x,y,z:-(nz(x,y,z,.10,2)*1.6-.6),W*.95,2.5,'paint'); S.out('matte',.5); g=np.random.default_rng(int(t*8)+1); F=G(-52,52,-26,26,-2,42,.6)
    for i in range(150): b=g.uniform(0,2*pi); u=g.random()**.7; F.ell((X_(0)+cos(b)*(6+34*u),sin(b)*(5+13*u),30*(1-u)**1.6*g.random()+g.random()*5),(g.uniform(.7,3.0)*(1.15-.6*u),)*3,W,k=1.2)
    F.out('matte'); foam(X_(0),42,17)
def bigwave(t):
    """A breaking wave: streaked face drawing up into the lip, foam tumbling down the front, spray blowing off the crest."""
    S=G(-150,150,-52,52,-3,146,1.25); A=L('#12688f'); a=t*2*pi; H=lambda y:118*np.exp(-((y+4)/78)**2)+2.5*sin(y*.12+a)
    def f(x,y,z):
        h=H(y); u=x-9*sin(y*.05); q=np.clip(z/h,0,1); back=z-h*np.exp(-np.maximum(-u,0)**2/(2*60**2)); face=(u-14)-(40*q**5-46*sin(q*pi)*(.55+.45*q)); return np.maximum(np.maximum(back,face),-(z+2))*.5
    S.field(f,A,1); S.disp(lambda x,y,z:1.5*np.sin(y*.42+1.6*np.sin(z*.05+x*.03)+.6*np.sin(z*.11-a))*np.clip(z/30,0,1)+1.1*nz(x*.07,y*.07,z*.05-0*t,1.,3))
    S.field(lambda x,y,z:-(z-66),L('#3fb3c9'),24,'paint'); S.field(lambda x,y,z:-(z-100),L('#9be4e2'),16,'paint')
    lace=lambda x,y,z:np.abs(np.sin(y*.21+1.3*np.sin(z*.07-a)+.8*np.sin(x*.05))*np.sin(z*.10-a+1.1*np.sin(y*.13+x*.04)))-.075-.05*np.clip(z/100,0,1); S.field(lambda x,y,z:np.where(x>-8,lace(x,y,z)*9,9),L('#e9f8f7'),.9,'paint')
    g=np.random.default_rng(1)
    for i in range(330):            # the lip: foam rolls over the crest and falls down the front, each clot on its own turn of the loop
        y=g.uniform(-48,34); u=(g.random()+t)%1; h=H(y); p=V(-4+72*u+g.normal(0,3),y,h*(1.0-.03*u)-62*max(u-.72,0)**1.5*4+g.normal(0,2.2)); S.ell(p,(g.uniform(1.6,5.4)*sin(pi*min(u*1.15+.08,1))+.6,)*3,W*g.uniform(.86,1),k=1.8)
    for i in range(210): u=(g.random()+t)%1; S.ell((8+95*u+g.normal(0,8),g.uniform(-48,0),3+14*sin(pi*u)*g.random()),(g.uniform(1.8,6.4)*sin(pi*u)+.5,)*3,W*g.uniform(.88,1),k=2)
    S.out('wet',.6); F=G(-60,100,-52,30,60,150,.8)
    for i in range(150): u=(g.random()+t)%1; y=g.uniform(-46,24); F.ell((-4-46*u+g.normal(0,3),y,H(y)+4+20*u-26*u*u+g.uniform(0,6)),(g.uniform(.7,1.7)*sin(pi*min(u+.1,1)),)*3,W,k=.3)
    F.out('ice',.3)
def gusher(t):
    S=G(-42,42,-15,15,-2,92,.42); g=np.random.default_rng(5); K=L('#0d0c0e'); w=t*2*pi
    for k in range(3): S.path([(sin(z*.16-w+k*2.1)*(1+z*.012),cos(z*.16-w+k*2.1)*1.2,z) for z in np.linspace(0,68,24)],np.linspace(2.9,2.0,24),K,1.2)
    for i in range(15): b=i/15*2*pi+.3; l=g.uniform(.6,1.25); q=np.linspace(0,1,14); S.path([(cos(b)*28*l*u,sin(b)*8*l*u,66+sin(u*pi*.95)*(13+4*sin(w+i))-u*u*58*l) for u in q],[2.6*(1-u*.75)*(.8+.3*sin(u*16-w*2+i)) for u in q],K,1.0)
    for i in range(70): q=(g.random()+t)%1; b=g.uniform(0,2*pi); l=g.uniform(.6,1.3); S.ell((cos(b)*31*l*q,sin(b)*9*l*q,66+sin(q*pi)*15-q*q*66),(1.5-q*.7,1.5-q*.7,2.0-q*.7),K,k=.6)
    S.ell((0,0,0),(25,10,1.6),K,k=.8); [S.path([(21*cos(b),8.6*sin(b),.4),(27*cos(b+.1),10*sin(b+.1),2+2*sin(w+b*3))],[1.6,.4],K,.8) for b in np.linspace(0,2*pi,16)[:-1]]; S.out('wet',.4)
def mound(t):
    S=G(-20,20,-13,13,-3,10); S.ell((0,0,-1),(17,11,6),L('#e0b877'),k=.4); [S.path([(q*-5,-6,4.6),(q*5,-8.4,2)],[1,1],L('#a4502a'),.3) for q in(-1,1)]; S.out('matte')
def boom(t):
    g=np.random.default_rng(9); r=10+t*34; S=G(-62,62,-34,34,-2,104,1.0); n=34
    for i in range(n): d=g.normal(0,1,3); d[2]=abs(d[2]); d/=np.linalg.norm(d); c=(L('#ffd23a')*(1-t)**2*1.6+L('#ff6a1a')*(1-t)*1.0+L('#5a5450')*t*1.3); S.ell(d*V(r*.95,r*.6,r)+V(0,0,r*.45+t*30),(r*g.uniform(.26,.5)*(1-.35*t),)*3,c*g.uniform(.7,1.2),k=2)
    S.out('glowsoft' if t<.45 else 'matte')
def telly(t):
    S=G(-28,28,-17,17,-1,60); c=WOOD
    S.box((0,2,19),(23,11,18),c*.9,.8); S.box((-4.6,-9.2,19.6),(15.4,3,13),L('#20262c'),3); S.out('wood')
    B=G(-24,16,-13,-5,4,36,.2); B.box((-4.6,-11.7,19.6),(13.6,1.2,11.4),L('#6fc2ea'),3); B.box((-4.6,-12.1,13),(13.4,1.1,4.6),L('#1c78a6'),1); B.ell((-9+6*sin(t*2*pi),-13,26),(4,.6,1.6),W,k=.3); B.ell((1,-13,24.4),(3,.6,1.2),W,k=.3); B.out('glowsoft')
    D=G(10,28,-16,-6,6,60,.24); [D.ell((16.6,-10,z),(3,2.6,3),DK,k=.2) for z in(26,16)]; D.out('matte'); A=G(-22,22,-4,8,34,62,.25); A.path([(0,2,36),(-6,2,46),(-14,2,57)],[1,.8,.5],DK,.3); A.path([(0,2,36),(5,2,47),(12,2,59)],[1,.8,.5],DK,.3); A.path([(5,2,47),(3,2,53)],[.6,.3],DK,.2); A.out('wood')
def ballot(t):
    S=G(-24,24,-17,17,-1,44); S.box((0,0,15),(17,11.4,15),L('#c98f50'),.6); S.box((0,0,31.6),(19,13,3),L('#dba968'),.6); S.box((0,-1,35),(8,1.4,2),BLK,.3,op='sub'); S.out('matte'); F=G(-16,16,-14,-9,8,26,.2); F.box((0,-11.8,17),(13,.5,6.8),L('#fbf6e6'),.3); F.out('matte'); P=G(-8,8,-4,4,28,46,.2); P.box((1,-1,37.6),(5,.35,4.6),W,.1,rot((0,1,0),9)); P.out('matte'); return dict(label=dict(t='VOTE',x=0,y=-18.4,size=10.5,w=24,col='#b3202a'))
def tin(t):
    S=G(-17,17,-12,12,-1,24,.2); S.box((0,0,7.4),(13,9,7.4),L('#9c2440'),1.6); S.box((0,0,16),(14,10,2.6),L('#c53f5a'),1.2); S.box((0,-8.8,7.6),(9.6,.5,3.8),L('#f7ebc8'),.4); S.out('wet'); return dict(label=dict(t='BISCUITS',x=0,y=-8.6,size=5.2,w=17,col='#7a1a30'))
def lettuce(t):
    k=int(round(t*3)); S=G(-22,22,-18,18,-1,26,.28); A,B=[('#4fa32e','#a6dd62'),('#9a9a34','#cfc868'),('#5e4526','#957444')][k]; g=np.random.default_rng(3); dr=k/2; S.ell((0,0,8-2.5*dr),(8,7.6,8-2*dr),L(B),k=.4)
    for i in range(15):
        a=i*2.4; r=9+3*(i%3); h=(9-(i%3)*2.6)*(1-.55*dr); c=V(cos(a)*r*.62,sin(a)*r*.55,h*.75+1.5); R=rot((0,0,1),np.degrees(a))@rot((0,1,0),28+12*(i%3)+38*dr); S.ell(c,(1.0,6.4,7.4*(1-.2*dr)),L(A)*g.uniform(.8,1.2)*.65+L(B)*.35,k=.35,R=R); S.path([c-R@V(-.9,0,6),c+R@V(1,0,6)],[.55,.3],L(B)*1.2,.2)
    S.out('wet' if k==0 else 'matte')
def cork(t): pass
def castle(t):
    S=G(-34,34,-20,20,-2,60,.42); C=L('#dfb26a'); S.cyl((0,0,-2),(0,0,6),25,22,C,1); S.box((0,2,10),(19,9,9),C,.8)
    def tower(x,y,r,h): 
        S.cyl((x,y,0),(x,y,h),r*1.06,r*.96,C,.4); S.cyl((x,y,h),(x,y,h+3),r*1.16,r*1.16,C*.96,.3); S.cyl((x,y,h+2),(x,y,h+5),r*.8,r*.8,None,.1,'sub')
        for i in range(8): a=i*pi/4+.2; S.box((x+cos(a)*r*1.05,y+sin(a)*r*1.05,h+4),(1.3,1.3,1.8),C,.4)
    tower(-19,-4,6.6,20); tower(19,-4,6.6,20); tower(0,3,9,31)
    for x in(-9.5,-4.8,4.8,9.5): S.box((x,-7,20),(1.7,1.6,2),C,.4)
    S.ell((0,-10,3),(4.4,5,8),C*.35,k=.4,op='sub'); [S.ell((x,-10.6 if abs(x)>1 else -6.4,z),(1.3,2.4,2.2),C*.35,k=.2,op='sub') for x,z in((-19,13),(19,13),(0,24))]; S.out('matte'); F=G(-3,16,-3,6,34,58,.2); pole(F,(0,3,34),(0,3,56),.6,DK); F.field(lambda x,y,z:np.maximum(np.maximum(np.abs(y-3-1.2*np.sin(x*.5))-.4,-(x-.4)),np.abs(z-51.4)-(12.6-x)*.40)*.7,RED,.05); F.out('fab')
def flagpole(t):
    S=G(-9,9,-9,9,-2,148,.4); P=[(1.2*sin(z*.05),0,z) for z in np.linspace(-1,140,18)]; S.path(P,np.linspace(2.9,1.7,18),L('#a5743f'),.2); S.out('wood'); C=G(-10,10,-9,9,-3,152,.4); C.ell((.4,0,143),(4.6,)*3,DK,k=.2); [C.ell((5.6*cos(a),4.6*sin(a),.6),(2.6,2.3,2.2),L('#8f8d88')*(.8+.1*(i%3)),k=.1) for i,a in enumerate(np.linspace(0,6.28,8)[:-1])]; C.out('matte')
def flag(t,torn=False):
    a=t*2*pi; LN,HH=64,38; w=lambda x:3.6*np.sin(x*.115-a)*np.clip(x/22,0,1); S=G(-1,LN+3,-7,7,-HH-5,5,.24); BL,RD=L('#1d3a8f'),L('#cf1f33'); mid=-HH/2
    def edge(x,z): return x-(LN if not torn else 41+4*np.sin(z*.9)+3.2*np.sin(z*2.1+1)+2*np.sin(z*4.3))
    zz=lambda x,z: z+.9*np.sin(x*.1-a+1)
    S.field(lambda x,y,z:np.maximum(np.maximum(np.abs(y-w(x))-.42,np.maximum(zz(x,z),-(zz(x,z)+HH))),np.maximum(-x,edge(x,z)))*.75,BL,.05)
    dg=lambda x,z,s: np.abs((zz(x,z)-mid)-s*(x-LN/2)*HH/LN)*.86
    for wd,cl in((3.4,W),(1.2,RD)):
        for s in(1,-1): S.field(lambda x,y,z:dg(x,z,s)-wd,cl,.05,'paint')
    for wd,cl in((6.2,W),(3.7,RD)): S.field(lambda x,y,z:np.minimum(np.abs(zz(x,z)-mid),np.abs(x-LN/2))-wd,cl,.05,'paint')
    x=LN/2-(4 if torn else 0); r=lambda X,Z,cx,cz:np.hypot(X-cx,zz(X,Z)-cz); S.field(lambda X,y,z:r(X,z,x,mid)-9,DK,.05,'paint'); [S.field(lambda X,y,z:r(X,z,x+q*3.2,mid+2)-1.6,W,.05,'paint') for q in(-1,1)]; S.field(lambda X,y,z:np.maximum(np.abs(r(X,z,x,mid-.4)-4.6)-.7,zz(X,z)-mid+1.4),W,.05,'paint'); S.out('fab')
def flagtorn(t): flag(t,True)
def barpost(t):
    S=G(-10,10,-8,8,-2,44,.24); S.box((0,0,17),(4.4,4,19),WOOD,.6); S.box((0,0,36.6),(5.4,5,1.2),WOOD*.8,.4); S.out('wood'); C=G(-6,6,-9,-3,26,40,.2); C.cyl((0,-6,32),(0,-3,32),3,3,BLK,.2); C.out('metal')
def bararm(t):
    S=G(-16,64,-9,-3,-5,5,.2); S.cone((-12,-6,0),(60,-6,0),2.7,2.3,W,.1); S.field(lambda x,y,z:-np.sin((x-z*.7)*pi/9)*2.4,RED,.1,'paint'); S.box((-12,-6,0),(3.4,2.6,3.6),BLK,.6); S.out()
# ---------------------------------------------------------------- crab, as the immigration officer sees himself
def crabm(t,walk=False,pm=False,pinch=False,paper=False):
    a=t*2*pi; S=G(-23,23,-14,12,-1,36,.155); C=L('#d9391b'); D=L('#8f1d10'); C2=L('#f7a25c'); up=1.0*sin(a) if walk else 0; b=.35*sin(a)
    S.field(lambda x,y,z:(np.sqrt((x/9.4)**2+((y+.2)/6.6)**2+((z-6.2-b)/np.where(z>6.2+b,4.7,3.6))**2)-1)*4.2,C,.4); S.ell((0,-2.2,3.9+b),(7.2,4.6,2.6),C2,k=1.2); [S.cone((q*(6.4+.9*i),-3.4+i*1.5,6.9+b-.1*i),(q*(8.2+.8*i),-4.2+i*1.5,7.6+b),1.0,.22,C,.4) for q in(-1,1) for i in range(4)]                                                  # shell with a spiny edge
    S.disp(lambda x,y,z:np.where(z>7+b,-.34*np.clip(nz(x,y,z,.8,3),0,1)**.6,0)); S.field(lambda x,y,z:np.maximum(-(nz(x,y,z,.62,5)*2.2-1.05),7.2+b-z),C2,.35,'paint'); S.field(lambda x,y,z:-(z-10.0-b),D*1.4,2.2,'paint'); S.path(bez([(-5,-5.6,8.6+b),(0,-7.4,8.0+b),(5,-5.6,8.6+b)],8),[.25]*8,D,.18,'paint')
    for q in(-1,1):
        S.path([(q*2.6,-4.4,9+b),(q*3.0,-5.2,12.4+b)],[1.0,.75],C,.4); S.ell((q*2.8,-4.9,10.8+b),(1.0,1.0,.4),D*1.3,k=.15)
        for i in range(4):
            l=1.1*sin(a+i*2.1+q) if walk else 0; p0=V(q*7,-1.5+i*1.7,5.2+b); p1=V(q*(11.6+.7*i),-2+i*2.5+l,9.0+abs(l)*.6-.35*i); p2=V(q*(14.4+.7*i)+l*q*.3,-2.4+i*3.0+l,4.6+.3*abs(l)); p3=V(q*(15.8+.8*i)+l*q*.5,-2.6+i*3.3+l,0)
            S.path([p0,p1],[1.0,1.15],C,.25); S.path([p1,p2],[.95,.8],C*1.05,.12); S.path([p2,p3],[.68,.16],D*1.25,.12); S.ell(p1,(1.12,)*3,C2,k=.2); S.ell(p2,(.86,)*3,C2,k=.15)
        z=2.6*abs(sin(a*2)) if pinch else .8*sin(a+q); s0=V(q*7,-4,6.4+b); s1=V(q*11.8,-6.4,6.0); s2=V(q*12.4,-8.4,9.6+z); S.path([s0,s1],[1.25,1.3],C,.3); S.path([s1,s2],[1.2,1.3],C,.3); S.ell(s1,(1.5,)*3,C2,k=.25); S.ell(s2,(1.35,)*3,C2,k=.2); m=V(q*12.0,-9.2,13.0+z); S.ell(m,(3.5,2.3,3.5),C,k=.5); S.field(lambda x,y,z_:np.maximum(np.hypot((x-m[0])*1.0,z_-m[2])-3.7,-(nz(x,y,z_,1.0,2+q)*2.2-1.05)),C2,.3,'paint')
        o=.55 if not pinch else (1.25 if sin(a*4)>0 else .15)
        for w,rr in((-1,1.75),(1,1.45)):                                       # the two fingers of the claw, curving in to meet
            F=bez([m+V(w*2.0,0,1.8),m+V(w*(3.6+o),-.2,5.4),m+V(w*(.35+o*1.5),-.3,8.8)],9); S.path(F,np.linspace(rr,.28,9),C,.35); S.field(lambda x,y,z_:np.where(np.hypot(x-m[0],y-m[1])<6,-(z_-m[2]-7.1),9),L('#fbe6cf'),.7,'paint'); [S.cone(F[j]+V(-w*(rr*(1-j/9)*.5),-.1,0),F[j]+V(-w*(rr*(1-j/9)+.5),-.2,.1),.42,.12,L('#fbe6cf'),.1) for j in(3,4,5,6)]
        S.cone((q*1.1,-6.6,9.6+b),(q*2.0,-9.6,12.2+b),.22,.08,D*1.4,.08)
    S.path(bez([(-3.0,-6.7,5.4+b),(0,-7.7,(6.2 if pm else 4.0)+b),(3.0,-6.7,5.4+b)],8),[.34]*8,L('#4a0d08'),.18); [S.path([(q*3.1,-6.6,5.3+b),(q*3.5,-6.5,5.0+b if pm else 6.0+b)],[.3,.2],D,.15) for q in(-1,1)]; [S.ell((q*5.0,-5.9,6.5+b),(1.1,.6,.8),L('#ff7a5a'),k=.6) for q in(-1,1)]
    for q in(-1,1): eye2(S,(q*3.2,-5.5,14.3+b+(.6 if pm else 0)),2.0,(.22,-.95,.0),C*.95,iris='#7a4a18',shut=.16 if not pm else .46); pm or S.path([(q*1.7,-6.9,16.8+b),(q*4.7,-6.3,16.6+b)],[.34,.28],D*.8,.1)
    if pm:
        # his bowler sits down on his shell, and his eyes come up through two holes in the brim
        H=L('#17181d'); z=10.6+b; y=.9; cr=(6.2,4.6,7.4); bx,by,yb=9.4,8.4,-1.6; th=np.linspace(0,2*pi,49); h=G(-12,12,-14,9,z-3,z+12,.13); h.ell((0,y,z+1.0),cr,H,k=.1); h.box((0,y,z-3.2),(12,12,3.4),None,.1,op='sub'); h.ell((0,yb,z+.3),(bx,by,.55),H,k=.5)
        h.path([(bx*cos(i),yb+(by-.1)*sin(i),z+.75+.55*cos(i)**2) for i in th],[.55]*49,H*1.5,.35)
        for u in np.linspace(1.0,2.9,6): k_=np.sqrt(1-((u-1.0)/cr[2])**2); h.path([(cr[0]*k_*cos(i),y+cr[1]*k_*sin(i),z+u) for i in th],[.42]*49,L('#565b69'),.1)      # the band
        for q in(-1,1): h.cyl((q*2.95,-5.15,z-2.4),(q*2.95,-5.15,z+3),1.62,1.62,None,.12,op='sub'); h.path([(q*2.95+1.72*cos(i),-5.15+1.72*sin(i),z+.72) for i in th],[.26]*49,L('#8d93a3'),.1)
        h.out('cloth',.4)
        r=V(5.6,-7.4,7+b); Bl=L('#2464d8'); [S.ell(r+V(cos(i*pi/6)*1.9,0,sin(i*pi/6)*1.9),(.62,.45,.62),Bl*(1 if i%2 else .75),k=.12) for i in range(12)]; S.ell(r,(1.7,.45,1.7),Bl*.85,k=.1); S.ell(r+V(0,-.35,0),(1.25,.45,1.25),W,k=.06); S.ell(r+V(0,-.75,0),(.6,.2,.6),L('#e2b33a'),k=.05); [S.box(r+V(q*.95,.15,-3.5),(.62,.22,2.0),Bl*(.9 if q>0 else 1.05),.1,rot((0,1,0),q*9)) for q in(-1,1)]
    S.out('wet',.35)
    if paper: R=rot((0,1,0),-10); P=G(-23,-3,-15,-9,12,38,.13); P.box((-13,-11.9,25),(5.8,.28,7.4),W,.1,R); [P.box(V(-13,-12.2,25)+R@V(-.5*(i%2),0,3.2-1.7*i),(4.2-.5*(i%2),.12,.22),L('#6a6a6a'),.05,R) for i in range(5)]; P.box(V(-13,-12.2,25)+R@V(0,0,5.6),(3.4,.14,.6),L('#22387e'),.05,R); P.ell(V(-13,-12.2,25)+R@V(3.4,0,-5.4),(1.2,.3,1.2),RED,k=.05); P.out('matte')
crab=lambda t:crabm(t); crabwalk=lambda t:crabm(t,True); crabpinch=lambda t:crabm(t,pinch=True); pm=lambda t:crabm(t,pm=True); pmwalk=lambda t:crabm(t,True,True); pmpinch=lambda t:crabm(t,pinch=True,pm=True); pmpaper=lambda t:crabm(t,pm=True,paper=True)
def gullsit(t):
    S=G(-16,16,-10,10,-1,25,.13); f=1 if t<.75 else -1; W2=L('#f7f6f1'); Ro=rot((0,1,0),-14); S.ell((0,0,8),(8.4,4.9,5),W2,k=.3,R=Ro); plume(S,(1.4,0,7.6),(7.6,4.9,4.8),W2,4,60,Ro,2.0); S.path([(5,0,10),(6.6,0,15)],[3.3,2.6],W2,1); S.ell((7,0,16.4),(3.5,3.1,3.1),W2,k=.7)
    for q in(-1,1):
        for j,(n,x0,l,c,w) in enumerate(((4,-4.4,7.6,'#2a2d33',.8),(6,-.6,6.6,'#8f9fae',1.15),(6,2.2,4.6,'#a9b6c2',1.15))):
            for i in range(n): z=(5.6+i*(5.4/n) if j else 7.2+i*.62)+.12*x0; y=q*(4.75-.09*(i-1.4)**2); feather(S,(x0+1.4,y+q*(.55-.14*j)+q*.25*j,z+.7),(x0-l,y*.62+q*.25*j,z*.94+.15*i-.4),w*.82,L(c)*(1 if i%2 else .93),(0,q,.25),.30)
    [feather(S,(-6,w,7.6),(-13,w*1.8,6.6),.9,W2*.95,(0,0,1),.3) for w in(-1.2,0,1.2)]
    S.path(bez([(7+3*f,-.6,16.4),(7+6.4*f,-1.3,16.3),(7+7.2*f,-1.5,14.7)],8),[1.2,1.15,1.05,.95,.8,.6,.4,.16],L('#f2b02c'),.2); S.ell((7+6.0*f,-2.0,15.0),(.5,.35,.32),L('#d8301f'),k=.12); eye2(S,(7+1.6*f,-2.55,17.3),.78,(.35*f,-.93,0),W2*.92,iris='#e6b52c',shut=.10)
    for q in(-1,1):
        S.cone((q,q*1.4,4),(q+.5,q*1.4,.5),.45,.4,L('#e9973a'),.1); [S.path([(q+.5,q*1.4,.4),(q+.5+2.4*cos(b),q*1.4+1.9*sin(b),.22)],[.38,.24],L('#e9973a'),.35) for b in(-.6,0,.6)]
    S.out('fab')
# ---------------------------------------------------------------- held things: the hand is at 0,0
def fish(t):
    S=G(-9,19,-9,6,-32,8,.14); R=np.stack([unit((.05,-.10,-1)),unit((-.30,-1,.08)),unit((1,-.30,0))],1); R[:,2]=np.cross(R[:,0],R[:,1]); fishy(S,(4,-2.5,-15),R,1.22,L('#6fb2d4'),L('#2a6288')); S.out('wet')
def tiny(t): fish(t)
def boot(t):
    S=G(-10,22,-9,6,-30,8,.2); B=L('#7a4a26'); S.path([(2,-2,3),(2,-2,-10),(2,-2,-19)],[5.4,4.8,5],B,.6); S.path([(2,-2,-20),(9,-2,-21.4),(14,-2,-22)],[5,4.4,4],B,.8); S.ell((2,-2,4.4),(4.4,4.4,5),B*.2,k=.3,op='sub'); S.box((7,-2,-26),(10.6,4.8,1.2),L('#2b1f1a'),.8); S.box((-1,-2,-27.4),(3,4.2,1.4),L('#2b1f1a'),.5); [S.path([(4.6,-6.2+.3*i,-3-i*4),(7.4,-3,-4-i*4)],[.5,.5],L('#d9c08c'),.1) for i in range(4)]; S.out('wet')
def coconut(t):
    S=G(-6,21,-11,9,-8,27,.15); S.ell((6,-1,4),(8.4,8,8.2),L('#7a5128'),k=.3); S.box((6,-1,14.6),(9,9,4),None,.1,op='sub'); coir(S,2); S.cyl((6,-1,9.6),(6,-1,10.9),6.3,5.9,L('#fbf8ee'),.35); S.cyl((6,-1,10.3),(6,-1,12),4.9,4.9,None,.2,op='sub'); S.cyl((6,-1,9),(6,-1,10.5),4.9,4.9,L('#e9f3ee'),.1); S.out('matte',.3); T=G(-6,21,-11,9,8,28,.12)
    T.path([(7,-1,9.5),(10.4,-2,20.6),(14.2,-2.4,24)],[.72,.72,.72],L('#ff5fa2'),.1); T.field(lambda x,y,z:.22-np.abs(((z*1.1+x*.6)%2)-1)*.5,W,.1,'paint'); T.path([(3,-3,10),(.2,-4,20.4)],[.2,.2],L('#e8d3a0'),.05)                                               # striped straw, then a paper parasol
    c=V(.2,-4,20.2); T.field(lambda x,y,z:np.maximum(np.abs(np.hypot(x-c[0],y-c[1])*.42+(z-c[2])*1.0+.25*np.abs(sin(np.arctan2(y-c[1],x-c[0])*4)))-.18,np.hypot(x-c[0],y-c[1])-5.4),L('#ffc42a'),.05); T.field(lambda x,y,z:np.where(z>17,-sin(np.arctan2(y-c[1],x-c[0])*4)*.8,9),L('#ff7a3a'),.12,'paint'); T.ell(c,(.4,)*3,RED,k=.05); R=rot((0,1,0),30); T.cyl((11.5,-3,10.6),(12.1,-3.8,10.9),2.9,2.9,L('#ffb52e'),.15); T.cyl((11.6,-3.3,10.7),(12.3,-4.1,11),2.3,2.3,L('#ffd873'),.1); T.out('wet',.35)
def nut(t):
    S=G(-10,10,-10,10,-10,11,.13); S.ell((0,0,0),(7.6,7.4,7.8),L('#7a5128'),k=.3); coir(S,1); [S.ell((2.1*cos(a)+2.6,-6.9,2.1*sin(a)+1.4),(1.15,1.3,1.15),L('#1d1008'),k=.3,op='sub') for a in(pi/2,pi/2+2.1,pi/2+4.2)]; [S.ell((2.1*cos(a)+2.6,-6.0,2.1*sin(a)+1.4),(1.35,.7,1.35),L('#24140a'),k=.25) for a in(pi/2,pi/2+2.1,pi/2+4.2)]; tuft(S,(-.5,0,7.2),1.7,12,L('#8a5f33')); S.out('matte',.3)
def bottle(t):
    S=G(-7,11,-7,5,-6,34,.17); S.path([(2,-1,-2),(2,-1,14),(2,-1,19),(2,-1,26)],[4.6,4.6,2,1.8],L('#4fa06c'),.3); S.cone((2,-1,26),(2,-1,29.4),1.7,2,WOOD,.1); S.box((2,-5,6.5),(2.6,.7,5.4),L('#f6eed6'),.2); S.out('wet')
def leaf(t):
    S=G(-46,46,-20,16,-8,58,.36); gr=L('#3f9a3a'); S.path(bez([(0,0,-6),(1.6,0,14),(0,0,36)],12),np.linspace(1.6,1.1,12),L('#7d9438'),.2); dome=lambda x,y:36+15.5*np.sqrt(np.clip(1-(x/42)**2-((y+1)/15)**2,0,1)); a_=lambda x,y:np.arctan2((y+1)*2.7,x); rad=lambda x,y:np.sqrt((x/42)**2+((y+1)/15)**2)
    S.field(lambda x,y,z:np.maximum(np.abs(z-dome(x,y)+1.5*rad(x,y)**2*np.abs(sin(a_(x,y)*5.5))+1.4*np.exp(-(rad(x,y)/.05)**2))*.55-.42,(rad(x,y)-.97+.05*np.abs(sin(a_(x,y)*5.5)))*13),gr,.25); S.field(lambda x,y,z:np.where(z>28,np.abs(((a_(x,y)*5.5/pi+.5)%1)-.5)*rad(x,y)*7-.10,9),L('#a9d86a'),.16,'paint')
    S.field(lambda x,y,z:np.where(z>28,.55-np.abs(((rad(x,y)*9-np.abs(((a_(x,y)*5.5/pi+.5)%1)-.5)*3)%1)-.5)*2.4+.25,9),L('#2f7d30'),.4,'paint'); S.out('wet',.4)
def parcel(t):
    S=G(-15,15,-13,9,-2,26,.2); S.box((0,-2,10),(11,8.4,9),L('#c48d4c'),.6); S.box((0,-2,10),(2,8.8,9.4),L('#efdca4'),.3); S.box((-6,-10.6,13.4),(3.4,.4,2.4),W,.2); S.box((7,-10.6,5),(2,.4,2),BLK,.1); S.out('matte')
def charger(t): S=G(-10,14,-7,5,-20,22,.18); S.box((5,-1,7),(6,3.6,7),W,1.6); [S.box((5+q*2.4,-1,16),(.7,.8,3),L('#b9bec6'),.2) for q in(-1,1)]; S.path(bez([(5,-1,0),(12,-1,-12),(-6,-1,-18),(-7,-1,-8)],12),[.8]*12,W,.1); S.out('wet')
def fan(t):
    S=G(-34,34,-7,5,-6,42,.24); g=L('#58a83e'); S.cone((0,0,-6),(0,0,4),1.3,1.0,L('#8a9a3f'),.2)
    for i,a in enumerate(np.linspace(-1.22,1.22,17)): d=V(sin(a),0,cos(a)); l=33-5*abs(a)**1.5+1.2*(i%2); y=-.5*(i%2)-.3; feather(S,d*3+V(0,y,0),d*l*.72+V(0,y-.6,0),1.75,g*(.82+.11*(i%4)),(0,1,0),.32); feather(S,d*l*.35+V(0,y-.3,0),d*l+V(0,y-1.1,-.8),1.35,g*(.95+.11*(i%3)),(0,1,0),.28); S.path([d*3+V(0,y-.5,0),d*l*.9+V(0,y-1.2,0)],[.28,.10],L('#b9d86a'),.08)
    S.path([(-2.4,-1.2,3.6),(2.4,-1.4,4.4)],[.55,.55],L('#d9c08c'),.05); S.path([(-2.2,-1.4,4.8),(2.2,-1.2,3.4)],[.5,.5],L('#c9a86c'),.05); S.out('fab',.35)
# Things he reads or looks at face him, so we see their backs, turned a little to the right as he is.
def book(t):
    S=G(-16,28,-14,16,-4,26,.17); c=V(5,0,10); T_=rot((0,0,1),33)@rot((1,0,0),9); RB=L('#a32f26'); GD=L('#e8b84a')
    for q in(-1,1):
        R=T_@rot((0,0,1),q*17); P=lambda a,b,z:c+R@V(q*a,b,z); S.box(P(8.4,0,0),(8.5,.6,10.4),RB,.35,R)                                  # covers
        for i,o in enumerate((1.2,2.0,2.8)): S.box(P(8.0-.15*i,o,.35),(7.9-.3*i,.45,9.8-.1*i),L(['#efe4c8','#fbf5e4','#f1e7cd'][i]),.2,R,k=.05)     # pages, on his side
        for z,h in((8.6,.22),(-8.6,.22)): S.box(P(8.6,-.62,z),(6.9,.16,h),GD,.05,R)
        for a in(1.8,15.4): S.box(P(a,-.62,0),(.22,.16,8.6),GD,.05,R)
    R=T_; S.cyl(c+R@V(0,-.2,-10.3),c+R@V(0,-.2,10.3),1.35,1.35,RB*.9,.3); [S.cyl(c+R@V(0,-.2,z-.3),c+R@V(0,-.2,z+.3),1.52,1.52,GD,.05) for z in(-7,-3.4,3.4,7)]
    R=T_@rot((0,0,1),17); q0=lambda a,z:c+R@V(a,-.72,z); S.ell(q0(8.6,1.2),(3.0,.25,3.0),GD,k=.05,R=R); S.ell(q0(8.6,1.2),(2.2,.5,2.2),RB*.8,k=.05,R=R); S.path([q0(8.6,-.4),q0(8.3,1.2),q0(8.9,2.6)],[.3,.26,.2],GD,.05); [S.path([q0(8.9,2.5),q0(8.9+1.5*sin(a),2.5+1.1*cos(a)-.3)],[.28,.12],GD,.05) for a in(-1.7,-.8,.3,1.2,1.9)]      # a palm on the front cover
    S.out('matte',.35)
def coffee(t):
    S=G(-7,16,-11,9,-4,16,.14); S.ell((4,-1,6),(7.2,7.1,7.6),L('#7a5128'),k=.2); S.box((4,-1,15),(9,9,4.6),None,.1,op='sub'); coir(S,4,1.1,.28); S.cyl((4,-1,7.6),(4,-1,10.8),6.1,6.4,L('#f4ead2'),.3); S.cyl((4,-1,9.6),(4,-1,12),5.6,5.8,None,.15,op='sub'); S.cyl((4,-1,8.6),(4,-1,9.7),5.7,5.7,L('#4a2814'),.1); S.field(lambda x,y,z:np.where(z>9.2,np.abs(np.hypot(x-4,y+1)-4.9)-.35,9),L('#b98552'),.3,'paint'); S.out('matte',.3); steam(t,4,11)
def tea(t):
    S=G(-8,20,-10,8,-2,18,.14); S.cyl((4,-1,.4),(4,-1,14),5.9,6.8,L('#f8f5ec'),.8); S.cyl((4,-1,1.8),(4,-1,16),5.2,6.1,L('#fbf9f2'),.2,'sub'); S.cyl((4,-1,1.4),(4,-1,12.4),5.2,6.1,L('#a8622f'),.1); 
    for z,h in((9.4,1.0),(7.2,.28),(11.4,.28)): S.field(lambda x,y,zz:np.where(np.hypot(x-4,y+1)>5.6,np.abs(zz-z)-h,9),L('#2456b8'),.08,'paint')
    S.path(bez([(10.0,-1,12),(16.4,-1,12.6),(16.4,-1,4.4),(9.6,-1,3.6)],14),[1.15]*14,L('#f8f5ec'),.45); S.path([(7,-6.6,13.6),(7.2,-8.0,12.4),(7.2,-8.3,8.8)],[.10]*3,W,.03); S.box((7.2,-8.5,7.6),(1.3,.16,1.6),L('#ffd23a'),.1); S.box((7.2,-8.7,7.6),(.8,.12,.9),RED,.1); S.out('wet',.35); steam(t,4,15.5)
def scope(t): S=G(-10,34,-7,5,-6,14,.2); R=rot((0,1,0),-14); [S.cyl(R@V(a,-1,2),R@V(b,-1,2),r,r,L(c),.15) for a,b,r,c in((-7,6,2.6,'#8a5a2a'),(6,17,3.2,'#b9842f'),(17,28,4,'#8a5a2a'),(27,29.4,4.6,'#e2b33a'),(5.4,7,3.6,'#e2b33a'),(16,18,4.3,'#e2b33a'),(-9,-7,3,'#e2b33a'))]; S.out('metal')
def stick(t): S=G(-10,34,-4,4,-8,30,.2); S.path([(-6,-1,-5),(10,-1.6,8),(29,-1,25)],[1.5,1.3,.8],L('#8a5f36'),.2); S.path([(14,-1.4,11.6),(18,-1,19)],[.9,.4],L('#8a5f36'),.3); S.out('wood')
def phone(t):
    S=G(-7,13,-8,8,-3,23,.12); R=rot((0,0,1),32)@rot((1,0,0),10); c=V(2.6,-1,9.6); P=lambda a,b,z:c+R@V(a,b,z); S.box(c,(5,1,9.4),L('#23486b'),1,R); S.box(P(0,1.0,.1),(4.4,.3,8.6),L('#0c0e12'),.4,R)
    S.box(P(-2.3,-1.1,6.2),(1.9,.4,2.5),L('#16304a'),.7,R); [S.ell(P(-2.3,-1.5,z),(1.0,.45,1.0),L('#0a0c10'),k=.05,R=R) for z in(7.3,5.1)]; [S.ell(P(-2.5,-1.9,z+.2),(.3,.15,.3),L('#7fb4e8'),k=.03,R=R) for z in(7.3,5.1)]; S.ell(P(.5,-1.1,7.4),(.45,.2,.45),L('#fff3c4'),k=.03,R=R)
    S.ell(P(.2,-1.0,-1),(1.7,.22,1.7),L('#d9b04a'),k=.05,R=R); S.out('wet',.35); O=G(-7,13,-8,8,-3,23,.16); O.box(P(0,1.3,.1),(4.1,.12,8.2),L('#8fd0ff'),.3,R); O.out('glowsoft',.3)
def mirror(t):
    S=G(-11,20,-11,11,-6,33,.17); R=rot((0,0,1),40)@rot((1,0,0),7); c=V(5,-.5,18); P=lambda a,b,z:c+R@V(a,b,z); K=L('#ef8fa6'); S.cone((0,-1,-4),P(-1.2,0,-10.5),1.5,1.25,K,.3); S.ell(c,(10,1.7,12),K,k=.5,R=R)
    t_=np.linspace(0,2*pi,41); S.path([P(8.6*cos(a),-.7,10.5*sin(a)) for a in t_],[.55]*41,L('#fbd3dc'),.2); [S.ell(P(2.6*cos(a),-1.6,2.6*sin(a)),(1.5,.5,1.5),L('#fbd3dc'),k=.2,R=R) for a in np.linspace(0,2*pi,6)[:5]]; S.ell(P(0,-1.8,0),(1.3,.6,1.3),L('#e8b84a'),k=.1,R=R); S.out('wet',.35)
    M=G(-11,20,-11,11,4,32,.18); M.ell(P(0,1.35,0),(8.6,.8,10.6),L('#eaf6fb'),k=.1,R=R); M.out('metal',.3)
def shell(t): S=G(-12,12,-8,6,-3,18,.17); [S.cone((0,-1,0),(sin(a)*8,-2,cos(a)*12.4),1.3,2.2,L(['#f3b0bb','#f8cfd4'][i%2]),.4) for i,a in enumerate(np.linspace(-1.15,1.15,9))]; S.out('wet')
def broom(t):
    S=G(-7,40,-10,8,-52,9,.28); P=bez([(-3,-1,5),(6,-.4,-12),(17,-1,-32)],14); S.path(P,np.linspace(1.15,1.05,14),L('#a5793f'),.2); [S.ell(P[i],(1.45,1.3,.8),L('#8a6232'),k=.4) for i in(3,7,11)]; g=np.random.default_rng(4)
    for i in range(30): a=g.uniform(-1,1); y=g.uniform(-1,1); feather(S,(16.4+a*1.2,-1+y,-30.5),(19.4+a*7.4,-1+y*3.6,-46-g.random()*3+abs(a)*2),1.0,L(['#3f8a3a','#6fae4a','#a3a04a','#58963c'][i%4]),(0,1,0),.3)
    for z in(0,1.3,2.6): S.path([(16.8+z*.3+2.3*cos(b),-1+1.8*sin(b),-31.4-z) for b in np.linspace(0,2*pi,17)],[.42]*17,L('#e0cfa2'),.05)
    S.out('fab',.35)
def juggle(t):
    for i in range(3):
        p=t*2*pi+i*2*pi/3; c=V(sin(p)*12-5,-1,14+abs(cos(p))*26); S=G(c[0]-7,c[0]+7,-8,6,c[2]-7,c[2]+8,.14); S.ell(c,(5,4.9,5.1),L('#7a5128'),k=.1); coir(S,i*2,1.4,.26); r=p*1.5; [S.ell(c+V(1.4*cos(a+r)+1,-4.55,1.4*sin(a+r)+.9),(.8,.75,.8),L('#22130a'),k=.2) for a in(0,2.1,4.2)]; S.out('matte',.3)
def egg(t):
    S=G(-10,28,-17,15,-4,8,.2); S.cyl((7,-1,-1.4),(7,-1,.6),12.4,13.4,L('#8b5e34'),.5); S.cyl((7,-1,-.2),(7,-1,2),11.6,12.2,None,.3,op='sub'); S.field(lambda x,y,z:.35-np.abs((np.hypot(x-7,y+1)%1.9)-.95)*.8,L('#6d4522'),.2,'paint')
    w=lambda x,y:np.hypot(x-7,(y+1.4)*1.15)-(8.6+1.2*sin(np.arctan2(y+1.4,x-7)*3+.6)+.7*sin(np.arctan2(y+1.4,x-7)*5+2)); S.field(lambda x,y,z:np.maximum(w(x,y)*.7,np.abs(z-.5-.9*np.exp(-(np.hypot(x-6.4,y+1.8)/5)**2))-.75),W,.5); S.field(lambda x,y,z:np.where(z>-.2,np.abs(w(x,y)+.5)-.22+.3*nz(x,y,z,.8),9),L('#c98a3f'),.35,'paint'); S.ell((6.4,-1.8,2.3),(3.8,3.7,2.3),L('#ffab12'),k=.25); g=np.random.default_rng(2)
    [S.ell((7+a*cos(b),-1.4+a*sin(b),1.5),(.18,.18,.14),L('#2a2320'),k=.04) for a,b in zip(g.uniform(2,8,22),g.uniform(0,6.3,22))]; S.out('wet',.35)
def mallow(t):
    S=G(-7,38,-7,5,-5,26,.15); P=bez([(-3,-1,-2),(12,-.6,7.6),(27,-1.4,14)],12); S.path(P,np.linspace(1.0,.6,12),L('#7a5230'),.1); S.path([P[5],P[5]+V(1.6,-.6,3)],[.5,.3],L('#6b4426'),.2); d=unit(V(5.2,0,3)); c=V(28,-1.4,14.6); S.cyl(c-d*3.2,c+d*3.2,3.9,3.9,L('#fff6e6'),1.4); S.ell(c,(4.2,4.1,4.1),L('#fff6e6'),k=.6)
    if t<.5: S.field(lambda x,y,z:np.where(x>23,-(nz(x,y,z,.55,2)*1.6-.25+(z-15)*-.12),9),L('#d9954a'),.8,'paint')
    else: S.disp(lambda x,y,z:np.where(x>23.5,.5*nz(x,y,z,.9,1),0)); S.field(lambda x,y,z:np.where(x>23,-1.,9),L('#2b1f19'),.4,'paint'); S.field(lambda x,y,z:np.where(x>23,-(nz(x,y,z,.9,1)-.62),9),L('#8a3a1a'),.2,'paint')
    S.out('matte',.3)
def pen(t):      # a chunky injection pen, needle towards him
    S=G(-17,17,-6,6,-9,9,.12); d=unit(V(-1,-.12,-.10)); p=lambda k:V(0,-1.4,0)+d*k; S.cyl(p(-11),p(4),2.5,2.5,L('#2f6fc4'),.5); S.cyl(p(4),p(8),2.1,1.5,L('#e9eef2'),.4); S.cyl(p(-13.2),p(-11),1.7,1.7,L('#f0a030'),.3); S.cyl(p(-4),p(2),2.62,2.62,L('#f4f6f8'),.1); S.cyl(p(-1.6),p(-.6),2.72,2.72,RED,.05); S.path([p(8),p(13.5)],[.30,.14],L('#c9d2da'),.05); S.out('toy')
def coolbox(t):
    S=G(-15,15,-12,12,-3,24); R=rot((0,1,0),6)@rot((0,0,1),18); at=lambda x,y,z:V(0,0,7)+R@V(x,y,z); S.box(at(0,0,-1),(10.5,7.6,7.4),L('#2f7fc8'),1.2,R); S.box(at(0,0,8),(11,8.1,2.2),W,1.,R)
    S.box(at(0,-7.8,-1),(4.6,.35,4.6),W,.6,R); S.box(at(0,-8.2,-1),(3.2,.3,1.0),L('#1f9d57'),.1,R); S.box(at(0,-8.2,-1),(1.0,.3,3.2),L('#1f9d57'),.1,R); S.path([at(-9,0,9),at(-8,-3,13.5),at(8,-3,13.5),at(9,0,9)],[.7]*4,L('#dfe6ea'),.2); S.out('toy'); foam(0,12,5)
def letter(t): S=G(-5,23,-6,4,-3,19,.15); S.box((9,-1.4,8),(11,.5,7.4),L('#f8f2e0'),.3); [S.path([(9,-2,7),(9+q*10.6,-2,15)],[.35,.35],L('#b9b09a'),.1) for q in(-1,1)]; S.ell((9,-2.2,6.8),(2.4,.7,2.4),RED,k=.1); S.out('matte')
def paper(t):
    S=G(-6,22,-9,12,-6,30,.15); R=rot((0,0,1),30)@rot((0,1,0),8); c=V(7,-.6,11.5); I=R.T; C=L('#efe6cf')
    def f(x,y,z):
        X,Y,Z=x-c[0],y-c[1],z-c[2]; a,b,d=[I[i][0]*X+I[i][1]*Y+I[i][2]*Z for i in range(3)]; bend=.012*a*a+.010*np.clip(d,0,99)**2-.25*np.exp(-(d/.9)**2); return np.maximum(np.maximum(np.abs(a)-8.4,np.abs(d)-11.6),np.abs(b-bend)-.26)*.8,a,d       # a sheet with a crease across the middle and curling edges
    S.field(lambda x,y,z:f(x,y,z)[0],C,.05); S.field(lambda x,y,z:np.abs(f(x,y,z)[2])-.16,C*.72,.15,'paint')
    for w,z in((6.2,8.6),(6.2,6.6),(5.0,4.6),(6.2,-3.2),(6.2,-5.2),(4.2,-7.2)):                                                                          # print just showing through from his side
        S.field(lambda x,y,z_,w=w,z=z:np.maximum(np.abs(f(x,y,z_)[2]-z)-.28,np.abs(f(x,y,z_)[1])-w),C*.86,.25,'paint')
    S.out('matte',.3)
def kevin(t):
    S=G(-6,18,-11,9,-5,23,.14); S.ell((6,-1,7),(8.4,8.2,8.6),L('#7a5128'),k=.3); coir(S,3); tuft(S,(5.4,-1,14.8),2.3,22,L('#5b3a1c'),4)
    for q in(-1,1): eye2(S,(5.4+q*2.35,-8.3,9.6),2.0,(.12*-q+.2,-1,.02),L('#8a5f33'),iris='#3b6fb0',shut=-.02); S.path([(5.4+q*1.0,-9.4,13.4),(5.4+q*2.5,-9.3,13.8),(5.4+q*4.0,-8.7,12.9)],[.34,.40,.24],L('#3a210f'),.12)
    S.path(bez([(1.9,-8.4,5.3),(5.6,-10.2,2.0),(9.6,-8.3,5.4)],9),[.35,.6,.8,.9,.95,.9,.8,.6,.35],L('#3a0f0c'),.1); S.path(bez([(2.7,-8.8,5.0),(5.6,-10.1,3.3),(8.9,-8.7,5.0)],7),[.3,.42,.46,.48,.46,.42,.3],W,.06); S.ell((6.4,-9.4,6.9),(.9,.7,.7),L('#9a6a38'),k=.35); [S.ell((5.4+q*4.3,-7.5,6.4),(1.1,.6,.8),L('#d8744a'),k=.5) for q in(-1,1)]; S.out('matte',.3)
def radio(t):
    S=G(-7,23,-11,9,-4,36,.17); S.ell((5,-1,7),(8.6,8,8.6),L('#7a5128'),k=.3); coir(S,5); M=L('#c9cfd4'); S.box((2.6,-8.4,7.6),(4.4,1.0,3.9),L('#d9a24a'),.9); [S.box((2.6,-9.5,10.2-1.3*i),(3.5,.3,.34),L('#1d1510'),.2) for i in range(5)]; S.cyl((9.6,-6.5,10),(9.9,-8.9,10.3),1.7,1.6,L('#e2b33a'),.2); S.path([(9.9,-9.1,10.4),(10.7,-9.0,11.3)],[.25,.2],L('#3a210f'),.05); S.cyl((9.6,-6.3,5),(9.9,-8.5,5),1.2,1.1,RED,.2)
    for a,b,r in(((8,-1,14),(11.6,-1,21.4),.55),((11.6,-1,21.4),(14.8,-1,28),.4),((14.8,-1,28),(17.4,-1,33.4),.26)): S.cone(a,b,r,r,M,.05)
    S.ell((17.5,-1,33.8),(.85,)*3,RED,k=.08); S.path(bez([(-2.6,-6,3),(-5.6,-7,8),(-3.6,-5,13),(2,-3,15)],14),[.24]*14,L('#c2542e'),.05); S.path(bez([(-2.2,-6.4,2.6),(-6.4,-7,6),(-4.6,-5,14),(1.4,-3,15.4)],14),[.22]*14,L('#2a6bd0'),.05); S.out('matte',.3)
def sandwich(t):
    S=G(-8,25,-9,7,-4,23,.14); tri=lambda x,z:np.maximum(-(z+1),np.maximum((x-8)*.86+(z-7)*.5-6.6,-(x-8)*.86+(z-7)*.5-6.6)); rp=lambda x,z:.45*sin(x*1.6)+.35*sin(z*2.1+x)
    for c,h,cl,o,w in((-4.6,1.25,'#f7e8c6',.0,0),(-2.9,.26,'#5fb048',1.1,1),(-2.2,.42,'#e2452f',.15,0),(-1.2,.40,'#f29aa2',.55,1),(-.3,.34,'#ffd05a',.7,0),(.4,.24,'#6fbf50',1.0,1),(2.0,1.25,'#f7e8c6',.0,0)): S.field(lambda x,y,z:np.maximum(tri(x,z)-o-(rp(x,z)*.6 if w else 0),np.abs(y-c-(rp(z,x)*.5 if w else 0))-h)*.9,L(cl),.10)
    S.field(lambda x,y,z:np.where((np.abs(y+4.6)<1.6)|(np.abs(y-2)<1.6),-(tri(x,z)+.75),9),L('#b5752f'),.3,'paint'); S.disp(lambda x,y,z:np.where(np.abs(y+4.6)<1.7,.16*np.clip(nz(x,y,z,1.5,2),0,1),0)); S.field(lambda x,y,z:np.where(np.abs(y+4.6)<1.7,(-nz(x,y,z,1.5,2)+.55)*.6,9),L('#e2cc9c'),.15,'paint'); S.cone((8,-1.4,12),(8,-1.4,20.6),.22,.22,L('#d9b777'),.05); S.ell((8,-1.4,19.2),(1.15,1.15,1.4),L('#7a9a3a'),k=.1); S.ell((8,-2.4,19.2),(.4,.4,.45),RED,k=.05); S.out('matte',.3)
def stone(t): S=G(-7,7,-6,6,-4,5,.12); S.ell((0,0,0),(5,4,2.6),L('#8a8f96'),k=.2); S.out('matte')
def vr(t): S=G(-10,18,-10,8,-8,10,.2); S.box((5,-1,0),(7,6.6,4.6),BLK*1.4,2); S.box((10.6,-1,0),(1.8,5.6,3.4),L('#5fb8ff'),.8); S.out('wet')
def dish(t):
    """A satellite dish built from what the tide brings in: a salvaged reflector on driftwood legs, with half a coconut for a receiver."""
    from mathutils import Matrix
    ax=V(.42,-.60,.68); ax/=np.linalg.norm(ax); c0=V(-3.5,1.5,25); q=Vector((0,0,1)).rotation_difference(Vector(ax)); R=np.array(q.to_matrix()); W3=lambda p:c0+R@V(*p)
    PR=[(0,.05)]+[(6.6*(r/19.)**2,r) for r in np.linspace(1.5,19,14)]
    def col(z,a):
        r=19*np.sqrt(np.clip(z,0,9)/6.6); c=np.broadcast_to(L('#e4e6e2'),z.shape+(3,)).copy(); g=np.minimum((a*12/(2*pi))%1,1-(a*12/(2*pi))%1)*2*pi/12*np.maximum(r,.5); rust=np.clip(sin(a*7+1)*sin(a*3+r*.5)+.12*r-1.75,0,1)[...,None]
        c=np.where((g<.16)[...,None]|(np.abs(r-7)<.14)[...,None]|(np.abs(r-13)<.14)[...,None],c*.62,c); c=c*(1-rust*.75)+L('#9a5426')*rust*.75                                                 # panel joints and a little rust
        for a0,r0,cc in((2.2,12.5,'#c9502f'),(4.6,10,'#3f7fae')):                                                                                                                       # riveted patches
            d=np.maximum(np.abs((a-a0)*r0)-3.0,np.abs(r-r0)-2.4); c=np.where((d<0)[...,None],L(cc),c); c=np.where((np.abs(d)<.16)[...,None],L(cc)*.55,c)
        return c
    o=lathe('bowl',PR,150,360,col,mat='toy'); so=o.modifiers.new('s','SOLIDIFY'); so.thickness=.03; so.offset=1; o.matrix_world=Matrix.Translation(Vector(c0)*U)@q.to_matrix().to_4x4()
    S=G(-32,32,-26,22,-1,52,.24); t_=np.linspace(0,2*pi,61); S.path([W3((19.2*cos(a),19.2*sin(a),6.75)) for a in t_],[.75]*61,L('#aab0b4'),.1)                                          # rim
    F=W3((0,0,20)); [S.path([W3((17.6*cos(a),17.6*sin(a),6.2)),F],[.42,.36],L('#8d949a'),.1) for a in(.4,2.5,4.6)]
    hub=W3((0,0,-2.6)); S.cyl(W3((0,0,-.4)),hub,3.6,2.6,L('#5f676e'),.3); [S.ell(W3((2.9*cos(a),2.9*sin(a),-1.3)),(.55,.55,.55),L('#c3c8cc'),k=.05) for a in np.linspace(0,2*pi,7)[:6]]; S.out('metal',.4)
    T=G(-26,24,-20,24,-1,30,.2); wd=L('#9a7a55'); top=hub+V(0,0,-.5); feet=[(-15,-6,0),(8.5,-8,0),(-3,15,0)]
    for i,f in enumerate(feet): f=V(*f); m=(top+f)/2+V(.8*(-1)**i,.5,0); e=top+(top-f)*.13; T.path(bez([f,m,top,e],10),list(np.linspace(1.75,1.15,10)),wd*(1-.1*i),.15); T.cone(m,m+V(2.0*(-1)**i,-1.2,2.2),.7,.3,wd*.85,.2)
    T.path([(V(*feet[0])*.6+top*.4),(V(*feet[1])*.6+top*.4)],[.8,.7],wd*.8,.15); T.out('wood',.4)
    K=G(-28,26,-22,20,-1,46,.17); [K.path([top+V(2.0*cos(a),1.8*sin(a),-1.8+.10*a) for a in np.linspace(0,8*pi,90)],[.42]*90,L('#e0cfa2'),.06)]                                                      # rope lashing
    cable=bez([F+V(-.4,0,0),F*.6+c0*.4+V(1,-3,-5),V(6,-11,13),V(9,-11.5,2),V(15,-11,.7),V(17,-10.6,3)],26); K.path(cable,[.36]*26,L('#23272c'),.05); K.out('matte',.35)
    N_=G(-6,34,-26,8,-1,48,.17); N_.ell(F,(3.5,3.5,3.5),L('#6d4522'),k=.1);
    N_.ell(F-ax*2.6,(2.6,2.6,2.6),L('#f3ecd8'),k=.1); N_.ell(F-ax*3.6,(1.0,1.0,1.0),L('#c9372c'),k=.1)                                                                                     # half a coconut, white side to the dish
    N_.box((18,-10,3.0),(4.6,3.2,3.2),L('#39424c'),.7); N_.box((18,-13.3,3.4),(3.4,.3,1.9),L('#12161b'),.2); [N_.cyl((18+q*2.6,-10,6),(18+q*2.6,-10,7.3),.7,.6,L('#d23a2e' if q<0 else '#22262b'),.05) for q in(-1,1)]; N_.out('toy',.35)
    B=G(12,24,-16,-10,0,8,.12); [B.ell((15.8+i*1.5,-13.7,3.9),(.42,.3,.42),L('#53ff8a'),k=.02) for i in range(3+int(t*4)%2)]; B.box((18,-13.6,2.5),(2.4,.2,.28),L('#ffd23a'),.05); B.out('glow',.3)
    Q=G(-32,30,-26,20,2,50,.2)                                                                                                                                                                 # seaweed caught on the rim
    for i,a in enumerate((3.50,3.60,3.72,3.90,5.42,5.52,5.66)):
        p=W3((19.4*cos(a),19.4*sin(a),7)); ln=7+4*((i*7)%3)/2; w=[p+V(0,.6,1.1)]+[p+V(.55*sin(j*1.5+i*2),-1.1,.4-ln*j/11) for j in range(12)]; Q.path(w,[.35]+[.42+.16*(j%2) for j in range(11)]+[.14],L(['#4f7a35','#39602c','#6f8a3a'][i%3]),.12)
    Q.out('wet',.4)
SEA=set('swimmer liner cargo sailboat rowboat jetski yacht pirate kayak surfer bigyacht warship hms narcosub taxboat protestboat raft tinyboat dinghy trawler trawlerisle bus whale shark tentacle turtle duck flamingo serpent nessie mermaid lifering crate iceberg wreck spout bigwave'.split())
FR=dict(swimmer=(8,7),drone=(4,14),dish=(4,2),hotair=(4,7),hotair2=(8,4),airship=(4,20),rowboat=(8,3),jetski=(4,10),kayak=(8,5),whale=(10,2),tentacle=(8,4),turtle=(8,4),serpent=(8,3),nessie=(8,2),parrot=(6,14),gull=(6,7),pelican=(6,5),butterfly=(5,12),mermaid=(8,2.5),dinghy=(6,3),beachball=(6,6),ufo=(4,8),mothership=(4,5),plane=(4,16),heli=(4,18),satellite=(2,2),jet=(4,12),airliner=(4,8),booster=(2,12),leader=(6,6),missile=(2,12),meteor=(4,10),fallsat=(12,8),sleigh=(8,8),spout=(8,9),gusher=(6,8),boom=(8,4,'progress'),telly=(8,1),hms=(4,1.5),flag=(10,9),flagtorn=(10,9),crab=(18,9),crabwalk=(18,42),crabpinch=(18,36),pm=(18,9),pmwalk=(18,42),pmpinch=(18,36),pmpaper=(18,9),gullsit=(4,.4),lettuce=(3,0),coffee=(6,6),tea=(6,6),juggle=(12,7.6),mallow=(2,0))
FR.update({n:(8,6) for n in 'sailboat pirate yacht bigyacht warship taxboat protestboat raft trawler trawlerisle narcosub surfer'.split()},gull=(12,14),parrot=(10,20),pelican=(10,8),shark=(8,8),bigshark=(8,6),dolphin=(8,12),seal=(8,5),leap=(6,12),castaway=(8,8),duck=(8,4),flamingo=(8,4),tinyboat=(8,5),bigwave=(10,9),bus=(8,5),balloon=(8,4),crate=(8,4),coolbox=(8,4),lifering=(8,4),wreck=(8,4),iceberg=(8,3))
ROCK=dict(bus=1.1,crate=3.,coolbox=3.,lifering=4.,wreck=.8,iceberg=1.)       # degrees a floating thing tips on the swell
STILL={'swimmer','rowboat','jetski','kayak','hms','dinghy'}      # these already move their own people
SWIM=dict(shark=(.16,-1,20),bigshark=(.20,-10,62),dolphin=(.20,2,24),leap=(.35,0,12))      # sideways (or for the dolphin and the small fish, up and down) sweep of the tail: how much, from where, how long
def swim(n,t):
    """Bend a finished model for this moment of its loop: tails sweep, seals and rubber ducks rock."""
    a=t*2*pi
    if n in SWIM:
        k,x0,ln=SWIM[n]; ax=2 if n in('dolphin','leap') else 1
        for o in bpy.data.objects:
            if o.type!='MESH' or o.name.startswith('foam'): continue
            c=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',c); c=c.reshape(-1,3); u=np.clip((x0*U-c[:,0])/(ln*U),0,1.5); c[:,ax]+=k*ln*U*u**1.6*sin(a-u*1.3); c[:,ax]+=.03*ln*U*np.clip((c[:,0]/U-x0)/ln,0,1.5)*sin(a+2.); o.data.vertices.foreach_set('co',c.ravel()); o.data.update()
    elif n in ROCK:
        R=rot((0,1,0),ROCK[n]*sin(a))
        for o in bpy.data.objects:
            if o.type!='MESH' or o.name.startswith('foam'): continue
            c=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',c); c=c.reshape(-1,3)@np.asarray(R).T; c[:,2]+=.5*U*sin(a-1.); o.data.vertices.foreach_set('co',c.ravel()); o.data.update()
    elif n=='balloon':
        for o in bpy.data.objects:
            if o.type!='MESH': continue
            c=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',c); c=c.reshape(-1,3); z=c[:,2]; k=np.clip((z.max()-z)/(z.max()-z.min()+1e-6),0,1); c[:,0]+=1.8*U*k**1.5*sin(a-k*4); o.data.vertices.foreach_set('co',c.ravel()); o.data.update()
    elif n in('seal','duck','flamingo','tinyboat'):
        g=dict(seal=3.5,duck=5,flamingo=5,tinyboat=6)[n]*pi/180; R=rot((0,1,0),np.degrees(g*sin(a)))
        for o in bpy.data.objects:
            if o.type!='MESH' or o.name.startswith('foam'): continue
            c=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',c); c=c.reshape(-1,3)
            if n=='seal': k=np.clip(c[:,2]/U/20,0,1.2)**1.5; c[:,0]+=k*1.6*U*sin(a); c[:,2]+=k*.5*U*cos(a)      # sways his neck and head
            else: c=c@np.asarray(R).T
            o.data.vertices.foreach_set('co',c.ravel()); o.data.update()
KX=dict(hms=1.5,dinghy=2.1,castaway=2.)   # drawn very large in some scenes, so rendered with more pixels
SETS=dict(visitors='swimmer liner cargo drone kiteart sailboat rowboat jetski yacht pirate kayak surfer bigyacht warship hms narcosub taxboat protestboat raft tinyboat dinghy trawler trawlerisle bus castaway whale dolphin shark bigshark tentacle turtle duck flamingo seal serpent nessie parrot gull pelican butterfly leap mermaid lifering crate coolbox chest iceberg beachball balloon hotair hotair2 airship paperplane ufo mothership plane heli satellite jet airliner wreck booster leader missile rock fallsat sleigh spout bigwave gusher mound telly ballot castle flagpole flag flagtorn barpost bararm tin lettuce crab crabwalk crabpinch pm pmwalk pmpinch pmpaper gullsit dish'.split(),
 items='fish tiny boot coconut nut bottle leaf parcel charger fan book coffee tea scope stick phone mirror shell broom juggle egg mallow letter pen paper kevin radio sandwich stone vr'.split())
if __name__=='__main__':
    OUT,SET=sys.argv[1:3]; PART,PARTS=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,1); D=os.path.join(OUT,SET); os.makedirs(D,exist_ok=True); Q=float(os.environ.get('Q','1')); K=5.*Q; clear(); coll=bpy.context.collection
    s=setup(100,100,int(28*float(os.environ.get('SPPX','1')))); s.render.film_transparent=True; s.render.image_settings.color_mode='RGBA'; s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=.02
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; cam=bpy.data.objects.new('cam',c); s.camera=cam; P_=np.radians(7)
    w=bpy.data.worlds.new('w'); s.world=w; t_=w.node_tree or (setattr(w,'use_nodes',True) or w.node_tree); bg=t_.nodes['Background']; tc=t_.nodes.new('ShaderNodeTexCoord'); se=t_.nodes.new('ShaderNodeSeparateXYZ'); rp=t_.nodes.new('ShaderNodeValToRGB'); t_.links.new(tc.outputs['Generated'],se.inputs[0]); t_.links.new(se.outputs[2],rp.inputs[0]); t_.links.new(rp.outputs[0],bg.inputs[0])
    e=rp.color_ramp.elements; e[0].position=0; e[0].color=(*lin('#c9e6ea'),1); e[1].position=.75; e[1].color=(*lin('#1a5fb8'),1); x=e.new(.16); x.color=(*lin('#5bbcf0'),1)
    import relight; RIG=relight.Rig(s,coll,3.4); LITS=[x for x in os.environ.get('LIGHTS','').split(',') if x]
    MAT=mats(); meta={}; only=os.environ.get('ONLY'); names=[n for n in SETS[SET] if not only or n in only.split(',')]; jobs=[(n,i) for n in names for i in range(1 if os.environ.get('FIRST') else FR.get(n,(1,))[0])]
    for j,(n,i) in enumerate(jobs):
        if j%PARTS!=PART: continue
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        for m_ in list(bpy.data.meshes): bpy.data.meshes.remove(m_)

        RIG.lamps(coll); cam=bpy.data.objects.new('cam',c); coll.objects.link(cam); s.camera=cam; day=sun((47,0,-26),4.3,(1,.88,.70),1.5); fl=bpy.data.lights.new('fill','AREA'); fl.energy=210; fl.size=6; fl.color=(1,.93,.86); fo=bpy.data.objects.new('fill',fl); coll.objects.link(fo); fo.location=(3,-12,5); fo.rotation_euler=(Vector((0,0,1))-fo.location).to_track_quat('-Z','Y').to_euler()
        K=5.*Q*KX.get(n,1); f=FR.get(n,(1,))[0]; globals()['TT']=i/f if f>1 and n not in STILL else None; r=globals()[n](i/f) or {}; swim(n,i/f); bpy.context.view_layer.update(); up=np.array([0,sin(P_),cos(P_)]); v=np.concatenate([np.array([o.matrix_world@q.co for q in list(o.data.vertices)[::3]]) for o in bpy.data.objects if o.type=='MESH']); X=v[:,0]/U; Z=v@up/U
        x0,x1,z0,z1=X.min()-3,X.max()+3,Z.min()-3,Z.max()+3
        if n in SEA: z0=max(z0,-9)
        rx,ry=int((x1-x0)*K)+1,int((z1-z0)*K)+1; s.render.resolution_x,s.render.resolution_y=rx,ry; c.ortho_scale=max(rx,ry)/K*U; mx,mz=x0+rx/K/2,z1-ry/K/2; cam.rotation_euler=(pi/2-P_,0,0); cam.location=Vector((mx*U,0,0))+Vector(up)*mz*U+Vector((0,-cos(P_),sin(P_)))*20
        if n in SEA: h=mkmesh('hold',[(-60,-60,0),(60,-60,0),(60,60,0),(-60,60,0)],[(0,1,2,3)],MAT['matte']); h.is_holdout=True; h.visible_shadow=False; h.visible_diffuse=False; h.visible_glossy=False
        for k in LITS:
            if k[0]=='f' and n in SEA: continue      # out at sea the fire is too far away
            if k=='nm': s.render.filepath=os.path.join(D,'%s_%d.nm.png'%(n,i)); RIG.normals(lambda:bpy.ops.render.render(write_still=True)); continue
            RIG.on(k,(day,fo),1.0,.35); s.render.filepath=os.path.join(D,'%s_%d.%s.png'%(n,i,k)); bpy.ops.render.render(write_still=True); RIG.off()
        if not os.environ.get('FULL'): s.render.filepath=os.path.join(D,'%s_%d.png'%(n,i)); bpy.ops.render.render(write_still=True)
        meta['%s_%d'%(n,i)]=dict(anchor=[round(float(-x0*K),1),round(float(z1*K),1)],k=K,frames=f,fps=FR.get(n,(1,0))[1] if f>1 else 0,mode=FR[n][2] if n in FR and len(FR[n])>2 else None,**r); json.dump(meta,open(os.path.join(D,'meta%d.json'%PART),'w')); print('shot',n,i,flush=True)
