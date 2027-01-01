"""Render a figure in every game pose to transparent sprites. usage: sprites.py OUT who [part parts] ; env ONLY=pose,pose Q=.5 SPPX=4"""
import sys,os,json; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import bpy,numpy as np; from sdf import *; from shot import setup,clear,sun; from mathutils import Vector; import figure,jimmy
OUT,WHO=sys.argv[1:3]; PART,PARTS=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,1); D=os.path.join(OUT,WHO); os.makedirs(D,exist_ok=True)
K=5.*float(os.environ.get('Q','1')); U=figure.UNIT; PITCH=7
clear(); coll=bpy.context.collection
def make(who):
    if who=='jimmy': return figure.Figure()
    if who=='jimmyx': return figure.Figure(hat='santa')
    import guests; return guests.make(who)
FLOW=WHO.endswith('flow'); ACT=WHO.endswith('act') or FLOW; BASE=WHO[:-4] if FLOW else WHO[:-3] if ACT else WHO; fig=make(BASE); poses=json.load(open(HERE+'/poses.json'))
import acts
if ACT: poses=(acts.flow if FLOW else acts.poses)(BASE)      # a set called jimmyact, guest-daveact ... is the acting between the poses
RXW,RYH=int(300*K),int(260*K)      # game units covered by the frame
s=setup(RXW,RYH,int(28*float(os.environ.get('SPPX','1')))); s.render.film_transparent=True; s.render.image_settings.color_mode='RGBA'; s.render.use_persistent_data=True
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=300/U; cam=bpy.data.objects.new('cam',c); coll.objects.link(cam); s.camera=cam
cz=np.radians(PITCH); mid=Vector((0,0,85/U)); cam.location=mid+Vector((0,-8*np.cos(cz),8*np.sin(cz))); cam.rotation_euler=(np.pi/2-cz,0,0)
w=bpy.data.worlds.new('w'); s.world=w; t=w.node_tree or (setattr(w,'use_nodes',True) or w.node_tree); bg=t.nodes['Background']; tc=t.nodes.new('ShaderNodeTexCoord'); se=t.nodes.new('ShaderNodeSeparateXYZ'); rp=t.nodes.new('ShaderNodeValToRGB'); t.links.new(tc.outputs['Generated'],se.inputs[0]); t.links.new(se.outputs[2],rp.inputs[0]); t.links.new(rp.outputs[0],bg.inputs[0])
e=rp.color_ramp.elements; e[0].position=0; e[0].color=(*lin('#d3f0f2'),1); e[1].position=.75; e[1].color=(*lin('#1a5fb8'),1); x=e.new(.16); x.color=(*lin('#5bbcf0'),1)
SUN=sun((47,0,-33),4.6,(1,.86,.66),5)      # the island's own sun, sky and exposure (stage.py), so he belongs to it
if BASE.startswith('jimmy'):      # the peak of his cap would put a black bar across his eyes at noon: the sun ignores it there, the sky still shades him softly
    nb=bpy.data.collections.new('hatless'); [nb.objects.link(o) for o in fig.h.children_recursive if o.name.startswith(('cap','santa','trim'))]; SUN.light_linking.blocker_collection=nb
    for q in nb.collection_objects: q.light_linking.link_state='EXCLUDE'
rl=bpy.data.lights.new('rim','AREA'); rl.energy=14; rl.size=1.2; rl.color=(1,.95,.86); ro=bpy.data.objects.new('rim',rl); coll.objects.link(ro); ro.location=(2.2,2.6,2.9); ro.rotation_euler=(Vector((0,0,1))-ro.location).to_track_quat('-Z','Y').to_euler()
fl=bpy.data.lights.new('fill','AREA'); fl.energy=float(os.environ.get('FILL','16')); fl.size=1.6; fl.color=(1,.92,.84); fo=bpy.data.objects.new('fill',fl); coll.objects.link(fo); fo.location=(1.2,-3.4,1.2); fo.rotation_euler=(Vector((0,0,1))-fo.location).to_track_quat('-Z','Y').to_euler()
m=N('sandy'); m.p(Base_Color=tuple(lin('#edca8d')),Roughness=.95); gnd=mkmesh('ground',[(-6,-6,0),(6,-6,0),(6,6,0),(-6,6,0)],[(0,1,2,3)],m.m)
s.view_settings.look='AgX - High Contrast'; s.view_settings.exposure=float(os.environ.get('EXPO','.0'))
# loose sand in front of his feet: it hides what has sunk in, so he stands in the beach and not on it
_n=90; _g=np.linspace(-1.35,1.35,_n); _X,_Y=np.meshgrid(_g,_g,indexing='ij'); _r=np.random.default_rng(2); _Z=.011+sum(a*np.sin(_X*fx+px)*np.sin(_Y*fy+py) for a,fx,fy,px,py in zip([.005,.004,.003,.002],*[_r.uniform(l,h,4) for l,h in((9,40),(9,40),(0,6),(0,6))]))
bury=mkmesh('bury',np.stack([_X,_Y,_Z],-1).reshape(-1,3),[(i*_n+j,(i+1)*_n+j,(i+1)*_n+j+1,i*_n+j+1) for i in range(_n-1) for j in range(_n-1)],m.m); bury.is_holdout=True; bury.visible_shadow=bury.visible_diffuse=bury.visible_glossy=False
from bpy_extras.object_utils import world_to_camera_view as wcv
def gu(p): q=wcv(s,cam,p); return [round((q.x-.5)*300,2),round(((1-q.y)-.5)*260,2)]     # game units from the frame centre
def shoot(f): s.render.filepath=f; bpy.ops.render.render(write_still=True)
def window(grow=0.):
    """Only trace the part of the picture he is in (shadows need room to the sides and below)."""
    p=[]
    for o in fig.objs():
        if o.type=='MESH' and len(o.data.vertices): v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)[::7]; M=np.array(o.matrix_world); p.append(v@M[:3,:3].T+M[:3,3])
    p=np.concatenate(p); q=np.array(cam.matrix_world.inverted()); e=p@q[:3,:3].T+q[:3,3]; W_=300/U; H_=W_*RYH/RXW; x=e[:,0]/W_+.5; y=e[:,1]/H_+.5; m=6/300
    b=(x.min()-m-grow,x.max()+m+grow,y.min()-m*1.2-grow,y.max()+m*1.6); s.render.use_border=True; s.render.use_crop_to_border=False; s.render.border_min_x,s.render.border_max_x,s.render.border_min_y,s.render.border_max_y=[float(np.clip(t,0,1)) for t in b]
import relight; RIG=relight.Rig(s,coll)
FULL=bool(os.environ.get('FULL')); LITS=[x for x in os.environ.get('LIGHTS','').split(',') if x]
meta={}; only=os.environ.get('ONLY'); PICK_=[int(x) for x in os.environ.get('PICK','').split(',') if x]; jobs=[]
want=getattr(__import__('guests'),'POSES',{}).get(WHO) if BASE not in('jimmy','jimmyx') and not ACT else None
for n,p in poses.items():
    if (only and n not in only.split(',')) or (want and n not in want): continue
    for i,o in enumerate(p['frames']): PICK_ and i not in PICK_ or jobs.append((n,i,o if ACT else acts.alive(n,i,len(p['frames']),o),None))
    if len(p['frames'])==1 and n!='lie' and not ACT: jobs.append((n,'b',p['frames'][0],1.))
p_=poses
for j,(n,i,o,lid) in enumerate(jobs):
    if j%PARTS!=PART: continue
    fig.pose(n,o,lid); R=fig.root; dz=0 if p_[n].get('bob') else -o['dy']/U; lie=n.startswith('lie'); YAW=54-o.get('yaw',0.)
    R.rotation_mode='XYZ'; R.rotation_euler=(np.radians(-90) if lie else 0,0,np.radians(YAW)); hx=o.get('hx',0.); R.location=(hx*np.cos(np.radians(YAW)),hx*np.sin(np.radians(YAW)),(.225 if lie else -fig.pts['low']+dz))
    if lie: R.rotation_euler=(rot3:=(__import__('mathutils').Matrix.Rotation(np.radians(YAW+18),3,'Z')@__import__('mathutils').Matrix.Rotation(np.radians(-90),3,'X')).to_euler())
    if 'lay' in o:      # on the way down: tipped back about the hips, which stay where they are on the sand
        a_=o['lay']; Mx=__import__('mathutils').Matrix.Rotation; R.rotation_euler=(Mx(np.radians(YAW+18*a_),3,'Z')@Mx(np.radians(-90*a_),3,'X')).to_euler(); R.location=(0,0,.185*(1-a_)+.225*a_+.10*np.sin(np.pi*a_)*o.get('lift',0.))
    bpy.context.view_layer.update(); gnd.visible_camera=False; gnd.is_shadow_catcher=False
    W_=lambda p: R.matrix_world@Vector(p); name='%s_%s'%(n,i); FULL or shoot(os.path.join(D,name+'.png'))      # FULL: every picture is in one of the lights, the plain one is not needed
    q=dict(hand=gu(W_(fig.pts['hand'])),hand2=gu(W_(fig.pts['hand2'])),head=gu(W_(fig.pts['head']+V(0,0,.05))),origin=gu(Vector((0,0,0)) if not lie else Vector((0,0,0))),seat=gu(W_(fig.pts['seat'])),heel=gu(W_(fig.pts['heel'])))
    if 'tip' in fig.pts: q['tip']=gu(W_(fig.pts['tip']))
    meta[name]=q
    # cast shadow, once for each way he can face (the figure is flipped in the game, the sun is not)
    if lid is None and not ACT and not FULL and not os.environ.get('NOSH'):
        spp=s.cycles.samples; s.cycles.samples=max(12,spp//4); s.render.resolution_percentage=34; ro.hide_render=fo.hide_render=bury.hide_render=True; gnd.visible_camera=True; gnd.is_shadow_catcher=True
        for ob in fig.objs(): ob.visible_camera=False
        for k,az in(('r',-33),('l',33)): SUN.rotation_euler=np.radians((47,0,az)); shoot(os.path.join(D,name+'.s'+k+'.png'))
        SUN.rotation_euler=np.radians((47,0,-33)); s.cycles.samples=spp; s.render.resolution_percentage=100; ro.hide_render=fo.hide_render=bury.hide_render=False
        for ob in fig.objs(): ob.visible_camera=True
    # the light from behind him, on its own: the game adds it in the colour of the low sun or the moon
    if lid is None and not FULL and not os.environ.get('NOSH'):
        spp=s.cycles.samples; s.cycles.samples=max(8,spp//2); s.render.resolution_percentage=40; ro.hide_render=fo.hide_render=True; bg.inputs[1].default_value=0.; SUN.rotation_euler=np.radians((66,0,180)); SUN.data.color=(1,1,1); SUN.data.angle=np.radians(6)
        shoot(os.path.join(D,name+'.k.png'))
        SUN.rotation_euler=np.radians((47,0,-33)); SUN.data.color=(1,.86,.66); SUN.data.angle=np.radians(5); bg.inputs[1].default_value=1.; s.cycles.samples=spp; s.render.resolution_percentage=100; ro.hide_render=fo.hide_render=False
    if FLOW: window()
    for k in LITS:
        if k=='nm': RIG.normals(lambda:shoot(os.path.join(D,name+'.nm.png'))); continue
        RIG.on(k,(SUN,ro,fo)); shoot(os.path.join(D,name+'.'+k+'.png'))
        if lid is None and (not ACT or FLOW and i%3==0 and not p_[n].get('small') and not n.endswith(('-look','-shrug','-talk','-turn','-yawn','-pat','-laugh','-sneeze','-doze','-lie'))):      # the long shadow the fire, the low sun or the moon throws
            spp=s.cycles.samples; s.cycles.samples=max(16,spp//2); s.render.resolution_percentage=34; bury.hide_render=RIG.soft.hide_render=True; gnd.visible_camera=gnd.is_shadow_catcher=True
            if k[0]=='f': bg.inputs[1].default_value=0.; RIG.sun.hide_render=True
            for o in RIG.fire: o.location[1]=-.04; o.location[0]*=1.15      # on the sand he and the fire are the same way back, so the shadow falls straight to the side
            for ob in fig.objs(): ob.visible_camera=False
            if FLOW: s.render.use_border=False
            shoot(os.path.join(D,name+'.s'+k+'.png'))
            if k in 'ydn': RIG.sun.rotation_euler[2]*=-1; shoot(os.path.join(D,name+'.s'+dict(y='z',d='e',n='m')[k]+'.png')); RIG.sun.rotation_euler[2]*=-1      # for when the game turns him round: the sun must not turn with him
            s.cycles.samples=spp; s.render.resolution_percentage=100; bury.hide_render=gnd.visible_camera=gnd.is_shadow_catcher=False
            for ob in fig.objs(): ob.visible_camera=True
            if FLOW: window()
        RIG.off()
    json.dump(meta,open(os.path.join(D,'meta%d.json'%PART),'w')); print('shot',name,flush=True)
