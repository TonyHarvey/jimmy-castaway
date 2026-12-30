"""Render queue. Runs on the PC with the graphics card: watches art/3d/queue/ on this branch, renders each new job, packs it and pushes the pictures.
A job is a small JSON file: {"runs":[{"set":"visitors","only":["whale","crab"]}]}. Only sets and names are read from it, never commands. A set can also be day, dusk or night: the sea and the beach in that light.
A job with "draft": 1 is a quick look: the pictures land in art/3d/draft/ and the finished art is left alone.
"lights": ["y","n"] also renders people and things in the other lights (relight.py). "proof": 1 packs everything afresh into art/3d/proof/ and leaves the finished art alone. "full": 1 does the same into art/3d/lit/, without the plain pictures nobody needs once every light has its own.
"test": 1 works like "full" but packs into art/3d/test/. Light "nm" is not a light but the way every surface faces, for lights the game adds itself.
usage: farm.py RAWDIR [hours]   (stops by itself after the time given, or when art/3d/queue/STOP appears)"""
import sys,os,re,json,glob,time,subprocess as sp
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); RAW=os.path.abspath(sys.argv[1]); END=time.time()+3600*float(sys.argv[2] if len(sys.argv)>2 else 3); Q=os.path.join(HERE,'queue'); OUT=os.path.join(HERE,'out'); os.makedirs(RAW,exist_ok=True)
ME=open(os.path.abspath(__file__),'rb').read(); MANY=int(os.environ.get('FARM_MANY') or max(4,min(6,(os.cpu_count() or 8)//2)))      # most of the work on a figure is cloth, on the processor, so several run side by side
def git(*a): r=sp.run(['git']+list(a),cwd=HERE,capture_output=True,text=True); return r.returncode==0,(r.stdout+r.stderr).strip()
def render(job,d):
    os.makedirs(d,exist_ok=True)
    procs=[]; bad=[]; lights=job.get('lights') or []; assert all(x in('y','d','n','fa','fb','nm') for x in lights)
    for n,r in enumerate(job['runs']):
        who=r['set']; only=r.get('only') or []; assert re.fullmatch(r'[a-z0-9-]+',who) and all(re.fullmatch(r'[a-z0-9_-]+',x) for x in only)
        e=dict(os.environ,SPPX='4'); e['LIGHTS']=','.join(lights); e['FULL']='1' if job.get('full') or job.get('test') or job.get('flow') else ''; job.get('draft') and e.update(SPPX='1.5',NOSH='1')
        if only: e['ONLY']=','.join(only)
        if job.get('pick'): e['PICK']=','.join(str(int(x)) for x in job['pick'])
        if job.get('q'): e['Q']=str(float(job['q']))
        e['FULL']='1' if lights and job.get('draft') else e['FULL']
        parts=int(r.get('parts',3)); f='props.py' if who in('visitors','items') else 'sprites.py'
        if who in('day','dusk','night','nightfire'):          # the sea in all its phases, and the island over it
            T=dict(TOD=who.replace('fire',''),FIRE='1' if 'fire' in who else '')
            for i in range(parts): procs.append((who,i,[sys.executable,os.path.join(HERE,'scene.py'),d,'sea',str(i),str(parts)],dict(e,**T)))
            procs.append((who,parts,[sys.executable,os.path.join(HERE,'scene.py'),d,'set' if job.get('proof') or job.get('full') else 'isle'],dict(e,**T) if job.get('proof') or job.get('full') else dict(e,**T,Q='1.7'))); continue
        for i in range(parts): procs.append((who,i,[sys.executable,os.path.join(HERE,f),d,who,str(i),str(parts)],e))
        if who=='flame': procs=[q for q in procs if q[0]!=who]; [procs.append((who,i,[sys.executable,os.path.join(HERE,'flame.py'),d,str(i),str(parts)],e)) for i in range(parts)]      # the campfire's flames
        if who=='cinematic':          # the path-traced test scene: a fixed number of pictures shared between the parts
            procs=[q for q in procs if q[0]!=who]; [procs.append((who,i,[sys.executable,os.path.join(HERE,'cinema.py'),d,str(i),str(parts)],{k:v for k,v in e.items() if k!='SPPX'})) for i in range(parts)]
    run=[]
    while procs or run:
        while procs and len(run)<MANY: who,i,c,e=procs.pop(0); L=os.path.join(d,'log-%s-%d.txt'%(who,i)); run.append((who,i,L,sp.Popen(c,env=e,cwd=HERE,stdout=open(L,'w'),stderr=sp.STDOUT)))
        time.sleep(1)
        for x in run[:]:
            if x[3].poll() is not None: run.remove(x); x[3].returncode and bad.append((x[0],x[1],open(x[2],errors='replace').read()[-600:]))
    if job['runs'][0]['set']=='cinematic': p=sp.run([sys.executable,os.path.join(HERE,'cinema.py'),d,'film'],capture_output=True,text=True); return bad+([('film',0,p.stderr[-600:])] if p.returncode else []),p.stdout[-300:]
    if job['runs'][0]['set']=='flame': o=os.path.join(HERE,'proof') if job.get('proof') else OUT; os.makedirs(o,exist_ok=True); p=sp.run([sys.executable,os.path.join(HERE,'flame.py'),d,'pack',o],capture_output=True,text=True); return bad,(p.stdout+p.stderr)[-300:]
    if job.get('draft'):
        T=os.path.join(HERE,'draft'); os.makedirs(T,exist_ok=True); n=0
        for w in sorted({r['set'] for r in job['runs']}):
            for f in glob.glob(os.path.join(d,w,'*.png')):
                if re.search(r'\.(s[rl]|k)\.png$',f): continue
                Image.open(f).convert('RGBA').save(os.path.join(T,'%s-%s.webp'%(w,os.path.basename(f)[:-4])),quality=90); n+=1
        return bad,'%d draft pictures'%n
    pf='flow' if job.get('flow') else 'test' if job.get('test') else 'proof' if job.get('proof') else 'lit' if job.get('full') else None; sets=sorted({r['set'] for r in job['runs']}); p=sp.run([sys.executable,os.path.join(HERE,'pack.py'),d,os.path.join(HERE,pf) if pf else OUT]+sets,env=dict(os.environ,MERGE='' if pf else '1',AVIF='1' if job.get('full') or job.get('test') or job.get('flow') else ''),capture_output=True,text=True); return bad,(p.stdout+p.stderr)[-800:]
while time.time()<END:
    ok,m=git('pull','--rebase','--autostash'); ok or print('pull:',m,flush=True)
    if os.path.exists(os.path.join(Q,'STOP')): print('stopped'); break
    if open(os.path.abspath(__file__),'rb').read()!=ME: print('farm.py has changed: starting again',flush=True); sp.Popen([sys.executable,os.path.abspath(__file__),RAW,'%.3f'%((END-time.time())/3600)],cwd=HERE); break
    todo=[f for f in sorted(glob.glob(Q+'/*.json')) if not os.path.exists(f[:-5]+'.done')]
    if not todo: time.sleep(15); continue
    f=todo[0]; n=os.path.basename(f)[:-5]; t=time.time(); print('job',n,flush=True)
    try: bad,m=render(json.load(open(f)),os.path.join(RAW,n))
    except Exception as x: bad,m=[('job',0,repr(x))],''
    open(f[:-5]+'.done','w').write(json.dumps(dict(seconds=round(time.time()-t),failed=bad,pack=m),indent=1)); git('add','-A',OUT,Q,os.path.join(HERE,'cinema'),*[x for x in[os.path.join(HERE,y) for y in('draft','proof','lit','test','flow')] if os.path.isdir(x)]); git('commit','-m','Render: '+n)
    for k in range(6):
        ok,m=git('push','origin','HEAD')
        if ok: break
        git('pull','--rebase','--autostash'); time.sleep(5)
    print('finished',n,round(time.time()-t),'s, failures:',len(bad),'' if ok else m,flush=True)
