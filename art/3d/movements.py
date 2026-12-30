"""Add the flowing movements, the facing maps for the live light and Pinch's hat to a finished assets folder. usage: movements.py ASSETS FILMDIR [THINGSDIR]
flow-<who>.js      somebody's movements by day, with their shadows
lit-<l>-f<who>.js  the same at dusk (d), by moonlight (n), by the campfire (f), and which way everything faces (m)
lit-m-things.js    which way the boats, the crab and the rest face (THINGSDIR/visitors.json with nm)
The old in-between pictures (act-jimmy.js, act-guests.js and their lights) go: the new movements replace them."""
import sys,os,json,base64,glob; A,F=sys.argv[1:3]; T=sys.argv[3] if len(sys.argv)>3 else None; W={}
def uri(d,f):
    p=os.path.join(d,f); return 'data:%s;base64,'%('video/ivf' if f.endswith('.ivf') else 'image/'+f.rsplit('.',1)[1])+base64.b64encode(open(p,'rb').read()).decode()
J=lambda x:json.dumps(x,separators=(',',':'))
def write(f,t): open(os.path.join(A,f),'w').write(t); k=f.split('-')[0]+('-'+f.split('-')[1] if f[:3]=='lit' else ''); W[k]=W.get(k,0)+len(t)*.75/1e6; print('%-28s %6.2f MB'%(f,len(t)*.75/1e6))
def lits(part,L):
    for w,d in L.items(): write('lit-%s-%s.js'%(w,part),'(window.JIMMY_LIT=window.JIMMY_LIT||{})[%s]=%s;\n'%(J(w+'-'+part),J(d)))
for f in glob.glob(A+'/flow-*.js')+glob.glob(A+'/lit-?-f*.js')+glob.glob(A+'/lit-m-*.js'): os.remove(f)
p=os.path.join(A,'manifest.js'); t=open(p).read(); i=t.index('{',t.index('JIMMY_ASSETS')); head=t[:i]; M=json.loads(t[i:t.rindex('}')+1]); who=[]
OLD=dict(walk=51.567,wave=40.1,uke=48.)      # rates for the test pictures of 30 Dec, which don't say
for f in sorted(glob.glob(F+'/*flow.json')):
    n=os.path.basename(f)[:-9].replace('guest-',''); d=json.load(open(f)); L={}
    for m,s in d.items():
        l=s.pop('lit',{}); s.pop('key',None); src=l['y']['src'] if 'y' in l else s['src']; nm=s.pop('nm',None) or l.get('nm',{}).get('src'); full='nm' in l
        s['src']=uri(F,src)
        if m in OLD and 'rate' not in s: s['rate']=OLD[m]
        if nm: L.setdefault('m',{})[m]=dict(m=uri(F,nm)); s['nz']=1 if full or 'dummy' in F else .5
        for w,q in l.items():
            if w not in('y','nm'): L.setdefault(w[0],{}).setdefault(m,{})[w]=uri(F,q['src'])
        for k in list(s):
            if k[:2]=='sh' and isinstance(s[k],dict): s[k]['src']=uri(F,s[k]['src'])
    write('flow-%s.js'%n,'(window.JIMMY_FLOW=window.JIMMY_FLOW||{}).%s=%s;\n'%(n,J(d))); lits('f'+n,L); who.append(n)
M['flow']=who
if os.environ.get('CRAB'):      # CRAB=../lit : Pinch, his new hat and his smoother walk, in every light
    C=os.environ['CRAB']; d=json.load(open(C+'/visitors.json')); X={}
    for m in 'crab crabwalk crabpinch pm pmwalk pmpinch pmpaper'.split():
        s=d[m]; l=s.pop('lit',{}); s.pop('key',None); s['src']=uri(C,l['y']['src'] if 'y' in l else s['src'])
        for k in list(s):
            if k[:2]=='sh' and isinstance(s[k],dict): s[k]['src']=uri(C,s[k]['src'])
        for w,q in l.items():
            if w not in('y','nm'): X.setdefault(w[0],{}).setdefault(m,{})[w]=uri(C,q['src'])
        print(m,M['visitors'].get(m,{}).get('frames'),'->',s['frames']); M['visitors'][m]=s
    for w,q in X.items():
        f=os.path.join(A,'lit-%s-things.js'%w); t2=open(f).read(); i=t2.index('=',t2.index('||{})'))+1; o=json.loads(t2[i:t2.rindex(';')]); o.update(q); open(f,'w').write(t2[:i]+J(o)+';\n')
if T:
    d=json.load(open(T+'/visitors.json')); L={}
    for m,s in d.items():
        q=s.get('lit',{}).get('nm')
        if q and m in M['visitors']: L[m]=dict(m=uri(T,q['src'])); assert (s.get('w'),s.get('h'),s.get('frames'))==tuple(M['visitors'][m].get(k) for k in('w','h','frames')),m
    lits('things',dict(m=L)); M['marks']=True
elif who: M['marks']=True
if who:
    for f in(['act-guests.js','lit-d-guestsact.js','lit-n-guestsact.js','lit-f-guestsact.js'] if len(who)>5 else []):
        if os.path.exists(os.path.join(A,f)): os.remove(os.path.join(A,f)); print('gone',f)
    KEEP=lambda n:n.endswith(('-slim','-round','-jab')) and n not in('walk-slim','dance-slim')      # the slimming jab has its own few pictures
    for f in(['act-jimmy.js','lit-d-jimmyact.js','lit-n-jimmyact.js','lit-f-jimmyact.js'] if 'jimmy' in who else [])+(['act-xmas.js','lit-d-jimmyxact.js','lit-n-jimmyxact.js','lit-f-jimmyxact.js'] if 'jimmyx' in who else []):
        q=os.path.join(A,f)
        if os.path.exists(q): t2=open(q).read(); i=t2.index('=',t2.index('||{})'))+1; d={k:v for k,v in json.loads(t2[i:t2.rindex(';')]).items() if KEEP(k)}; open(q,'w').write(t2[:i]+J(d)+';\n'); print(f,'kept',len(d),round(os.path.getsize(q)/1e6,1),'MB')
    M['acts']=[f for f in M.get('acts',[]) if os.path.exists(os.path.join(A,f))]
open(p,'w').write(head+J(M)+';\n'); print({k:round(v) for k,v in W.items()},'all assets',round(sum(os.path.getsize(f) for f in glob.glob(A+'/*'))/1e6),'MB')
