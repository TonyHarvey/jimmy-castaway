"""The lights a person or a thing can stand in. Each gives a finished picture of its own, traced in that light, so the game only has to choose and blend.
y: the day, d: the low sun at dusk, n: moonlight, fa: moonlight with the campfire in front of him, fb: with the campfire behind him. The sun and moon are those of stage.py."""
import bpy,numpy as np; from sdf import *; from shot import sun
SKY=dict(y=(['#d3f0f2','#a6e0f3','#5bbcf0','#2a8ade','#1a5fb8'],.62),d=(['#ffb978','#f79a72','#b3708e','#5a5596','#2a2f66'],.62),n=(['#3b4b80','#2b3a70','#1a2656','#101a42','#0a1130'],.80))
SETUP=dict(y=((66,0,-135),9.,(1,.80,.54),1.2,1.1,(.8,.88,1.),.1),d=((76,0,142),5.2,(1,.50,.22),3,.8,(.75,.75,1.),.25),n=((52,0,158),3.4,(.44,.63,1.),1.2,.8,(.42,.60,1.),.35))      # sun or moon: angle, strength, colour, softness; soft light from the front: strength, colour; exposure
class Rig:
    """m: how many of the model's units make a metre."""
    def __init__(s,scene,coll,m=1.):
        s.s=scene; s.m=m; t=s.t=scene.world.node_tree; s.bg=t.nodes['Background']; s.plain=s.bg.inputs[0].links[0].from_socket; s.power=s.bg.inputs[1].default_value; s.ramp={}
        tc=t.nodes.new('ShaderNodeTexCoord'); se=t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'],se.inputs[0])
        for k,(cs,_) in SKY.items():
            r=t.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=0.; e[0].color=(*lin(cs[0]),1); e[1].position=.75; e[1].color=(*lin(cs[4]),1); t.links.new(se.outputs[2],r.inputs[0]); s.ramp[k]=r.outputs[0]
            for p,c in((.05,1),(.16,2),(.36,3)): x=e.new(p); x.color=(*lin(cs[c]),1)
        s.lamps(coll)
    def lamps(s,coll):
        s.sun=sun((50,0,0),1,(1,1,1),2); s.soft=sun((50,0,-33),.5,(1,1,1),20); s.fire=[]; s.mine=[s.sun,s.soft]
        for z,r,e in((.30,.11,56.),(.52,.09,36.)): l=bpy.data.lights.new('blaze','POINT'); l.color=(1,.52,.20); l.shadow_soft_size=r*s.m; l.energy=e*s.m**2; o=bpy.data.objects.new('blaze',l); coll.objects.link(o); o['z']=z; s.fire.append(o); s.mine.append(o)
        for o in s.mine: o.hide_render=True
    def on(s,k,others,near=1.25,front=.55):
        """Switch every other light off and this one on."""
        s.keep=[(o,o.hide_render) for o in others],s.s.view_settings.exposure; b='n' if k in('fa','fb') else k; a,e,c,g,se,sc,x=SETUP[b]
        for o in others: o.hide_render=True
        s.t.links.new(s.ramp[b],s.bg.inputs[0]); s.bg.inputs[1].default_value=SKY[b][1]; q=s.sun; q.rotation_euler=np.radians(a); q.data.energy=e; q.data.color=c; q.data.angle=np.radians(g); s.soft.data.energy=se; s.soft.data.color=sc; q.hide_render=s.soft.hide_render=False; s.s.view_settings.exposure=x
        for o in s.fire: o.hide_render=k not in('fa','fb'); o.location=((near if k=='fa' else -near)*s.m,-front*s.m,o['z']*s.m)
    def off(s):
        for o,h in s.keep[0]: o.hide_render=h
        s.s.view_settings.exposure=s.keep[1]; s.t.links.new(s.plain,s.bg.inputs[0]); s.bg.inputs[1].default_value=s.power
        for o in s.mine: o.hide_render=True
    def normals(s,shoot):
        """Which way every bit of the surface faces, seen from the camera (red right, green up, blue towards us): what the game needs to light him from anywhere."""
        if not hasattr(s,'NM'):
            m=s.NM=bpy.data.materials.new('facing'); m.use_nodes=True; t=m.node_tree; t.nodes.clear(); n=lambda k:t.nodes.new('ShaderNode'+k); g,v,a,e,o=n('NewGeometry'),n('VectorTransform'),n('VectorMath'),n('Emission'),n('OutputMaterial')
            v.vector_type='NORMAL'; v.convert_from='WORLD'; v.convert_to='CAMERA'; a.operation='MULTIPLY_ADD'; a.inputs[1].default_value=(.5,.5,-.5); a.inputs[2].default_value=(.5,.5,.5); l=t.links.new; l(g.outputs['Normal'],v.inputs[0]); l(v.outputs[0],a.inputs[0]); l(a.outputs[0],e.inputs[0]); l(e.outputs[0],o.inputs[0])
        S=s.s; V_=S.view_settings; keep=V_.view_transform,V_.look,V_.exposure,S.cycles.samples,S.cycles.use_denoising,S.cycles.max_bounces; L=bpy.context.view_layer
        V_.look='None'; V_.view_transform='Raw'; V_.exposure=0.; S.cycles.samples=24; S.cycles.use_denoising=False; S.cycles.max_bounces=0; L.material_override=s.NM; shoot()
        L.material_override=None; V_.view_transform=keep[0]; V_.look=keep[1]; V_.exposure,S.cycles.samples,S.cycles.use_denoising,S.cycles.max_bounces=keep[2:]
