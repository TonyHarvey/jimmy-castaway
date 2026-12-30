"""Turn raw renders into compact WebP files plus JSON. usage: pack.py RAW OUT name... (jimmy jimmyx brenda ... day dusk night)"""
import sys,os,glob,json; import numpy as np; from PIL import Image
RAW,OUT=sys.argv[1:3]; HERE=os.path.dirname(os.path.abspath(__file__)); POSES=json.load(open(HERE+'/poses.json')); os.makedirs(OUT,exist_ok=True)
from PIL import features
X='.avif' if os.environ.get('AVIF') and features.check('avif') else '.webp'
def save(im,f,q): im.save(os.path.join(OUT,f),'AVIF',quality=q-18,speed=int(os.environ.get('AVSPEED','5'))) if X=='.avif' else im.save(os.path.join(OUT,f),'WEBP',quality=q,method=6,alpha_quality=90,exact=False)
def plain(D,k): f='%s/%s.png'%(D,k); return f if os.path.exists(f) else '%s/%s.y.png'%(D,k)      # the day picture, by either name
def bbox(ims):
    a=np.max([np.asarray(i)[...,3] for i in ims],0)>4; r=np.where(a.any(1))[0]; c=np.where(a.any(0))[0]; return (int(c[0]),int(r[0]),int(c[-1])+1,int(r[-1])+1) if len(r) else None
def sheet(ims,b):      # frames side by side, on more than one row when the strip would be wider than WebP allows
    w,h=b[2]-b[0],b[3]-b[1]; c=max(1,min(len(ims),16000//w)); S=Image.new('RGBA',(w*c,h*-(-len(ims)//c))); [S.paste(i.crop(b),(k%c*w,k//c*h)) for k,i in enumerate(ims)]; return S
def shade(im):                       # the renderer's shadow is linear light; the canvas blends in display space
    a=np.asarray(im).astype(np.float32)[...,3]/255; a=np.clip((1-(1-a)**.42-.03)/.97,0,1); o=np.zeros(a.shape+(4,),np.uint8); o[...,:3]=(52,40,48); o[...,3]=a*255; return Image.fromarray(o,'RGBA')
LITQ=dict(y=84,d=80,n=80,fa=82,fb=82,nm=78)
def relit(s,D,ks,name,lay):      # the same pictures in the other lights: same size, same anchor
    for k,q in LITQ.items():
        if k=='y' and not os.path.exists('%s/%s.png'%(D,ks[0])): continue      # that is the plain picture already
        fs=['%s/%s.%s.png'%(D,x,k) for x in ks]
        if all(map(os.path.exists,fs)): s.setdefault('lit',{})[k]=dict(src='%s-%s'%(name,k)+X); save(lay([Image.open(f).convert('RGBA') for f in fs]),s['lit'][k]['src'],q)
def long_shade(im):      # a low light: the shadow runs out of the picture, so it thins out with distance
    a=np.asarray(im).astype(np.float32)[...,3]/255; w=a.shape[1]; q=np.abs(np.arange(w)/w-.5)*2; a=np.clip((1-(1-a)**.60)*1.27-.07,0,1)*np.clip((.97-q)/.62,0,1)**.8; o=np.zeros(a.shape+(4,),np.uint8); o[...,:3]=(46,40,62); o[...,3]=a*235; return Image.fromarray(o,'RGBA')
def tight(im,f,q): im.save(os.path.join(OUT,f),'AVIF',quality=q,speed=5)
def flowing(who):
    """The flowing movements (acts.flow). Pictures in passing (small) are kept a little smaller, shadows come once for every three pictures, and "nm" (which way he faces) at half size."""
    import acts; D=os.path.join(RAW,who); M={}; out={}; P_=acts.flow(who[:-4])
    for f in glob.glob(D+'/meta*.json'): M.update(json.load(open(f)))
    for n,p in P_.items():
        N=len(p['frames']); ks=['%s_%d'%(n,i) for i in range(N)]
        if not all(k in M for k in ks): (any(k in M for k in ks) and print('incomplete',n)); continue
        z=.8 if p.get('small') else 1.; o=lambda k,w:(lambda im:im if z==1 else im.resize((round(im.width*z),round(im.height*z)),Image.LANCZOS))(Image.open('%s/%s.%s.png'%(D,k,w)).convert('RGBA'))
        ims=[o(k,'y') for k in ks]; k=ims[0].width/300.; b=bbox(ims); b=(b[0],b[1],b[2]+(b[2]-b[0])%2,b[3]+(b[3]-b[1])%2); w,h=b[2]-b[0],b[3]-b[1]; px=lambda key,pt:[round((M[key][pt][0]+150)*k-b[0],1),round((M[key][pt][1]+130)*k-b[1],1)]
        s=dict(src='%s-%s'%(who,n)+X,frames=N,w=w,h=h,scale=round(1/k,5),head=[px(q,'head') for q in ks],hand=[px(q,'hand') for q in ks],anchor=[px(ks[0],'heel')[0],px(ks[0],'origin')[1]] if n.startswith('lie') else px(ks[0],'origin'),mode=p['mode'],lit={})
        if p.get('rate'): s['rate']=p['rate']
        if any('tip' in M[q] for q in ks): s['tip']=[px(q,'tip') if 'tip' in M[q] else None for q in ks]
        if p.get('seat'): s['seat']=[px(ks[0],'heel')[0],s['anchor'][1]]
        sm=6 if p.get('small') else 0; tight(sheet(ims,b),s['src'],60-sm)
        for l,q in dict(d=53,n=52,fa=51,fb=51).items():
            if os.path.exists('%s/%s.%s.png'%(D,ks[0],l)): s['lit'][l]=dict(src='%s-%s-%s'%(who,n,l)+X); tight(sheet([o(q_,l) for q_ in ks],b),s['lit'][l]['src'],q-sm)
        if os.path.exists('%s/%s.nm.png'%(D,ks[0])): c=[o(q_,'nm').crop(b).resize((w//2,h//2),Image.BOX) for q_ in ks]; s['nm']='%s-%s-nm'%(who,n)+X; tight(sheet(c,(0,0,w//2,h//2)),s['nm'],50)
        for side in('y','z','d','e','n','m','fa','fb'):
            fs=['%s/%s.s%s.png'%(D,q,side) for q in ks[::3]]
            if not all(map(os.path.exists,fs)): continue
            sh=[long_shade(Image.open(f).convert('RGBA')) for f in fs]; b2=bbox(sh)
            if b2: r=sh[0].width/300.; ax,ay=(s['anchor'][0]+b[0])/k*r-b2[0],(s['anchor'][1]+b[1])/k*r-b2[1]; s['sh'+side]=dict(src='%s-%s-s%s'%(who,n,side)+X,w=b2[2]-b2[0],h=b2[3]-b2[1],anchor=[round(ax,1),round(ay,1)],scale=round(1/r,5),step=3); save(sheet(sh,b2),s['sh'+side]['src'],60)
        out[n]=s
    J=os.path.join(OUT,who+'.json')
    if os.path.exists(J): old=json.load(open(J)); old.update(out); out=old
    json.dump(out,open(J,'w'))
def figure(who):
    D=os.path.join(RAW,who); M={}; out={}; P_=POSES
    if who.endswith('act'): import acts; P_=acts.poses(who[:-3])
    if who.endswith('flow'): import acts; P_=acts.flow(who[:-4])
    for f in glob.glob(D+'/meta*.json'): M.update(json.load(open(f)))
    for n,p in P_.items():
        N=len(p['frames']); ks=['%s_%d'%(n,i) for i in range(N)]
        if not all(k in M for k in ks): continue
        bl=n+'_b' in M; o=lambda k:Image.open(plain(D,k)).convert('RGBA'); ims=[o(k) for k in ks+([n+'_b'] if bl else [])]; k=ims[0].width/300.; b=bbox(ims); w,h=b[2]-b[0],b[3]-b[1]
        px=lambda key,pt:[round((M[key][pt][0]+150)*k-b[0],1),round((M[key][pt][1]+130)*k-b[1],1)]
        s=dict(src='%s-%s'%(who,n)+X,frames=N,w=w,h=h,scale=round(1/k,5),head=[px(q,'head') for q in ks],hand=[px(q,'hand') for q in ks])
        s['anchor']=[px(ks[0],'heel')[0],px(ks[0],'origin')[1]] if n.startswith('lie') else px(ks[0],'origin')
        if bl: s['blink']=1
        if 'tip' in M[ks[0]]: s['tip']=[px(q,'tip') for q in ks]
        if p.get('seat'): s['seat']=[px(ks[0],'heel')[0],s['anchor'][1]]
        for a in('fps','mode','bob','tilt'):
            if p.get(a): s[a]=p[a]
        save(sheet(ims,b),s['src'],78 if who.endswith(('act','flow')) else 86)
        relit(s,D,ks+([n+'_b'] if bl else []),'%s-%s'%(who,n),lambda l:sheet(l,b))
        fs=['%s/%s.k.png'%(D,q) for q in ks]      # the light from behind, small: it is soft and mostly black
        if all(map(os.path.exists,fs)):
            ky=[Image.open(f).convert('RGBA') for f in fs]; r=ky[0].width/300.; b3=(int(b[0]/k*r),int(b[1]/k*r),int(np.ceil(b[2]/k*r)),int(np.ceil(b[3]/k*r))); s['key']=dict(src='%s-%s-k'%(who,n)+X,w=b3[2]-b3[0],h=b3[3]-b3[1],anchor=[round((s['anchor'][0]+b[0])/k*r-b3[0],1),round((s['anchor'][1]+b[1])/k*r-b3[1],1)],scale=round(1/r,5)); save(sheet(ky,b3),s['key']['src'],62)
        for side in('r','l','y','z','d','e','n','m','fa','fb'):
            fs=['%s/%s.s%s.png'%(D,q,side) for q in ks]
            if not all(map(os.path.exists,fs)): continue
            sh=[(shade if side in 'rl' else long_shade)(Image.open(f).convert('RGBA')) for f in fs]; b2=bbox(sh)
            if b2: r=sh[0].width/300.; ax,ay=(s['anchor'][0]+b[0])/k*r-b2[0],(s['anchor'][1]+b[1])/k*r-b2[1]; s['sh'+side]=dict(src='%s-%s-s%s'%(who,n,side)+X,w=b2[2]-b2[0],h=b2[3]-b2[1],anchor=[round(ax,1),round(ay,1)],scale=round(1/r,5)); save(sheet(sh,b2),s['sh'+side]['src'],60)
        out[n]=s
    J=os.path.join(OUT,who+'.json')
    if os.environ.get('MERGE') and os.path.exists(J): old=json.load(open(J)); old.update(out); out=old     # MERGE=1: only some poses were rendered again
    json.dump(out,open(J,'w'))
def beach(tod):      # MERGE=1: new sea and island pictures for a scene that is already packed
    D=os.path.join(RAW,tod); J='%s/%s.json'%(OUT,tod); m=json.load(open(J)); fs=sorted(glob.glob(D+'/sea*.png')); assert len(fs)==32,len(fs)
    for n,f in enumerate(fs):
        im=Image.open(f); 
        if not n: a=np.asarray(im)[...,3]; t=int(np.argmax((a>250).mean(1)>.98)); u=1100/im.width; m['seabox']=[-550,round(-120+t*u,2),1100,round((im.height-t)*u,2)]
        save(im.convert('RGB').crop((0,t,im.width,im.height)),'%s-sea%02d'%(tod,n)+X,76)
    m['sea']=len(fs); isl=np.asarray(Image.open(D+'/island.png').convert('RGBA')).copy(); mk=np.asarray(Image.open(D+'/mask.png').convert('RGBA')).astype(np.float32); isl[...,3]=(isl[...,3]*np.clip(mk[...,0]/255,0,1)).astype(np.uint8)
    im=Image.fromarray(isl,'RGBA'); b=bbox([im]); u=720/im.width; m['layers']['island']=dict(src=tod+'-island'+X,x=round(-290+b[0]*u,2),y=round(-125+b[1]*u,2),w=round((b[2]-b[0])*u,2),h=round((b[3]-b[1])*u,2)); save(im.crop(b),tod+'-island'+X,86); json.dump(m,open(J,'w'))
def scene(tod):
    D=os.path.join(RAW,tod); m=json.load(open(D+'/set.json')); o=lambda n:Image.open('%s/%s.png'%(D,n)); L={}; n=0
    def put(name,im,x,y,u,q=84):
        b=bbox([im]); 
        if b: L[name]=dict(src='%s-%s'%(tod,name)+X,x=round(x+b[0]*u,2),y=round(y+b[1]*u,2),w=round((b[2]-b[0])*u,2),h=round((b[3]-b[1])*u,2)); save(im.crop(b),L[name]['src'],q)
    for f in sorted(glob.glob(D+'/sea*.png')):
        im=Image.open(f); a=np.asarray(im)[...,3]; t=int(np.argmax((a>250).mean(1)>.98)); u=1100/im.width; m['seabox']=[-550,round(-120+t*u,2),1100,round((im.height-t)*u,2)]; im=im.convert('RGB').crop((0,t,im.width,im.height))
        if tod=='nightfire':      # the fire only reaches the water round the beach: keep that part, with soft sides
            x0,x1=int(270/u),int(960/u); im=im.crop((x0,0,x1,im.height)).convert('RGBA'); m['seabox'][0]=round(x0*u-550,2); m['seabox'][2]=round((x1-x0)*u,2); q=np.arange(x1-x0)*u; im.putalpha(Image.fromarray(np.broadcast_to((np.clip(np.minimum(q,q[-1]-q)/60,0,1)*255).astype(np.uint8),(im.height,len(q))).copy()))
        save(im,'%s-sea%02d'%(tod,n)+X,78); n+=1
    m['sea']=n; u=1/m.pop('k')
    isl=np.asarray(o('island').convert('RGBA')).copy(); mk=np.asarray(o('mask').convert('RGBA')).astype(np.float32); isl[...,3]=(isl[...,3]*np.clip(mk[...,0]/255,0,1)).astype(np.uint8); put('island',Image.fromarray(isl,'RGBA'),-290,-125,u,86)
    put('far',o('far').convert('RGBA'),-550,-160,u); put('trunk',o('trunk').convert('RGBA'),*m['trunkbox'][:2],u,88)
    for f,(b,d) in m['fronds'].items(): put(f,o(f).convert('RGBA'),b[0],b[1],u)
    m['order']=[f for f,_ in sorted(m['fronds'].items(),key=lambda t:-t[1][1])]
    for c in m['clouds']: put(c,o(c).convert('RGBA'),0,0,u,82)
    del m['fronds'],m['trunkbox'],m['clouds']; m['layers']=L; json.dump(m,open('%s/%s.json'%(OUT,tod),'w'))
SKY=dict(cloud=(236,84),cirrus=(560,70),milky=(700,72),moon=(44,86))       # width in game units, quality
def skies():                                    # clouds.py and sky.py pictures (RAWDIR itself) go into the three scenes already packed
    for tod in('day','dusk','night'):
        J='%s/%s.json'%(OUT,tod); m=json.load(open(J)); L=m['layers']
        for n in[n for n in L if n.startswith('cloud')]: del L[n]
        for f in sorted(glob.glob('%s/%s-*.png'%(RAW,tod))):
            n=os.path.basename(f)[len(tod)+1:-4]; w,q=SKY[n.rstrip('0123456789')]; im=Image.open(f).convert('RGBA'); u=w/im.width
            if n.startswith('cloud'):
                a=np.asarray(im).astype(np.float32); d=1-a[...,:3].mean(-1,keepdims=True)/255; a[...,:3]=np.clip(a[...,:3]+d*(np.array((-14,4,30),np.float32) if tod=='day' else 0),0,255); im=Image.fromarray(a.astype(np.uint8),'RGBA')      # shade picks up the blue of the sky
            b=im.getchannel('A').point(lambda v:255 if v>3 else 0).getbbox(); im=im.crop(b); L[n]=dict(src='%s-%s'%(tod,n)+X,x=0,y=0,w=round(im.width*u,2),h=round(im.height*u,2)); save(im,L[n]['src'],q)
        json.dump(m,open(J,'w'))
def props(set_):
    D=os.path.join(RAW,set_); M={}; out={}
    for f in glob.glob(D+'/meta*.json'): M.update(json.load(open(f)))
    for n in sorted({k.rsplit('_',1)[0] for k in M}):
        N=M[n+'_0']['frames'] if n+'_0' in M else 0; ks=['%s_%d'%(n,i) for i in range(N)]
        if not N or not all(k in M for k in ks): print('incomplete',n); continue
        ims=[Image.open(plain(D,k)).convert('RGBA') for k in ks]; A=[M[k]['anchor'] for k in ks]; ax=max(int(np.ceil(a[0])) for a in A); ay=max(int(np.ceil(a[1])) for a in A)      # line frames up on their anchors
        w=max(ax-a[0]+i.width for a,i in zip(A,ims)); h=max(ay-a[1]+i.height for a,i in zip(A,ims)); C=[]
        def line(ims):
            C=[]
            for a,i in zip(A,ims): c=Image.new('RGBA',(int(w)+2,int(h)+2)); c.paste(i,(round(ax-a[0]),round(ay-a[1]))); C.append(c)
            return C
        C=line(ims); b=bbox(C); m=M[ks[0]]; s=dict(src='%s-%s'%(set_,n)+X,frames=N,w=b[2]-b[0],h=b[3]-b[1],anchor=[ax-b[0],ay-b[1]],scale=round(1/m['k'],5))
        for a in('fps','mode','label','tow'):
            if m.get(a): s[a]=m[a]
        save(sheet(C,b),s['src'],85); relit(s,D,ks,'%s-%s'%(set_,n),lambda l:sheet(line(l),b)); out[n]=s
    J=os.path.join(OUT,set_+'.json')
    if os.path.exists(J): old=json.load(open(J)); old.update(out); out=old
    json.dump(out,open(J,'w'))
if sys.argv[3:] and all(n.endswith('flow') for n in sys.argv[3:]):      # movements are packed as little films (film.py): everything rendered so far that has not been packed yet
    import subprocess; r=subprocess.run([sys.executable,os.path.join(HERE,'film.py'),os.path.dirname(os.path.normpath(RAW)),os.path.join(OUT,'film')],capture_output=True,text=True); print((r.stdout+r.stderr)[-1500:]); sys.exit(r.returncode)
for n in sys.argv[3:]: (skies() if n=='sky' else ((beach if os.environ.get('MERGE') else scene) if n in('day','dusk','night','nightfire') else props if n in('visitors','items') else flowing if n.endswith('flow') else figure)(n)); print('packed',n,flush=True)
