"""Everyone else on the island: heads, clothes and the poses each one needs. All invented characters."""
import numpy as np, bpy
import jimmy as jm, figure
from sdf import *
LOOKS=dict(
 brenda=dict(skin='#d98a63',pink='#cf4f3c',light='#e8ab86',hair=('#b98a4e','#e8c98a'),style='bob',hat='hard',glasses=1,lips='#b3202a',nose=.72,shirt='#dcea1e',sleeves=1,bands=[(.70,.024,'#d9dde0'),(.86,.024,'#d9dde0')],shorts='#27304c',long_legs=1,shoe='#1c1a1c',belly=.62,bust=1),
 giles=dict(skin='#dc8f6c',pink='#d1493c',light='#edb497',hair=('#2a1a10','#6a4526'),style='quiff',nose=.95,collar=1,shirt='#f0a9ba',sleeves=1,shorts='#e6dcc0',long_legs=1,shoe='#6b3a1c',belly=.42),
 noor=dict(iris=('#24120a','#5a3018','#9a6236'),skin='#7a4a2e',pink='#7f3b2a',light='#85523a',hair=('#0d0907','#2c1e15'),style='afro',lips='#8a3634',nose=.80,earring='#f2b632',shirt='#1f8f88',print=('#f4c02e','#e4572e'),sleeves=1,vest='#ff7414',shorts='#2f4a6b',long_legs=1,shoe='#d9d3c6',belly=.36,bust=.8),
 eli=dict(iris=('#24120a','#5a3018','#9a6236'),skin='#5f3824',pink='#5f2b20',light='#694029',hair=('#0c0806','#241812'),style='afro',afro=.80,beard=.45,nose=.88,shirt='#e9e4d6',bands=[(.70,.018,'#2f6f9a'),(.80,.018,'#2f6f9a'),(.90,.018,'#2f6f9a')],vest='#ffa21a',shorts='#5d4a36',long_legs=1,shoe='#2b2622',belly=.40),
 dave=dict(skin='#e0906a',pink='#d8452f',light='#eeb492',hair=('#3a2414','#6e4a2a'),style='crop',tash=1,nose=1.08,shirt='#f0b91f',shorts='#2466ad',belly=.90),
 sandra=dict(skin='#dc8a60',pink='#d1503c',light='#eab08a',hair=('#c9962f','#f6dc8e'),style='long',lips='#c3203a',nose=.68,shirt='#e0405f',shorts='#e0405f',belly=.45,bust=1),
 smug1=dict(skin='#c9805a',pink='#a94433',light='#d99a72',hair=('#0f0b08','#33261c'),style='crop',beard=.9,hat='beanie',shades=1,nose=1.05,shirt='#23262d',sleeves=1,shorts='#1b1d22',long_legs=1,shoe='#0e0e10',belly=.60),
 smug2=dict(skin='#b8714a',pink='#9c4030',light='#cb8b62',hair=('#1a110b','#3f2d20'),style='crop',hat='beanie',hatcol='#3b2c55',tash=1,nose=.9,shirt='#35294a',sleeves=1,shorts='#1b1d22',long_legs=1,shoe='#0e0e10',belly=.30),
 gary=dict(skin='#dd9474',pink='#d8503f',light='#eebba0',hair=('#6a6a6c','#b9b9bc'),style='bald',glasses=1,nose=1.0,shirt='#eef1f4',sleeves=1,collar=1,tie='#a11f2c',shorts='#2b3444',long_legs=1,shoe='#151417',belly=.85))
POSES={'guest-'+k:v.split() for k,v in dict(brenda='stand walk read hold sit lookup lookout throw cross point startled',giles='stand walk point hold startled fist slump cross',noor='stand walk read hold sit point',eli='stand walk sit hold',dave='stand walk cross slump wave',sandra='stand walk sit wave',smug1='stand walk crouch hold',smug2='stand walk crouch hold',gary='stand walk cross').items()}
def head(M,look):
    L=look; SK,PINK,LIGHT=jm.SK,jm.PINK,jm.LIGHT; g=np.random.default_rng(12); jm.rng=np.random.default_rng(8); jm.STR.clear(); fem=L.get('bust'); ns=L.get('nose',1.); lo,hi=[lin(c) for c in L['hair']]
    P=bpy.data.objects.new('head',None); bpy.context.collection.objects.link(P); parts=[]; S=SDF((-.33,-.36,-.3),(.33,.28,.3),.004)
    S.ell((0,0,.03),(.182,.182,.2),SK); S.ell((0,-.045,-.09),(.128 if fem else .152,.135,.128),SK,k=.08); S.ell((0,-.125,-.185),(.042 if fem else .066,.045,.038),SK,k=.05)     # chin
    for q in(-1,1):
        S.ell((q*.095,-.135,-.035),(.056,.047,.047),PINK*.55+SK*.45,k=.05); S.ell((q*.19,.015,.005),(.020,.040,.055),SK,k=.02,R=rot((0,0,1),q*22)); S.ell((q*.2,-.002,.008),(.012,.022,.034),PINK,k=.012,op='sub',R=rot((0,0,1),q*22))
        S.ell((q*.07,-.165,.045),(.05,.035,.045),SK*.92,k=.03,op='sub'); S.ell((q*.075,-.163,.1),(.058,.028,.020),SK,k=.03)
        S.path(bez([(q*.052,-.195,-.022),(q*.090,-.182,-.045),(q*.096,-.165,-.085)],6),[.003,.005,.005,.005,.004,.002],SK*.82,.012,'sub')
        S.ell((q*.034*ns,-.195,-.020),(.022*ns,.026*ns,.020*ns),PINK*.6+SK*.4,k=.018)
    S.ell((0,-.18,.04),(.020,.032,.05),SK,k=.03); S.ell((0,-.205-.022*ns,-.010),(.044*ns,.048*ns,.040*ns),PINK*.7+SK*.3,k=.03)
    lip=lin(L['lips']) if L.get('lips') else PINK*.8+SK*.2; w=.052 if fem else .062; r=.0105 if L.get('lips') else .008
    S.path(bez([(-w,-.158,-.098),(-w*.4,-.196,-.116),(w*.4,-.196,-.114),(w*1.05,-.158,-.090)],12),[r*.4]+[r]*10+[r*.4],lip,.005); S.path(bez([(-w*.95,-.166,-.097),(0,-.206,-.108),(w*.95,-.166,-.090)],10),[.0035]*10,lip*.25,.003,'sub')
    parts.append(S.mesh('face',M['skin'])); B=SDF((-.36,-.36,-.62),(.36,.36,.36),.0046); locks=[]
    def lk(p,r,h=None):
        h=g.random() if h is None else h; pts=bez(p,10); t=np.linspace(0,1,10); rs=r*np.maximum(.12,(np.sin(np.pi*(.28+.72*t))**.75)); B.path(pts,rs*.86,(lo*(1-h)+hi*h)*.55,.0045); locks.append((pts,rs))
    st=L['style']; hat=L.get('hat')
    if st in('bob','long'):
        ln=.30 if st=='bob' else .47; B.ell((0,.022,.055),(.196,.192,.190),lo*.6,k=.02)
        B.field(lambda x,y,z:np.maximum(np.maximum(np.sqrt((x/.150)**2+((z+.02)/.175)**2)*.15-.15,y+.02),-10),None,.02,'sub')
        for i in range(62):
            q=1 if i%2 else -1; u=(i//2)/30; th=q*(.78+2.32*u); x,y=np.sin(th),-np.cos(th); j=g.normal(0,1,4); p0=V(q*.012+x*.05,-.03+.05*u,.235); s=1.02+.05*g.random()
            lk([p0,V(x*.200*s,y*.200*s+.01,.20),V(x*.216*s,y*.206*s+.015,.02),V(x*.200*s+.012*j[0],y*.190*s+.02,.10-ln*.62),V(x*(.226 if st=='long' else .222)*s,y*.215*s+.025,.11-ln*.92),V(x*.120*s+.012*j[1],y*.14+.030,.12-ln*(1.05+.05*j[2]))],.031)
        for q in(-1,1):
            for i in range(5): lk([V(-.05,-.10,.215),V(-.05+q*.09,-.185,.20-.01*i),V(q*(.185+.004*i),-.135+.03*i,.12-.02*i),V(q*(.205+.004*i),-.08+.03*i,.0)],.024)
    elif st=='quiff':
        B.ell((0,.03,.075),(.190,.180,.165),lo*.6,k=.02); B.field(lambda x,y,z:np.maximum(np.sqrt((x/.150)**2+((z+.01)/.150)**2)*.15-.15,y+.02),None,.02,'sub')
        for i in range(16): x=(i-7.5)*.020; j=g.normal(0,1,3); lk([V(x*.95,-.115,.185),V(x*1.05,-.215,.250+.006*j[0]),V(x+.03,-.13,.330+.01*j[1]),V(x+.045,.04,.285),V(x+.02,.14,.17)],.028)
        for q in(-1,1):
            for i in range(12): th=q*(1.25+.15*i); x,y=np.sin(th),-np.cos(th); lk([V(x*.17,y*.17,.19),V(x*.205,y*.20,.12),V(x*.200,y*.205+.01,.03),V(x*.180,y*.19+.01,-.05-.01*(i%3))],.026)
    elif st=='afro':        # short springy curls all over a rounded shape
        a_=L.get('afro',1.); R_=(.268*a_,.252*a_,.245*a_); C_=V(0,.045*a_**2,.03+.075*a_); B.ell(C_,V(*R_)*.93,lo*.6,k=.02); B.field(lambda x,y,z:np.maximum(np.sqrt((x/.158)**2+((z+.015)/.165)**2)*.15-.15,y+.03),None,.02,'sub')
        for i in range(520):
            n=g.normal(0,1,3); n/=np.linalg.norm(n); q=C_+n*V(*R_)*.93
            if n[2]<-.72 or (q[1]<-.02 and (q[0]/.165)**2+((q[2]+.015)/.175)**2<1): continue
            t=np.cross(n,g.normal(0,1,3)); t/=np.linalg.norm(t); u=np.cross(n,t); lk([q,q+n*.018+t*.018,q+n*.030+u*.018,q+n*.034-t*.012,q+n*.022-u*.010],.019)
    else:
        if st=='crop': B.ell((0,.025,.075),(.190,.185,.165),lo*.6,k=.02); B.field(lambda x,y,z:np.maximum(np.sqrt((x/.152)**2+((z+.012)/.150)**2)*.15-.15,y+.02),None,.02,'sub')
        for i in range(260 if st=='crop' else 60):
            th=g.uniform(-np.pi,np.pi); el=np.arcsin(g.uniform(.12 if abs(th)<1.25 else -.22,1)) if st=='crop' else g.uniform(-.25,.45); 
            if abs(th)<(1.02 if st=='crop' else 1.35) and el<(.30+.10*np.cos(th*3)+.10*g.random() if st=='crop' else 9): continue
            n=V(np.sin(th)*np.cos(el),-np.cos(th)*np.cos(el),np.sin(el)); p=n*V(.186,.182,.172)+V(0,.02,.065); t=np.cross(n,V(1,.2,0)); t/=np.linalg.norm(t); lk([p-n*.01,p+n*.012+t*.02,p+n*.016+t*.05,p+n*.008+t*.075],.021)
    bd=L.get('beard')
    if bd:
        B.ell((0,-.05,-.13),(.152,.130,.105),lo*.7,k=.03); B.field(lambda x,y,z:np.maximum(np.sqrt((x/.078)**2+((z+.085)/.042)**2)*.07-.07,y+.05),None,.02,'sub'); B.ell((0,0,.03),(.187,.187,.17),None,k=.01,op='sub')
        for i in range(90):
            th=g.uniform(-1.75,1.75); z=g.uniform(-.225,-.05); 
            if abs(th)<.55 and z>-.135: continue
            r=.165-.35*max(-.12-z,0); p=V(np.sin(th)*r*.95,-np.cos(th)*r*.92-.035,z); lk([p*.98,p+V(p[0]*.12,-.012,-.015),p+V(p[0]*.10,-.010,-.035*bd-.01),p+V(0,0,-.075*bd-.012)],.020)
    if bd or L.get('tash'):
        for q in(-1,1):
            for i in range(6): u=i/5; p0=V(q*(.004+.02*u),-.216+.010*u,-.066-.010*u); lk([p0,p0+V(q*.03,-.016,.006-.012*u),p0+V(q*.055,.008,-.016-.014*u),p0+V(q*(.080-.01*u),.03,-.026-.03*u)],.016)
    for q in(-1,1):
        for i in range(6): u=i/5; p0=V(q*(.024+.080*u),-.196+.028*u,.112+(.016 if fem else .008)*np.sin(u*3)); lk([p0,p0+V(q*.016,-.012,.010),p0+V(q*.040,-.002,.006-.018*u)],.0065 if fem else .015)
    if L.get('earring'):
        E_=SDF((-.26,-.10,-.16),(.26,.10,.02),.003); [E_.path([(q*.208+.0,.004+.026*np.sin(a),-.082-.026*np.cos(a)) for a in np.linspace(0,6.2832,20)],[.0055]*20,lin(L['earring']),.002) for q in(-1,1)]; parts.append(E_.mesh('earring',M['varnish'],.3))
    parts.append(B.mesh('hairbase',M['hair'],.5)); parts.append(jm.strands('hair',M['guesthair'],(lambda H:jm.tuck(H,.098,.185) if hat else H)(jm.grow(locks,110 if st in('bob','long') else 75,np.random.default_rng(5),14,.0022 if st in('bob','long') else .004,.035 if st in('bob','long') else .08)),.00072))
    if hat=='hard':
        W=lin('#f2f2ee'); H=SDF((-.32,-.42,.02),(.32,.34,.42),.0042); H.field(lambda x,y,z:np.maximum(np.abs((np.sqrt((x/.225)**2+((y-.015)/.235)**2+((z-.125)/.185)**2)-1)*.2)-.007,-(z-.125)),W,.004); H.path([(0,-.21,.18),(0,-.12,.285),(0,.02,.318),(0,.15,.275),(0,.24,.17)],[.020,.022,.022,.022,.018],W,.012)
        for q in(-1,1): H.path([(q*.075,-.18,.20),(q*.08,-.09,.275),(q*.08,.02,.298),(q*.08,.13,.262)],[.010,.012,.012,.010],W,.010)
        H.field(lambda x,y,z:np.maximum(np.abs(z-.128-.10*np.minimum(y+.1,0)*-.6)-.006,(np.sqrt((x/.236)**2+((y-.0)/np.where(y<0,.315,.250))**2)-1)*.23),W,.006); h_=H.mesh('hard',M['varnish']); h_.scale=(1.05,1.05,1.05); h_.location=(0,0,-.004); parts.append(h_)
    if hat=='beanie':
        W=lin(L.get('hatcol','#1a1c22')); H=SDF((-.30,-.30,.02),(.30,.32,.44),.0042); H.field(lambda x,y,z:np.maximum(((np.sqrt((x/.212)**2+((y-.018)/.214)**2+((z-.13)/.205)**2)-1)*.2)+.004*np.cos(np.arctan2(x,y-.018)*40),-(z-.105)),W,.004)
        t=np.linspace(0,6.2832,48); H.path([(np.sin(a)*.208,.016-np.cos(a)*.212,.118) for a in t],[.030]*48,W*1.25,.006); parts.append(H.mesh('beanie',M['fabric']))
    if L.get('glasses') or L.get('shades'):
        G=SDF((-.27,-.30,-.05),(.27,.10,.16),.0026); F=lin('#2a1c1c' if L.get('glasses') else '#0b0b0d'); sh=L.get('shades')
        for q in(-1,1):
            c=V(q*.068,-.216,.050); t=np.linspace(0,6.2832,30); G.path([c+V(np.cos(a)*.056,abs(np.cos(a))*.004,np.sin(a)*(.044 if sh else .050)) for a in t],[.0052]*30,F,.002); G.path([c+V(q*.055,.004,.012),(q*.198,-.10,.055),(q*.205,.03,.035)],[.005]*3,F,.002)
            if sh: G.ell(c,(.054,.006,.043),F,k=.002)
        G.path([(-.014,-.222,.055),(0,-.232,.062),(.014,-.222,.055)],[.005]*3,F,.002); parts.append(G.mesh('specs',M['varnish'],.4))
    for o in parts: o.parent=P
    return P
def make(who):
    k=who.replace('guest-',''); L=dict(LOOKS[k]); jm.LASH=1.5 if L.get('bust') else .75; jm.IRIS=L.get('iris',jm.IRIS); jm.SK,jm.PINK,jm.LIGHT=lin(L['skin']),lin(L['pink']),lin(L['light']); L['head']=head; return figure.Figure(L)
