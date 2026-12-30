"""Pack the flowing movements as little films instead of sheets of pictures: each picture only stores what changed since the one before, so they weigh a third to a half as much.
usage: film.py RAWPARENT OUT [workers]      RAWPARENT holds one folder per render job, each with <who>flow/<clip>_<n>.<light>.png and meta*.json
Every film (AV1, .ivf) holds a clip in one light: the colours, already multiplied by the see-through part, on top, and the see-through part below them as grey.
OUT/<who>.json says the same as pack.flowing's, except that src, lit and nm name films."""
import sys,os,glob,json,subprocess as sp,shutil,time; import numpy as np; from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
Q=dict(y=(19,5),d=(21,6),n=(21,6),fa=(21,6),fb=(21,6),nm=(30,6))
def exe():
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError: return shutil.which('ffmpeg')
def film(ims,f,q,p):
    w,h=ims[0].size; W,H=w+w%2,h+h%2; b=[]
    for im in ims:
        a=np.zeros((H,W,4),np.float32); a[:h,:w]=np.asarray(im.convert('RGBA')); c=a[...,:3]*(a[...,3:]/255); b.append(np.concatenate([c,np.repeat(a[...,3:],3,-1)]).round().astype(np.uint8).tobytes())
    r=sp.run([exe(),'-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','%dx%d'%(W,2*H),'-r','30','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-g','999','-c:v','libaom-av1','-crf',str(q),'-b:v','0','-cpu-used',str(p),'-row-mt','1','-threads','2','-pix_fmt','yuv420p','-f','ivf',f+'.tmp'],input=b''.join(b),stderr=sp.PIPE)
    if r.returncode: raise RuntimeError(r.stderr[-400:].decode(errors='replace'))
    os.replace(f+'.tmp',f)
def one(D,who,n,p,M,OUT):
    sys.argv=['pack.py',D,OUT]; from pack import bbox,sheet,long_shade
    N=len(p['frames']); ks=['%s_%d'%(n,i) for i in range(N)]; o=lambda k,w:Image.open('%s/%s.%s.png'%(D,k,w)).convert('RGBA'); ims=[o(k,'y') for k in ks]; k=ims[0].width/300.
    b=bbox(ims); b=(b[0],b[1],b[2]+(b[2]-b[0])%2,b[3]+(b[3]-b[1])%2); w,h=b[2]-b[0],b[3]-b[1]; px=lambda key,pt:[round((M[key][pt][0]+150)*k-b[0],1),round((M[key][pt][1]+130)*k-b[1],1)]
    s=dict(src='%s-%s.ivf'%(who,n),frames=N,w=w,h=h,scale=round(1/k,5),head=[px(q,'head') for q in ks],hand=[px(q,'hand') for q in ks],anchor=[px(ks[0],'heel')[0],px(ks[0],'origin')[1]] if n.startswith('lie') else px(ks[0],'origin'),mode=p['mode'],lit={})
    if p.get('rate'): s['rate']=p['rate']
    if any('tip' in M[q] for q in ks): s['tip']=[px(q,'tip') if 'tip' in M[q] else None for q in ks]
    if p.get('seat'): s['seat']=[px(ks[0],'heel')[0],s['anchor'][1]]
    film([i.crop(b) for i in ims],os.path.join(OUT,s['src']),*Q['y'])
    for l in('d','n','fa','fb'):
        if os.path.exists('%s/%s.%s.png'%(D,ks[0],l)): s['lit'][l]=dict(src='%s-%s-%s.ivf'%(who,n,l)); film([o(q,l).crop(b) for q in ks],os.path.join(OUT,s['lit'][l]['src']),*Q[l])
    if os.path.exists('%s/%s.nm.png'%(D,ks[0])): s['nm']='%s-%s-nm.ivf'%(who,n); film([o(q,'nm').crop(b).resize((w//2,h//2),Image.BOX) for q in ks],os.path.join(OUT,s['nm']),*Q['nm'])
    for side in('y','z','d','e','n','m','fa','fb'):
        fs=['%s/%s.s%s.png'%(D,q,side) for q in ks[::3]]
        if not all(map(os.path.exists,fs)): continue
        sh=[long_shade(Image.open(f).convert('RGBA')) for f in fs]; b2=bbox(sh)
        if b2: r=sh[0].width/300.; ax,ay=(s['anchor'][0]+b[0])/k*r-b2[0],(s['anchor'][1]+b[1])/k*r-b2[1]; f='%s-%s-s%s.avif'%(who,n,side); s['sh'+side]=dict(src=f,w=b2[2]-b2[0],h=b2[3]-b2[1],anchor=[round(ax,1),round(ay,1)],scale=round(1/r,5),step=3); sheet(sh,b2).save(os.path.join(OUT,f),'AVIF',quality=38,speed=5)
    return s
def clips(R):
    import acts; out=[]
    for D in sorted(glob.glob(os.path.join(R,'*','*flow'))):
        who=os.path.basename(D); M={}
        if '-film' in os.path.basename(os.path.dirname(D)): continue
        for f in glob.glob(D+'/meta*.json'): M.update(json.load(open(f)))
        for n,p in acts.flow(who[:-4]).items():
            if all('%s_%d'%(n,i) in M for i in range(len(p['frames']))): out.append((D,who,n,p,M))
    return out

if __name__=='__main__':
    R,OUT=sys.argv[1:3]; os.makedirs(OUT,exist_ok=True); many=int(sys.argv[3]) if len(sys.argv)>3 else max(3,(os.cpu_count() or 8)//3)
    if len(sys.argv)>4:      # one worker's share; anything already made from the same job is left alone
        i=int(sys.argv[4])
        for D,who,n,p,M in clips(R)[i::many]:
            t=os.path.join(OUT,'part-%s-%s.json'%(who,n)); src=os.path.basename(os.path.dirname(D))
            if os.path.exists(t) and json.load(open(t)).get('from')==src: continue
            s=one(D,who,n,p,M,OUT); json.dump(dict(s,**{'from':src}),open(t,'w')); print(who,n,flush=True)
        sys.exit()
    sys.argv=sys.argv[:3]; t0=time.time(); ps=[sp.Popen([sys.executable,os.path.abspath(__file__),R,OUT,str(many),str(i)],stdout=sp.DEVNULL,stderr=open(os.path.join(R,'film-%d.txt'%i),'w')) for i in range(many)]; bad=sum(p.wait()!=0 for p in ps); J={}
    for f in sorted(glob.glob(OUT+'/part-*.json')):
        who,n=os.path.basename(f)[5:-5].split('flow-',1); s=json.load(open(f)); s.pop('from',None); J.setdefault(who+'flow',{})[n]=s
    for w,d in J.items(): json.dump(d,open(os.path.join(OUT,w+'.json'),'w'))
    print('films:',{w:len(d) for w,d in J.items()},'workers that failed:',bad,round(sum(os.path.getsize(f) for f in glob.glob(OUT+'/*'))/1e6),'MB',round(time.time()-t0),'s')
    if bad: print('\n'.join(open(f,errors='replace').read()[-500:] for f in glob.glob(R+'/film-*.txt')))
