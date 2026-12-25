"""THE GIANT: one film-grade frame. python scene.py -- out_prefix [--pct 25] [--spp 48] [--t 0..1] [--w 1206 --h 2622] [--nohead]
Writes <out>.exr (linear colour + depth). grade.py turns it into the picture."""
import bpy, sys, os, glob, math, argparse, time, tempfile, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
sys.path += glob.glob(bpy.utils.resource_path('LOCAL')+'/python/lib/python*/site-packages')
import openvdb as vdb
HERE=os.path.dirname(os.path.abspath(__file__)); TAU=2*math.pi
ICE=np.array([.30,.68,1.0]); VIO=np.array([.42,.10,1.0]); WHT=np.array([.86,.92,1.0]); CV=np.array([.44,.12,1.0])
FLOOR=5.05                                    # body height where the cloud sea sits (becomes z=0)

def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def rot(ax,d):
    c,s=math.cos(math.radians(d)),math.sin(math.radians(d))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]]) if ax=='x' else np.array([[c,-s,0],[s,c,0],[0,0,1]])

# ---------- materials ----------
class NT:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name); s.m.use_nodes=True; s.t=s.m.node_tree; s.t.nodes.clear()
        s.out=s.t.nodes.new('ShaderNodeOutputMaterial')
    def n(s,typ,_in=None,**k):
        x=s.t.nodes.new('ShaderNode'+typ)
        for a,b in k.items(): setattr(x,a,b)
        for a,b in (_in or {}).items():
            i=x.inputs[a]
            if hasattr(b,'bl_idname') or isinstance(b,bpy.types.NodeSocket): s.t.links.new(b if isinstance(b,bpy.types.NodeSocket) else b.outputs[0],i)
            else: i.default_value=b
        return x
    def math(s,op,a,b=0.,c=0.): return s.n('Math',{0:a,1:b,2:c},operation=op).outputs[0]
    def attr(s,name): return s.n('Attribute',attribute_name=name)
    def surf(s,x): s.t.links.new(x.outputs[0],s.out.inputs['Surface'])
    def vol(s,x): s.t.links.new(x.outputs[0],s.out.inputs['Volume'])
def col(c,k=1.): return (*(np.asarray(c)*k),1)

def mesh(name,v,f,mat,sub=0,attrs=None,smoothf=True):
    me=bpy.data.meshes.new(name); f=np.asarray(f); k=f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,'f4').ravel())
    me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel().astype('i4'))
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,k,dtype='i4'))
    me.polygons.foreach_set('use_smooth',np.full(len(f),smoothf))
    for a,d in (attrs or {}).items():
        d=np.asarray(d,'f4')
        if d.ndim==1: me.attributes.new(a,'FLOAT','POINT').data.foreach_set('value',d)
        else: me.attributes.new(a,'FLOAT_VECTOR','POINT').data.foreach_set('vector',d.ravel())
    me.update(calc_edges=True); me.validate(); me.materials.append(mat)
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o)
    if sub: s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub
    return o
def light(name,typ,loc,e,c,size=1.,look=None,**k):
    L=bpy.data.lights.new(name,typ); L.energy=e; L.color=tuple(c)
    if typ=='AREA': L.shape='RECTANGLE'; L.size=size if np.isscalar(size) else size[0]; L.size_y=size if np.isscalar(size) else size[1]
    elif typ=='POINT': L.shadow_soft_size=size
    o=bpy.data.objects.new(name,L); o.location=loc; bpy.context.collection.objects.link(o)
    if look is not None: o.rotation_euler=(Vector(look)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    for a,b in k.items(): setattr(o,a,b)
    return o

# ---------- the figure ----------
YAW=25
def pose(p,w):
    piv=np.array([0,-.25,6.75]); R=rot('z',-7)@rot('x',15); q=(p-piv)@R.T+piv
    p=p+(q-p)*w[:,None]; return p@rot('z',YAW).T-np.array([0,0,FLOOR])
def figure(t,A):
    a=np.load(HERE+'/assets.npz'); V=a['V'].astype(float); F=a['F']; bv=a['bv'].astype(float); bf=a['bf']
    z0=V[:,2].copy(); P=pose(V,smooth(5.95,6.95,z0))
    lid=np.zeros(len(V))                                  # the empty pockets behind the closed lids stay hidden: glass is black there
    for sx in (-.31,.31): lid=np.maximum(lid,np.exp(-(np.linalg.norm((V-[sx,-1.12,7.40])/[.40,.42,.27],axis=1))**4))
    lash=np.zeros(len(V))
    for sx in (-.31,.31): lash=np.maximum(lash,np.exp(-(np.linalg.norm((V-[sx,-1.32,7.345])/[.44,.34,.11],axis=1))**4))
    b=bv*np.array([.90,.90,.88])+np.array([0,-.40,7.72]); BP=pose(b,np.ones(len(b)))
    # glass
    m=NT('glass'); lp=m.n('LightPath'); clear=m.attr('clear').outputs['Fac']; glow=m.attr('glow')
    noise=m.n('TexNoise',{'Scale':1.3,'Detail':2.})
    tint=m.n('MixRGB',{0:clear,1:col((.035,.04,.075)),2:col((.80,.84,.98))})
    refr=m.n('BsdfRefraction',{'Color':tint,'IOR':1.10,'Roughness':.015})
    gl=m.n('BsdfAnisotropic' if hasattr(bpy.types,'ShaderNodeBsdfAnisotropic') else 'BsdfGlossy',{'Color':(1,1,1,1),'Roughness':.13})
    fr=m.n('Fresnel',{'IOR':1.55}); geo=m.n('NewGeometry')
    frf=m.math('MULTIPLY',m.math('MULTIPLY',fr.outputs[0],m.math('SUBTRACT',1.,m.math('MULTIPLY',m.attr('lash').outputs['Fac'],.96))),m.math('SUBTRACT',1.,m.math('MULTIPLY',geo.outputs['Backfacing'],.75)))
    dark=m.n('MixShader',{0:m.math('MAXIMUM',m.math('MULTIPLY',m.math('SUBTRACT',1.,clear),.80),m.math('MULTIPLY',m.attr('lid').outputs['Fac'],1.)),1:refr,2:m.n('BsdfDiffuse',{'Color':col((.040,.042,.075))})})
    body=m.n('MixShader',{0:frf,1:dark,2:gl})
    em=m.n('Emission',{'Color':glow.outputs['Color'],'Strength':1.})
    add=m.n('AddShader',{0:body,1:em})
    tr=m.n('BsdfTransparent',{'Color':col((.62,.66,.85))})
    vis=m.n('MixShader',{0:m.attr('vis').outputs['Fac'],1:m.n('BsdfTransparent'),2:add})
    m.surf(m.n('MixShader',{0:lp.outputs['Is Shadow Ray'],1:vis,2:tr}))
    tree=cKDTree(BP); d,_=tree.query(P)
    clear=.10+.90*smooth(7.52,7.92,z0+.50*smooth(-1.05,-.45,V[:,1]))     # black glass up to the brow, clear above; further back the clear part reaches lower
    g=np.exp(-d/.30)[:,None]*VIO*.030+np.exp(-d/.9)[:,None]*(.5*ICE+.5*VIO)*.006
    if not A.nohead: mesh('giant',P,F,m.m,3,{'clear':clear,'glow':g,'lid':lid,'lash':lash,'vis':smooth(-.40,.0,P[:,2])})
    # brain
    E=np.concatenate([bf[:,[0,1]],bf[:,[1,2]],bf[:,[2,0]]]); n=len(b)
    W=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); W.data[:]=1
    deg=np.asarray(W.sum(1)).ravel(); L=lambda x:(W@x)/(deg[:,None] if x.ndim>1 else deg)
    fn=np.cross(b[bf[:,1]]-b[bf[:,0]],b[bf[:,2]]-b[bf[:,0]]); N=np.zeros_like(b)
    for i in range(3): np.add.at(N,bf[:,i],fn)
    N/=np.linalg.norm(N,axis=1)[:,None]+1e-9
    if (N*(b-b.mean(0))).sum()<0: N=-N
    s=b.copy()
    for _ in range(6): s=L(s)
    c=((s-b)*N).sum(1)                                   # >0 in the grooves
    for _ in range(1): c=.5*c+.5*L(c)
    c/=np.percentile(abs(c),90); groove=smooth(-.25,1.0,c); ridge=smooth(.1,1.0,-c)
    rng=np.random.default_rng(5); act=np.zeros(n)
    for i in range(7):                                   # thoughts: soft fronts of light crossing the folds, whole turns per loop
        o=b[rng.integers(n)]; r=np.linalg.norm(b-o,axis=1); ph=(r*.75-t*1+i/7*3.7)%1
        act+=np.exp(-((ph-.5)/.10)**2)*np.exp(-r/.75)
    act=np.clip(act,0,1.6)
    front=smooth(-.9,.9,-(b[:,1]+.4)/.8+(b[:,2]-7.7)*.5)[:,None]
    base=VIO*(1-front*.55)+ICE*front*.55
    colr=groove[:,None]*base*3.2+groove[:,None]**3*WHT*.35+ridge[:,None]*VIO*.05
    colr=colr*(.45+1.5*act[:,None])+(groove[:,None]**2*act[:,None]**2)*(WHT*3.4+ICE*1.6)
    bm=NT('brain'); e=bm.attr('em'); lw=bm.n('LayerWeight',{'Blend':.35})
    rim=bm.n('Emission',{'Color':col(ICE),'Strength':bm.math('MULTIPLY',bm.math('POWER',lw.outputs['Facing'],2.5),.55)})
    pb=bm.n('BsdfPrincipled',{'Base Color':col((.05,.03,.12)),'Roughness':.28,'Coat Weight':.6,'IOR':1.5})
    bm.surf(bm.n('AddShader',{0:bm.n('AddShader',{0:pb,1:bm.n('Emission',{'Color':e.outputs['Color'],'Strength':1.0})}),1:rim}))
    bm.m.cycles.emission_sampling='NONE'
    if not A.nohead: mesh('brain',BP,bf,bm.m,2,{'em':colr})
    bc=BP.mean(0)
    if 1:                                                # the lights stay on in the clean plate too, so the layers match
        for i,(off,cc,e) in enumerate((((-.25,-.3,.1),ICE*.6+VIO*.4,26),((.25,.25,.05),VIO,30),((0,0,-.35),VIO*.7+ICE*.3,20))):
            light(f'mind{i}','POINT',tuple(bc+np.array(off)),e*(1+.10*math.sin(TAU*(t+i/3))),cc,.28,visible_camera=False,visible_glossy=False,visible_transmission=False)
    # nerve threads: shortest paths through a random cloud of points inside the body
    if not A.nohead:
        q=[Vector(x) for x in P]; bvh=BVHTree.FromPolygons(q,[tuple(f) for f in F])
        lo,hi=P.min(0),P.max(0); pts=[]
        root=pose(np.array([[0,-.12,7.12]]),np.ones(1))[0]
        cand=rng.uniform(lo,hi,(60000,3))
        for x in cand:
            h=bvh.find_nearest(Vector(x))
            if h[0] is None: continue
            dd=(h[0]-Vector(x)).dot(h[1])
            if dd>.035: pts.append(x)
        pts=np.array(pts)[:14000]; pts=pts[~(cKDTree(BP).query(pts)[0]<.10)]; pts=np.r_[[root],pts]
        dk,ik=cKDTree(pts).query(pts,k=14); I=np.repeat(np.arange(len(pts)),13); J=ik[:,1:].ravel(); W2=dk[:,1:].ravel()**1.7
        dist,pre=dijkstra(coo_matrix((W2,(I,J)),(len(pts),)*2).tocsr(),directed=False,indices=0,return_predecessors=True)
        zz=pts[:,2]; prob=np.where(zz<.9,1.,.0)+np.where(zz>1.3,.10,0); prob[~np.isfinite(dist)]=0; prob/=prob.sum()
        T=rng.choice(len(pts),900,replace=False,p=prob); flow=np.zeros(len(pts))
        for x in T:
            while x>=0 and x!=0: flow[x]+=1; x=pre[x]
        used=np.where(flow>0)[0]; pos=pts.copy()
        for _ in range(4):
            new=pos.copy(); cnt=np.ones(len(pts)); u=used[pre[used]>=0]
            np.add.at(new,u,pos[pre[u]]); np.add.at(cnt,u,1); np.add.at(new,pre[u],pos[u]); np.add.at(cnt,pre[u],1)
            pos=new/cnt[:,None]; pos[0]=root
        # path length
        pl=np.zeros(len(pts)); 
        for x in used[np.argsort(dist[used])]: pl[x]=pl[pre[x]]+np.linalg.norm(pos[x]-pos[pre[x]])
        seg=used[pre[used]>=0]; seg=seg[pos[seg][:,2]>-.30]; a0,a1=pos[pre[seg]],pos[seg]; r=np.clip(.0021*flow[seg]**.42,.0024,.0115)
        r0=np.clip(.0021*np.maximum(flow[pre[seg]],1)**.42,.0024,.0115); r0=np.where(pre[seg]==0,r,np.minimum(r0,r*1.5))
        ax=a1-a0; ax/=np.linalg.norm(ax,axis=1)[:,None]+1e-9; up=np.where(abs(ax[:,2:])<.9,[[0,0,1.]],[[1.,0,0]]); x1=np.cross(ax,up); x1/=np.linalg.norm(x1,axis=1)[:,None]; x2=np.cross(ax,x1)
        S=5; vs=[];pls=[];fl=[]
        for k in range(S):
            c,sn=math.cos(TAU*k/S),math.sin(TAU*k/S); dirv=c*x1+sn*x2
            vs+= [a0+dirv*r0[:,None],a1+dirv*r[:,None]]; pls+=[pl[pre[seg]],pl[seg]]; fl+=[flow[seg]]*2
        M=len(seg); vs=np.concatenate(vs); pls=np.concatenate(pls); fl=np.concatenate(fl); fc=[]
        for k in range(S):
            k2=(k+1)%S; fc.append(np.stack([2*k*M+np.arange(M),2*k2*M+np.arange(M),(2*k2+1)*M+np.arange(M),(2*k+1)*M+np.arange(M)],1))
        pulse=np.exp(-((((pls*.55-t*2)%1)-.5)/.13)**2)+.6*np.exp(-((((pls*.31-t+.4)%1)-.5)/.09)**2)
        k=np.clip(fl/60,0,1)[:,None]; fade=np.exp(-pls/4.5)[:,None]
        ce=(VIO*(1-k*.4)+ICE*k*.5+WHT*k*.25)*(1.4+4.2*pulse[:,None])*fade*(.8+1.6*k)*smooth(-.30,.10,vs[:,2])[:,None]
        tm=NT('nerve'); tm.surf(tm.n('Emission',{'Color':tm.attr('em').outputs['Color'],'Strength':1.7})); tm.m.cycles.emission_sampling='NONE'
        mesh('nerves',vs,np.concatenate(fc),tm.m,0,{'em':ce})
    neck=pose(np.array([[0,-.1,6.3],[0,-.3,5.3]]),np.array([.4,0.]))
    if not A.nohead: light('neck','POINT',tuple(neck[0]),7,VIO*.6+ICE*.4,.12,visible_camera=False,visible_glossy=False,visible_transmission=False)
    for nm,pt,e_,c_ in (('cl1',(-1.9,-1.5,-.12),46,CV),('cl2',(1.75,-1.3,-.10),24,ICE),('cl3',(-2.6,2.5,.0),36,CV*.7+ICE*.3),('cl4',(2.8,3.0,.0),44,ICE),('cl5',(.2,-8.0,-.35),1.5,ICE)):
        light(nm,'POINT',pt,e_*(1+.18*math.sin(TAU*(t+pt[0]*.3))),c_,.25,visible_camera=False,visible_glossy=False,visible_transmission=False)
    light('chest','POINT',tuple(neck[1]),120,CV,.3,visible_camera=False,visible_glossy=False,visible_transmission=False)
    return BP

# ---------- clouds ----------
def noise_cube(seed,N=160):
    r=np.random.default_rng(seed).normal(size=(N,)*3).astype('f4'); r=gaussian_filter(r,3.4,mode='wrap'); return r/r.std()
NC=[noise_cube(s) for s in (1,2)]
def fbm(X,Y,Z,scale,octs,t,vel,cube=0,ridged=False):
    """looping flow: two copies half a loop apart, cross-faded"""
    out=0; w1=.5-.5*math.cos(TAU*t)
    for w,ph in ((w1,t-.5),(1-w1,(t+.5)%1-.5)):
        if w<1e-4: continue
        amp=1.; f=scale; s=0; tot=0
        for o in range(octs):
            v=ph*(1+.35*o); off=17.3*o
            n=map_coordinates(NC[(cube+o)%2],[((X-vel[0]*v)*f*12+off)%160,((Y-vel[1]*v)*f*12+off*1.7)%160,((Z-vel[2]*v)*f*12+off*.6)%160],order=1,mode='grid-wrap')
            s=s+amp*(1-1.6*abs(n) if ridged else n); tot+=amp*amp; amp*=.52; f*=2.07
        out=out+w*s/math.sqrt(tot)
    return out
def cloud_grid(name,x,y,z,vox,t,tmp,near):
    X,Y,Z=np.meshgrid(*[np.arange(a,b,vox,dtype='f4') for a,b in (x,y,z)],indexing='ij')
    x2,y2=X[:,:,0],Y[:,:,0]; z2=np.zeros_like(x2)
    big=fbm(x2,y2,z2,.16,3,t,(.10,.05,.10)); bil=fbm(x2,y2,z2+3,.55,3,t,(.10,.04,.12),1,True)
    clr=np.exp(-(((x2-.05)/1.42)**2+((y2+5.1)/1.85)**2)**1.6) if near else 0*x2      # the window onto the city
    bank=np.exp(-((x2/3.4)**2+((y2+.3)/1.7)**2))                                      # clouds pile up round the chest
    top=.02+.20*big+.24*bil+.34*bank-1.3*clr
    det=fbm(X,Y,Z,1.0,5 if near else 3,t,(.12,.05,.16),0,True)
    bot=-.42
    d=smooth(0,.075,top[:,:,None]+.30*det-Z)*smooth(bot-.12,bot+.12,Z+.05*det)
    d*=np.clip(.62+.38*big[:,:,None]+.35*det,.04,2)
    veil=.022*np.exp(-np.maximum(Z,0)/.55)*(1+.5*big[:,:,None])*(1-.75*clr[:,:,None]) # thin haze above the sea
    dens=(d*10.+veil*(Z>bot)).astype('f4')
    if near:                                                                          # soft front edge
        dens*=smooth(y[0],y[0]+1.2,Y)
    dens[:2]=dens[-2:]=0; dens[:,:2]=dens[:,-2:]=0; dens[:,:,:2]=dens[:,:,-2:]=0
    g=vdb.FloatGrid(); g.copyFromArray(np.where(dens<.004,0,dens)); g.name='density'; g.gridClass=vdb.GridClass.FOG_VOLUME
    g.transform=vdb.createLinearTransform([[vox,0,0,0],[0,vox,0,0],[0,0,vox,0],[x[0],y[0],z[0],1]])
    p=f'{tmp}/{name}.vdb'; vdb.write(p,grids=[g]); v=bpy.data.volumes.new(name); v.filepath=p
    o=bpy.data.objects.new(name,v); bpy.context.collection.objects.link(o); return o
def clouds(t,tmp,q):
    m=NT('cloud'); at=m.attr('density')
    # scatter + matching absorption = neutral extinction. Scatter alone lets red through (a sunset: brown clouds).
    m.vol(m.n('AddShader',{0:m.n('VolumeScatter',{'Color':col((.76,.85,.97)),'Density':at.outputs['Fac'],'Anisotropy':.25}),1:m.n('VolumeAbsorption',{'Color':col((.76,.85,.97)),'Density':at.outputs['Fac']})}))
    a=cloud_grid('near',(-4.6,4.6),(-11.,8.8),(-.62,1.4),.036/q,t,tmp,True); b=cloud_grid('far',(-20,20),(8.6,75),(-.65,.9),.16,t,tmp,False)
    for o in (a,b): o.data.materials.append(m.m)

# ---------- the city ----------
def city(t):
    rng=np.random.default_rng(11); G=-.85
    riv=lambda y: -.55+.55*np.sin(y*.55+1.2)+.10*np.sin(y*1.7)
    gm=NT('ground'); gm.surf(gm.n('BsdfPrincipled',{'Base Color':col((.004,.005,.009)),'Roughness':.22,'IOR':1.4}))
    mesh('ground',[[-30,-14,G],[30,-14,G],[30,40,G],[-30,40,G]],[[0,1,2,3]],gm.m)
    n=7000; x=rng.uniform(-3.2,3.2,n); y=rng.uniform(-4.4,4,n); s=.095
    x=np.round(x/s)*s+rng.choice([-.022,.022],n); y=np.round(y/s)*s+rng.choice([-.022,.022],n)
    key=np.unique(np.stack([np.round(x/.02),np.round(y/.02)],1),axis=0,return_index=True)[1]; x,y=x[key],y[key]
    dq=map_coordinates(NC[0][:,:,7],[(x*18)%160,(y*18)%160],order=1,mode='grid-wrap'); ok=(abs(x-riv(y))>.21)&(dq>-.35)&~((np.round(x/s)%4==0)&(abs(x/s-np.round(x/s))<.3)); x,y=x[ok],y[ok]; n=len(x)
    core=np.exp(-(((x-.55)/.55)**2+((y+2.6)/.9)**2))+.45*np.exp(-(((x+1.0)/.4)**2+((y+1.4)/.8)**2))
    h=.025+.05*rng.random(n)+core*rng.random(n)**2.0*.80; wd=rng.uniform(.012,.019,n)
    c=np.array([[-1,-1,0],[1,-1,0],[1,1,0],[-1,1,0],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
    v=np.stack([x,y,np.full(n,G)],1)[:,None]+c[None]*np.stack([wd,wd,h],1)[:,None]
    f=np.array([[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7],[4,5,6,7]])[None]+8*np.arange(n)[:,None,None]
    a,b=np.meshgrid(np.linspace(-1,1,2),[0]); 
    bm=NT('tower'); geo=bm.n('NewGeometry'); sp=bm.n('SeparateXYZ',{0:geo.outputs['Position']}); sd=bm.attr('seed').outputs['Fac']
    fl=lambda s_,k: bm.math('FLOOR',bm.math('MULTIPLY',s_,k))
    u=bm.math('ADD',sp.outputs[0],sp.outputs[1]); cell=bm.n('CombineXYZ',{0:fl(u,150.),1:fl(sp.outputs[2],95.),2:sd})
    wn=bm.n('TexWhiteNoise',{'Vector':cell},noise_dimensions='3D'); on=bm.math('GREATER_THAN',wn.outputs['Value'],.80)
    frz=bm.math('FRACT',bm.math('MULTIPLY',sp.outputs[2],95.)); on=bm.math('MULTIPLY',on,bm.math('LESS_THAN',frz,.55))
    nz=bm.n('SeparateXYZ',{0:geo.outputs['Normal']}); on=bm.math('MULTIPLY',on,bm.math('LESS_THAN',nz.outputs[2],.5))
    cr=bm.n('MixRGB',{0:wn.outputs['Color'],1:col(ICE),2:col(WHT)})
    e=bm.n('Emission',{'Color':cr,'Strength':bm.math('MULTIPLY',on,1.1)})
    bm.surf(bm.n('AddShader',{0:bm.n('BsdfPrincipled',{'Base Color':col((.01,.012,.02)),'Roughness':.25}),1:e})); bm.m.cycles.emission_sampling='NONE'
    mesh('towers',v.reshape(-1,3),f.reshape(-1,4),bm.m,0,{'seed':np.repeat(rng.random(n)*50,8)},False)
    # lamps: streets, avenues, bridge, tower tips
    P=[];C=[];R=[]
    def lamp(p,c,r): P.append(p);C.append(c);R.append(np.broadcast_to(r,len(p)))
    m_=11000; X=rng.uniform(-3.4,3.4,m_); Y=rng.uniform(-4.4,6,m_); half=rng.random(m_)<.5
    X=np.where(half,np.round(X/s)*s+s/2,X); Y=np.where(half,Y,np.round(Y/s)*s+s/2)
    dist_=map_coordinates(NC[0][:,:,7],[(X*18)%160,(Y*18)%160],order=1,mode='grid-wrap'); k=(abs(X-riv(Y))>.19)&(dist_+.9*rng.normal(size=m_)*.6>-.15); X,Y=X[k],Y[k]; tw=.75+.35*np.sin(TAU*(t*rng.integers(1,4,len(X))+rng.random(len(X))))
    ave=(np.round((X-s/2)/s)%4==0)|(np.round((Y-s/2)/s)%5==0); mix=rng.random(len(X))[:,None]
    cc=(ICE*mix+WHT*(1-mix))*np.where(rng.random(len(X))<.13,1,0)[:,None]*0+(ICE*mix+WHT*(1-mix)); vio=rng.random(len(X))<.16; cc[vio]=VIO*1.2+.15
    lamp(np.stack([X,Y,np.full(len(X),G+.012)],1),cc*(np.where(ave,6.5,.9)*tw)[:,None],np.where(ave,.0042,.0030))
    for sd_ in (-1,1):                                                                # river banks
        yy=np.arange(-4.0,4,.06); lamp(np.stack([riv(yy)+sd_*.185,yy,np.full(len(yy),G+.012)],1),np.tile(ICE*7,(len(yy),1)),.0042)
    by=-3.05; bx=np.linspace(-.42,.42,57)+riv(by); th=.23                             # the bridge
    lamp(np.stack([bx,np.full(57,by),np.full(57,G+.075)],1),np.tile(WHT*13,(57,1)),.0045)
    q=(bx-riv(by)); tx=.20; cab=np.where(abs(q)<tx,.095+(th-.095)*(q/tx)**2,.075+(th-.075)*np.clip(1-(abs(q)-tx)/.22,0,1)**1.6)
    lamp(np.stack([bx,np.full(57,by),G+cab],1),np.tile(ICE*13,(57,1)),.0038)
    for sx in (-tx,tx): zz=np.linspace(.02,th+.02,14); lamp(np.stack([np.full(14,sx+riv(by)),np.full(14,by),G+zz],1),np.tile(ICE*.6*13+WHT*.4*13,(14,1)),.0045)
    top=h>.30; lamp(np.stack([x[top],y[top],G+h[top]+.008],1),np.tile(WHT*22,(top.sum(),1)),.0055)
    # aircraft: two beacons crossing the quiet sky
    pl=np.array([[1.12,-3.2,2.15],[-1.35,-1.8,1.75]])+np.array([[-.10,0,.006],[.07,0,.004]])*(t-.5)*0
    for p,k_ in zip(pl,(1.,.55)):
        bl=.55+.45*math.cos(TAU*2*t)
        lamp(np.array([p,p+[.030,0,-.003],p+[-.030,0,-.003]]),np.array([WHT*60*bl,ICE*6,VIO*10])*k_,np.array([.0036,.0022,.0022]))
    P=np.concatenate(P);C=np.concatenate(C);R=np.concatenate(R)
    oc=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float); of=np.array([[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]])
    lm=NT('lamp'); lm.surf(lm.n('Emission',{'Color':lm.attr('em').outputs['Color'],'Strength':1.})); lm.m.cycles.emission_sampling='NONE'
    mesh('lamps',(P[:,None]+oc[None]*R[:,None,None]).reshape(-1,3),(of[None]+6*np.arange(len(P))[:,None,None]).reshape(-1,3),lm.m,0,{'em':np.repeat(C,6,0)},False)
    light('cityglow','AREA',(.3,-2.8,G+.02),9,ICE*.9+VIO*.1,(3.,3.5),look=(.3,-2.8,5),visible_camera=False,visible_glossy=False)
    light('cityglow2','AREA',(-1,3,G+.02),9,CV*.6+ICE*.4,(9,7),look=(-1,3,5),visible_camera=False,visible_glossy=False)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--pct',type=float,default=25); ap.add_argument('--spp',type=int,default=48)
    ap.add_argument('--t',type=float,default=0.); ap.add_argument('--w',type=int,default=1206); ap.add_argument('--h',type=int,default=2622)
    ap.add_argument('--nohead',action='store_true'); ap.add_argument('--q',type=float,default=1.); ap.add_argument('--crop',type=float,nargs=4); ap.add_argument('--threads',type=int,default=0)
    A=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]); t=A.t%1; t0=time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; tmp=tempfile.mkdtemp()
    figure(t,A); print('figure',round(time.time()-t0,1)); clouds(t,tmp,A.q); print('clouds',round(time.time()-t0,1)); city(t); print('city',round(time.time()-t0,1))
    # key shapes for the glass: tall soft strips behind, a faint high top light
    light('rimL','AREA',(-5.0,3.4,3.2),210,ICE*.9+WHT*.1,(.5,6),look=(0,0,2.2),visible_camera=False)
    light('rimR','AREA',(4.6,3.0,2.6),260,VIO*.85+ICE*.15,(.5,6),look=(0,0,2.0),visible_camera=False)
    light('top','AREA',(3.2,-6.5,7.0),45,ICE*.6+WHT*.4,(4.5,2.2),look=(0,-.6,2.2),visible_camera=False,visible_glossy=False)
    light('face','AREA',(5.5,-6.5,2.6),380,ICE*.85+WHT*.15,(1.2,1.2),look=(.2,-.9,2.1),visible_camera=False,visible_glossy=False,visible_volume_scatter=False)
    light('moon','AREA',(-14,26,12),520,ICE*.9+VIO*.1,(9,9),look=(0,0,0),visible_camera=False,visible_glossy=False)
    w=bpy.data.worlds.new('w'); w.use_nodes=True; sc.world=w; nt=w.node_tree; bg=nt.nodes['Background']
    bg.inputs[0].default_value=(.0006,.0010,.0030,1); bg.inputs[1].default_value=1
    # soft studio lobes that only the glass can see
    N=nt.nodes; Lk=nt.links; tc=N.new('ShaderNodeTexCoord'); acc=None
    for d_,k_,c_ in (((.80,-.60,.16),14,ICE*4.0),((-.60,-.72,.42),14,VIO*2.8+ICE*.4),((.15,-.72,-.66),11,ICE*2.2+WHT*.3),((-.95,.1,.25),14,ICE*.8),((.35,-.35,.9),8,ICE*.10+VIO*.10)):
        d_=np.array(d_)/np.linalg.norm(d_); vm=N.new('ShaderNodeVectorMath'); vm.operation='DOT_PRODUCT'; Lk.new(tc.outputs['Generated'],vm.inputs[0]); vm.inputs[1].default_value=tuple(d_)
        e=N.new('ShaderNodeMath'); e.operation='MULTIPLY_ADD'; Lk.new(vm.outputs['Value'],e.inputs[0]); e.inputs[1].default_value=k_; e.inputs[2].default_value=-k_
        x=N.new('ShaderNodeMath'); x.operation='EXPONENT'; Lk.new(e.outputs[0],x.inputs[0])
        b=N.new('ShaderNodeBackground'); b.inputs[0].default_value=col(c_); Lk.new(x.outputs[0],b.inputs[1])
        if acc is None: acc=b
        else: ad=N.new('ShaderNodeAddShader'); Lk.new(acc.outputs[0],ad.inputs[0]); Lk.new(b.outputs[0],ad.inputs[1]); acc=ad
    lp=N.new('ShaderNodeLightPath'); mx=N.new('ShaderNodeMixShader'); Lk.new(lp.outputs['Is Glossy Ray'],mx.inputs[0]); Lk.new(bg.outputs[0],mx.inputs[1]); Lk.new(acc.outputs[0],mx.inputs[2]); Lk.new(mx.outputs[0],N['World Output'].inputs['Surface'])
    cam=bpy.data.cameras.new('cam'); co=bpy.data.objects.new('cam',cam); bpy.context.collection.objects.link(co); sc.camera=co
    D=13.9; sway=math.sin(TAU*t)
    co.location=(.10*sway,-D+.10*math.cos(TAU*t)-.10,1.65+.035*math.sin(TAU*t+.8)); 
    co.rotation_euler=(Vector((.12+.02*sway,0,.80))-co.location).to_track_quat('-Z','Y').to_euler()
    cam.sensor_fit='VERTICAL'; cam.angle=math.radians(32.4); cam.dof.use_dof=True; cam.dof.focus_distance=D-1.6; cam.dof.aperture_fstop=1.3; cam.clip_end=400
    r=sc.render; r.engine='CYCLES'; r.resolution_x=A.w; r.resolution_y=A.h; r.resolution_percentage=int(A.pct); r.film_transparent=False
    if A.threads: r.threads_mode='FIXED'; r.threads=A.threads
    if A.crop: r.use_border=True; r.use_crop_to_border=True; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=A.crop[0],A.crop[1],1-A.crop[3],1-A.crop[2]
    c=sc.cycles; c.samples=A.spp; c.use_adaptive_sampling=True; c.adaptive_threshold=.02; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.max_bounces=10; c.diffuse_bounces=1; c.glossy_bounces=3; c.transmission_bounces=8; c.volume_bounces=2; c.transparent_max_bounces=10
    c.sample_clamp_indirect=3; c.sample_clamp_direct=0; c.caustics_reflective=False; c.caustics_refractive=False; c.seed=int(t*1000); r.use_persistent_data=False
    for k_,v_ in (('volume_biased',True),('volume_max_steps',160),('volume_step_rate',2.)):
        if hasattr(c,k_): setattr(c,k_,v_)
    vl=sc.view_layers[0]; vl.use_pass_z=True
    im=r.image_settings
    if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='16'; r.filepath=os.path.abspath(A.out)
    r.use_file_extension=True; bpy.ops.render.render(write_still=True); print('TOTAL',round(time.time()-t0,1))
main()
