"""Small signed-distance modeller: smooth-blended primitives -> coloured Blender mesh."""
import numpy as np, bpy
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates, gaussian_filter
V=lambda *a: np.array(a,float)
def lin(h):
    h=h.lstrip('#'); c=np.array([int(h[i:i+2],16)/255 for i in (0,2,4)])
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
class SDF:
    def __init__(s,lo,hi,res):
        s.lo=V(*lo); s.res=res; s.n=np.ceil((V(*hi)-s.lo)/res).astype(int)+1
        s.d=np.full(s.n,1.,np.float32); s.c=np.zeros((*s.n,3),np.float32)
    def _box(s,lo,hi,pad):
        a=np.clip(np.floor((lo-pad-s.lo)/s.res).astype(int),0,s.n); b=np.clip(np.ceil((hi+pad-s.lo)/s.res).astype(int)+1,0,s.n)
        sl=tuple(slice(i,j) for i,j in zip(a,b))
        g=np.meshgrid(*[s.lo[k]+s.res*np.arange(a[k],b[k]) for k in range(3)],indexing='ij',sparse=True)
        return sl,g
    def _mix(s,sl,d,col,k,op):
        D=s.d[sl]; C=s.c[sl]
        if D.size==0: return
        d=d.astype(np.float32)
        if op=='add':
            h=np.clip(.5+.5*(D-d)/k,0,1); s.d[sl]=D*(1-h)+d*h-k*h*(1-h)
        elif op=='sub':
            h=np.clip(.5-.5*(D+d)/k,0,1); s.d[sl]=D*(1-h)-d*h+k*h*(1-h)
        elif op=='paint':
            h=np.clip(.5-.5*d/k,0,1)
        if col is not None: s.c[sl]=C*(1-h[...,None])+np.asarray(col,np.float32)*h[...,None]
    def ell(s,c,r,col=None,k=.02,op='add',R=None):
        c=V(*c); r=V(*(r if np.ndim(r) else (r,)*3)); m=r.max()
        sl,g=s._box(c-m,c+m,k+.03); p=[g[i]-c[i] for i in range(3)]
        if R is not None:
            R=np.asarray(R).T; p=[R[i][0]*p[0]+R[i][1]*p[1]+R[i][2]*p[2] for i in range(3)]
        k0=np.sqrt(sum((p[i]/r[i])**2 for i in range(3))); k1=np.sqrt(sum((p[i]/r[i]**2)**2 for i in range(3)))
        s._mix(sl,k0*(k0-1)/np.maximum(k1,1e-6),col,k,op); return s
    def cone(s,a,b,ra,rb,col=None,k=.02,op='add'):
        a=V(*a); b=V(*b); m=max(ra,rb); sl,g=s._box(np.minimum(a,b)-m,np.maximum(a,b)+m,k+.03)
        ba=b-a; p=[g[i]-a[i] for i in range(3)]; h=np.clip(sum(p[i]*ba[i] for i in range(3))/(ba@ba+1e-12),0,1)
        s._mix(sl,np.sqrt(sum((p[i]-ba[i]*h)**2 for i in range(3)))-(ra+(rb-ra)*h),col,k,op); return s
    def path(s,pts,rs,col=None,k=.01,op='add'):
        P=np.array(pts,float); m=max(rs); sl,g=s._box(P.min(0)-m,P.max(0)+m,k+.03); D=None
        for i in range(len(P)-1):
            a,ba=P[i],P[i+1]-P[i]; p=[g[j]-a[j] for j in range(3)]; h=np.clip(sum(p[j]*ba[j] for j in range(3))/(ba@ba+1e-12),0,1)
            d=np.sqrt(sum((p[j]-ba[j]*h)**2 for j in range(3)))-(rs[i]+(rs[i+1]-rs[i])*h); D=d if D is None else np.minimum(D,d)
        s._mix(sl,D,col,k,op); return s
    def field(s,f,col=None,k=.01,op='add'):
        sl,g=s._box(s.lo,s.lo+s.res*s.n,0); s._mix(sl,f(*np.broadcast_arrays(*g)),col,k,op); return s
    def mesh(s,name,mat=None,blur=.6,smooth=True):
        d=gaussian_filter(s.d,blur) if blur else s.d
        v,f,_,_=marching_cubes(np.pad(d,1,constant_values=1),0); v-=1
        c=np.stack([map_coordinates(s.c[...,i],v.T,order=1,mode='nearest') for i in range(3)],1)
        return mkmesh(name,v*s.res+s.lo,f[:,::-1],mat,c,smooth)
def mkmesh(name,v,f,mat=None,col=None,smooth=True,attrs=None):
    me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(v,float).tolist(),[],[list(map(int,q)) for q in f]); me.update()
    if col is not None:
        a=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel())
    for k,x in (attrs or {}).items():
        a=me.attributes.new(k,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(x,np.float32).ravel())
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def bez(p,n=8):
    p=[V(*q) for q in p]; out=[]
    for t in np.linspace(0,1,n):
        q=p
        while len(q)>1: q=[q[i]*(1-t)+q[i+1]*t for i in range(len(q)-1)]
        out.append(q[0])
    return out
def rot(ax,deg):
    ax=V(*ax); ax=ax/np.linalg.norm(ax); t=np.radians(deg); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
class N:
    """Node-material helper."""
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.b=s.t.nodes['Principled BSDF']; s.out=s.t.nodes['Material Output']
    def n(s,kind,ins=None,**kw):
        x=s.t.nodes.new('ShaderNode'+kind)
        for k,v in kw.items(): setattr(x,k,v)
        for k,v in (ins or {}).items(): s.set(x.inputs[k],v)
        return x
    def set(s,sock,v):
        if isinstance(v,bpy.types.NodeSocket): s.t.links.new(v,sock)
        else:
            if hasattr(v,'__len__') and sock.type=='RGBA' and len(v)==3: v=(*v,1)
            sock.default_value=v
    def p(s,**kw):
        for k,v in kw.items(): s.set(s.b.inputs[k.replace('_',' ')],v)
        return s
    def math(s,op,a,b=0.,c=0.): 
        x=s.t.nodes.new('ShaderNodeMath'); x.operation=op
        for i,v in enumerate((a,b,c)): s.set(x.inputs[i],v)
        return x.outputs[0]
    def mix(s,f,a,b,blend='MIX'):
        x=s.t.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type=blend
        s.set(x.inputs[0],f); s.set(x.inputs[6],a); s.set(x.inputs[7],b); return x.outputs[2]
    def noise(s,scale,detail=4,vec=None,rough=.5,dist=0):
        x=s.n('TexNoise',{'Scale':scale,'Detail':detail,'Roughness':rough,'Distortion':dist})
        s.set(x.inputs['Vector'],vec if vec is not None else s.n('TexCoord').outputs['Object']); return x.outputs[0]
    def ramp(s,f,lo,hi,a=0.,b=1.):
        x=s.n('MapRange',{'Value':f,'From Min':lo,'From Max':hi,'To Min':a,'To Max':b},interpolation_type='SMOOTHSTEP'); return x.outputs[0]
    def attr(s,name): return s.n('Attribute',attribute_name=name)
    def bump(s,h,strength=.3,dist=.01): 
        s.set(s.b.inputs['Normal'],s.n('Bump',{'Height':h,'Strength':strength,'Distance':dist}).outputs[0]); return s
