import sys; sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))  # which windows upstairs the last picture shows, lit or dark: python vis.py W H
import opening as O, set as S, bpy, numpy as np
from mathutils import Vector
W,H=map(int,sys.argv[1:3]); O.setup(W,H,4); O.pose(6.9); O.lights(6.9); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); sc=bpy.context.scene
M=np.array(O.cam.matrix_world); ty=12/O.cam.data.lens; tx=ty*W/H
r=[]
for k,o in S.UP.items():
    vs=np.array([v.co for v in o.data.vertices]); hit=0; q=(vs-M[:3,3])@M[:3,:3]; x=q[:,0]/-q[:,2]/tx*.5+.5; y=.5-q[:,1]/-q[:,2]/ty*.5
    if q[:,2].max()>0 or x.min()<0 or x.max()>1 or y.min()<0 or y.max()>1: continue
    for a in (.2,.5,.8):
        for b in (.2,.5,.8):
            p=(vs[0]*(1-a)+vs[1]*a)*(1-b)+(vs[3]*(1-a)+vs[2]*a)*b; d=Vector(p)-Vector(M[:3,3]); L=d.length; org=Vector(M[:3,3]); d.normalize()
            for _ in range(6):
                ok,loc,n,i,ob,m=sc.ray_cast(dg,org,d)
                if ok and ob.name.startswith('glass'): org=loc+d*.002; continue
                break
            hit+= ok and ob.name==o.name
    if hit>=1: r.append((round((y.max()-y.min())*2622), k, 'lit' if o.color[3]>0 else 'dark', hit))
r.sort(reverse=True); print(len(r),'visible; dark',sum(q[2]=='dark' for q in r)); print(r)
