"""The campfire's flames for the game: burning gas from cinema.py, an 8-second loop. usage: flame.py RAW [part parts] , then flame.py RAW pack OUT"""
import sys,os,glob,json; HERE=os.path.dirname(os.path.abspath(__file__)); D=os.path.join(sys.argv[1],'flame'); os.makedirs(D,exist_ok=True); LEN=160; PX=4.      # pictures in the loop, dots to a game unit
import numpy as np
def colour(f):
    """Thickness and heat, as rendered, become a picture with soft edges."""
    from PIL import Image,ImageFilter; F=np.asarray(Image.open(f).convert('RGB').filter(ImageFilter.GaussianBlur(1.2)),np.float32)/255; t,h=F[...,0],F[...,1]/np.maximum(F[...,0],1e-3); al=(1-np.exp(-t*4.))*np.clip((.70*68*PX+55*PX-np.arange(len(t)))/(9*PX),0,1)[:,None]**.8; k=np.clip(t*.55+h*.50-.06,0,1)
    pal=[(0,(150,18,4)),(.22,(226,58,8)),(.45,(255,124,20)),(.72,(255,190,58)),(1.,(255,240,176))]; c=np.stack([np.interp(k,[q for q,_ in pal],[c[i] for _,c in pal]) for i in range(3)]+[al*250],-1); return Image.fromarray(c.clip(0,255).astype(np.uint8),'RGBA')
if sys.argv[2:3]==['pack']:
    from PIL import Image; fs=sorted(glob.glob(D+'/f???.png')); assert len(fs)==LEN; ims=[colour(f) for f in fs]; b=Image.fromarray(np.max([np.asarray(i)[...,3] for i in ims],0)).point(lambda v:255 if v>6 else 0).getbbox(); w,h=b[2]-b[0],b[3]-b[1]; c=min(LEN,16000//w); S=Image.new('RGBA',(w*c,h*-(-LEN//c))); [S.paste(i.crop(b),(k%c*w,k//c*h)) for k,i in enumerate(ims)]
    S.save(os.path.join(sys.argv[3],'items-blaze.webp'),quality=74,method=6,alpha_quality=80); m=json.load(open(D+'/meta.json')); json.dump(dict(blaze=dict(src='items-blaze.webp',frames=LEN,fps=LEN/8,w=w,h=h,scale=1/PX,anchor=[m[0]-b[0],m[1]-b[1]])),open(os.path.join(sys.argv[3],'blaze.json'),'w')); print(w,h,os.path.getsize(os.path.join(sys.argv[3],'items-blaze.webp'))); sys.exit()
PART,PARTS=(int(sys.argv[2]),int(sys.argv[3])) if len(sys.argv)>3 else (0,1)
import bpy; from sdf import *; from shot import setup,clear; clear(); coll=bpy.context.collection; pi=np.pi; FH=.95; s=setup(int(90*PX),int(110*PX),64)
src=open(os.path.join(HERE,'cinema.py')).read(); a=src.index("m=N('fire')"); b=src.index("[t_.links.remove(l)"); fx=fy=FZ=0.; exec(src[a:b]); [t_.links.remove(l) for l in list(m.out.inputs[0].links)]
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,FH/2)); o=bpy.context.object; o.scale=(.62,.62,FH); o.data.materials.append(m.m); real.inputs[0].default_value=0.
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=110/68; C=bpy.data.objects.new('c',c); coll.objects.link(C); C.location=(0,-5,.70); C.rotation_euler=(pi/2,0,0); s.camera=C
r=s.render; r.film_transparent=False; w=s.world or bpy.data.worlds.new('w'); s.world=w; w.node_tree.nodes['Background'].inputs[1].default_value=0.; v=s.view_settings; v.look='None'; v.view_transform='Raw'; v.exposure=0.; s.cycles.use_denoising=False; r.image_settings.color_mode='RGB'; json.dump([45*PX,(55+.70*68)*PX],open(D+'/meta.json','w'))
for i in range(PART,LEN,PARTS): clock.outputs[0].default_value=i/LEN; r.filepath=D+'/f%03d.png'%i; bpy.ops.render.render(write_still=True)
