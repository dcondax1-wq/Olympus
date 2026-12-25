import numpy as np,sys
from PIL import Image
S=sys.argv[1]+'/';d=np.load(S+'nerves.npz');P,r,ln=d['P'],d['r'],d['ln'];o=np.r_[0,np.cumsum(ln)]
views=[(0,(0,.9,0),470),(90,(0,.9,.05),470),(0,(0,1.6,0),1700),(0,(-.36,1.0,.25),2400)];im=np.zeros((900,420*4),float)
for i,(yaw,c,s) in enumerate(views):
    a=np.radians(yaw);R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]]);q=(P-c)@R.T*s
    for a0,l in zip(o[:-1],ln):
        A,B=q[a0:a0+l-1],q[a0+1:a0+l];n=max(2,int(np.abs(B-A).max())+1)
        t=np.linspace(0,1,n)[:,None,None];X=(A+(B-A)*t).reshape(-1,3);w=np.tile(r[a0:a0+l-1],n);x=(X[:,0]+210).astype(int);y=(450-X[:,1]).astype(int);m=(x>=0)&(x<420)&(y>=0)&(y<900)
        np.maximum.at(im,(y[m],x[m]+420*i),np.clip(w[m]*70000+50,0,255))
Image.fromarray(im.clip(0,255).astype('u1')).save(S+'nv.png')
