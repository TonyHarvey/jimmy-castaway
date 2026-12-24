"""Turn the packed pictures into the game's asset files. usage: build.py ASSETSDIR
A set comes from lit/ (every light, see relight.py) when it is there, otherwise from out/.
manifest.js    Jimmy, visitors, items by day (anything not rendered in 3D yet is kept from the existing manifest)
xmas.js        Jimmy in his Santa hat, loaded in December only
act-*.js       in-between poses, glances and weight shifts (not loaded on the light setting)
scene-*.js     the island and sea by day, dusk, night and night with the campfire, loaded when that light is needed
lit-<l>-*.js   the people and things at dusk (d), by moonlight (n) and by the campfire (f), loaded when that light is needed"""
import sys,os,json,base64,glob; HERE=os.path.dirname(os.path.abspath(__file__)); A=sys.argv[1]; DIRS=[os.path.join(HERE,d) for d in(os.environ.get('LIT','lit'),'out')]      # LIT: another folder to take the new pictures from, for tests
at=lambda n:next((d for d in DIRS if os.path.exists(os.path.join(d,n+'.json'))),None); has=lambda n:at(n) is not None; load=lambda n:json.load(open(os.path.join(at(n),n+'.json')))
def uri(d,f): return 'data:image/%s;base64,'%f.rsplit('.',1)[1]+base64.b64encode(open(os.path.join(d,f),'rb').read()).decode()
J=lambda x:json.dumps(x,separators=(',',':'))
def write(f,t): open(os.path.join(A,f),'w').write(t); print(f,round(len(t)/1e6,2),'MB')
LIT={}      # part -> light -> name -> pictures
def sprites(n,part=None,sub=None):
    d,D=load(n),at(n)
    for m,s in d.items():
        s['src']=uri(D,s['src'])
        for k in('shr','shl','key','shy','shz','shd','she','shn','shm','shfa','shfb'):
            if k in s: s[k]['src']=uri(D,s[k]['src'])
        for w,q in s.pop('lit',{}).items():
            if w=='y': s['src']=uri(D,q['src']); continue
            g=LIT.setdefault(part,{}).setdefault(w[0],{}); g=g.setdefault(sub,{}) if sub else g; g.setdefault(m,{})[w]=uri(D,q['src'])
    return d
for f in glob.glob(os.path.join(A,'lit-*.js')): os.remove(f)
p=os.path.join(A,'manifest.js'); t=open(p).read(); M=json.loads(t[t.index('{'):t.rindex('}')+1])
if has('jimmy'): M['jimmy']['poses'].update(sprites('jimmy','jimmy')); M['jimmy'].pop('xmas',None); M['jimmy']['xmasFile']='xmas.js'; M['items'].pop('hat_xmas',None)
if has('jimmyx'): write('xmas.js','window.JIMMY_XMAS='+J(sprites('jimmyx','jimmyx'))+';\n')
for n in('visitors','items'):
    if has(n): M[n].update(sprites(n,'things'))
if has('blaze'): M['items'].update(sprites('blaze'))
# the acting between and inside the poses, loaded once the scene is up
ACT=[]; names=sorted({os.path.basename(f)[6:-5] for d in DIRS for f in glob.glob(d+'/guest-*.json')})
for n,f in(('jimmy','act-jimmy.js'),('jimmyx','act-xmas.js')):
    if has(n+'act'): write(f,'(window.JIMMY_ACTS=window.JIMMY_ACTS||{}).%s=%s;\n'%(n,J(sprites(n+'act',n+'act')))); ACT.append(f)
ga={g[:-3]:sprites('guest-'+g,'guestsact',g[:-3]) for g in names if g.endswith('act')}
if ga: write('act-guests.js','(window.JIMMY_ACTS=window.JIMMY_ACTS||{}).guests=%s;\n'%J(ga)); ACT.append('act-guests.js')
if ACT: M['acts']=ACT
g={n:sprites('guest-'+n,'guests',n) for n in names if not n.endswith('act')}
if g: M['guests']=g
sc=[k for k in('day','dusk','night','nightfire') if has(k)]; M['scenes']=[k for k in sc if k!='nightfire']; M['layers']={}
for k in sc:
    m,D=load(k),at(k)
    for l in m['layers'].values(): l['src']=uri(D,l['src'])
    o=os.path.join(DIRS[1],k+'.json')      # the sky is painted apart (clouds.py), so it always comes from out/
    if D!=DIRS[1] and os.path.exists(o):
        for n,l in json.load(open(o))['layers'].items():
            if n.startswith(('cloud','cirrus','milky','moon')): m['layers'][n]=dict(l,src=uri(DIRS[1],l['src']))
    x='avif' if os.path.exists(os.path.join(D,k+'-sea00.avif')) else 'webp'
    m['sea']=[uri(D,'%s-sea%02d.%s'%(k,i,x)) for i in range(m['sea'])]; write('scene-%s.js'%k,'(window.JIMMY_SCENE=window.JIMMY_SCENE||{})[%s]=%s;\n'%(J(k),J(m)))
for part,q in LIT.items():
    for w,d in q.items(): write('lit-%s-%s.js'%(w,part),'(window.JIMMY_LIT=window.JIMMY_LIT||{})[%s]=%s;\n'%(J(w+'-'+part),J(d)))
M.pop('lit',None)
if has('nightfire'): M['lit']=True
write('manifest.js','/* Rendered art for Jimmy Castaway. Built by art/3d/build.py; the page also works without it. */\nwindow.JIMMY_ASSETS='+J(M)+';\n')
