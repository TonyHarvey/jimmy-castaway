"""Render and pack everything named, several processes at once. usage: render_all.py RAW name... ; env SPPX (4 on a big GPU), JOBS (processes at once)"""
import sys,os,subprocess,time; HERE=os.path.dirname(os.path.abspath(__file__)); RAW=os.path.abspath(sys.argv[1]); J=int(os.environ.get('JOBS','3')); OUT=os.path.join(HERE,'out'); os.makedirs(RAW,exist_ok=True)
jobs=[]
for n in sys.argv[2:]:
    if n in('day','dusk','night'): jobs+=[(n,['scene.py',RAW,'set'],n+' 1.7'),(n,['scene.py',RAW,'sea','0','2'],n),(n,['scene.py',RAW,'sea','1','2'],n)]
    elif n in('visitors','items'): jobs+=[(n,['props.py',RAW,n,str(i),'5'],None) for i in range(5)]
    else: jobs+=[(n,['sprites.py',RAW,n,str(i),'3'],None) for i in range(3)]
run=[]; t=time.time(); bad=0; todo=list(enumerate(jobs))
while todo or run:
    while todo and len(run)<J:
        i,(n,a,tod)=todo.pop(0); e=dict(os.environ,**({'TOD':tod.split()[0],'Q':(tod+' 1').split()[1]} if tod else {})); log=open(os.path.join(RAW,'log%02d-%s.txt'%(i,n)),'w'); run.append((subprocess.Popen([sys.executable,os.path.join(HERE,a[0])]+a[1:],env=e,stdout=log,stderr=subprocess.STDOUT),n,i))
    time.sleep(1)
    for r in run[:]:
        if r[0].poll() is not None: run.remove(r); bad+=r[0].returncode!=0; print('done' if r[0].returncode==0 else 'FAILED',r[1],r[2],round(time.time()-t),'s',flush=True)
subprocess.run([sys.executable,os.path.join(HERE,'pack.py'),RAW,OUT]+sys.argv[2:],check=True); print('all packed',round(time.time()-t),'s, failures:',bad)
