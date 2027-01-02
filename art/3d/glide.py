"""Work out how every part of a person moves from one breathing picture to the next, so the game can glide between them instead of showing both at once (which looks blurred).
usage: glide.py ASSETS [WHO,WHO...] [OUT]     reads ASSETS/flow-<who>.js, writes ASSETS/glide.js (or one part to OUT); needs numpy, opencv and ffmpeg
For each step i -> i+1 a small grid holds four bytes a cell: where things go (x, y) and where they came from (x, y), in 1/12 pixel, 128 = no movement."""
import sys,os,json,base64,struct,glob,subprocess as sp,numpy as np,cv2
CELL=12
def films(f):
    t=open(f).read(); return json.loads(t[t.index('={"')+1:].rstrip().rstrip(';'))
def pictures(u,w,h):
    b=base64.b64decode(u.split(',')[1]); W,H=struct.unpack('<HH',b[12:16])
    r=sp.run(['ffmpeg','-v','error','-f','ivf','-i','-','-vf','scale=in_color_matrix=bt709:in_range=tv','-f','rawvideo','-pix_fmt','rgb24','-'],input=b,stdout=sp.PIPE,check=True).stdout
    a=np.frombuffer(r,np.uint8).reshape(-1,H,W,3).astype(np.float32); c,m=a[:,:H//2][:,:h,:w],a[:,H//2:][:,:h,:w,1]
    return [cv2.cvtColor(np.clip(x+(255-y[...,None])*.5,0,255).astype(np.uint8),cv2.COLOR_RGB2GRAY) for x,y in zip(c,m)],m
def moves(p,q,a):
    d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setVariationalRefinementAlpha(40); d.setVariationalRefinementIterations(10); d.setFinestScale(1); d.setPatchSize(12)
    f=d.calc(p,q,None); m=(a>128)*(np.hypot(f[...,0],f[...,1])<9).astype(np.float32); m=m.astype(np.float32); w=cv2.GaussianBlur(m,(0,0),5)+1e-4
    f=np.stack([cv2.GaussianBlur(f[...,j]*m,(0,0),5)/w for j in(0,1)],-1); h,w=p.shape
    return cv2.resize(f,(max(2,round(w/CELL)),max(2,round(h/CELL))),interpolation=cv2.INTER_AREA)
def clip(n,s):
    g,a=pictures(s['src'],s['w'],s['h']); N=8 if n=='lie-rest' else 10; out=[]
    for i in range(N):
        j=i+1 if N==8 else (i+1)%10; out.append(np.concatenate([moves(g[i],g[j],a[i]),moves(g[j],g[i],a[j])],-1))
    o=np.stack(out); return dict(w=o.shape[2],h=o.shape[1],n=N,d=base64.b64encode(np.clip(np.round(o*12+128),0,255).astype(np.uint8).tobytes()).decode())
if __name__=='__main__':
    A=sys.argv[1]; who=sys.argv[2].split(',') if len(sys.argv)>2 else sorted(os.path.basename(f)[5:-3] for f in glob.glob(A+'/flow-*.js')); J={}
    for w in who: J[w]={n:clip(n,s) for n,s in films('%s/flow-%s.js'%(A,w)).items() if n.endswith('-rest')}; print(w,len(J[w]),flush=True)
    if len(sys.argv)>3: json.dump(J,open(sys.argv[3],'w'))
    else: open(A+'/glide.js','w').write('window.JIMMY_GLIDE='+json.dumps(J,separators=(',',':'))+';\n')
