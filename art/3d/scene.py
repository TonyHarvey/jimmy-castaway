"""Render the scenery for the game. usage: TOD=day|dusk|night scene.py OUT sea|set|test [part parts]"""
import sys,os,json; OUT,GROUP=sys.argv[1:3]; PART,PARTS=(int(sys.argv[3]),int(sys.argv[4])) if len(sys.argv)>4 else (0,1); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from stage import *
from bpy_extras.object_utils import world_to_camera_view as wcv
SC=bpy.context.scene; SC.render.image_settings.file_format='PNG'; NS=32; SET=TOD+('fire' if os.environ.get('FIRE') else ''); D=os.path.join(OUT,SET); os.makedirs(D,exist_ok=True); bpy.context.view_layer.update()
ALL=lambda: [o for o in bpy.data.objects if o.type in('MESH','FONT','CURVES')]; Q=float(os.environ.get('Q','1'))
def gu(p): q=wcv(SC,C,Vector(p)); return [round((q.x-.5)*PW,2),round((1-q.y)*PH-PTOP,2)]      # game units, y=0 at the waterline
def shoot(name,box,spp,alpha=True):
    """box in game units: x0,y0,x1,y1"""
    r=SC.render; r.use_border=r.use_crop_to_border=True; X=lambda x:min(max((x+PW/2)/PW,0),1); Y=lambda y:1-min(max((y+PTOP)/PH,0),1); r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=X(box[0]),X(box[2]),Y(box[3]),Y(box[1])
    r.resolution_percentage=int(100*Q); r.film_transparent=alpha; r.image_settings.color_mode='RGBA' if alpha else 'RGB'; SC.cycles.samples=max(8,int(spp*float(os.environ.get('SPPX','1')))); r.filepath=os.path.join(D,name+'.png'); bpy.ops.render.render(write_still=True); print('shot',TOD,name,round(time.time()-T0),flush=True)
def cam_only(objs):
    keep=set(objs)
    for o in ALL(): o.visible_camera=o in keep
def box(o,m=6):
    v=np.array([gu(o.matrix_world@p.co) for p in list(o.data.vertices)[::5]]); a=v.min(0)-m; b=v.max(0)+m; return [float(max(a[0],-PW/2)),float(max(a[1],-PTOP)),float(min(b[0],PW/2)),float(min(b[1],PBOT))]
FRO=[o for _,o in FR]; TR=[o for o in ALL() if o.name=='trunk']; ISL=[o for o in ALL() if o.name.startswith('isle')]; HILL=[o for o in ALL() if o not in FRO+TR+ISL+CL+[COCO,sea]]
HOR=-119
def sand_out(x): SAND.is_holdout=x
for o in CL: o.hide_render=True
if GROUP in('sea','test'):
    cam_only([o for o in ALL() if o not in FRO+[COCO]+CL+TR+ISL])
    for i in ([0] if GROUP=='test' else [int(x) for x in os.environ['PH'].split(',')] if 'PH' in os.environ else range(PART,NS,PARTS)): sea_phase(i/NS); shoot('sea%02d'%i,(-550,HOR-1,550,PBOT),40)
if GROUP=='trunk': sand_out(True); cam_only(TR+[SAND]); shoot('trunk',box(TR[0]),64)
if GROUP in('set','test','isle'):
    meta=dict(k=K*int(100*Q)/100,PW=PW,PTOP=PTOP,PBOT=PBOT,top=gu(top),sign=[gu(p) for p in SIGNAT],gull=gu((5.75,2.5,.42)),trunk=[gu(p) for p in tr_[::8]],fronds={},clouds={})
    if GROUP in('set','isle'):
        cam_only(HILL); sea.hide_render=True; shoot('island',(-290,-125,430,70),64)       # no water: drawn again over boats that pass behind
        # the front of the beach belongs to the sea pictures, where the waves wash over it
        m=N('mask'); P3=m.n('SeparateXYZ',{0:m.n('NewGeometry').outputs['Position']}); z=P3.outputs[2]; em=m.n('Emission',{0:m.math('MAXIMUM',m.ramp(z,.15,.19),m.math('MULTIPLY',m.ramp(z,.05,.09),m.ramp(P3.outputs[1],Y0,Y0+.1)))}); m.t.links.new(em.outputs[0],m.out.inputs[0]); old=[(o,list(o.data.materials)) for o in HILL]; w_=m.m
        for o in HILL: o.data.materials.clear(); o.data.materials.append(w_)
        vt=SC.view_settings.view_transform,SC.view_settings.look,SC.view_settings.exposure; SC.view_settings.look='None'; SC.view_settings.view_transform='Raw'; SC.view_settings.exposure=0; shoot('mask',(-290,-125,430,70),8,True); SC.view_settings.view_transform,SC.view_settings.look,SC.view_settings.exposure=vt
        for o,ms in old:
            o.data.materials.clear()
            for x in ms: o.data.materials.append(x)
        if GROUP=='isle': sys.exit()        # only the island and its mask
        sea.hide_render=False; cam_only(ISL); shoot('far',(-550,-160,550,HOR+1),24)
        if TOD=='day':
            for i,o in enumerate(CL):
                o.hide_render=False; o.visible_camera=True; sy=c.shift_y; b=box(o)
                if b[1]<=-PTOP+1: c.shift_y+=.1; bpy.context.view_layer.update(); b=box(o)
                shoot('cloud%d'%i,b,40); meta['clouds']['cloud%d'%i]=[b[2]-b[0],b[3]-b[1]]; o.hide_render=True; c.shift_y=sy; bpy.context.view_layer.update()
    sand_out(True); cam_only(TR+[SAND]); tb=box(TR[0]); shoot('trunk',tb,64); sand_out(False); meta['trunkbox']=tb      # the sand hides the part below ground
    if GROUP=='test': cam_only(FRO+[COCO]); shoot('fronds',(-300,-330,200,-100),24)
    else:
        for d,o in FR+[(-.05,COCO)]: b=box(o); cam_only([o]); shoot(o.name,b,48); meta['fronds'][o.name]=[b,float(d)]
    json.dump(meta,open(os.path.join(D,'set.json'),'w'))
