"""The island, sea, palm and scenery as the game sees it. 68 game units = 1 metre; the line everyone walks on is y=Y0,
where the sand height is exactly the game's own gy(x). TOD=day|dusk|night picks the light."""
import sys,time; import os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import bpy,numpy as np
from sdf import *
from shot import setup,clear,cam,sun
Y0=-.4; GU=68.; TOD=os.environ.get('TOD','day')
rng=np.random.default_rng(3); T0=time.time()
W,Hh,SPP=1920,1080,64
clear(); coll=bpy.context.collection; FONT=bpy.data.fonts.load(os.path.join(HERE,'font/pm.ttf'))
def vn(x,y,s,seed=0):
    r=np.random.default_rng(seed); o=0
    for i in range(7):
        a=r.uniform(0,6.28); f=s*r.uniform(.6,1.7); o=o+np.sin((np.cos(a)*x+np.sin(a)*y)*f+r.uniform(0,6.28))
    return o/7
def ground(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float); d=y-Y0; a=np.arctan2(d,x); off=np.clip(np.abs(d)/.9,0,1)
    r=np.sqrt((x/3.853)**2+(d/np.where(d<0,2.45,2.0))**2)/(1+off*(.05*np.sin(3*a+1)+.035*np.sin(5*a+.5)+.02*np.sin(9*a)))
    h=np.where(r<1,.6765*np.cos(np.minimum(r,1)*np.pi/2),-1.063*(r-1)-.25*np.maximum(r-1,0)**2); h=h+off*(.10*np.exp(-(((x+1.6)/1.1)**2+((d-1.0)/.7)**2))+np.where(r<1.1,.035*vn(x,y,2.2,1)*np.clip(1.1-r,0,.5)*2,0))
    h=h+np.where((d>0)&(r<1.2),.15*np.exp(-((d-.75)/.45)**2)*np.clip(1.15-r,0,.3)/.3,0)
    q=((x-5.55)/.95)**2+((y-2.6)/.7)**2; h=np.maximum(h,.17*(1-q)*np.where(q<1,1,2.2))      # sandbank off to the right
    return np.maximum(h,-2.6)
BX,BY=4.6,-.5
def G(x,y): return float(ground(x,y))
# ---------- waves washing up the beach: two an 8-second loop, a big one and a small one, arriving a little earlier or later along the shore
def swash(tt,x):
    x=np.asarray(x,float); f=.16*np.sin(x*.9+1.)+.09*np.sin(x*2.3+.4)+.03*np.sin(x*6.1); v=2*tt+f; u=v%1; A=.098+.030*np.cos(np.pi*np.floor(v))+.012*np.sin(x*3.7+2)
    p=np.where(u<.35,np.sin(np.pi/2*np.minimum(u,.35)/.35),np.cos(np.pi/2*(np.maximum(u,.35)-.35)/.65)**1.3); return -.030+A*p,u,A
def wetline(tt,x):      # how far up the sand is still wet, and how fresh the last high-water mark is
    L=np.stack([swash(tt-q/64.,x)[0]-.020*q/32. for q in range(33)]); return L.max(0),1-L.argmax(0)/32.
# ---------- sand
n=700; xs=np.linspace(-7,7,n); ys=np.linspace(-5.5,4.5,500); X,Y=np.meshgrid(xs,ys,indexing='ij'); Z=ground(X,Y)
dry=np.clip(Z/.25,0,1); Z=Z+dry*(.010*vn(X,Y,9,5)+.006*np.sin(X*3+Y*26+2.5*vn(X,Y,3,8)))
steps=bez([(-2.2,-1.15,0),(-1.0,-1.75,0),(.7,-1.55,0),(2.3,-1.05,0)],20)     # footprints
for i,p in enumerate(steps[:-1]):
    d=steps[i+1]-p; d/=np.linalg.norm(d); s=V(-d[1],d[0],0)*(.085 if i%2 else -.085); c=p+s; u=(X-c[0])*d[0]+(Y-c[1])*d[1]; v=-(X-c[0])*d[1]+(Y-c[1])*d[0]
    q=np.sqrt((u/.125)**2+(v/.062)**2); Z=Z-.050*np.exp(-q**4)+.018*np.exp(-((q-1.35)/.3)**2)
def grid(n0,n1): 
    i=np.arange(n0*n1).reshape(n0,n1); return np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4)
s=N('sand'); pos=s.n('NewGeometry').outputs['Position']; z=s.n('SeparateXYZ',{0:pos}).outputs[2]
c=s.mix(s.noise(1.6,5,pos),tuple(lin('#e6bd79')),tuple(lin('#f3d59a'))); c=s.mix(s.ramp(s.noise(170,2,pos),.60,.72,0,.45),c,tuple(lin('#a87842')))
wl=s.math('SUBTRACT',s.math('ADD',z,s.math('MULTIPLY_ADD',s.noise(7,3,pos),-.020,.010)),s.attr('wetl').outputs['Fac']); wet=s.ramp(wl,-.004,.012,1,0); damp=s.ramp(wl,.0,.06,.45,0)
c=s.mix(s.math('MAXIMUM',s.math('MULTIPLY',wet,.80),damp),c,tuple(lin('#a5763f')))
mark=s.math('MULTIPLY',s.math('MULTIPLY',s.ramp(s.math('ABSOLUTE',s.math('ADD',wl,.004)),.0015,.0045,1,0),s.math('MULTIPLY',s.ramp(s.noise(5,4,pos,.7),.44,.70),.5)),s.attr('fresh').outputs['Fac']); c=s.mix(mark,c,(.92,.95,.93))
cof=s.n('CombineXYZ'); cof.name='sunoff'; cpos=s.n('VectorMath',{0:pos,1:cof.outputs[0]},operation='ADD').outputs[0]; vo=s.n('TexVoronoi',{'Scale':2.9,'Vector':s.n('VectorMath',{0:pos,1:s.n('TexNoise',{'Scale':1.5,'Vector':cpos}).outputs[1]},operation='ADD').outputs[0]},feature='DISTANCE_TO_EDGE'); ca=s.math('MULTIPLY',s.math('POWER',s.ramp(vo.outputs[0],0,.17,1,0),1.7),s.math('MULTIPLY',s.ramp(z,-.12,-.40,0,.62),s.ramp(z,-1.5,-.7,0,1))); c=s.mix(ca,c,(1.5,1.42,1.2))      # sunlight dancing on the bottom
s.p(Base_Color=c,Roughness=s.mix(wet,(.95,)*3,(.16,)*3)); s.bump(s.math('ADD',s.noise(90,3,pos),s.math('MULTIPLY',s.noise(260,2,pos),.6)),.28,.012)
SANDMAT=s.m; SAND=mkmesh('sand',np.stack([X,Y,Z],-1).reshape(-1,3),grid(n,500),s.m,attrs={'wetl':wetline(0.,X)[0],'fresh':wetline(0.,X)[1]}); X_SAND=X
# ---------- sea
def sp(lo,mid0,mid1,hi,n,m): return np.r_[mid0-np.geomspace(.04,mid0-lo,m)[::-1],np.linspace(mid0,mid1,n),mid1+np.geomspace(.04,hi-mid1,m)]
xs=sp(-600,-8,8,600,460,110); ys=sp(-8.5,-5.5,4,900,380,130); X,Y=np.meshgrid(xs,ys,indexing='ij'); gz=ground(X,Y); dep=-gz
far=np.hypot(X,Y); amp=np.clip(dep/1.2,.12,1)
def waves(tt):
    w=np.zeros_like(X)+0.; r2=np.random.default_rng(11)
    for i in range(16):
        L=np.geomspace(.45,5,16)[i]; a=-1.35+r2.normal(0,.55); k=6.283/L; ph=(np.cos(a)*X+np.sin(a)*Y)*k+r2.uniform(0,6.28)+.6*vn(X,Y,.6,i)-6.2832*tt*(3 if i<4 else 2 if i<10 else 1);  fade=np.clip(L*70/np.maximum(far,1)-1,0,1)
        w+=.0125*L**.75*((.5+.5*np.sin(ph))**1.8-.4)*fade
    w*=amp; d0=-gz; lev,u,A=swash(tt,X); near=np.exp(-np.maximum(d0,0)*2.2); w=w*(1-.8*near)+lev*near
    q=(u-.30)%1; dc=1.15*(1-q)**1.15; H=.62*A*np.sin(np.pi*np.clip(q,0,1))**.7*np.clip(dc/.10,0,1); o=d0-dc      # the breaker: rolls in from deeper water and spends itself as the wash runs up
    H=H*(.65+.35*np.sin(X*1.7+1.3+3*vn(X,Y,.8,40)))*np.where(d0>-.2,1,0); R=np.where(o<0,np.exp(-(o/.055)**2),np.exp(-(o/.17)**2)); w=w+H*R
    ATT['crest']=(np.where(o<0,np.exp(-(o/.05)**2),np.exp(-(o/.10)**2))*np.clip((.85-dc)/.4,0,1)*np.clip(H/.03,0,1)*np.clip(.75+.9*vn(X,Y,1.6,41),.15,1)); ATT['trail']=np.where(o>0,np.exp(-o/.22),0)*np.clip((.75-dc)/.4,0,1)
    ATT['adv']=np.where(u<.40,1.,np.clip(1-(u-.40)/.35,.25,1)); ATT['cap']=np.clip((w-.055)/.05,0,1)*np.clip((d0-1.2)/.6,0,1)
    return w,w-gz
ATT={}
w,dep=waves(0.)
s=N('sea'); g0=s.n('NewGeometry').outputs['Position']; off=s.n('CombineXYZ'); off.name='seaoff'; pos=s.n('VectorMath',{0:g0,1:off.outputs[0]},operation='ADD').outputs[0]; d=s.attr('dep').outputs['Fac']; t=s.t
c=s.mix(s.ramp(d,.0,1.0),tuple(lin('#5fe0cf')),tuple(lin('#10a5b4'))); c=s.mix(s.ramp(d,.7,2.5),c,tuple(lin('#07628f'))); dist=s.ramp(s.n('CameraData').outputs[1],25,300,0,1); c=s.mix(dist,c,tuple(lin('#0b4f86')))
al=s.ramp(d,0,1.7,.10,1); s.p(Base_Color=c,Roughness=.5); s.set(s.b.inputs['Specular IOR Level'],0.)
bn=s.n('Bump',{'Height':s.math('ADD',s.noise(3.2,4,pos,.6),s.math('MULTIPLY',s.noise(11,3,pos),.35)),'Strength':.32,'Distance':.06}).outputs[0]
tr=s.n('BsdfTransparent',{0:tuple(lin('#c2fff2'))}); b1=s.n('MixShader',{0:al,1:tr.outputs[0],2:s.b.outputs[0]})
gl=s.n('BsdfGlossy',{'Roughness':.09,'Normal':bn}); fr=s.n('Fresnel',{'IOR':1.33,'Normal':bn}).outputs[0]; b2=s.n('MixShader',{0:s.math('MULTIPLY',s.math('MINIMUM',s.math('MULTIPLY',fr,.8),.55),s.ramp(s.n('CameraData').outputs[1],18,160,1,.50)),1:b1.outputs[0],2:gl.outputs[0]})
nz=s.noise(1.3,3,pos); br=s.noise(9,4,pos,.65); vf=s.n('TexVoronoi',{'Scale':7.,'Vector':s.n('VectorMath',{0:pos,1:s.n('TexNoise',{'Scale':5.,'Vector':pos}).outputs[1]},operation='ADD').outputs[0]},feature='DISTANCE_TO_EDGE').outputs[0]
dd=s.math('ADD',d,s.math('MULTIPLY_ADD',nz,-.17,.085)); at=lambda k:s.attr(k).outputs['Fac']; f1=s.math('MULTIPLY',s.math('MULTIPLY',s.ramp(dd,.012,.070,1,0),s.ramp(br,.36,.54,.25,1)),at('adv')); lace=s.ramp(vf,.02,.085,1,0)
f2=s.math('MULTIPLY',s.math('MULTIPLY',s.ramp(dd,.10,.15),s.ramp(dd,.20,.42,1,0)),s.math('MULTIPLY',lace,.8))
bl=s.ramp(br,.34,.56); f3=s.math('ADD',s.math('MULTIPLY',at('crest'),s.math('MULTIPLY_ADD',bl,.75,.25)),s.math('MULTIPLY',s.math('MULTIPLY',at('trail'),lace),.75)); f3=s.math('ADD',f3,s.math('MULTIPLY',at('cap'),s.math('MULTIPLY',s.ramp(br,.50,.62),.8)))
foam=s.math('MINIMUM',s.math('ADD',s.math('ADD',f1,f2),f3),.95); wf=s.n('BsdfDiffuse',{0:(.92,.96,.95,1)})
b3=s.n('MixShader',{0:foam,1:b2.outputs[0],2:wf.outputs[0]}); t.links.new(b3.outputs[0],s.out.inputs[0])
sea=mkmesh('sea',np.stack([X,Y,w],-1).reshape(-1,3),grid(len(xs),len(ys)),s.m,attrs=dict(ATT,dep=dep)); sea.visible_shadow=False
SEAMAT=s.m
def sea_phase(tt):
    w,d=waves(tt); sea.data.vertices.foreach_set('co',np.stack([X_SEA,Y_SEA,w],-1).astype(np.float32).ravel()); sea.data.attributes['dep'].data.foreach_set('value',d.astype(np.float32).ravel())
    for k,v in ATT.items(): sea.data.attributes[k].data.foreach_set('value',np.asarray(v).astype(np.float32).ravel())
    sea.data.update(); a,b=wetline(tt,X_SAND); SAND.data.attributes['wetl'].data.foreach_set('value',a.astype(np.float32).ravel()); SAND.data.attributes['fresh'].data.foreach_set('value',b.astype(np.float32).ravel()); SAND.data.update()
    o=SANDMAT.node_tree.nodes['sunoff']; a=6.2832*tt; o.inputs[0].default_value=.16*np.cos(a); o.inputs[1].default_value=.16*np.sin(a); o.inputs[2].default_value=.12*np.cos(a)
    o=SEAMAT.node_tree.nodes['seaoff']; a=6.2832*tt; o.inputs[0].default_value=.07*np.cos(a)-.07; o.inputs[1].default_value=.07*np.sin(a); o.inputs[2].default_value=.10*np.sin(a)
X_SEA,Y_SEA=X,Y
# ---------- materials
def vm(name,rough=.8,bs=60,bst=.4,bd=.01,sss=0,**kw):
    s=N(name); cc=s.attr('Col').outputs['Color']; s.p(Base_Color=s.mix(s.ramp(s.noise(5,5),.4,.7,0,.35),cc,s.mix(1.,cc,(.55,.5,.5),'MULTIPLY')),Roughness=rough,**kw); s.bump(s.noise(bs,4),bst,bd); return s.m
bark=vm('bark',.85,45,.6,.02); wood=vm('wood',.8,30,.5,.01); rock=vm('rock',.85,18,.7,.03); shell=vm('shell',.35,40,.15,.005,Coat_Weight=.35); leather=vm('leather',.45,60,.3,.005,Coat_Weight=.2)
def wd(name,sc):
    s=N(name); cc=s.attr('Col').outputs['Color']; m=s.n('Mapping',{'Vector':s.n('NewGeometry').outputs['Position'],'Scale':sc}).outputs[0]; g=s.noise(1.,6,m,.65,.4); g2=s.noise(2.7,3,m)
    s.p(Base_Color=s.mix(s.ramp(g,.42,.66,0,.75),s.mix(s.ramp(g2,.3,.7,0,.3),cc,tuple(lin('#e0bd8a'))),s.mix(1.,cc,(.38,.32,.28),'MULTIPLY')),Roughness=.8); s.bump(g,.55,.012); return s.m
wood=wd('wood',(3,26,26)); woodv=wd('woodv',(26,26,3))
s=N('leaf'); cc=s.attr('Col').outputs['Color']; s.p(Base_Color=cc,Roughness=.42); tl=s.n('BsdfTranslucent',{0:s.mix(1.,cc,(1.9,1.8,.7),'MULTIPLY')}); mx=s.n('MixShader',{0:.38,1:s.b.outputs[0],2:tl.outputs[0]}); s.t.links.new(mx.outputs[0],s.out.inputs[0]); leaf=s.m
# ---------- palm
def sweep(pts,rs,cols,seg=22):
    v=[];f=[];cl=[]; pts=np.array(pts)
    for i,p in enumerate(pts):
        d=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]; d/=np.linalg.norm(d); a=np.cross(d,V(0,1,0)); a/=np.linalg.norm(a); b=np.cross(d,a)
        for q in np.linspace(0,2*np.pi,seg,endpoint=False): v.append(p+rs[i]*(1+.035*np.sin(q*5+i*.35))*(np.cos(q)*a+np.sin(q)*b)); cl.append(cols[i])
    for i in range(len(pts)-1):
        for j in range(seg): f.append((i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j))
    return v,f,cl
def frond(base,az,el,L,droop,cols,v,f,cl,nl=30,wid=.6,rn=rng):
    d0=V(np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)); h=V(np.cos(az),np.sin(az),0); base=V(*base)
    P=np.array(bez([base,base+d0*L*.4,base+h*L*.78*np.cos(el*.6)+V(0,0,L*(.42*np.sin(el)-droop*.35)),base+h*L*.92+V(0,0,-droop*L)],nl+8))
    k=len(v); vv,ff,_=sweep(P,np.linspace(.030,.006,len(P)),[0]*len(P),7); v+=vv; f+=[tuple(k+q for q in g) for g in ff]; cl+=[lin('#8f9a3c')]*len(vv)
    for i in range(5,len(P)-1):
        u=(i-5)/(len(P)-6); tn=P[i+1]-P[i-1]; tn/=np.linalg.norm(tn); sd=np.cross(tn,V(0,0,1)); sd/=np.linalg.norm(sd)+1e-9; up=np.cross(sd,tn); ln=wid*(np.sin(np.pi*(.16+.80*u))**.7)*rn.uniform(.86,1.08)
        for q in(-1,1):
            dr=(sd*q*.86+tn*(.42+.5*u)+up*.22); dr/=np.linalg.norm(dr); wd=.040*(1-.35*u); m=5; k=len(v); c=cols[0]*(1-(h_:=rn.random()))+cols[1]*h_
            if rn.random()<.05: c=lin('#b59a45')
            for t in np.linspace(0,1,m):
                ce=P[i]+dr*ln*t+V(0,0,-.34*ln*t*t*(1+rn.uniform(-.1,.3))); wt=wd*(np.sin(np.pi*(.18+.80*t))**.8)*1.1
                v+=[ce-tn*wt+up*-.012,ce+up*.010,ce+tn*wt+up*-.012]; cl+=[c*(.8+.35*t)]*3
            for a in range(m-1):
                for b in(0,1): f.append((k+a*3+b,k+a*3+b+1,k+a*3+4+b,k+a*3+3+b))
bx,by=-112/GU,.12; tr_=bez([(bx,by,G(bx,by)-.1),(bx-.22,by,1.55),(-1.45,.08,2.6),(-.92,.02,3.42)],27*6); rs=[];cols=[]
for i in range(len(tr_)):
    u=i/len(tr_); ph=(i%6)/5; rs.append((.215-.10*u+.13*np.exp(-u*16))*(.90+.16*ph)); cols.append(lin('#8a6139')*(.45+.75*ph)+.02*rng.random())
mkmesh('trunk',*sweep(tr_,rs,cols)[:2],bark,np.array(sweep(tr_,rs,cols)[2]))
top=tr_[-1]; FR=[]; g1,g2=lin('#2f7d22'),lin('#6fae2c')
for i in range(17):
    v,f,cl=[],[],[]; lay=i%2; az=i*2.39996+.3; frond(top+V(0,0,.02),az,[.95,.35][lay]+rng.normal(0,.09),rng.uniform(1.75,2.15),[.12,.42][lay]+rng.normal(0,.05),(g1,g2),v,f,cl); FR.append((np.sin(az)+(.35 if lay else 0)*-1,mkmesh('frond%02d'%i,v,f,leaf,np.array(cl))))
for i in range(3):
    v,f,cl=[],[],[]; az=i*2.2+1; frond(top-V(0,0,.05),az,-.5,1.1,.8,(lin('#8c6b32'),lin('#a98a45')),v,f,cl,22,.32); FR.append((np.sin(az)-.1,mkmesh('frond%02d'%(17+i),v,f,leaf,np.array(cl))))
S=SDF(top-.5,top+.5,.008)
for i in range(6): a=i*1.05+.4; S.ell(top+V(np.cos(a)*.19,np.sin(a)*.19,-.13-.07*(i%2)),(.115,.115,.13),lin(['#6d4522','#7e8a35','#5b3718'][i%3]),k=.01)
COCO=S.mesh('coconuts',bark)
# ---------- rocks
def rk(x,y,r,seed,sink=.3,col='#8d8a86'):
    rr=np.random.default_rng(seed); z=G(x,y); S=SDF((x-r*1.7,y-r*1.7,z-r*1.2),(x+r*1.7,y+r*1.7,z+r*1.6),r/26); S.ell((x,y,z+r*(.45-sink)),(r*rr.uniform(1,1.3),r,r*rr.uniform(.65,.95)),lin(col)*rr.uniform(.8,1.15),k=.01)
    for i in range(13):
        n=rr.normal(0,1,3); n[2]=abs(n[2])*.8; n/=np.linalg.norm(n); o=r*rr.uniform(.66,.92); c=V(x,y,z+r*(.45-sink)); S.field(lambda X,Y,Z:o-((X-c[0])*n[0]+(Y-c[1])*n[1]+(Z-c[2])*n[2]),None,r*.07,'sub')
    S.mesh('rock',rock)
for a in [(-3.55,.25,.34,1),(-3.95,.0,.24,2),(-3.62,-.95,.16,3),(3.0,.75,.36,4),(3.42,.45,.24,5),(2.55,1.0,.2,6),(-2.45,.85,.20,8),(-2.05,.20,.12,10),(3.75,-.75,.13,12),(5.75,2.5,.17,14),(5.95,2.62,.10,15)]: rk(*a)
# ---------- grass
v,f,cl=[],[],[]
def tuft(x,y,n,h):
    for i in range(n):
        a=rng.uniform(0,6.28); b=V(x,y,0)+V(np.cos(a),np.sin(a),0)*rng.uniform(0,.13); b[2]=G(b[0],b[1])-.01; l=h*rng.uniform(.55,1.1); o=V(np.cos(a),np.sin(a),0); s=V(-o[1],o[0],0); k=len(v); c=g1*.8*(1-(q:=rng.random()))+lin('#9fbf45')*q; be=rng.uniform(.25,.8)
        for t in np.linspace(0,1,6): p=b+V(0,0,l*t*(1-.25*be*t))+o*l*be*t*t; w=.013*(1-t)**.7+.001; v.extend([p-s*w,p+s*w]); cl.extend([c*(.5+.7*t)]*2)
        for m in range(5): f.append((k+2*m,k+2*m+1,k+2*m+3,k+2*m+2))
for x,y,n,h in [(-2.05,.35,46,.42),(-1.3,.6,40,.5),(-3.2,.1,36,.36),(2.65,.6,46,.44),(1.75,.75,30,.5),(-3.3,-.62,24,.24),(.6,.8,34,.4),(-.6,.9,30,.35),(3.2,.12,26,.3),(5.4,2.7,20,.24)]: tuft(x,y,n,h)
mkmesh('grass',v,f,leaf,np.array(cl))
# ---------- boards / sign / crate
def plank(c,sz,R,col,seed,mat=wood):
    rr=np.random.default_rng(seed); c=V(*c); ex=np.abs(np.asarray(R))@V(*sz)+.045; S=SDF(c-ex,c+ex,max(max(sz)/110,.0035)); vert=sz[2]>sz[0]*2 and sz[2]>sz[1]*2; Rt=np.asarray(R).T
    def fn(X,Y,Z):
        p=[Rt[i][0]*(X-c[0])+Rt[i][1]*(Y-c[1])+Rt[i][2]*(Z-c[2]) for i in range(3)]; e=0 if vert or sz[0]<.05 else .010*np.sin(p[2]*50+seed)+.007*np.sin(p[2]*113); q=[np.abs(p[0])+e-sz[0],np.abs(p[1])-sz[1]-.003*np.sin(p[2]*70+3*np.sin(p[0]*4)),np.abs(p[2])-sz[2]-.006*np.sin(p[0]*13+seed)]
        return np.sqrt(sum(np.maximum(a,0)**2 for a in q))+np.minimum(np.maximum.reduce(q),0)-.008
    S.field(fn,lin(col)*rr.uniform(.85,1.12),.004); return S.mesh('plank',woodv if vert and mat is wood else mat)
def text(t,loc,rx,size,col,ext=.0006,extra=0):
    cu=bpy.data.curves.new('t','FONT'); cu.body=t; cu.size=size; cu.extrude=ext; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.font=FONT; o=bpy.data.objects.new('t',cu); coll.objects.link(o); o.location=loc; o.rotation_euler=np.radians(rx); m=N('paint'); m.p(Base_Color=tuple(lin(col)),Roughness=.7); cu.materials.append(m.m); return o
sx,sy=-186/GU,-.12; sz=G(sx,sy); R0=rot((0,0,1),12)
plank((sx,sy+.05,sz+.42),(.045,.035,.60),R0,'#7a5330',1); plank((sx,sy,sz+.80),(.56,.022,.115),R0@rot((0,1,0),4),'#b98a52',2); plank((sx+.03,sy+.004,sz+.53),(.47,.022,.10),R0@rot((0,1,0),-5),'#a87843',3)
SIGNAT=[V(sx,sy,sz+.80)+R0@rot((0,1,0),4)@V(x,-.034,0) for x in(-.5,.5)]     # the game writes the changing name between these
for nx,nz,bd in((0,.80,4),):
    for q in(-.018,.018): o=V(sx,sy,sz+nz)+R0@V(q,-.034,.05*np.sign(q)); bpy.ops.mesh.primitive_uv_sphere_add(radius=.011,location=o); k_=N('nail'); k_.p(Base_Color=(.10,.08,.07,1),Roughness=.45,Metallic=.8); bpy.context.object.data.materials.append(k_.m)
text("POP. 1  + CRAB",V(sx+.03,sy+.004,sz+.53)+R0@rot((0,1,0),-5)@V(0,-.0355,0),(90,5,12),.135,'#3b2413')
ck=V(.18,.42); cz=G(*ck)
for i,(c,s_) in enumerate([((0,-.24,.07),(.27,.016,.065)),((0,-.24,.215),(.27,.016,.065)),((0,-.24,.36),(.27,.016,.065)),((.25,0,.07),(.016,.23,.065)),((.25,0,.215),(.016,.23,.065)),((.25,0,.36),(.016,.23,.065)),((-.25,0,.2),(.016,.23,.2)),((0,.23,.2),(.27,.016,.2)),((-.23,-.262,.21),(.04,.012,.225)),((.23,-.262,.21),(.04,.012,.225))]):
    R=rot((0,0,1),-24)@rot((0,1,0),6); plank(V(*ck,cz-.06)+R@V(*c),s_,R,'#a5743f' if i<8 else '#7e5630',20+i)
Rc=rot((0,0,1),-24)@rot((0,1,0),6); text("THIS WAY UP",V(*ck,cz-.06)+Rc@V(0,-.269,.215),(90,186,-24),.068,'#3b2413')
# bottles in the crate
s=N('glass'); s.p(Base_Color=tuple(lin('#5fae7a')),Roughness=.05,Transmission_Weight=.85,IOR=1.4); glass=s.m
for dx,dy,ti in((-.12,-.05,8),(.05,-.02,-9),(.13,.08,14)):
    b=V(*ck,cz+.12)+Rc@V(dx,dy,0); u=rot((0,1,0),ti)@V(0,0,1); S=SDF(b-.2,b+.55,.006); S.path([b,b+u*.24,b+u*.30,b+u*.42],[.052,.052,.020,.019],None,.01); S.mesh('bottle',glass); K=SDF(b+u*.42-.05,b+u*.42+.05,.004); K.cone(b+u*.41,b+u*.45,.017,.019,lin('#b98a52')); K.mesh('cork',wood)
# ---------- campfire
fx,fy=72/GU,-.18; S0=[(fx+np.cos(a)*.27,fy+np.sin(a)*.23,.082,40+i) for i,a in enumerate(np.linspace(0,6.28,10)[:-1])]
for a in S0: rk(*a,sink=.15)
z=G(fx,fy); S=SDF((fx-.5,fy-.5,z-.1),(fx+.5,fy+.5,z+.4),.007)
for a in(0,1.3,2.5,4,5.2): S.cone((fx+np.cos(a)*.21,fy+np.sin(a)*.17,z+.02),(fx-np.cos(a)*.06,fy-np.sin(a)*.05,z+.21),.036,.028,lin('#3a2a20'),.004)
S.mesh('logs',wood)
S=SDF((-3.2,-1.9,-.1),(-1.4,-.9,.8),.009); a=V(-2.75,-1.45,G(-2.75,-1.45)+.05); b=V(-1.75,-1.62,G(-1.75,-1.62)+.06); S.path(bez([a,a*.6+b*.4+V(0,0,.10),b],9),[.045,.06,.062,.066,.06,.058,.055,.05,.03],lin('#b59b7c'),.01); S.path(bez([a*.45+b*.55,a*.35+b*.65+V(.02,.05,.16),a*.3+b*.7+V(.1,.03,.25)],6),[.034,.03,.026,.02,.015,.01],lin('#b59b7c'),.03); S.mesh('drift',wood)
v=[];S=SDF((-4.2,-2.9,-.1),(4.2,.6,.95),.0125)
for i in range(130):
    x,y=rng.uniform(-3.7,3.7),rng.uniform(-2.7,.3); z=G(x,y)
    if z>.03: q=rng.uniform(.012,.030); S.ell((x,y,z+q*.2),(q*1.3,q,q*.7),lin(['#8d8a86','#b9a88c','#6f6a66','#e9dcc4','#a4673f'][rng.integers(5)]),k=.002)
S.mesh('pebbles',shell,.3)
# ---------- crab judge
def crab(x,y,yaw,sc,up=1.,look=(0,0),bob=0.):
    P=bpy.data.objects.new('crab',None); coll.objects.link(P); C=lin('#d63a1c'); C2=lin('#f08040'); S=SDF((-.52,-.32,-.05),(.4,.25,.52),.0045)
    S.ell((0,0,.12+bob),(.155,.115,.085),C,k=.01); S.ell((0,-.03,.085),(.13,.095,.055),C2,k=.03)
    for q in(-1,1):
        S.path([(q*.05,-.075,.17),(q*.055,-.095,.235)],[.014,.012],C,.012)
        for i in range(3): a=[-.25,.15,.55][i]; S.path([(q*.12,a*.2,.09),(q*(.22+.02*i),a*.35,.15),(q*(.275+.01*i),a*.5,.0)],[.021,.018,.007],C,.008)
    Ra=rot((0,1,0),-(1-up)*104); piv=V(-.21,-.13,.14); A=lambda x,y,z: piv+Ra@(V(x,y,z)-piv)
    S.path([(-.12,-.07,.12+bob),piv,A(-.20,-.17,.25)],[.024,.022,.026],C,.01); S.ell(A(-.195,-.175,.31),(.062,.040,.072),C,k=.012,R=Ra); S.cone(A(-.225,-.18,.35),A(-.200,-.18,.415),.026,.008,C,.008); S.cone(A(-.165,-.18,.35),A(-.178,-.18,.41),.022,.007,C,.008)
    S.path([(.12,-.07,.12),(.22,-.12,.12),(.21,-.17,.19)],[.024,.022,.024],C,.01); S.ell((.205,-.18,.235),(.055,.036,.06),C,k=.012); S.cone((.175,-.18,.27),(.187,-.18,.325),.022,.007,C,.008); S.cone((.232,-.18,.27),(.218,-.18,.33),.022,.007,C,.008)
    S.path(bez([(-.05,-.118,.092),(0,-.128,.108),(.05,-.118,.092)],6),[.005]*6,lin('#5a120a'),.004)
    ob=[S.mesh('crab',shell)]
    m=N('w'); m.p(Base_Color=(.9,.88,.82,1),Roughness=.15); k=N('k'); k.p(Base_Color=(.005,.005,.006,1),Roughness=.1)
    for q in(-1,1):
        for r,l,mt in((.034,(q*.056,-.10,.258),m.m),(.017,(q*.056+.014*look[0],-.123+.004*abs(look[0]),.260+.013*look[1]),k.m)): bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=l); o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(mt); ob.append(o)
    ob.append(plank(A(-.19,-.215,.42),(.010,.007,.15),Ra,'#8a6238',60)); ob.append(plank(A(-.19,-.225,.60),(.115,.008,.095),Ra@rot((0,1,0),5),'#efe3c6',61)); ob+=[] if up<.2 else [text('2',A(-.19,-.2465,.60),(90,5-(1-up)*104,0),.17,'#1b1a1a',.0006)]
    for o in ob: o.parent=P
    P.location=(x,y,G(x,y)); P.scale=(sc,)*3; P.rotation_euler=(0,0,np.radians(yaw)); return [P]+ob
# ---------- gull on the sign
def gull(p,yaw,sc,hy=0.,tilt=0.):
    WH=lin('#f3f1ea'); GR=lin('#8f9aa5'); S=SDF((-.35,-.4,-.05),(.35,.4,.55),.005); S.ell((0,0,.18),(.095,.17,.10),WH,k=.01); S.path([(0,-.10,.22),(0,-.15,.33)],[.065,.055],WH,.03); S.path([(0,.12,.18),(0,.28,.17)],[.05,.016],WH,.03)
    for q in(-1,1): S.ell((q*.08,.045,.195),(.034,.17,.075),GR,k=.006,R=rot((1,0,0),-6)); S.cone((q*.075,.15,.18),(q*.03,.31,.165),.03,.008,lin('#23262b'),.008); S.cone((q*.035,0,.10),(q*.035,-.01,0),.009,.009,lin('#e08a2c'),.004); S.ell((q*.035,-.035,.004),(.02,.04,.007),lin('#e08a2c'),k=.004)
    R=rot((0,0,1),hy)@rot((1,0,0),tilt); H=lambda x,y,z: V(0,-.152,.345)+R@V(x,y+.152,z-.345)
    S.ell(H(0,-.155,.36),(.062,.07,.06),WH,k=.02,R=R)
    for q in(-1,1): S.ell(H(q*.052,-.185,.375),(.013,.012,.014),(.004,)*3,k=.002,R=R)
    S.path([H(0,-.20,.352),H(0,-.275,.345),H(0,-.295,.325)],[.024,.017,.007],lin('#eda12e'),.006); o=S.mesh('gull',shell); o.location=p; o.scale=(sc,)*3; o.rotation_euler=(0,0,np.radians(yaw)); return o
GULL=lambda **k: gull((5.75,2.5,.42),-62,1.0,**k)
# ---------- shells, starfish
S=SDF((-.15,-.15,-.03),(.15,.15,.05),.004)
for i in range(5): a=i*1.2566; S.cone((0,0,.012),(np.cos(a)*.105,np.sin(a)*.105,.006),.030,.011,lin('#e8692f'),.02)
st=S.mesh('star',shell); st.location=(.35,-1.35,G(.35,-1.35)+.005); st.rotation_euler=(-.25,0,.4)
for x,y,c in((2.6,-1.35,'#f1dcc4'),(-1.4,-1.25,'#eec6b0'),(-.5,-2.05,'#f4e6d2'),(1.3,-2.1,'#f1dcc4')):
    z=G(x,y); S=SDF((x-.08,y-.08,z-.03),(x+.08,y+.08,z+.08),.003)
    for i in range(7): a=(i-3)*.33; S.cone((x,y+.03,z+.012),(x+np.sin(a)*.052,y+.03-np.cos(a)*.058,z+.014),.008,.0115,lin(c),.004)
    S.mesh('shell',shell)
# ---------- clouds, far islands
s=N('cloud'); s.p(Base_Color=(.93,.94,.96,1),Roughness=1.,Emission_Color=tuple(lin('#a9cdee')),Emission_Strength=.30); s.set(s.b.inputs['Specular IOR Level'],0.); cl_m=s.m
def cloud(c,w,seed):
    r=np.random.default_rng(seed); S=SDF((-1.35,-.6,-.2),(1.35,.6,.95),.014); B_=[]
    for i in range(8): x=np.linspace(-.85,.85,8)[i]; q=(1-abs(x)**1.6)*r.uniform(.6,1.1); B_.append((V(x,r.uniform(-.1,.1),q*.22),.15+.17*q))
    for lv,(n,fr_) in enumerate([(5,.55),(4,.5)]):
        new=[]
        for p,rad in (B_ if lv==0 else B_[8:]):
            for _ in range(n): d=r.normal(0,1,3); d[2]=abs(d[2])*.9; d[1]=-abs(d[1])*.8; d/=np.linalg.norm(d); new.append((p+d*rad*.82,rad*fr_*r.uniform(.7,1.15)))
        B_=B_+new
    for p,rad in B_: S.ell(p,rad,None,k=.022)
    S.field(lambda x,y,z:z+.05+.02*np.sin(x*9),None,.09,'sub'); o=S.mesh('cloud',cl_m,.8); o.location=c; o.scale=(w,)*3; o.visible_shadow=False; CL.append(o)
CL=[]
import os
for a in [] if os.environ.get('LITE') else [((0,75,17),13,1),((0,95,13.5),12,2),((0,120,9),9,3),((0,130,9),13,4),((0,140,20),9,6),((0,140,8.5),12,7)] if TOD=='day' else []: cloud(*a)
s=N('isle'); s.p(Base_Color=tuple(lin(dict(day='#6f9fb4',dusk='#7a5f7e',night='#1b2748')[TOD])),Roughness=1.,Emission_Color=tuple(lin('#8dc0dc')),Emission_Strength=dict(day=.45,dusk=.10,night=.02)[TOD]); isl=s.m
for x,y,w_,h_,sd in((-155,260,40,9,1),(-112,280,24,5,2),(172,300,48,7,3)):
    n=60; gx,gy=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n),indexing='ij'); q=np.clip(1-(gx**2+gy**2),0,1)**.8*(.7+.5*vn(gx,gy,5,sd)+.18*vn(gx,gy,15,sd)); mkmesh('isle',np.stack([x+gx*w_,y+gy*w_*.4,q*h_-.3],-1).reshape(-1,3),grid(n,n),isl).visible_glossy=False
# ---------- light, sky, camera
s=setup(W,Hh,SPP); w=s.world or bpy.data.worlds.new('w'); s.world=w; t=w.node_tree
tc=t.nodes.new('ShaderNodeTexCoord'); se=t.nodes.new('ShaderNodeSeparateXYZ'); rp=t.nodes.new('ShaderNodeValToRGB'); t.links.new(tc.outputs['Generated'],se.inputs[0]); t.links.new(se.outputs[2],rp.inputs[0]); t.links.new(rp.outputs[0],t.nodes['Background'].inputs[0])
LIGHT=dict(day=dict(sky=['#d3f0f2','#a6e0f3','#5bbcf0','#2a8ade','#1a5fb8'],sun=(66,0,-135),e=9.,col=(1,.80,.54),ang=1.2,w=.62),
 dusk=dict(sky=['#ffb978','#f79a72','#b3708e','#5a5596','#2a2f66'],sun=(76,0,142),e=5.2,col=(1,.50,.22),ang=3,w=.62),
 night=dict(sky=['#3b4b80','#2b3a70','#1a2656','#101a42','#0a1130'],sun=(50,0,148),e=1.3,col=(.44,.63,1.),ang=1.2,w=.80))[TOD]
e=rp.color_ramp.elements; e[0].position=0.; e[0].color=(*lin(LIGHT['sky'][0]),1); e[1].position=.75; e[1].color=(*lin(LIGHT['sky'][4]),1)
for p,c in((.05,1),(.16,2),(.36,3)): x=e.new(p); x.color=(*lin(LIGHT['sky'][c]),1)
t.nodes['Background'].inputs[1].default_value=LIGHT['w']
SUN=sun(LIGHT['sun'],LIGHT['e'],LIGHT['col'],LIGHT['ang']); SUN.visible_glossy=False      # the game draws the glints itself, under wherever its sun or moon stands
sun((50,0,-33),dict(day=.9,dusk=.8,night=.42)[TOD],dict(day=(.8,.88,1.),dusk=(.75,.75,1.),night=(.44,.62,1.))[TOD],20).visible_glossy=False       # soft fill from the front so nothing goes black
from mathutils import Vector
if os.environ.get('FIRE'):      # the same night with the campfire burning: the game lays this over the plain night as the fire grows
    FZ=G(fx,fy)+.05
    for z_,r_,e_ in((.24,.11,56.),(.46,.09,36.)): l=bpy.data.lights.new('blaze','POINT'); l.color=(1,.52,.20); l.shadow_soft_size=r_; l.energy=e_; o=bpy.data.objects.new('blaze',l); coll.objects.link(o); o.visible_camera=False; o.location=(fx,fy-.16,FZ+z_)
    s2=N('ember'); g=s2.noise(16,4); hz=s2.n('SeparateXYZ',{0:s2.n('NewGeometry').outputs['Position']}).outputs[2]; near=s2.math('MULTIPLY',s2.ramp(g,.45,.62),s2.ramp(hz,FZ+.04,FZ+.20)); s2.p(Base_Color=(.018,.013,.010),Roughness=.9,Emission_Color=(1,.16,.02),Emission_Strength=s2.math('MULTIPLY',near,7.)); s2.bump(s2.noise(40,4),.6,.01)
    [o.data.materials.clear() or o.data.materials.append(s2.m) for o in bpy.data.objects if o.name.startswith('logs')]
# The camera looks level at the horizon, slid down so the frame holds the plate: PW x PH game units, horizon PT_ units from the top, walking line at true scale.
CD=11.5; CH=119/GU; PW,PTOP,PBOT=1100,330,130; K=float(os.environ.get('K','2.4'))
c=bpy.data.cameras.new('c'); C=bpy.data.objects.new('cam',c); coll.objects.link(C); s.camera=C; C.location=(0,Y0-CD,CH); C.rotation_euler=(np.pi/2,0,0); c.sensor_width=36; c.lens=36*CD/(PW/GU); c.clip_end=3000
PH=PTOP+PBOT; c.shift_y=(PTOP-PH/2-119)/PW; W,Hh=int(PW*K),int(PH*K); s.render.resolution_x,s.render.resolution_y=W,Hh
s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=dict(day=.1,dusk=.25,night=.35)[TOD]
s.cycles.sample_clamp_indirect=6; s.cycles.transparent_max_bounces=12; s.render.use_persistent_data=True; bpy.context.view_layer.update(); print('scene built',round(time.time()-T0,1),flush=True)
