"""python film.py WORK OUTDIR W H FPS SPP [first last | list like 0.6,5.4]   one unbroken fall: orbit -> storm -> summit (10.2 s)"""
import sys, os, math, ctypes as C, subprocess, time, numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
from PIL import Image
from scipy import ndimage as N
from scipy.interpolate import PchipInterpolator as PI, CubicSpline as CS
HERE=os.path.dirname(os.path.abspath(__file__)); WK,OUT,W,H,FPS,SPP=sys.argv[1],sys.argv[2],*map(int,sys.argv[3:7]); os.makedirs(OUT,exist_ok=True); F=C.c_float; I=C.c_int; PF=C.POINTER(F)
so=os.path.abspath(WK+'/dive.so'); src=HERE+'/dive.ispc'
if not os.path.exists(so) or os.path.getmtime(so)<os.path.getmtime(src):
    subprocess.run([os.environ.get('ISPC','ispc'),'-O3','--opt=fast-math','--target=avx512skx-x16','--pic','--addressing=32',src,'-o',WK+'/dive.o'],check=True); subprocess.run(['g++','-shared','-o',so+'.n',WK+'/dive.o'],check=True); os.replace(so+'.n',so)
L=C.CDLL(so)
class Cam(C.Structure): _fields_=[(k,F) for k in 'px py pz fx fy fz rx ry rz ux uy uz foc sx sy t'.split()]+[('W',I),('H',I)]+[(k,F) for k in 'mx my mz moon amb city twi sunx suny sunz edge lit slit plume sea seed'.split()]+[('nf',I)]
class Maps(C.Structure): _fields_=[(k,PF) for k in 'h sh sl ao cv pd pe ps n3 cov lights land fine alb'.split()]+[('n',I),('cell',F),('cx',F),('cy',F),('mn',I)]
me=np.load(WK+'/meta.npz'); M=Maps(); keep=[]
for k in 'h sh sl ao cv pd pe ps n3 cov lights land fine alb'.split(): a=np.ascontiguousarray(np.load(f'{WK}/{k}.npy'),np.float32); keep.append(a); setattr(M,k,a.ctypes.data_as(PF))
M.n=int(me['n']);M.cell=float(me['cell']);M.cx=float(me['cx']);M.cy=float(me['cy']);M.mn=keep[9].shape[0]
# the flight: seconds, height km, distance km, side km, pitch deg, roll deg
K=np.array([[0,430,570,40,-31.5,0],[1.3,384,505,34,-33,-1],[2.5,214,275,18,-41,-4],[3.4,76,86,6,-50,-7],[4.1,24.5,30,1.6,-56,-6],[4.7,11.4,13.6,.6,-52,-1],[5.2,6.4,6.5,.22,-33,4],[5.75,4.42,4.72,.12,-14,3.4],[6.5,3.80,4.25,.05,-7.2,.8],[7.6,3.68,4.1,.02,-6.6,0],[8.8,3.63,3.92,0,-6.75,0],[10.2,3.61,3.84,0,-6.9,0]])
T=K[:,0]; lz=PI(T,np.log(K[:,1])); lx=PI(T,np.log(K[:,2])); sy=PI(T,K[:,3]); pit=PI(T,K[:,4]); rol=PI(T,K[:,5])
sm=lambda f,t,w=.16:sum(f(min(max(t+w*o,0),10.2))*g for o,g in zip((-1.5,-1,-.5,0,.5,1,1.5),(.06,.12,.2,.24,.2,.12,.06)))
def ss(a,b,x): t=min(1,max(0,(x-a)/(b-a))); return t*t*(3-2*t)
# lightning: start, x, y, z, strength, radius, strokes
FL=[(1.05,-95,-70,6,.8,24),(1.62,40,95,6,.65,21),(2.12,-60,62,7,.9,20),(2.45,70,-55,6,.8,17),(2.75,38,-1,6,2.6,4.6),(3.05,24,9,7,3.2,4.2),(3.42,15,1.5,8,3.0,4.0),(3.85,22,-8,7,3.4,3.6),(4.12,14,-1.5,9,3.2,2.8),(4.44,12.2,3.2,9.4,1.7,1.7),(4.82,9.8,-2.2,6.6,1.5,1.5),(6.55,-74,-24,7,2.6,6.),(7.85,-76,-27,7.5,3.2,6.5),(8.05,-70,-21,6.5,2.0,5.),(9.35,-78,-26,7,1.3,6.)]
def stroke(q): return 0 if q<0 else ss(0,.035,q)*(math.exp(-q*9)+(.75*math.exp(-(q-.13)*11) if q>.13 else 0)+(.35*math.exp(-(q-.29)*7) if q>.29 else 0))
def cam(t,W,H):
    c=Cam(); c.W,c.H,c.t=W,H,t; z,D,y=math.exp(sm(lz,t)),math.exp(sm(lx,t)),sm(sy,t); c.px,c.py,c.pz=D,y,z; p,ro=math.radians(sm(pit,t)),math.radians(sm(rol,t)); wide=W>H; c.foc=W/2/math.tan(math.radians(20)) if not wide else H*.90; e=ss(5.3,6.9,t); tip=math.atan2(4.75-z,D)-math.atan((.20 if wide else .23)*H/c.foc); p=p*(1-e)+tip*e
    yaw=math.atan2(-y,D); f=np.array([-math.cos(p)*math.cos(yaw),math.cos(p)*math.sin(yaw),math.sin(p)]); r=np.array([math.sin(yaw),math.cos(yaw),0.]); u=np.cross(r,f); r2=r*math.cos(ro)+u*math.sin(ro); u2=u*math.cos(ro)-r*math.sin(ro)
    c.fx,c.fy,c.fz=f; c.rx,c.ry,c.rz=r2; c.ux,c.uy,c.uz=u2; e=ss(4.6,7.4,t)
    c.sx=.16*W/c.foc*e if wide else 0; c.sy=0; ma,me=(1.20,.27) if t<4.86 else (1.377,.4841); c.mx,c.my,c.mz=math.cos(ma)*math.cos(me),math.sin(ma)*math.cos(me),math.sin(me)
    c.moon=.36+.18*ss(2.4,3.6,t)+1.15*ss(4.7,5.2,t); c.amb=.030-.002*ss(4.6,5.6,t); c.city=1.1*ss(.25,1.9,t); c.moon*=ss(.35,2.1,t); c.seed=ss(4.55,5.05,t); c.sea=1-.72*c.seed; c.twi=2.8*ss(.02,1.2,t)*(1-ss(3.6,4.8,t)); el=math.radians(-24.2+3.2*ss(0,2.4,t)); az=math.radians(9); c.sunx,c.suny,c.sunz=-math.cos(el)*math.cos(az),math.cos(el)*math.sin(az),math.sin(el)
    c.edge=1.05-3.9*ss(7.05,8.35,t); q=t-5.2; c.lit=0 if q<0 else ss(0,.05,q)*(.9*math.exp(-q*4.2)+(.8*math.exp(-(q-.17)*4.5) if q>.17 else 0)+(.42*math.exp(-(q-.52)*3.2) if q>.52 else 0)); c.slit=1.5; c.plume=1
    fl=[(x,y,z,s*stroke(t-a),rr) for a,x,y,z,s,rr in FL if 0<=t-a<1.1]; fl+=[(13.,-4.,7.,1.0*c.lit,2.4)] if 0<c.lit else []; c.nf=len(fl); return c,np.array(fl+[(0,0,0,0,1)],np.float32)
rg=np.random.default_rng(4); NS=26000; v=rg.normal(size=(NS,3)); v/=np.linalg.norm(v,axis=1)[:,None]; mag=np.minimum((rg.random(NS)+2e-5)**-.80,2600)*.0085; col=np.stack([np.full(NS,.80),np.full(NS,.90),np.ones(NS)],1)+rg.normal(size=(NS,1))*np.array([[.10,.03,-.05]]); col=np.clip(col,.55,1)*np.array([.93,.97,1.]); col[:,0]=np.minimum(col[:,0],col[:,2]*.93); col[:,1]=np.minimum(col[:,1],col[:,2]*.98)
def stars(c,W,H,S,w):
    f=np.array([c.fx,c.fy,c.fz]);r=np.array([c.rx,c.ry,c.rz]);u=np.array([c.ux,c.uy,c.uz]); z=v@f; k=z>.1; X=((v@r)[k]/z[k]+c.sx)*c.foc+W/2-.5; Y=H/2-((v@u)[k]/z[k]+c.sy)*c.foc-.5; k2=(X>2)&(Y>2)&(X<W-3)&(Y<H-3); X,Y=X[k2],Y[k2]; q=(mag[k,None]*col[k])[k2]*w*(W/1206)**2; s=max(.55,.72*W/1206) if W<H else .8; ix,iy=np.round(X).astype(int),np.round(Y).astype(int)
    for a in range(-2,3):
        for b in range(-2,3): g=np.exp(-((ix+a-X)**2+(iy+b-Y)**2)/(2*s*s))/(6.283*s*s); np.add.at(S,(iy+b,ix+a),q*g[:,None])
pool=TP(4)
def picture(t,name):
    A=np.zeros((H,W,4),np.float32); S=np.zeros((H,W,3),np.float32); t0=time.time()
    for s in range(SPP):
        c,fl=cam(max(0,t+((s+.5)/SPP-.5)*.5/min(FPS,30)),W,H); L_=lambda j:L.row(C.byref(c),C.byref(M),fl.ctypes.data_as(PF),j,s,A[j].ctypes.data_as(PF)); list(pool.map(L_,range(H),chunksize=4)); [stars(cam(max(0,t+((s+(q+.5)/4)/SPP-.5)*.5/min(FPS,30)),W,H)[0],W,H,S,.25/SPP) for q in range(4)]
    A/=SPP; x=A[...,:3]+S*A[...,3:]*14; x*=ss(-.02,.35,t)
    sc=W/1206 if W<H else H/1440; ds=max(1,round(4*sc)); y=x[:H//ds*ds,:W//ds*ds].reshape(H//ds,ds,W//ds,ds,3).mean((1,3)); bl=sum(g*np.stack([N.gaussian_filter(y[...,k],q*sc*4/ds/4) for k in range(3)],-1) for q,g in ((6,.05),(22,.035),(80,.022))); bl=np.stack([N.zoom(bl[...,k],(H/bl.shape[0],W/bl.shape[1]),order=1) for k in range(3)],-1); x=x*.92+bl
    x*=2.3; l=x@np.array([.2126,.7152,.0722],np.float32); x=np.maximum(0,x-.0035); m=lambda q:(q*(2.51*q+.03))/(q*(2.43*q+.59)+.14); x=m(x*.62)
    yy,xx=np.mgrid[:H,:W]; vg=1-.30*np.clip((((xx/W-.5)*1.25)**2+((yy/H-.45)*1.15)**2)*2,0,1); g=np.random.default_rng(int(t*1000)).normal(size=(H,W,1)); x=np.clip(x*vg[...,None],0,1)**(1/2.2)*255; x=x+g*(1.1+1.6*np.sqrt(x/255)*(1-x/255))
    f=f'{OUT}/{name}.png'; Image.fromarray(np.clip(x+.5,0,255).astype('u1')).save(f+'.tmp.png'); os.replace(f+'.tmp.png',f); print(name,round(t,2),round(time.time()-t0,1),'s',flush=True)
a=sys.argv[7:] 
if a and (',' in a[0] or '.' in a[0]): [picture(float(q),'s%05.2f'%float(q)) for q in a[0].split(',') if q]
else:
    n=round(10.2*FPS); lo,hi=(int(a[0]),int(a[1])) if len(a)>1 else (0,n)
    for k in range(lo,min(hi,n)):
        if not os.path.exists(f'{OUT}/{k:04d}.png'): picture(k/FPS,f'{k:04d}')
