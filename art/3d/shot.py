"""Character close-up test."""
import sys,time; import os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import bpy,numpy as np
from sdf import *
from mathutils import Vector
def setup(w,h,spp):
    import addon_utils; addon_utils.enable('cycles',default_set=True)
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device=gpu(); s.cycles.samples=spp; s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.02
    s.cycles.use_denoising=True; s.cycles.denoiser='OPENIMAGEDENOISE'; s.render.resolution_x=w; s.render.resolution_y=h; s.render.threads_mode='AUTO'
    s.cycles.max_bounces=6; s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Medium High Contrast'; return s
def gpu():
    """Use an NVIDIA card through OptiX when there is one, else the CPU."""
    p=bpy.context.preferences.addons['cycles'].preferences
    try:
        p.compute_device_type='OPTIX'; p.refresh_devices(); d=[x for x in p.devices if x.type=='OPTIX']
        for x in p.devices: x.use=x.type=='OPTIX'
        if d: return 'GPU'
    except TypeError: pass
    p.compute_device_type='NONE'; return 'CPU'
def clear():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def cam(loc,at,lens):
    c=bpy.data.cameras.new('c'); c.lens=lens; o=bpy.data.objects.new('cam',c); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o; return o
def sun(rot_,e,col=(1,.9,.74),ang=2):
    l=bpy.data.lights.new('sun','SUN'); l.energy=e; l.color=col; l.angle=np.radians(ang); o=bpy.data.objects.new('sun',l); bpy.context.collection.objects.link(o); o.rotation_euler=np.radians(rot_); return o
if __name__=='__main__':
    t=time.time(); clear(); import jimmy; J,h,tip,_,M=jimmy.build(); print('built',time.time()-t)
    J.rotation_euler=(0,0,np.radians(18)); h.rotation_euler=np.radians((6,3,6))
    s=setup(700,700,48); w=bpy.data.worlds.new('w') if not s.world else s.world; s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.55,.8,1); w.node_tree.nodes['Background'].inputs[1].default_value=.8
    sun((50,0,-40),4.2); m=N('g'); m.p(Base_Color=tuple(lin('#e3c48d')),Roughness=.9); mkmesh('g',[(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[(0,1,2,3)],m.m)
    c=cam((0,-5.2,1.35),(.12,0,.80),95); s.render.filepath=os.path.join(HERE,'full.png'); bpy.ops.render.render(write_still=True)
    c.location=(.0,-3.2,1.42); c.rotation_euler=(Vector((0,0,1.28))-Vector(c.location)).to_track_quat('-Z','Y').to_euler(); c.data.lens=150; s.render.filepath=os.path.join(HERE,'face.png'); bpy.ops.render.render(write_still=True); print(time.time()-t)
