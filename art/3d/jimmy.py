import numpy as np, bpy
from sdf import *
rng=np.random.default_rng(7)
STR=[]                      # (path, radii, kind) of every sculpted lock; strands are grown along them
def strands(name,mat,curves,radius,parent=None):
    """curves: list of (n,3) arrays with equal n -> one Cycles hair object."""
    P=np.stack(curves).astype(np.float32); m,n,_=P.shape; h=bpy.data.hair_curves.new(name); h.add_curves([n]*m); h.position_data.foreach_set('vector',P.ravel())
    a=h.attributes.get('radius') or h.attributes.new('radius','FLOAT','POINT'); t=np.linspace(0,1,n); rr=np.outer(np.broadcast_to(radius,(m,)),1-.75*t**2); a.data.foreach_set('value',rr.astype(np.float32).ravel())
    h.materials.append(mat); o=bpy.data.objects.new(name,h); bpy.context.collection.objects.link(o)
    if parent: o.parent=parent
    return o
def grow(locks,per,g,n=12,frizz=.0065,fly=.10):
    """Grow strands in clumps along sculpted lock paths, with frizz and a few flyaways."""
    out=[]; t=np.linspace(0,1,n)
    for pts,rs in locks:
        pts=np.array(pts); u=np.linspace(0,1,len(pts)); C=np.stack([np.interp(t,u,pts[:,k]) for k in range(3)],1); R=np.interp(t,u,rs)*1.10
        T=np.gradient(C,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-9; A=np.cross(T,V(.3,1,.2)); A/=np.linalg.norm(A,axis=1)[:,None]+1e-9; Bn=np.cross(T,A)
        for _ in range(int(per)):
            th=g.uniform(0,6.28); q=np.sqrt(g.uniform(.2,1))*(1+.35*abs(g.normal())); tw=g.normal(0,.5); f=g.random()<fly; k=1+(g.uniform(.5,1.6)*t**2 if f else 0); a=th+tw*t; L=g.uniform(.70,1.22); s0=g.uniform(0,.45)**1.3
            p=C+R[:,None]*q*np.reshape(k,(-1,1))*(np.cos(a)[:,None]*A+np.sin(a)[:,None]*Bn); w=g.uniform(0,6.28,3); fr=g.uniform(6,13); p=p+frizz*(2.2 if f else 1)*np.sin(fr*t[:,None]+w)*t[:,None]**.7
            out.append(np.stack([np.interp(np.minimum(s0+t*(L-s0),1),t,p[:,k]) for k in range(3)],1)+(T[-1]*max(L-1,0)*.10)*t[:,None]**3)
    return out
def tuck(H,z0=.088,r=.186):
    """Press hair flat where the hat covers it, so none pokes through."""
    for p in H:
        k=np.clip((p[:,2]-z0)/.018,0,1); a=np.hypot(p[:,0],p[:,1]-.01); m=np.where(a>r,r/np.maximum(a,1e-6),1.); m=1+(m-1)*k; p[:,0]*=m; p[:,1]=.01+(p[:,1]-.01)*m; f=p[:,1]<-.17; p[f,2]=np.minimum(p[f,2],.126)
    return H
SK=lin('#cb7b52'); PINK=lin('#bc503a'); LIGHT=lin('#dba27c'); GIN=lin('#b0430f'); GIN2=lin('#7a2a08'); GINL=lin('#dc7420')
def strand(name,c1,c2,ro=.32):
    m=N(name); hi=m.n('HairInfo'); rn=hi.outputs['Random']; h=m.n('BsdfHairPrincipled',parametrization='COLOR'); m.set(h.inputs['Color'],m.mix(rn,tuple(lin(c1)),tuple(lin(c2)))); m.set(h.inputs['Roughness'],ro); m.set(h.inputs['Radial Roughness'],.45); m.set(h.inputs['Random Roughness'],.3); m.t.links.new(h.outputs[0],m.out.inputs[0]); return m.m
LASH=.8
IRIS=('#22454f','#4f96a3','#a9dcdc')     # rim, colour, flecks; guests can have their own
def mats():
    M={}
    s=N('skin'); c=s.attr('Col').outputs['Color']; n=s.noise(9,4)
    fk=s.math('MULTIPLY',s.ramp(s.noise(70,2),.62,.72,0,.30),s.ramp(s.noise(5,2),.42,.6)); base=s.mix(s.ramp(n,.32,.72,0,.30),c,s.mix(1.,c,(1.02,.66,.58),'MULTIPLY')); base=s.mix(s.ramp(s.noise(22,4),.5,.75,0,.18),base,tuple(lin('#f3c2a0')))
    s.p(Base_Color=s.mix(fk,base,tuple(lin('#a04a26'))),Roughness=s.ramp(s.noise(70,3),.3,.7,.36,.56),Subsurface_Weight=.42,Subsurface_Radius=(.05,.018,.009),Subsurface_Scale=.55,Coat_Weight=.03,Coat_Roughness=.35)
    po=s.n('TexVoronoi',{'Scale':210.,'Vector':s.n('TexCoord').outputs['Object']}).outputs[0]; wr=s.n('Mapping',{'Vector':s.n('TexCoord').outputs['Object'],'Scale':(16,16,62)}).outputs[0]
    s.bump(s.math('ADD',s.math('ADD',s.math('MULTIPLY',po,.55),s.math('MULTIPLY',s.noise(1.,4,wr,.6,.6),.8)),s.math('MULTIPLY',s.noise(38,4),.7)),.42,.0055); M['skin']=s.m
    s=N('hair'); s.p(Base_Color=s.attr('Col').outputs['Color'],Roughness=.72,Subsurface_Weight=.08,Subsurface_Radius=(.03,.012,.005),Subsurface_Scale=.4); s.set(s.b.inputs['Specular IOR Level'],.28)
    mp=s.n('Mapping',{'Vector':s.n('TexCoord').outputs['Object'],'Scale':(150,150,11)}).outputs[0]; st=s.noise(1.,3,mp,.6,.5); cc=s.attr('Col').outputs['Color']
    s.p(Base_Color=s.mix(s.ramp(st,.35,.65),s.mix(1.,cc,(.52,.45,.42),'MULTIPLY'),s.mix(1.,cc,(1.25,1.2,1.1),'MULTIPLY'))); s.bump(st,.75,.007); M['hair']=s.m
    def weave(s,sc):
        q=s.n('TexCoord').outputs['Object']; x=s.n('SeparateXYZ',{0:q}).outputs; a=s.math('SINE',s.math('MULTIPLY',s.math('ADD',x[0],s.math('MULTIPLY',x[1],.7)),sc)); b=s.math('SINE',s.math('MULTIPLY',s.math('ADD',x[2],s.math('MULTIPLY',x[1],.2)),sc))
        return s.math('ADD',s.math('MULTIPLY',s.math('ADD',a,b),.22),s.math('ADD',s.noise(260,2),s.math('MULTIPLY',s.noise(24,4),.9)))
    M['ginger']=strand('ginger','#8a2503','#d85a12'); M['brow']=strand('browhair','#9a3c0c','#d8701f'); M['bodyhair']=strand('bodyhair','#b8642a','#e8a05a'); M['white']=strand('white','#e9e6de','#ffffff',.5); M['thread']=strand('thread','#a5814c','#d9bd86',.6)
    s=N('cap'); w=s.noise(7,4); zc=s.n('SeparateXYZ',{0:s.n('TexCoord').outputs['Object']}).outputs[2]; s.p(Base_Color=s.mix(s.ramp(w,.45,.8,0,.28),s.attr('Col').outputs['Color'],tuple(lin('#d8604c'))),Roughness=.9,Sheen_Weight=.08); s.p(Base_Color=s.mix(s.ramp(s.math('ADD',zc,s.math('MULTIPLY',s.noise(16,4),.05)),.125,.165,.55,0),s.b.inputs['Base Color'].links[0].from_socket,tuple(lin('#5e1010')))); s.bump(s.math('ADD',s.math('MULTIPLY',weave(s,2300.),.25),s.math('MULTIPLY',s.noise(14,5),1.2)),.40,.004); M['cap']=s.m
    s=N('cloth'); w=s.noise(6,4); s.p(Base_Color=s.mix(s.ramp(s.noise(13,5,None,.65),.52,.70,0,.45),s.mix(s.ramp(w,.45,.72,0,.5),s.attr('Col').outputs['Color'],tuple(lin('#8d7044'))),tuple(lin('#6f5530'))),Roughness=.95,Sheen_Weight=.3); s.bump(s.math('ADD',s.math('MULTIPLY',weave(s,900.),.5),s.math('MULTIPLY',s.noise(15,5),1.4)),.5,.005); M['cloth']=s.m
    s=N('rope'); s.p(Base_Color=tuple(lin('#c9a873')),Roughness=.9); M['rope']=s.m
    # eyeball: iris drawn by angle around local -Y
    s=N('eye'); g=s.n('SeparateXYZ',{0:s.n('VectorMath',{0:s.n('TexCoord').outputs['Object']},operation='NORMALIZE').outputs[0]}); f=s.math('MULTIPLY',g.outputs[1],-1.)
    col=s.mix(s.ramp(f,.868,.880),tuple(lin('#f6efe2')),tuple(lin(IRIS[0]))); col=s.mix(s.ramp(f,.890,.90),col,tuple(lin(IRIS[1]))); col=s.mix(s.ramp(f,.958,.966),col,(.004,.004,.005))
    aa=s.math('ARCTAN2',g.outputs[0],g.outputs[2]); fib=s.noise(1.,3,s.n('CombineXYZ',{0:s.math('MULTIPLY',aa,9.),1:s.math('MULTIPLY',f,14.)}).outputs[0],.7); iris=s.math('MULTIPLY',s.ramp(f,.892,.90),s.ramp(f,.955,.962,1,0)); col=s.mix(s.math('MULTIPLY',iris,s.ramp(fib,.35,.65,0,.75)),col,tuple(lin(IRIS[2])))
    vn_=s.n('TexVoronoi',{'Scale':30.,'Vector':s.n('VectorMath',{0:s.n('TexCoord').outputs['Object'],1:s.n('TexNoise',{'Scale':26.,'Vector':s.n('TexCoord').outputs['Object']}).outputs[1]},operation='ADD').outputs[0]},feature='DISTANCE_TO_EDGE').outputs[0]; col=s.mix(s.math('MULTIPLY',s.ramp(vn_,0,.05,1,0),s.ramp(f,.80,.45,0,.45)),col,tuple(lin('#c2483a')))
    s.p(Base_Color=col,Roughness=.12,Coat_Weight=1.,Coat_Roughness=.03); M['eye']=s.m
    s=N('wet'); s.p(Base_Color=(.80,.45,.38),Roughness=.06,Coat_Weight=1.,Transmission_Weight=.6); M['wet']=s.m; M['lash']=strand('lash','#1c0d06','#3a1c0c')
    s=N('mouth'); s.p(Base_Color=tuple(lin('#4a1512')),Roughness=.6); M['mouth']=s.m
    s=N('patch'); s.p(Base_Color=tuple(lin('#e9d9b4')),Roughness=.9); s.bump(s.noise(200,2),.4,.003); M['patch']=s.m
    return M
def lock(S,p,r0,k=.0045,n=10,hue=None,taper=.12):
    pts=bez(p,n); t=np.linspace(0,1,n); rs=r0*np.maximum(taper,(np.sin(np.pi*(.28+.72*t))**.75))
    h=rng.random() if hue is None else hue; c=GIN2*(1-h)+GINL*h; c=c*.7+GIN*.3
    S.path(pts,rs*.86,c*.5,k); STR.append((pts,rs))
def eyes(M,P,look=(18,4),lid=0.):
    """look=(yaw,pitch) in degrees; lid 0 = weary, 1 = shut, negative = wide."""
    parts=[]
    for q in(-1,1):
        c=V(q*.066,-.143,.052); r=.05
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r,segments=48,ring_count=32,location=c); e=bpy.context.object; bpy.ops.object.shade_smooth(); e.data.materials.append(M['eye'])
        e.rotation_euler=(np.radians(look[1]),0,np.radians(look[0])); parts.append(e)
        cut=.012-(.012+.036)*max(lid,0)-.022*min(lid,0); tilt=(.16 if q<0 else -.16)*(1-max(lid,0))
        L=SDF(c-.075,c+.075,.0024)
        def up(x,y,z,c=c):
            X,Y,Z=x-c[0],y-c[1],z-c[2]; return np.maximum(np.abs(np.sqrt(X*X+Y*Y+Z*Z)-r-.0035)-.0042,-(Z-cut-tilt*X))
        def low(x,y,z,c=c):
            X,Y,Z=x-c[0],y-c[1],z-c[2]; return np.maximum(np.abs(np.sqrt(X*X+Y*Y+Z*Z)-r-.002)-.004,Z+.030)
        L.field(up,SK*.93,.003); L.field(low,SK*.62+PINK*.30,.003); parts.append(L.mesh('lid',M['skin'],.8))
        W=SDF(c-.075,c+.075,.0024); wl=[c+(r+.0016)*V(np.sin(t)*np.cos(-.60),-np.cos(t)*np.cos(-.60),np.sin(-.60)) for t in np.linspace(-1.15,1.15,14)]; W.path(wl,[.0016]*2+[.0026]*10+[.0016]*2,None,.001); parts.append(W.mesh('wet',M['wet'],.3))
        lz=cut+.001; g=np.random.default_rng(4+q); LA=[]; t=np.linspace(0,1,5)[:,None]
        for i in range(34 if LASH>1 else 24):
            u=g.uniform(-1.15,1.15); X=np.sin(u); z=lz+tilt*X*r*.9; rr=np.sqrt(max((r+.006)**2-z*z,1e-5)); p=c+V(X*rr,-np.cos(u)*rr,z); dn=V(X*.8+.25*q,-np.cos(u),0); L_=(.013+.003*g.random())*LASH; LA.append(p+dn*L_*t+V(0,0,1)*(L_*(.95*t*t-.35*t)))
        parts.append(strands('lash',M['lash'],LA,.0011))
    for o in parts: o.parent=P
    return parts
def santa(M,P,parts):
    """Christmas hat: soft red cone flopping to one side, fluffy trim and bobble."""
    RED=lin('#b30f14'); C=SDF((-.38,-.32,.0),(.34,.36,.62),.0045); c=[(0,.01,.12),(0,.02,.22),(-.02,.05,.34),(-.10,.09,.43),(-.20,.12,.42),(-.265,.14,.33)]; b=bez(c,16)
    C.path(b,[.205,.200,.19,.178,.165,.15,.135,.12,.106,.094,.083,.073,.063,.054,.046,.040],RED,.02); C.ell((0,.01,.03),(.186,.186,.16),None,k=.01,op='sub')
    for i in range(9): a=i*.7; C.cone((np.cos(a)*.2,np.sin(a)*.2,.16),(np.cos(a+.3)*.15,np.sin(a+.3)*.15+.03,.30),.010,.004,RED*.9,.03,'sub')
    parts.append(C.mesh('santa',M['cap'],.7)); g=np.random.default_rng(3); W=[]; t=np.linspace(0,1,6)[:,None]
    for i in range(9000):
        if i<7000: a=g.uniform(0,6.283); p=V(np.cos(a)*.200,.008+np.sin(a)*.200,.105); u=g.normal(0,1,3); u/=np.linalg.norm(u); o=V(np.cos(a),np.sin(a),0); u=u+o*.5; p=p+u*.022
        else: u=g.normal(0,1,3); u/=np.linalg.norm(u); p=V(-.275,.145,.30)+u*.034
        W.append(p+u*.026*t+g.normal(0,.008,3)*t*t)
    parts.append(strands('trim',M['white'],W,.0013))
    F=SDF((-.36,-.26,.0),(.26,.28,.38),.005); F.path([(np.cos(a)*.200,.008+np.sin(a)*.200,.105) for a in np.linspace(0,6.283,40)],[.030]*40,V(.8,.8,.8),.01); F.ell((-.275,.145,.30),(.040,)*3,V(.8,.8,.8)); parts.append(F.mesh('trimcore',M['patch']))
def head(M,hat='cap'):
    STR.clear()
    P=bpy.data.objects.new('head',None); bpy.context.collection.objects.link(P); parts=[]
    S=SDF((-.33,-.36,-.3),(.33,.28,.3),.004)
    S.ell((0,0,.03),(.185,.185,.2),SK); S.ell((0,-.05,-.09),(.15,.14,.12),SK,k=.08)
    for q in(-1,1):
        S.ell((q*.095,-.135,-.035),(.062,.05,.05),PINK,k=.05)      # cheeks
        S.ell((q*.19,.015,.005),(.022,.045,.062),SK,k=.02,R=rot((0,0,1),q*22)); S.ell((q*.2,-.002,.008),(.014,.025,.038),PINK,k=.012,op='sub',R=rot((0,0,1),q*22))
        S.ell((q*.07,-.165,.045),(.05,.035,.045),SK*.9,k=.03,op='sub')
        S.ell((q*.075,-.165,.1),(.06,.03,.022),SK,k=.03)             # brow
    for q in(-1,1):
        for a_ in(-.35,.05,.45): S.path([(q*.128,-.150,.045+a_*.02),(q*.150,-.122,.045+a_*.075)],[.0035,.002],SK*.75,.006,'sub')
        S.path(bez([(q*.052,-.205,-.012),(q*.095,-.190,-.03),(q*.118,-.165,-.065)],6),[.004,.006,.006,.006,.005,.003],SK*.8,.012,'sub')
    S.ell((0,-.18,.04),(.024,.035,.05),SK,k=.03)
    S.ell((0,-.228,-.012),(.052,.056,.046),PINK*1.02,k=.03)           # nose
    for q in(-1,1): S.ell((q*.04,-.2,-.022),(.026,.03,.024),PINK,k=.018); S.ell((q*.02,-.24,-.054),(.011,.014,.01),PINK*.4,k=.008,op='sub')
    parts.append(S.mesh('face',M['skin']))
    # beard, moustache, brows, hair
    B=SDF((-.33,-.4,-.5),(.33,.3,.28),.0042)
    B.ell((0,-.045,-.14),(.165,.14,.13),GIN,k=.04); B.ell((0,-.08,-.24),(.115,.09,.12),GIN,k=.05)
    B.ell((0,-.02,.03),(.2,.2,.4),None,k=.001,op='paint')
    B.ell((0,-.185,-.105),(.045,.04,.018),GIN2*.4,k=.02,op='sub')
    for row,(n,z0,rad,ln) in enumerate([(21,-.21,.115,.17),(25,-.155,.146,.17),(25,-.10,.165,.15),(19,-.05,.176,.12)]):
        for i in range(n):
            a=(i+.5*(row%2))/(n-1)*2-1; a=np.clip(a,-1,1); th=a*1.75
            if row==3 and abs(th)<.95: continue
            if row==2 and abs(th)<.42: continue
            j=rng.normal(0,1,6); x=np.sin(th); y=-np.cos(th); Z=z0+(abs(th)*.035 if row>1 else 0)
            L_=ln*(1-.22*abs(a))*(1+.12*j[0]); p0=V(x*rad*.92,y*rad*.95-.035,Z+.02)
            p1=p0+V(x*.055,y*.055,-L_*.35); p2=p0+V(x*.03+.012*j[1],y*.045,-L_*.8); p3=p0+V(x*-.015+.02*j[2],y*.02+.01*j[3],-L_*1.12)
            lock(B,[p0,p1,p2,p3],.0235*(1+.12*j[4]))
    for q in(-1,1):                                         # moustache
        for i in range(6):
            u=i/5; j=rng.normal(0,1,3)
            p0=V(q*(.004+.022*u),-.222+.012*u,-.068-.012*u*.3); p1=p0+V(q*.05,-.025,.012-.02*u); p2=p0+V(q*.10,.028,-.028-.018*u); p3=p0+V(q*(.150-.03*u),.07,-.035-.045*u+.008*j[0])
            lock(B,[p0,p1,p2,p3],.021,k=.007)
        for i in range(6):                                  # eyebrow
            u=i/5; p0=V(q*(.022+.085*u),-.20+.028*u,.112+.010*np.sin(u*3)+(.012 if q>0 else -.004)); lock(B,[p0,p0+V(q*.018,-.018,.016),p0+V(q*.045,-.004,.012-.02*u)],.0165,k=.007,n=5)
        for i in range(20):                                  # side/back hair
            th=q*(1.36+.09*i); j=rng.normal(0,1,3); x,y=np.sin(th),-np.cos(th); p0=V(x*.170,y*.170,.112-.02*(i%3)); L_=.215+.02*j[0]
            lock(B,[p0,p0+V(x*.035,y*.035,-L_*.4),p0+V(x*.03,y*.03,-L_*.8),p0+V(x*.020+.01*j[1],y*.018,-L_)],.026)
    parts.append(B.mesh('beard',M['hair'],.5)); gg=np.random.default_rng(5); parts.append(strands('beardhair',M['ginger'],tuck(grow([(p,q) for p,q in STR],150,gg)),.00085))
    # lower lip
    S=SDF((-.08,-.26,-.17),(.08,-.1,-.05),.0025); S.path(bez([(-.034,-.182,-.112),(0,-.212,-.118),(.034,-.182,-.110)],7),[.008,.012,.0135,.014,.0135,.012,.008],lin('#c4594c'),.004); parts.append(S.mesh('lip',M['skin']))
    if hat=='santa': santa(M,P,parts)
    # cap: crown, seams, brim
    RED=lin('#b30f14'); RD=lin('#7c0c10'); T=rot((1,0,0),-7)
    C=SDF((-.3,-.46,.0),(.3,.3,.36),.004)
    def crown(x,y,z):
        X,Y,Z=x,y-.012,z-.125; k0=np.sqrt((X/.212)**2+(Y/.215)**2+(Z/.142)**2); d=(k0-1)*.17
        d=d+.006*np.sin(9*np.arctan2(X,Y))*np.clip(-Z/.1+.6,0,1)*np.clip(1-Z/.1,0,1)
        a=np.arctan2(X,Y); seam=np.minimum.reduce([np.abs(np.sin(a-i*np.pi/3))*np.sqrt(X*X+Y*Y) for i in range(3)])
        d=d+.0045*np.exp(-(seam/.006)**2)
        return np.maximum(np.maximum(d,-(Z+.03+.10*Y*0)),-(d+.014))
    C.field(crown,RED,.004)
    def brim(x,y,z):
        Y=y+.12; e=(np.sqrt((x/.185)**2+(np.minimum(Y,0)/.255)**2)-1)*.17; zc=.112-.10*Y-1.6*x*x+.012*np.sin(x*17)
        w=np.sqrt(np.maximum(e,0)**2+np.maximum(np.abs(z-zc)-.006,0)**2)-.005
        return np.maximum(w,Y+.015)
    C.field(brim,RD*1.12,.006)
    C.ell((0,.012,.270),(.02,.02,.011),RD,k=.006)
    C.field(lambda x,y,z:np.maximum(np.abs(np.sqrt((x/.214)**2+((y-.012)/.217)**2)-1)*.2-.006,np.abs(z-.107)-.011),RD,.004)
    if hat=='cap': o=C.mesh('cap',M['cap'],.6); parts.append(o)
    for o in parts: o.parent=P
    for o in parts:
        if o.name.startswith('cap'): o.rotation_euler=(np.radians(-8.5),np.radians(3),np.radians(-7)); o.location=(0,.004,-.002)
        if o.name.startswith(('santa','trim')): o.rotation_euler=(np.radians(-13),0,0); o.location=(0,.006,.006)      # pushed back, so his eyebrows show
    # stitched patch on crown front
    return P
def grip(S,c,ax,palm,col,flip=1,s=1.):
    """Fist around a rod: axis ax, palm lies toward direction palm (perp to ax)."""
    ax=V(*ax)/np.linalg.norm(ax); palm=V(*palm); palm=palm-ax*(palm@ax); palm/=np.linalg.norm(palm); w=np.cross(ax,palm)*flip; c=V(*c)
    S.ell(c+palm*.035*s,(.040*s,.026*s,.052*s),col,k=.02,R=np.stack([w,palm,ax],1))
    for i in range(4):
        o=c+ax*(i-1.5)*.0265*s; R=.0315*s
        pts=[o+R*(np.cos(t)*palm+np.sin(t)*w) for t in np.radians(np.linspace(35,255,8))]
        S.path(pts,[.0165*s]*7+[.0145*s],col*(.97+.03*(i%2)),.0045)
    pts=[c+palm*.04*s+ax*.03*s-w*.02*s, c-w*.040*s+ax*.052*s+palm*.012*s, c-w*.018*s-palm*.036*s+ax*.056*s, c+w*.008*s-palm*.040*s+ax*.052*s]
    S.path(pts,np.array([.021,.0195,.017,.0145])*s,PINK*.5+col*.5,.008)
def torso(M,P,D,H1,H2,lean=(0,0),br=0.):
    """Upper body and arms, rebuilt for every pose. lean shifts the body sideways/forwards with height; br is breath 0..1."""
    global rng; rng=np.random.default_rng(21); parts=[]; D=np.asarray(D)
    def U(x,y,z): k=1.25*max(z-.60,0)**1.25; return V(x+lean[0]*k,y+lean[1]*k,z)
    S=SDF((-.52,-.80,.50),(.52,.35,1.42),.0055)
    S.ell(U(0,.0,.98),(.19,.135,.15),SK,k=.05); S.ell(U(0,-.05-.006*br,.755),(.232+.005*br,.232+.007*br,.215+.003*br),SK*.6+LIGHT*.4,k=.10)
    S.cone(U(0,.0,1.02),U(0,-.01,1.2),.085,.085,SK,k=.06)
    for q in(-1,1):
        S.ell(U(q*.085,-.095,.965),(.085,.05,.058),SK,k=.045); S.ell(U(q*.105,-.150,.945),(.014,.010,.014),lin('#b8523f'),k=.012)
        S.ell(U(q*.19,.0,1.03),(.068,.066,.062),PINK*.9+SK*.1,k=.05)
        S.ell(U(q*.19,-.02,.72),(.05,.09,.06),SK,k=.06)
    S.ell(U(0,-.287,.735),(.016,.02,.02),PINK*.5,k=.016,op='sub')
    pal=[V(-.55,.55,-.65),V(.5,.55,-.6)]
    for q,H,pl in((-1,H1,pal[0]),(1,H2,pal[1])):
        sh=U(q*.215,0,1.03+.004*br); d=np.asarray(D)
        pl=pl-d*(pl@d); pl/=np.linalg.norm(pl); wr=V(*H)+pl*.055-d*.012
        L1,L2=.255,.245; v=wr-sh; l=min(np.linalg.norm(v),L1+L2-.002); v/=np.linalg.norm(v); a=(L1*L1-L2*L2+l*l)/(2*l); h=np.sqrt(max(L1*L1-a*a,0))
        hint=V(q*1.,.45,-.75); hint-=v*(hint@v); hint/=np.linalg.norm(hint); el=sh+v*a+hint*h
        S.path([sh,sh*.5+el*.5+hint*.004,el],[.060,.053,.043],SK,.025); S.path([el,el*.55+wr*.45+hint*.008,wr],[.043,.046,.031],SK,.02); S.ell(el+hint*.018,(.024,)*3,PINK,k=.03)
        grip(S,H,D,pl,SK,flip=-q,s=1.12)
    parts.append(S.mesh('bodyskin',M['skin']))
    H=SDF((-.2,-.32,.8),(.2,0,1.1),.02); n0=len(STR)
    for i in range(26):
        x=rng.normal(0,.045); z=.955+rng.normal(0,.035); y=-.148+abs(x)*.12-(.97-z)*.12; j=rng.normal(0,1,2)
        y+=0; lock(H,[(x,y+.012,z),(x+.012*j[0],y-.016,z-.004),(x+.02*j[0],y-.012,z-.026)],.0055,k=.002,n=5)
    CH=STR[n0:]; del STR[n0:]
    parts.append(strands('chesthair',M['bodyhair'],grow(CH,5,np.random.default_rng(6),8,.004,.3),.0007))
    parts[-1].location=(lean[0]*.36,lean[1]*.36,0)
    for o in parts: o.parent=P
    return parts
def lower(M):
    global rng; rng=np.random.default_rng(22)
    P=bpy.data.objects.new('body',None); bpy.context.collection.objects.link(P); parts=[]
    S=SDF((-.35,-.4,-.02),(.35,.25,.62),.005)
    # legs / feet
    for q,fx,fy,yaw in((-1,-.135,-.0,-24),(1,.14,-.05,22)):
        hip=V(q*.095,.0,.52); kn=V(fx*.98,-.045+fy*.5,.31); an=V(fx,.02+fy,.075)
        S.path([hip,kn],[.092,.058],SK,.03); S.path([kn,kn*.55+an*.45+V(0,.018,0),an],[.052,.056,.036],SK,.02); S.ell(kn+V(0,-.035,0),(.036,.026,.036),PINK,k=.03)
        R=rot((0,0,1),yaw); F=lambda x,y,z: an+R@V(x,y,z-.075)
        S.ell(F(0,.028,.035),(.042,.045,.037),SK,k=.03); S.path([F(0,.0,.06),F(q*-.005,-.09,.042),F(0,-.15,.032)],[.040,.043,.040],SK,.03); S.ell(F(q*.012,-.145,.028),(.064,.045,.025),SK,k=.025)
        for i in range(5):
            x=-q*(.050-.0245*i); r=[.027,.0185,.0175,.0165,.0155][i]; y=[-.195,-.200,-.190,-.176,-.158][i]
            S.cone(F(x*.95,-.15,.027),F(x*1.12,y,r*.95),r*.85,r,PINK*.6+SK*.4,.007)
            S.ell(F(x*1.12,y-r*.55,r*1.75),(r*.55,r*.55,r*.22),LIGHT*1.25,k=.003)
    lg=S.mesh('legs',M['skin']); parts.append(lg); gg=np.random.default_rng(8); vs=np.array([v.co for v in lg.data.vertices]); ns=np.array([v.normal for v in lg.data.vertices]); ok=np.where((vs[:,2]>.10)&(vs[:,2]<.40))[0]; ok=gg.choice(ok,1500); t=np.linspace(0,1,5)[:,None]
    parts.append(strands('leghair',M['bodyhair'],[vs[i]+(ns[i]*.45+V(*gg.normal(0,.35,2),-.75))*gg.uniform(.014,.030)*t+V(0,0,-.006)*t*t for i in ok],.00055))
    # shorts: ragged hem, folds, rope belt
    KH=lin('#b9935a'); T=SDF((-.33,-.33,.26),(.33,.3,.72),.0045)
    T.ell((0,-.02,.57),(.225,.20,.12),KH,k=.04)
    for q,fx,fy in((-1,-.135,0),(1,.14,-.05)): T.path([(q*.1,-.01,.54),(fx*1.02,-.03+fy*.3,.30)],[.125,.108],KH,.035)
    def cut(x,y,z):
        a=np.arctan2(y,x-np.sign(x)*.13); return z-(.350+.012*np.sin(a*7)+.009*np.sin(a*17+1)+.006*np.sin(a*31))
    T.field(cut,KH*.6,.004,'sub')
    T.field(lambda x,y,z:.63+.05*np.clip((y+.05)/.25,-1,1)-z,KH*.8,.008,'sub')
    for q,fx,fy in((-1,-.135,0),(1,.14,-.05)): T.path([(q*.1,-.01,.44),(fx*1.02,-.03+fy*.3,.24)],[.098,.090],KH*.35,.006,'sub')
    for i in range(30):
        a=rng.uniform(0,6.28); z=rng.uniform(.42,.58); x,y=np.cos(a)*.24,np.sin(a)*.215; b=rng.normal(0,.05)
        T.cone((x,y-.02,z),(x*1.0+b,y-.02+b*.4,z+rng.uniform(-.09,.05)),.010,.004,KH*.92,.022,'sub')
    T.ell((-.115,-.215,.47),(.052,.03,.05),lin('#7d8f6b'),k=.004,op='paint')
    sh=T.mesh('shorts',M['cloth'],.7); parts.append(sh); gg=np.random.default_rng(9); vs=np.array([v.co for v in sh.data.vertices]); ns=np.array([v.normal for v in sh.data.vertices]); rad=np.hypot(vs[:,0]-np.sign(vs[:,0])*.137,vs[:,1]+.03)
    ok=np.where((vs[:,2]<.366))[0]; ok=gg.choice(ok,700); t=np.linspace(0,1,7)[:,None]
    parts.append(strands('fray',M['thread'],[vs[i]+V(0,0,-1)*gg.uniform(.010,.050)*t+V(*gg.normal(0,.012,2),0)*np.sin(3*t+gg.uniform(0,3))*t for i in ok],.0011))
    R=SDF((-.3,-.34,.5),(.3,.3,.74),.0035); n=150
    f=lambda t,o:V(np.cos(t)*(.224+.008*np.cos(t*44+o)),-.035+np.sin(t)*(.212+.008*np.cos(t*44+o)),.638+.045*np.sin(t)+.008*np.sin(t*44+o))
    for o in(0,np.pi):
        p=[f(t,o) for t in np.linspace(0,2*np.pi,n)]; R.path(p,[.0095]*n,None,.002)
    R.ell((.02,-.262,.592),(.024,.017,.02),None,k=.006)
    for e in((-.02,-.285,.50),(.065,-.28,.515)): R.path(bez([(.02,-.262,.59),(e[0],-.295,.58),e],7),[.0095]*6+[.013],None,.003)
    parts.append(R.mesh('belt',M['rope'],.4))
    for o in parts: o.parent=P
    return P
def rod(M,D,H1,H2,tipdrop=.45,L=1.8,fat=1.):
    if 'bamboo' not in M: s=N('bamboo'); s.p(Base_Color=tuple(lin('#a9783a')),Roughness=.5); M['bamboo']=s.m
    D=V(*D); t=np.linspace(-.2,L,60); pts=[V(*H1)+D*x+V(0,0,-tipdrop*max(x-.3,0)**2.3/(L-.3)**2.3) for x in t]
    def tube(pts,rs,mat,name,seg=12):
        v=[];f=[]; pts=np.array(pts)
        for i,p in enumerate(pts):
            d=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]; d/=np.linalg.norm(d); a=np.cross(d,V(0,1,.01)); a/=np.linalg.norm(a); b=np.cross(d,a)
            v+=[p+rs[i]*(np.cos(q)*a+np.sin(q)*b) for q in np.linspace(0,2*np.pi,seg,endpoint=False)]
        for i in range(len(pts)-1):
            for j in range(seg): f.append((i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j))
        return mkmesh(name,v,f,mat)
    rs=[fat*(.0135-.0095*i/59)*(1.22 if i%8==0 else 1) for i in range(60)]
    return tube(pts,rs,M['bamboo'],'rod'),pts[-1],tube
REST=dict(D=(.66,-.38,.62),H1=(-.085,-.385,.765),lean=(0,0),br=0.,head=(7,3,2),look=(18,4),lid=0.,drop=.45)
class Jimmy:
    def __init__(s):
        s.M=mats(); s.J=bpy.data.objects.new('jimmy',None); bpy.context.collection.objects.link(s.J)
        s.b=lower(s.M); s.h=head(s.M); s.tmp=[]
        for o in(s.b,s.h): o.parent=s.J
    def pose(s,**kw):
        p={**REST,**kw}
        for o in s.tmp:
            m=o.data; hc=o.type=='CURVES'; bpy.data.objects.remove(o)
            if m and m.users==0: (bpy.data.hair_curves if hc else bpy.data.meshes).remove(m)
        D=V(*p['D']); D/=np.linalg.norm(D); H1=V(*p['H1']); H2=H1+D*.21; ln=p['lean']
        s.tmp=torso(s.M,s.b,D,H1,H2,ln,p['br'])+eyes(s.M,s.h,p['look'],p['lid'])
        r,tip,s.tube=rod(s.M,D,H1,H2,p['drop']); r.parent=s.J; s.tmp.append(r)
        s.h.location=(ln[0]*.84,-.045+ln[1]*.84,1.315+.003*p['br']); s.h.rotation_euler=np.radians(p['head'])
        return tip
