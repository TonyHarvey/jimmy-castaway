"""A posable cartoon figure driven by the game's own 2D pose angles (radians from straight down, + = forwards).
Local space: faces -Y, +Z up, his right side is -X. One unit is about 74 game units."""
import re, numpy as np, bpy
import jimmy as jm, cloth
from sdf import *
UNIT=74.
def fwd(a,out=0.): return V(out,-np.sin(a)*np.sqrt(1-out*out),-np.cos(a)*np.sqrt(1-out*out))
def unit(v): return v/np.linalg.norm(v)
HANDS=dict(wave='open',startled='open',jacks='open',stretch='open',yoga='open',facepalm='open',lookout='flat',clap='open',shake='open',point='point',fist='fist',throw='fist',skim='fist',cast='grip',fish='grip',reel='grip',sweep='grip',sword='grip',umbrella='grip',hold='grip',fan='grip',scope='grip',phone='grip',read='grip',drink='grip',write='grip',carve='grip',crouch='open',dizzy='open',dance='open')
FACE=dict(startled=dict(lid=-.7,look=(6,-4)),lie=dict(lid=1.),slump=dict(lid=.35,look=(4,14)),facepalm=dict(lid=.8),dizzy=dict(lid=.25),lookup=dict(lid=-.3,look=(4,-14)),lookout=dict(lid=.15),read=dict(lid=.25,look=(4,16)),write=dict(lid=.25,look=(4,16)),fist=dict(lid=.3),wave=dict(lid=-.4),shake=dict(lid=-.2,look=(0,-12)),yoga=dict(lid=1.),stretch=dict(lid=.9),scope=dict(lid=.3),dance=dict(lid=.4),uke=dict(lid=.45,look=(4,14)),juggle=dict(lid=-.3,look=(2,-14)),hiccup=dict(lid=-.4),jacks=dict(lid=-.1),reel=dict(lid=-.3),run=dict(lid=-.35),sword=dict(lid=.2),crouch=dict(lid=-.1,look=(4,10)),cross=dict(lid=.3),hold=dict(lid=0.,look=(6,-2)),bow=dict(lid=.8))
STANCE=('stand','hold','lookup','admire','slump','umbrella','read','lookout','cross','phone','scope','point','scratch','facepalm')      # poses where the weight rests on one leg
def hand(S,wr,d,inner,kind,col,s=1.12,hw=1.):
    """wr wrist, d forearm direction, inner the way the palm faces."""
    d=unit(d); inner=unit(inner-d*(inner@d)); side=np.cross(d,inner); pc=wr+d*.052*s
    S.ell(pc,(.040*s,.024*s,.050*s),col,k=.022,R=np.stack([side,inner,d],1))
    tips=[]; curl=dict(open=.12,flat=.02,relax=.55,fist=1.6,grip=1.45,point=1.6)[kind]; curl=.55+(curl-.55)*hw
    for i in range(4):
        o=(i-1.5); base=pc+side*o*.0225*s+d*.040*s; c=.55+(.03-.55)*hw if (kind=='point' and i==3) else curl; spread=o*(.03+.13*hw if kind=='open' else .03); p=[base]; a=0.
        for L in (.036,.030,.024):
            a+=c; v=d*np.cos(a)+inner*np.sin(a)+side*spread; p.append(p[-1]+unit(v)*L*s*(.92 if i in(0,3) else 1.04))
        q=unit(p[-1]-p[-2]); nl=unit(np.cross(side,q)); nl=nl if nl@inner<0 else -nl; tips.append((p[-1]+nl*.0095*s+q*.003*s,np.stack([side,nl,q],1)))
        S.path(p,np.array([.0162,.0158,.0150,.0135])*s,col*(.97+.03*(i%2)),.004)
    for i in range(4): S.ell(pc+side*(i-1.5)*.0225*s+d*.036*s-inner*.014*s,(.012*s,)*3,jm.PINK*.35+col*.65,k=.012)      # knuckles
    th=side*.036*s; t0=pc+th-d*.012*s
    lay=[t0,t0+side*.024*s+d*.018*s,t0+side*.032*s+d*.031*s+inner*.004*s,t0+side*.040*s+d*.044*s+inner*.008*s] if hw<1 else [t0,t0+side*.024*s+d*.018*s,t0+side*.040*s+d*.044*s+inner*.008*s]
    pts=[t0,t0+side*.012*s+d*.03*s+inner*.012*s,pc+inner*.052*s+side*.012*s+d*.034*s,pc+inner*.056*s-side*.010*s+d*.036*s] if kind in('fist','grip') else lay
    if hw<1 and kind in('fist','grip'): pts=[x*(1-hw)+y*hw for x,y in zip(lay,pts)]
    S.path(pts,np.array([.0205,.019,.0165,.0145][:len(pts)])*s,jm.PINK*.4+col*.6,.008)
    if kind!='fist': [S.ell(c,(.0095*s,.0035*s,.0105*s),jm.LIGHT*1.2,k=.002,R=R) for c,R in tips]      # nails
    return pc+inner*.030*s+d*.02*s
def fabric():
    """Woven cotton in the cloth's own coordinates, with a stitched hem."""
    s=N('fabric'); c=s.attr('Col').outputs['Color']; q=s.attr('rest').outputs['Vector']; h=s.attr('hem').outputs['Fac']; x=s.n('SeparateXYZ',{0:q}).outputs; w=lambda k:s.math('ADD',s.math('SINE',s.math('MULTIPLY',s.math('ADD',x[0],s.math('MULTIPLY',x[1],.7)),k)),s.math('SINE',s.math('MULTIPLY',s.math('ADD',x[2],s.math('MULTIPLY',x[1],.2)),k)))
    seam=s.math('MULTIPLY',s.ramp(h,.016,.019,0,1),s.ramp(h,.020,.023,1,0)); base=s.mix(s.ramp(s.noise(6,4,q),.40,.75,0,.30),c,s.mix(1.,c,(.70,.68,.74),'MULTIPLY')); s.p(Base_Color=s.mix(s.math('MULTIPLY',seam,.55),base,s.mix(1.,c,(.45,.42,.45),'MULTIPLY')),Roughness=.88,Sheen_Weight=.35,Sheen_Roughness=.4,Subsurface_Weight=.05)
    s.bump(s.math('ADD',s.math('ADD',s.math('MULTIPLY',w(2100.),.05),s.math('MULTIPLY',s.noise(18,5,q,.62,.8),1.5)),s.math('MULTIPLY',seam,-1.2)),.45,.0055); return s.m
def leather():
    s=N('leather'); c=s.attr('Col').outputs['Color']; s.p(Base_Color=s.mix(s.ramp(s.noise(12,4),.45,.8,0,.25),c,s.mix(1.,c,(1.6,1.5,1.4),'MULTIPLY')),Roughness=s.ramp(s.noise(30,3),.3,.7,.32,.50),Coat_Weight=.15); s.bump(s.n('TexVoronoi',{'Scale':120.,'Vector':s.n('TexCoord').outputs['Object']}).outputs[0],.12,.003); return s.m
def silk():
    s=N('silk'); c=s.attr('Col').outputs['Color']; s.p(Base_Color=c,Roughness=.45,Sheen_Weight=.4,Anisotropic=.5); s.bump(s.noise(90,3),.2,.003); return s.m
def varnish():
    s=N('varnish'); c=s.attr('Col').outputs['Color']; s.p(Base_Color=c,Roughness=.4,Coat_Weight=.4); s.bump(s.noise(60,3),.15,.004); return s.m
class Figure:
    def __init__(s,look=None,hat='cap'):
        s.look=look or {}; s.girth=1.; s.M=jm.mats(); s.M['varnish']=varnish(); s.M['fabric']=fabric(); s.M['leather']=leather(); s.M['silk']=silk();
        if s.look: s.M['guesthair']=jm.strand('guesthair',*s.look['hair'],.34)
        s.root=bpy.data.objects.new('figure',None); bpy.context.collection.objects.link(s.root)
        s.h=(s.look.get('head') or jm.head)(s.M,**({'hat':hat} if not s.look.get('head') else {'look':s.look})); s.h.parent=s.root; s.tmp=[]; s.pts={}; s.rest={}
    def objs(s): return [o for o in bpy.data.objects if o.parent in(s.root,s.h)]
    def add(s,o): o.parent=s.root; s.tmp.append(o); return o
    def pose(s,name,o,lid=None,br=0.):
        act=name; name=name.split('-')[0]; g=o.get('girth',1.)
        if g!=s.girth: s.girth=g; s.__dict__.pop('G',None)      # another waistline: the clothes are cut again
        br=o.get('br',br); hx=o.get('hx',0.)
        for x in s.tmp:
            m=x.data; hc=x.type=='CURVES'; bpy.data.objects.remove(x)
            if m and m.users==0: (bpy.data.hair_curves if hc else bpy.data.meshes).remove(m)
        fl='hand' in o; hw=o.get('hand',1.); ss=lambda v,a,b:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))      # a flowing set: every switch below becomes a gradual change
        s.tmp=[]; SK,PINK,LIGHT=jm.SK,jm.PINK,jm.LIGHT; skb=s.look.get('shirt') is None; F=FACE.get(name,{}); kind=HANDS.get(name,'relax'); rot2=o.get('rot') or 0
        if name in STANCE and not o.get('hx'): hx=.020; o=dict(o,hx=hx,roll=o.get('roll',0.)-1.8)
        lean=o['lean']; RL=rot((0,1,0),o.get('roll',0.))@rot((1,0,0),np.degrees(lean)); sitting=o['hip']>-15; lay=o.get('lay',0.)      # 0 sitting up, 1 flat on his back exactly as in the pose lie
        U=lambda x,y,z: RL@V(x,y,z-.50); RE=RL
        # ---- legs first: they decide where the ground is
        legs=[]
        for q,(a,b) in((-1,o['rl']),(1,o['ll'])):
            out=(.06+.04*ss(o['hip'],-32,-12) if fl else .10 if sitting else .06); hip=V(q*.098,0,.0); kn=hip+fwd(a,q*out)*.225; an=kn+fwd(b,q*.03)*.240; kn=kn-V(hx*.5,0,0); an=an-V(hx,0,0)      # hips over one foot, both feet where they were
            fa=np.clip(b+np.pi/2,.75,3.0); Rz=rot((0,0,1),np.degrees(q*(.30+.18*o['feet']*(q>0) if fl else .30 if q<0 or name not in STANCE else .48))); fd=Rz@fwd(fa); up=Rz@V(0,-np.sin(fa-np.pi/2),np.cos(fa-np.pi/2)); up=unit(up-fd*(up@fd)); legs.append((q,hip,kn,an,fd,up,b))
        low=min(min((an-up*.075)[2],(an-up*.05+fd*.19)[2]) for _,_,_,an,fd,up,_ in legs)
        if sitting or fl: low=min(low,-.185) if name!='lie' else low
        # ---- skin
        S=SDF((-.75,-.95,-.62),(.75,.75,1.15),.0062); lk=s.look; dirs={}; arms=[]
        for q,(a,b) in((-1,o['ra']),(1,o['la'])):
            if name=='fist' and q<0: a,b=a+.45*hw,b+.30*hw       # keep the raised fist clear of his face
            rest=abs(a)<.22 and abs(b)<.35                  # hanging arms: a little bend, a little away from the body, never quite alike
            rw=(1-ss(abs(a),.18,.55))*(1-ss(abs(b),.30,.80)) if fl else float(rest); a,b=a-rw*(.05+.05*(q>0)),b+rw*(.20+.10*(q>0))
            reach=max(0,np.sin(a)); up2=max(0,-np.cos(a)); o1=q*(.20+.16*reach-.05*up2+(.22*ss(-a,.12,.42)*(1-lay) if fl else .22 if a<-.3 else 0)+.05*rw)
            inn=-.42*max(0,np.sin(b)) if abs(np.sin(b))>.5 and name not in('wave','jacks','startled','yoga','stretch','point','lie') else .06
            if fl:      # the way the forearm crosses the body: the hanging arm's and the pose's, blended by hw
                hip_=ss(-a,.12,.42)*ss(b,.1,.5); in_=lambda free:(lambda w:(.06*(1-w)-.42*max(0,np.sin(b))*w)*(1-hip_)-.55*hip_)(0. if free else ss(abs(np.sin(b)),.30,.70)); mine=-.75 if name=='cross' else -.62 if name in('facepalm','phone','scratch') and q<0 else in_(name in('wave','jacks','startled','yoga','stretch','point','lie')); inn=(in_(False)*(1-hw)+mine*hw)*(1-lay)+.06*lay
            if name=='cross' and not fl: inn=-.75
            if a<-.3 and b>.3 and not fl: inn=-.55      # hand on hip
            if name in('facepalm','phone','scratch') and q<0 and not fl: inn=-.62
            fb=fwd(b,q*inn if inn>0 else -q*abs(inn)); dirs[q]=(fwd(a,o1),fb); arms.append((q,a,b,inn,fb))
        K=s.skel(lean,o.get('roll',0.),dirs,{q:(hip,kn,an) for q,hip,kn,an,*_ in legs},o.get('shrug',0.),br)
        s.K=K; s.body(S,K); arms_,arms=arms,[]
        if skb: S.ell(U(0,-.292,.735),(.016,.02,.02),PINK*.5,k=.016,op='sub')
        for q,a,b,inn,fb in arms_:
            sh,el,wr=K['arm'][q]; arms.append((q,sh,el,wr,fb))
            inner=in0=V(-q,0,.0)-.35*fwd(b+np.pi/2)*-1
            if kind=='grip': inner=V(-q*.6,0,0)+fwd(b+np.pi/2)*.8*1.
            if name in('lookout',): inner=V(0,0,-1)
            if name in('wave','jacks','startled') : inner=V(-q*.2,-1,0)
            if name in('facepalm','scratch') and q<0: inner=V(.3,.9,-.2)
            if fl: inner=in0*(1-hw)+inner*hw+V(0,-.02*(1-lay),0)
            k2=kind if (q<0 or name in('wave','startled','jacks','stretch','yoga','clap','shake','crouch','dizzy','fish','reel','cast','sweep','read','scope','carve','dance','juggle')) else 'relax'
            hp=hand(S,wr,fb,inner,k2,SK,hw=hw if fl else 1.)
            if q<0: s.pts['hand']=hp; s.pts['hdir']=fb
            if q<0 and name=='uke': f0=fwd(1.5,q*inn if inn>0 else -q*abs(inn)); s.pts['strum']=el+f0*.235+f0*float((hp-wr)@fb)     # where the strumming hand rests: the ukulele hangs here and stays put
            else: s.pts['hand2']=hp
        shoe=s.look.get('shoe'); SH=SDF((-.75,-.95,-.62),(.75,.75,.30),.0062) if shoe else S
        for q,hip,kn,an,fd,up,b in legs:
            if not shoe: [S.ell(an+unit(np.cross(fd,up))*e*.030-up*.012,(.013,.015,.015),SK,k=.012) for e in(-1,1)]     # ankle bones
            sd=unit(np.cross(fd,up)); F_=lambda x,y,z:an+sd*x+fd*(-y)+up*(z-.075); BR=np.stack([sd,-fd,up],1)
            if shoe:       # welted shoes: upper, toe cap, sole and heel, laces
                c1=lin(shoe); SH.ell(F_(0,.030,.045),(.046,.050,.045),c1,k=.03,R=BR); SH.path([F_(0,.012,.085),F_(0,-.08,.052),F_(0,-.15,.036)],[.040,.045,.042],c1,.03); SH.ell(F_(0,-.170,.032),(.058,.060,.034),c1,k=.025,R=BR); SH.path([F_(-.040,-.135,.056),F_(0,-.128,.074),F_(.040,-.135,.056)],[.004]*3,c1*.6,.004)
                SH.ell(F_(0,-.155,.007),(.063,.082,.013),c1*.22+.02,k=.004,R=BR); SH.ell(F_(0,.022,.010),(.049,.052,.016),c1*.22+.02,k=.004,R=BR); SH.ell(F_(0,-.06,.008),(.040,.075,.012),c1*.22+.02,k=.004,R=BR)
                [SH.path([F_(-.022,y,z),F_(0,y-.004,z+.010),F_(.022,y,z)],[.0042]*3,c1*.45+.03,.002) for y,z in((-.045,.096),(-.070,.088),(-.094,.080))]
                continue
            c1=SK; c2=PINK*.45+SK*.55
            S.ell(F_(0,.028,.035),(.042,.045,.037),c1,k=.03,R=BR); S.path([F_(0,0,.06),F_(0,-.09,.042),F_(0,-.15,.032)],[.040,.043,.040],c1,.03); S.ell(F_(0,-.145,.028),(.064,.045,.025),c1,k=.025,R=BR)
            if True:
                g=1 if sd[0]*q>0 else -1       # big toe on the inside
                for i in range(5):
                    x=-g*(.050-.0245*i); r=[.027,.0185,.0175,.0165,.0155][i]; y=[-.195,-.200,-.190,-.176,-.158][i]
                    S.cone(F_(x*.95,-.15,.027),F_(x*1.12,y,r*.95),r*.85,r,c2,.007); S.ell(F_(x*1.12,y-r*.55,r*1.75),(r*.55,r*.55,r*.24),LIGHT*1.25,k=.003,R=BR)
        s.add(S.mesh('skin',s.M['skin']))
        if shoe: s.add(SH.mesh('shoes',s.M['leather'],.4))
        # ---- chest hair, shirt
        if skb:
            jm.rng=np.random.default_rng(21); CH=[]; g=jm.rng
            for i in range(26):
                x=g.normal(0,.045); z=.955+g.normal(0,.035); y=-.148+abs(x)*.12-(.97-z)*.12; j=g.normal(0,1,2)
                CH.append(([U(x,y+.012,z),U(x+.012*j[0],y-.016,z-.004),U(x+.02*j[0],y-.012,z-.026)],[.0055,.0055,.003]))
            s.add(jm.strands('chesthair',s.M['bodyhair'],jm.grow(CH,5,np.random.default_rng(6),8,.004,.3),.0007))
        s.lay=lay; s.clothes(name)
        s.root.rotation_mode='XYZ'
        head=U(0,-.045,1.315)
        s.h.location=head; s.pts['head']=head
        nod=np.degrees(lean*.55+o['head']*.8); s.h.rotation_mode='XYZ'; hy=-30-28*lay if name!='lie' else -58
        if name in('facepalm',): nod+=12*hw
        s.h.rotation_euler=np.radians((3+nod+o.get('nod',0),3+o.get('roll',0)*.4,hy+o.get('turn',0))); s.sway(o.get('sway',0.))
        L=(o['lid'] if o.get('lid') is not None else F.get('lid',.05)) if lid is None else lid; s.tmp+=jm.eyes(s.M,s.h,o.get('look') or F.get('look',(10,4)),L)
        s.pts['low']=low; s.pts['seat']=V(0,.05,-.185); s.pts['heel']=min((an-up*.075 for _,_,_,an,_,up,_ in legs),key=lambda v:v[1])
        s.legs=legs; s.arms=arms; s.pts.pop('tip',None)
        if o.get('rod') is not None: s.rod(o['rod'])
        if name=='uke' and hw>.4: s.uke()
    def skel(s,lean,roll,dirs,leg,shrug=0.,br=0.):
        """Joint positions. dirs: arm directions per side; leg: (hip, knee, ankle) per side."""
        RL=rot((0,1,0),roll)@rot((1,0,0),np.degrees(lean)); U=lambda x,y,z: RL@V(x,y,z-.50); K=dict(lean=lean,roll=roll,RL=RL,U=U,arm={},leg=leg,dirs=dirs,shrug=shrug,br=br); B={'trunk':(U(0,0,.62),U(0,0,1.02))}
        for q in(-1,1):
            sh=U(q*(.196 if s.look.get('bust') else .216),0,1.040+.045*shrug); el=sh+dirs[q][0]*.250; K['arm'][q]=(sh,el,el+dirs[q][1]*.235); B['ua%d'%q]=(sh,el); B['fa%d'%q]=(el,K['arm'][q][2]); B['th%d'%q]=leg[q][:2]; B['sh%d'%q]=leg[q][1:]
        K['bones']=B; return K
    def neutral(s):
        """Arms out and legs apart: the stance clothes are cut in."""
        d=lambda x,y,z:unit(V(x,y,z)); return s.skel(0.,0.,{q:(d(q*.75,-.05,-.75),d(q*.70,-.12,-.75)) for q in(-1,1)},{q:(V(q*.098,0,0),V(q*.150,-.02,-.222),V(q*.185,.0,-.460)) for q in(-1,1)})
    def between(s,K):
        A=s.neutral()
        def at(t):
            if t>=1: return K
            sl=cloth.slerp; leg={}
            for q in(-1,1):
                h0,k0,a0=A['leg'][q]; h,k,a=K['leg'][q]; hp=h0+(h-h0)*t; kn=hp+sl(k0-h0,k-h,t)*np.linalg.norm(k-h); leg[q]=(hp,kn,kn+sl(a0-k0,a-k,t)*np.linalg.norm(a-k))
            return s.skel(K['lean']*t,K['roll']*t,{q:tuple(sl(A['dirs'][q][i],K['dirs'][q][i],t) for i in(0,1)) for q in(-1,1)},leg,K['shrug']*t,K['br']*t)
        return A,at
    def body(s,S,K):
        """The body under the clothes, without hands and feet."""
        SK,PINK,LIGHT=jm.SK,jm.PINK,jm.LIGHT; U=K['U']; RE=K['RL']; be=s.look.get('belly',s.girth); bu=s.look.get('bust',0); br=K['br']; bx=.165+.067*be; byy=.130+.102*be
        S.ell(U(0,.0,.965),(.178 if bu else .192,.132,.150),SK,k=.05,R=RE); S.ell(U(0,-.05*be-.006*br,.755),(bx+.005*br,byy+.007*br,.215+.003*br),SK*.6+LIGHT*.4,k=.10,R=RE)
        S.ell(V(0,.0,.02),(.19,.17,.13),SK,k=.05); S.cone(U(0,.005,1.02),U(0,-.012,1.2),.082,.080 if bu else .086,SK,k=.05)
        for q in(-1,1):
            sh,el,wr=K['arm'][q]; ax=unit(el-sh); S.cone(U(q*.040,.020,1.115),sh+RE@V(-q*.02,.012,.010),.052,.046,SK,k=.04)      # neck runs down into the shoulder
            if bu: S.ell(U(q*.082,-.095,.935),(.076*bu,.072*bu,.074*bu),SK,k=.05,R=RE)
            else: S.ell(U(q*.085,-.092,.960),(.088,.050,.058),SK,k=.045,R=RE); S.ell(U(q*.105,-.146,.938),(.014,.010,.014),lin('#b8523f') if not s.look else SK,k=.012); S.path([U(q*.020,-.100,1.062),U(q*.100,-.098,1.074),U(q*.170,-.040,1.066)],[.012,.012,.010],SK,.030)      # chest, collar bone
            fl=np.clip(.35+.65*be,0,1); S.ell(U(q*(.150+.035*fl),-.01*fl,.72),(.052*fl,.09*fl,.065),SK,k=.06,R=RE)
            if be<.45: [S.ell(U(q*.040,-.128-.02*be,z),(.034,.016,.026),SK*.6+LIGHT*.4,k=.018,R=RE) for z in(.85,.785,.72)]      # so that is where they were
            side=unit(np.cross(ax,V(0,1,.01))); fr=np.cross(side,ax); Q=np.stack([side,fr,ax],1); t=.86 if bu else 1.; red=PINK*.55+SK*.45 if not s.look else SK
            S.ell(sh+ax*.045,(.058*t,.062*t,.082),red,k=.035,R=Q)                       # shoulder muscle
            S.path(bez([sh,sh*.5+el*.5+V(q*.008,.006,0),el],5),np.array([.050,.052,.048,.042,.038])*t,SK,.025); mid=sh*.45+el*.55; S.ell(mid-fr*.014*np.sign(fr[1]+1e-9),(.036*t,.034*t,.070),SK,k=.03,R=Q)
            fa=unit(wr-el); S.path(bez([el,el*.62+wr*.38+V(q*.008,.006,0),wr],6),np.array([.037,.047,.046,.039,.031,.027])*t,SK,.02); S.ell(el+unit(el*2-sh-wr+V(0,1e-4,0))*.020,(.020,)*3,PINK*.6+SK*.4,k=.028)
            hip,kn,an=K['leg'][q]; b=unit(an-kn); back=unit(V(0,1,0)-b*b[1]+V(0,1e-4,0)); S.path([hip,hip*.5+kn*.5,kn],[.094,.077,.055],SK,.03); S.path([kn,kn*.72+an*.28+back*.012,kn*.45+an*.55+back*.008,an],[.047,.050,.042,.031],SK,.02); S.ell(kn*.70+an*.30+back*.026,(.034,.030,.058),SK,k=.03)
            S.ell(kn+unit((kn-hip)-(an-kn)+V(0,-1e-3,0))*.026,(.031,.027,.034),PINK*.7+SK*.3,k=.025)
    def tailor(s):
        """Cut this person's clothes once, in the neutral stance."""
        lk=s.look; A=s.neutral(); U=A['U']; G=s.G={}; be=lk.get('belly',s.girth); arm=lambda q:A['arm'][q]; leg=lambda q:A['leg'][q]; smin=lambda a,b,k:np.minimum(a,b)
        def along(v,a,b): return (v-a)@unit(b-a)
        lim=.215 if lk.get('long_legs') else .205
        def bottoms(v):
            z=v[:,2]; q=np.where(v[:,0]<0,-1,1); out=z-(.128+.16*np.clip(v[:,1],-.2,.2)); low=np.full(len(v),-9.)
            for k in(-1,1):
                h,kn,an=leg(k); m=q==k
                if lk.get('long_legs'): d=along(v,kn,an)-(np.linalg.norm(an-kn)-.085)
                else:
                    d=along(v,h,kn)-lim; ax=unit(kn-h); e=unit(np.cross(ax,V(1,0,.01))); f=np.cross(ax,e); w=v-h; a=np.arctan2(w@f,w@e)
                    if not lk: d=d-.012*np.sin(a*7)-.009*np.sin(a*17+1)-.006*np.sin(a*31)
                low[m]=d[m]
            hand=np.abs(v[:,0])-.34-(.0 if not lk.get('long_legs') else .06)
            return np.maximum(np.maximum(out,low),hand)
        G['bottoms']=cloth.Garment(s.body,A,bottoms,off=.022 if not lk.get('long_legs') else .018,ease=(.05,.10) if lk.get('long_legs') else (.08,.07),pin=lambda v:np.clip((v[:,2]-(.085+.16*np.clip(v[:,1],-.2,.2)))/.03,0,1))
        if lk.get('shirt'):
            sl=1.0 if lk.get('sleeves') else .62
            def top(v):
                z=v[:,2]; d=(.055 if not lk.get('long_legs') else .075)-z; d=np.maximum(d,np.where(np.abs(v[:,0])<.15,z+.5-1.108-.34*v[:,1],-1))
                for q in(-1,1):
                    sh,el,wr=arm(q); a=along(v,sh,el); on=np.linalg.norm(v-sh-np.clip(a,0,.5)[:,None]*unit(el-sh),axis=1)<.105
                    e=(a-.250*sl) if sl<1 else along(v,el,wr)-.205
                    d=np.where(on,np.maximum(d,e),d)
                return d
            tight=bool(lk.get('vest')); G['top']=cloth.Garment(s.body,A,top,off=.016 if tight else .021,ease=(.01,.03) if tight else (.07,.17),gap=lambda v:.0045+.024*np.clip((.165-v[:,2])/.02,0,1)*(np.abs(v[:,0])<.30),pin=lambda v:np.where(np.abs(v[:,0])<.15,np.clip((v[:,2]+.5-1.075-.34*v[:,1])/.03,0,1),0)*.8)
    def clothes(s,name):
        lk=s.look; y=np.pi/2*getattr(s,'lay',0.); grav=V(0,1,-.05) if name=='lie' else V(0,np.sin(y),-np.cos(y)-.05*np.sin(y))
        if not hasattr(s,'G'): s.tailor()
        A,at=s.between(s.K); g=s.G['bottoms']; x=g.drape(at,grav); c=lin(lk.get('shorts','#b9935a')); n=len(x); C=np.tile(c,(n,1))
        o=s.add(g.mesh(x,'shorts',s.M['fabric' if lk else 'cloth'],C)); s.cx={'bottoms':x}
        if not lk:
            r=np.random.default_rng(9); rim=[i for i in g.rim if g.v0[i][2]<0]; t=np.linspace(0,1,7)[:,None]; pick=[rim[i] for i in r.choice(len(rim),620)]
            s.add(jm.strands('fray',s.M['thread'],[x[i]+V(0,.0,0)+(V(0,0,-.9)+grav*.2)*r.uniform(.010,.045)*t+V(*r.normal(0,.010,2),0)*np.sin(3*t+r.uniform(0,3))*t for i in pick],.0010))
            s.rope()
        if 'top' in s.G:
            g=s.G['top']; x=g.drape(at,grav); s.cx['top']=x; v=g.v0; C=np.tile(lin(lk['shirt']),(len(v),1)); z=v[:,2]+.5
            for b in lk.get('bands',[]): k=np.clip((b[1]+.004-np.abs(z-b[0]))/.008,0,1)[:,None]; C=C*(1-k)+lin(b[2])*k
            if lk.get('print'):
                a_,b_=[lin(q) for q in lk['print']]; f=np.sin(v[:,0]*34+np.sin(v[:,2]*20))*np.cos(v[:,2]*34+v[:,1]*17); C[f>.52]=a_; C[f>.80]=b_; C[f<-.72]=lin('#f3ead2')
            s.add(g.mesh(x,'shirt',s.M['fabric'],C)); s.extras(x,g)
    def rope(s):
        RL=s.K['RL']; n=110; BL=SDF((-.32,-.36,-.10),(.32,.32,.32),.0044)
        f=lambda t,o:RL@V(np.cos(t)*(.222+.008*np.cos(t*44+o)),-.030+np.sin(t)*(.214+.008*np.cos(t*44+o)),.112+.040*np.sin(t)+.008*np.sin(t*44+o))
        for o in(0,np.pi): BL.path([f(t,o) for t in np.linspace(0,2*np.pi,n)],[.0095]*n,None,.002)
        c=RL@V(.02,-.258,.070); BL.ell(c,(.024,.017,.02),None,k=.006)
        for e in((-.02,-.285,.0),(.065,-.28,.015)): BL.path(bez([c,c+V(e[0]-.02,-.03,0),c+V(e[0]-.02,-.023,-.092)],7),[.0095]*6+[.013],None,.003)
        s.add(BL.mesh('belt',s.M['rope'],.4))
    def extras(s,x,g):
        """Collar, buttons, tie and life jacket."""
        lk=s.look; U=s.K['U']; RE=s.K['RL']
        n=RE@V(0,.10,1); bu=lk.get('bust',0); be=lk.get('belly',s.girth); v0=g.v0
        if lk.get('collar'):
            rim=np.array([i for i in g.rim if v0[i][2]+.5>.98 and abs(v0[i][0])<.16]); c0=x[rim].mean(0); ex,ey=RE[:,0],RE[:,1]; an=np.arctan2((x[rim]-c0)@ex,-(x[rim]-c0)@ey); od=np.argsort(an); an,rim=an[od],rim[od]
            th=np.concatenate([np.linspace(.10,np.pi,34),np.linspace(np.pi,2*np.pi-.10,34)[1:]]); tw=(th+np.pi)%(2*np.pi)-np.pi; P=np.stack([np.interp(tw,an,x[rim][:,k],period=2*np.pi) for k in range(3)],1); up=RE[:,2]; o_=P-c0; o_-=np.outer(o_@up,up); o_/=np.linalg.norm(o_,axis=1)[:,None]
            tip=np.exp(-(np.minimum(th,2*np.pi-th)/.42)**2); w=.034+.034*tip; rows=[P-o_*.002-up*.010,P-o_*.012+up*.020,P-o_*.010+up*.027,P+o_*.004+up*.024,P+o_*(.016+.006*tip)[:,None]-up*(w*.45)[:,None],P+o_*(.026+.012*tip)[:,None]-up*w[:,None]]; m=len(th)
            M_=mkmesh('collar',np.concatenate(rows),[(i*m+j,i*m+j+1,i*m+m+j+1,i*m+m+j) for i in range(5) for j in range(m-1)],s.M['fabric'],np.tile(lin(lk['shirt'])*1.02,(6*m,1)),attrs=dict(hem=np.ones(6*m)*.1)); a_=M_.data.attributes.new('rest','FLOAT_VECTOR','POINT'); a_.data.foreach_set('vector',np.concatenate(rows).astype(np.float32).ravel())
            for t_,k_ in(('SUBSURF',dict(levels=1,render_levels=2)),('SOLIDIFY',dict(thickness=.006))): md=M_.modifiers.new(t_,t_); [setattr(md,a,b) for a,b in k_.items()]
            s.add(M_)
            loc=(x-U(0,0,.5))@RE; front=lambda z0:x[(q_:=np.where((np.abs(loc[:,0])<.03)&(np.abs(loc[:,2]+.5-z0)<.03))[0])[np.argmin(loc[q_,1])]]*V(1,1,1); mid=lambda z0:(lambda p:p-ex*((p-U(0,0,.5))@ex))(front(z0)); fw=-ey
            D=SDF(x.min(0)-.06,x.max(0)+.06,.0055)
            if lk.get('tie'):
                t=lin(lk['tie']); zs=np.linspace(1.045,.66,14); pt=[mid(z)+fw*.013 for z in zs]
                for i in range(13):
                    a,b=pt[i],pt[i+1]
                    if np.linalg.norm(b-a)<.004: b=a-RE[:,2]*.02      # two neighbours that found the same button of the shirt
                    ax=unit(b-a); sd=ex; nn=np.cross(ax,sd); wd=.016+.021*np.clip((i-1)/9,0,1)*(1 if i<12 else .45); D.ell((a+b)/2,(wd,.0075,np.linalg.norm(b-a)*.85),t,k=.016,R=np.stack([sd,nn,ax],1))
                D.ell(mid(1.055)+fw*.018,(.023,.014,.020),t*.9,k=.004,R=RE); s.add(D.mesh('tie',s.M['silk'],.5))
            else: [D.ell(mid(z)+fw*.007,(.0095,.0045,.0095),lin('#f4efe4'),k=.001,R=RE) for z in(1.0,.93,.86,.79,.72)]; s.add(D.mesh('buttons',s.M['varnish'],.2))
        arms=[(q,*s.K['arm'][q],0) for q in(-1,1)]
        if lk.get('vest'):             # a foam life jacket, zipped up, with webbing and reflective tape
            c=lin(lk['vest']); J=SDF((-.45,-.55,-.10),(.45,.45,.85),.006); o=.030; tr=.195 if bu else .212
            J.ell(U(0,0,.965),(tr+o*.8,.158+o+.02*bool(bu),.175),c,k=.05,R=RE); J.ell(U(0,-.05*be,.80),(.183+.067*be+o,.148+.102*be+o+.012*bool(bu),.215),c,k=.12,R=RE)
            if bu: [J.ell(U(q*.075,-.105,.93),(.082*bu+.02,.080*bu+.02,.082*bu+.02),c,k=.06,R=RE) for q in(-1,1)]
            J.ell(U(0,-.02,1.17),(.105,.115,.085),c,k=.02,op='sub'); J.path([U(0,-.40,1.12),U(0,-.40,1.00)],[.075,.012],c,.02,'sub'); J.path([U(0,-.17,1.12),U(0,-.20,1.00)],[.070,.012],c,.02,'sub')
            for q,sh,el,wr,fb in arms: J.ell(sh,(.090,)*3,c,k=.015,op='sub')
            pl=lambda z0:(lambda p0:(lambda x,y,z:(x-p0[0])*n[0]+(y-p0[1])*n[1]+(z-p0[2])*n[2]))(U(0,0,z0)); lo_=pl(.655); J.field(lambda x,y,z:lo_(x,y,z),c*.7,.012,'sub')
            for z0 in(.72,.84): w_=pl(z0); J.field(lambda x,y,z:np.abs(w_(x,y,z))-.015,lin('#1d2026'),.004,'paint')
            w2=pl(.945); J.field(lambda x,y,z:np.abs(w2(x,y,z))-.013,lin('#f1f3ec'),.004,'paint'); fy=-.05*be-(.148+.102*be)-o-.012*bool(bu)
            J.path([U(0,fy*.90,1.0),U(0,fy,.86),U(0,fy,.74),U(0,fy*.96,.66)],[.0065]*4,lin('#2a2d33'),.004); [J.ell(U(0,fy-.004,z0),(.030,.016,.019),lin('#2a2d33'),k=.004,R=RE) for z0 in(.72,.84)]
            s.add(J.mesh('vest',s.M['fabric'],.6))
    def sway(s,a):
        """Swing the loose end of a beard or long hair; it trails behind the head."""
        for o in s.h.children:
            if not re.match('beard|hair',o.name) or o.type not in('MESH','CURVES'): continue
            d=o.data; v,k=(d.vertices,'co') if o.type=='MESH' else (d.position_data,'vector'); b=s.rest.get(o.name)
            if b is None: b=np.empty(len(v)*3,np.float32); v.foreach_get(k,b); s.rest[o.name]=b
            p=b.reshape(-1,3).copy(); w=np.clip((-.13-p[:,2])/.30,0,1)**1.3; p[:,0]+=a*2.2*w; p[:,2]+=abs(a)*.25*w; v.foreach_set(k,p.ravel()); d.update_tag()
    def rod(s,a):
        h=s.pts['hand']; ob,tip,_=jm.rod(s.M,unit(V(-.10,-np.sin(a),np.cos(a))),h,h,.20,1.32,1.6); s.add(ob); s.pts['tip']=tip
    def uke(s):
        """A battered little ukulele across the belly, neck to his left hand."""
        A=s.pts['strum']; B=s.pts['hand2']; ax=B-A; ax[1]*=.4; ax=unit(ax+V(.25,0,.10)); n=unit(V(0,-1,.12)-ax*(V(0,-1,.12)@ax)); e=np.cross(ax,n); R=np.stack([ax,e,n],1); c=A-n*.045+ax*.02; P=lambda x,y,z=0:c+ax*x+e*y+n*z
        S=SDF(c-.62,c+.62,.0055); W=lin('#b06a2c'); S.ell(P(-.02,0),(.115,.105,.040),W,k=.01,R=R); S.ell(P(.115,0),(.085,.080,.038),W,k=.03,R=R)
        S.cone(P(.06,0,.05),P(.06,0,.020),.036,.036,lin('#20120a'),.003,'sub'); S.path([P(.15,0,.026),P(.42,0,.026)],[.021,.017],lin('#5b3215'),.004); S.ell(P(.46,0,.022),(.050,.034,.014),lin('#7a4520'),k=.008,R=R); S.path([P(-.085,-.035,.040),P(-.085,.035,.040)],[.008,.008],lin('#3a1f0e'),.003)
        for i in(-1,1):
            for x in(.44,.48): S.ell(P(x,i*.042,.022),(.010,.012,.008),lin('#e9e2cf'),k=.002,R=R)
        s.add(S.mesh('uke',s.M['varnish'],.4)); t=np.linspace(0,1,3)[:,None]
        s.add(jm.strands('strings',s.M['white'],[P(-.085,y,.050)*(1-t)+P(.43,y*.7,.046)*t for y in(-.013,-.0045,.0045,.013)],.0016))
