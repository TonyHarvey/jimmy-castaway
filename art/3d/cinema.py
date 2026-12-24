"""The Cinematic test: one fully path-traced scene, an 8-second loop of Jimmy playing by the campfire at night. A test only, not part of the game.
Everything stands in one world, so the fire really lights the people, the palm and the sand, and every shadow is a real one.
usage: TOD=night cinema.py OUT [part parts] ; env Q=.5 SPP=64 ONLYF=0,60 CROP=left,right,bottom,top (0 to 1)
       cinema.py OUT film        joins the finished pictures into cinema/master.mp4"""
import sys,os,glob; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); os.environ['TOD']='night'
OUT=sys.argv[1]; D=os.path.join(OUT,'cinema'); os.makedirs(D,exist_ok=True); FPS,LEN=30,240; RW,RH=2560,1440
import bpy,numpy as np
def comp(f):
    """The painted night sky goes behind the picture, then the fire gets the soft bloom a lens would give it."""
    from PIL import Image,ImageFilter; a=Image.open(f); sky=Image.open(os.path.join(HERE,'cinema','sky.webp')).convert('RGB').resize(a.size,Image.LANCZOS); sky.paste(a,(0,0),a)
    F=Image.open(f.replace('.png','.fire.png')).convert('RGB'); F=np.asarray(F.filter(ImageFilter.GaussianBlur(1.6*F.width/2560)),np.float32)/255; thick,heat=F[...,0],F[...,1]/np.maximum(F[...,0],1e-3); al=1-np.exp(-thick*4.); k=np.clip(thick*.55+heat*.50-.06,0,1)      # flames: how much gas is in the way and how hot it is, turned into colour here
    pal=[(0,(150,18,4)),(.22,(226,58,8)),(.45,(255,124,20)),(.72,(255,190,58)),(1.,(255,240,176))]; col=np.stack([np.interp(k,[q for q,_ in pal],[c[i] for _,c in pal]) for i in range(3)],-1); al=al[...,None]; sky=Image.fromarray((np.asarray(sky,np.float32)*(1-al*.9)+col*al*.98).clip(0,255).astype(np.uint8))
    w,h=a.size; s=sky.resize((w//4,h//4),Image.BOX); hot=np.asarray(s,np.float32); lum=hot.max(2,keepdims=True); hot=hot*np.clip((lum-170)/85,0,1); g=sum(np.asarray(Image.fromarray(hot.astype(np.uint8)).filter(ImageFilter.GaussianBlur(r*w/2560)),np.float32)*k for r,k in((5,.16),(18,.18),(55,.30)))
    g=np.asarray(Image.fromarray(np.clip(g,0,255).astype(np.uint8)).resize((w,h),Image.BICUBIC),np.float32); b=np.asarray(sky,np.float32); return Image.fromarray((255-(255-b)*(255-g)/255).astype(np.uint8))
if sys.argv[2:3]==['film']:
    fs=sorted(glob.glob(D+'/f???.png')); assert len(fs)==LEN,'%d of %d pictures'%(len(fs),LEN)
    from concurrent.futures import ThreadPoolExecutor; J=os.path.join(D,'done'); os.makedirs(J,exist_ok=True); list(ThreadPoolExecutor(6).map(lambda f:comp(f).save(os.path.join(J,os.path.basename(f)),compress_level=1),fs))
    s=bpy.context.scene; s.sequence_editor_create(); st=s.sequence_editor.strips.new_image('a',os.path.join(J,'f000.png'),1,1); [st.elements.append('f%03d.png'%i) for i in range(1,LEN)]; st.frame_final_duration=LEN
    r=s.render; r.resolution_x,r.resolution_y=RW,RH; r.resolution_percentage=100; r.fps=FPS; s.frame_start,s.frame_end=1,LEN; s.view_settings.view_transform='Standard'; r.use_sequencer=True; r.image_settings.media_type='VIDEO'; r.image_settings.file_format='FFMPEG'
    r.ffmpeg.format='MPEG4'; r.ffmpeg.codec='H264'; r.ffmpeg.constant_rate_factor='HIGH'; r.ffmpeg.ffmpeg_preset='GOOD'; r.ffmpeg.gopsize=LEN; r.filepath=os.path.join(HERE,'cinema','master.mp4'); bpy.ops.render.render(animation=True); print('film',os.path.getsize(r.filepath)); sys.exit()
PART,PARTS=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,1)
import props; from stage import *; import jimmy as jm,figure,guests,acts,json; P=json.load(open(HERE+'/poses.json')); sin,cos,pi=np.sin,np.cos,np.pi
props.MAT=props.mats(); s=bpy.context.scene
# ---------- the people, at their true size on the real sand. Each one keeps its own skin colours, which the modeller holds in the module
KEYS_=('SK','PINK','LIGHT','LASH','IRIS')
class Who:
    def __init__(w,fig,x,back,face,sink=.0): w.f=fig; w.g={k:getattr(jm,k,None) for k in KEYS_}; w.e=bpy.data.objects.new('stand',None); coll.objects.link(w.e); w.x,w.y=x/GU,Y0-back; w.face=face; w.sink=sink; k=figure.UNIT/GU; w.e.scale=(k,)*3; fig.root.parent=w.e; w.k=k
    def pose(w,name,o):
        [setattr(jm,k,v) for k,v in w.g.items() if v is not None]; w.f.pose(name,o); w.e.location=(w.x,w.y,G(w.x,w.y)-(w.f.pts['low']+w.sink)*w.k); w.e.rotation_euler=(0,0,np.radians(54*w.face))
JIM=Who(figure.Figure(),-14,-.22,1,.012); SAN=Who(guests.make('guest-sandra'),150,-.32,-1,.012)
text("JIMMY'S",V(sx,sy,sz+.80)+R0@rot((0,1,0),4)@V(0,-.0355,0),(90,-4,12),.21,'#5a1a10')
def ease(t,a,b): u=np.clip((t-a)/(b-a),0,1); return u*u*(3-2*u)
def blink(t,at): return max(np.clip(1-abs(t-a)/.09,0,1) for a in at)
def jimmy_at(t):
    o=dict(P['uke']['frames'][0]); f=2*pi*t; o.update(ra=[.5,1.5+.21*sin(2*f)],head=.15+.05*sin(f/2),lean=.022*sin(f/2),roll=1.5*sin(f/2+.6),nod=2.2*cos(f),sway=.016*sin(f/2-.9),hx=0.)
    g=ease(t,4.0,4.6)-ease(t,6.3,6.9); o.update(turn=-24*g+3*sin(2*pi*t/8),look=[10-14*g,8-5*g],lid=min(1.,.30-.15*g+blink(t,(1.3,4.25,5.6,7.4)))); return o
def sandra_at(t):
    o=dict(P['sit']['frames'][0]); f=2*pi*t; o.update(lean=.02*sin(f/2+.4),roll=1.6*sin(f/2),nod=1.8*cos(f/2),sway=.018*sin(f/2-1.),hx=0.)
    g=ease(t,1.8,2.4)-ease(t,4.4,5.0); o.update(turn=-16*g,look=[10-8*g,6-4*g],lid=min(1.,.05+blink(t,(.7,2.1,3.6,6.0,6.2)))); return o
# ---------- Pinch the crab
def crab_at(t):
    for o in [o for o in bpy.data.objects if o.get('pinch')]: m=o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(m)
    before=set(bpy.data.objects); props.crab(t/8*4%1); k=.92/GU/props.U; x,y=64/GU,Y0-.75
    for o in set(bpy.data.objects)-before: o['pinch']=1; o.scale=(k,)*3; o.location=(x,y,G(x,y)-.004); o.rotation_euler=(0,0,np.radians(-14))
# ---------- the fire: burning gas, not a picture. The noise it is made of repeats going up, so the loop closes
FZ=G(fx,fy)+.05; FH=.95
m=N('fire'); t_=m.t; q=m.n('NewGeometry').outputs['Position']; q=m.n('VectorMath',{0:q,1:(-fx,-fy,-FZ)},operation='ADD').outputs[0]; X_,Y_,Z_=m.n('SeparateXYZ',{0:q}).outputs; clock=m.n('Value'); clock.name='clock'; tm=clock.outputs[0]
def rising(scale,period,laps,detail,off):      # laps: how many times the pattern goes round in the 8 seconds
    a=m.math('SUBTRACT',m.math('MULTIPLY',Z_,2*pi/period),m.math('MULTIPLY',tm,2*pi*laps)); R=period/(2*pi); v=m.n('CombineXYZ',{0:m.math('MULTIPLY_ADD',X_,1.8,off),1:m.math('MULTIPLY',Y_,1.8),2:m.math('MULTIPLY',m.math('COSINE',a),R)}).outputs[0]
    return m.n('TexNoise',{'Scale':scale,'Detail':detail,'Roughness':.55,'Vector':v,'W':m.math('MULTIPLY',m.math('SINE',a),R)},noise_dimensions='4D').outputs[0]
n1=rising(3.0,2.0,6,1.,0.); n2=rising(6.5,1.3,11,3.5,5.); u=m.math('DIVIDE',Z_,FH); lean=m.math('MULTIPLY',m.math('SUBTRACT',n1,.5),m.math('MULTIPLY',u,.75))
r_=m.math('SQRT',m.math('ADD',m.math('POWER',m.math('ABSOLUTE',m.math('ADD',X_,lean)),2.),m.math('POWER',Y_,2.))); wide=m.math('ADD',.035,m.math('MULTIPLY',m.math('POWER',m.math('MAXIMUM',m.math('SUBTRACT',1.,u),0.),1.25),.19))
d=m.math('ADD',m.math('SUBTRACT',1.,m.math('DIVIDE',r_,wide)),m.math('MULTIPLY',m.math('SUBTRACT',m.math('ADD',m.math('MULTIPLY',n1,.55),m.math('MULTIPLY',n2,.6)),.60),m.math('ADD',1.3,m.math('MULTIPLY',u,3.6)))); d=m.math('MULTIPLY',m.ramp(d,.04,.46),m.math('MULTIPLY',m.ramp(Z_,.0,.06),m.ramp(u,.62,1.,1,0)))
heat=m.math('SUBTRACT',d,m.math('MULTIPLY',u,.55)); tint=m.n('CombineXYZ',{0:1.,1:m.ramp(heat,.0,1.),2:0.}); real=m.n('Mix',{6:tint.outputs[0],7:(1.,.27,.03,1.)},data_type='RGBA'); real.inputs[0].default_value=1.; vol=m.n('Emission',{0:real.outputs[2],1:m.math('MULTIPLY',m.math('POWER',d,1.6),4.)}); t_.links.new(vol.outputs[0],m.out.inputs[1])
[t_.links.remove(l) for l in list(m.out.inputs[0].links)]
bpy.ops.mesh.primitive_cube_add(size=1,location=(fx,fy,FZ+FH/2)); FIRE=bpy.context.object; FIRE.scale=(.62,.62,FH); FIRE.data.materials.append(m.m); FIRE.visible_diffuse=FIRE.visible_shadow=FIRE.visible_camera=False; FCLOCK=clock
lamps=[]      # the light it throws: two soft lamps inside the flames that never sit still
for i,(z,r,e) in enumerate(((.24,.11,.85),(.46,.09,.55))):
    l=bpy.data.lights.new('blaze','POINT'); l.color=(1,.52,.20); l.shadow_soft_size=r; o=bpy.data.objects.new('blaze',l); coll.objects.link(o); o.visible_camera=False; lamps.append((o,z,e*float(os.environ.get('BLAZE','66'))))
s2=N('ember'); g=s2.noise(16,4); hz=s2.n('SeparateXYZ',{0:s2.n('NewGeometry').outputs['Position']}).outputs[2]; near=s2.math('MULTIPLY',s2.ramp(g,.45,.62),s2.ramp(hz,FZ+.04,FZ+.20)); s2.p(Base_Color=(.018,.013,.010),Roughness=.9,Emission_Color=(1,.16,.02),Emission_Strength=s2.math('MULTIPLY',near,7.)); s2.bump(s2.noise(40,4),.6,.01)
[o.data.materials.clear() or o.data.materials.append(s2.m) for o in bpy.data.objects if o.name.startswith('logs')]
sm=N('spark'); sm.p(Base_Color=(0,0,0),Emission_Color=(1,.33,.06),Emission_Strength=14.); rs=np.random.default_rng(4); SPARK=[]
for i in range(26): bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=1); o=bpy.context.object; o.data.materials.append(sm.m); o.visible_diffuse=o.visible_shadow=False; SPARK.append((o,rs.integers(2,5),rs.uniform(),rs.uniform(0,6.28),rs.uniform(.05,.30),rs.uniform(1.1,2.2),rs.uniform(.003,.006)))
def flick(t,k): return 1+.11*sin(2*pi*t*(11+2*k)/8+k)+.08*sin(2*pi*t*(29+3*k)/8+2*k)+.06*sin(2*pi*t*(47-k)/8+1.3*k)
def fire_at(t):
    FCLOCK.outputs[0].default_value=t/8
    for k,(o,z,e) in enumerate(lamps): o.data.energy=e*flick(t,k); o.location=(fx+.035*sin(2*pi*t*(13+k)/8),fy-.16+.03*cos(2*pi*t*(17-k)/8),FZ+z+.03*sin(2*pi*t*(21+k)/8))
    for o,laps,ph,a,w,h,r in SPARK: u=(t/8*laps+ph)%1; o.location=(fx+cos(a)*w*u+.05*sin(9*u+a)*u,fy+sin(a)*w*u*.6,FZ+.25+h*u**.85); o.scale=(r*(1-u)**.5*np.clip(u*12,0,1)+1e-4,)*3
# ---------- moonlight: from the painted moon's side, colder and dimmer than the fire. A second, unseen moon only makes the glitter on the water
for o in bpy.data.objects:
    if o.type=='LIGHT' and o.data.type=='SUN': o.data.energy=(1.2 if o is SUN else .42); o.data.angle=np.radians(1.2 if o is SUN else 20)
GL=sun((90-7.5,0,180-8.5),.018,(.80,.88,1.),2.2); GL.visible_diffuse=False; GL.visible_transmission=False
def flames(f):
    """The flames on their own, everything in front of them cut out: thickness in red, heat in green."""
    v=s.view_settings; keep=v.view_transform,v.look,v.exposure,s.cycles.samples,s.cycles.use_denoising; real.inputs[0].default_value=0.; FIRE.visible_camera=True; ob=[o for o in bpy.data.objects if o.type in('MESH','CURVES','FONT') and o is not FIRE and not o.is_holdout]
    for o in ob: o.is_holdout=True
    v.look='None'; v.view_transform='Raw'; v.exposure=0.; s.cycles.samples=int(os.environ.get('FSPP','384')); s.cycles.use_denoising=False; r.filepath=f; bpy.ops.render.render(write_still=True)
    v.view_transform,v.look,v.exposure,s.cycles.samples,s.cycles.use_denoising=keep; real.inputs[0].default_value=1.; FIRE.visible_camera=False
    for o in ob: o.is_holdout=False
# ---------- the camera: the game's own framing, drifting sideways a little so that near and far slide past each other
VW=690; c.lens=36*CD/(VW/GU); c.shift_y=(95-119)/VW
def cam_at(t): C.location=(.16*sin(2*pi*t/8),Y0-CD,CH)
r=s.render; Q=float(os.environ.get('Q','1')); r.resolution_x,r.resolution_y=RW,RH; r.resolution_percentage=int(100*Q); r.use_border=r.use_crop_to_border='CROP' in os.environ; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=[float(x) for x in os.environ.get('CROP','0,1,0,1').split(',')]; r.film_transparent=True; r.image_settings.file_format='PNG'; r.image_settings.color_mode='RGBA'; r.image_settings.compression=15
s.cycles.samples=int(os.environ.get('SPP','400')); s.cycles.adaptive_threshold=.01; s.cycles.max_bounces=10; s.cycles.diffuse_bounces=5; s.cycles.volume_bounces=0; s.cycles.sample_clamp_indirect=4; s.cycles.sample_clamp_direct=0; s.cycles.use_denoising=True; r.use_persistent_data=False; s.view_settings.exposure=float(os.environ.get('EXPO','.35'))
for o in CL: o.hide_render=True
todo=[int(x) for x in os.environ['ONLYF'].split(',')] if 'ONLYF' in os.environ else range(PART,LEN,PARTS)
for i in todo:
    f=os.path.join(D,'f%03d.png'%i)
    if os.path.exists(f) and 'ONLYF' not in os.environ: continue      # carries on where it stopped
    t=i/FPS; T1=time.time(); JIM.pose('uke',jimmy_at(t)); SAN.pose('sit',sandra_at(t)); crab_at(t); fire_at(t); cam_at(t); sea_phase(i/LEN); bpy.context.view_layer.update(); T2=time.time()
    r.filepath=f[:-4]+'_part.png'; bpy.ops.render.render(write_still=True); flames(f[:-4]+'.fire.png'); os.replace(f[:-4]+'_part.png',f); print('shot',i,'model',round(T2-T1,1),'picture',round(time.time()-T2,1),flush=True)
