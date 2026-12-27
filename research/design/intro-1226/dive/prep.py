"""python prep.py WORK   public data -> maps for the renderer: real rock (USGS heights via the open terrain tiles), real city lights and the real storm of 2020-09-17 (NASA GIBS)"""
import sys, os, io, math, ctypes as C, subprocess, numpy as np, urllib.request as U
from concurrent.futures import ThreadPoolExecutor as P
from PIL import Image
from scipy import ndimage as N
W=sys.argv[1]; HERE=os.path.dirname(os.path.abspath(__file__)); os.makedirs(W,exist_ok=True); os.chdir(W)
def get(u):
    for k in range(4):
        try: return U.urlopen(u,timeout=90).read()
        except Exception as e: err=e
    raise err
def dem(z,rad,LAT,LON):
    n=2**z; la=math.radians(LAT); cx=(LON+180)/360*n; cy=(1-math.asinh(math.tan(la))/math.pi)/2*n; x0,y0=int(cx)-rad,int(cy)-rad; w=2*rad+1; H=np.zeros((w*256,)*2,np.float32)
    def one(a):
        i,j=a; t=np.asarray(Image.open(io.BytesIO(get(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x0+i}/{y0+j}.png'))).convert('RGB'),np.float32); H[j*256:j*256+256,i*256:i*256+256]=t[...,0]*256+t[...,1]+t[...,2]/256-32768
    list(P(16).map(one,[(i,j) for i in range(w) for j in range(w)])); return H,40075016.7*math.cos(la)/n/256e3,int((cy-y0)*256),int((cx-x0)*256)
def gibs(layer,time,name,px=8192,n=4,la0=26,la1=54,lo0=4,lo1=42):
    if os.path.exists(name): return
    w=px//n; I=Image.new('RGB',(px,px)); dl,da=(lo1-lo0)/n,(la1-la0)/n
    def one(a):
        i,j=a; I.paste(Image.open(io.BytesIO(get(f'https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1&LAYERS={layer}&STYLES=&SRS=EPSG:4326&BBOX={lo0+i*dl},{la1-(j+1)*da},{lo0+(i+1)*dl},{la1-j*da}&WIDTH={w}&HEIGHT={w}&FORMAT=image/png&TIME={time}'))).convert('RGB'),(i*w,j*w))
    list(P(8).map(one,[(i,j) for i in range(n) for j in range(n)])); I.save(name)
so=os.path.abspath('prep.so'); subprocess.run(['g++','-O3','-march=native','-ffast-math','-shared','-fPIC','-pthread','-o',so,HERE+'/prep.cpp'],check=True); L=C.CDLL(so); p=lambda a:a.ctypes.data_as(C.c_void_p); f=C.c_float
if not os.path.exists('n3.npy'): n3=np.zeros((128,)*3,np.float32); L.noise3(p(n3),128); np.save('n3.npy',n3); print('noise',n3.min(),n3.mean(),n3.max())
if not os.path.exists('alb.npy'):
    gibs('VIIRS_Black_Marble','2016-01-01','city.png'); gibs('VIIRS_NOAA20_CorrectedReflectance_TrueColor','2020-09-17','storm.png')
    a=np.asarray(Image.open('city.png'),np.float32)/255; l=np.clip((a[...,0]*.6+a[...,1]*.4)-.17,0,1)/.83; np.save('lights.npy',l.astype('f4')); np.save('land.npy',N.gaussian_filter(np.clip(a[...,2]-.05,0,.3)/.3,.8).astype('f4'))
    c=np.asarray(Image.open('storm.png'),np.float32); mn=c.min(-1); sat=(c.max(-1)-mn)/(c.max(-1)+1); s=np.clip((mn-70)/165,0,1); s=(.72*s*s*(3-2*s)+.28*np.clip((mn-190)/62,0,1))*np.clip(1.25-sat*3.2,0,1); l=N.gaussian_filter(mn,.5); lo=N.gaussian_filter(l,14); a_=np.clip((l-60)/195,0,1.05)**1.9+.034*(l-lo)*np.clip((l-90)/80,0,1); np.save('alb.npy',np.clip(a_,.03,1.5).astype('f4')); np.save('fine.npy',s.astype('f4')); np.save('cov.npy',np.clip(N.gaussian_filter(s,2.2)*1.02,0,1).astype('f4'))
if not os.path.exists('raw.npz'):
    H,cell,py,px=dem(15,6,43.7412,-110.8024); q=H[py-80:py+80,px-80:px+80]; i,j=np.unravel_index(q.argmax(),q.shape); np.savez('raw.npz',h=H,c=cell,py=py-80+i,px=px-80+j)
r=np.load('raw.npz'); H,cell,py,px=r['h'],float(r['c']),int(r['py']),int(r['px']); n=2560; h=H[py-n//2:py+n//2,px-n//2:px+n//2][::-1].copy()/1000   # row = north, column = east, summit in the middle
print('cell m',cell*1000,h.shape,h.max())
h=h[:n,:n]; h=np.vstack([h,h[-1:]])[1:] if False else h; y,x=np.mgrid[:n,:n]; i,j=np.unravel_index(h[n//2-20:n//2+20,n//2-20:n//2+20].argmax(),(40,40)); cy,cx=n//2-20+i,n//2-20+j; X,Y=(x-cx)*cell,(y-cy)*cell; R=np.hypot(X,Y)
ss=lambda a,b,v:(lambda t:t*t*(3-2*t))(np.clip((v-a)/(b-a),0,1))
h=(h-h[cy,cx])*1.38; h-=.8*ss(1.15,1.55,R)+.35*ss(.85,1.35,R)+.50*ss(.30,.95,R)+.50*ss(.8,1.7,R)+.9*ss(1.7,4.2,R); h+=4.75; k=620; h=N.zoom(h[cy-k:cy+k,cx-k:cx+k],2,order=3); cell=cell*(2*k-1)/(4*k-1); n=h.shape[0]; cy,cx=np.unravel_index(h.argmax(),h.shape)
rg=np.random.default_rng(5); wn=lambda q,a: N.gaussian_filter(rg.normal(size=h.shape),(q,q*a))*q*math.sqrt(a)*3.5
gy,gx=np.gradient(h,cell); st=ss(.7,1.9,np.hypot(gx,gy)); h=h+st*(.0050*np.abs(wn(5,1))+.0030*np.abs(wn(2.4,1))+.0016*wn(1.2,1)-.0050); h=h.astype(np.float32).copy(order='C')
np.savez('meta.npz',cell=cell,cx=cx,cy=cy,n=n); np.save('h.npy',h)
M=np.array([.170,.868,.466]);M/=np.linalg.norm(M); S=np.array([.451,-.752,.481]);S/=np.linalg.norm(S)
for nm,d,so_ in (('sh',M,.018),('sl',S,.05)): o=np.zeros_like(h); L.shadow(p(h),p(o),n,f(cell),f(d[0]),f(d[1]),f(d[2]),f(so_)); np.save(nm+'.npy',o)
o=np.zeros_like(h); L.skyview(p(h),p(o),n,f(cell)); np.save('ao.npy',o)
np.save('cv.npy',(np.clip((N.gaussian_filter(h,18)-N.gaussian_filter(h,2.4))/.02,-1,1)).astype('f4'))
# spindrift: crest cells upwind feed a plume; wind blows along +Y and a little towards the camera
w=np.array([.25,.97]); w/=np.linalg.norm(w); lap=np.clip((h-N.gaussian_filter(h,14))/.012,0,1)*ss(4.02,4.45,h); E=np.full_like(h,-9); D=np.zeros_like(h); A=np.zeros_like(h)
for k in range(0,200,2):
    s=k*2.6*cell; sh=(w[1]*k*2.6,w[0]*k*2.6); hh=N.shift(h,sh,order=1,mode='nearest'); st=N.shift(lap,sh,order=1)*math.exp(-s/.34)*min(1,k/6)*(1-k/200)
    b=st>D; D[b]=st[b]; E[b]=(hh+.05*s+.02)[b]; A[b]=s
v=np.clip(A/.25,0,1); bl=lambda a:(1-v)*N.gaussian_filter(a,3)+v*N.gaussian_filter(a,(26,12)); E=np.where(E<0,h,E); np.save('pd.npy',bl(D).astype('f4')); np.save('pe.npy',bl(E).astype('f4')); np.save('ps.npy',bl(A).astype('f4')); print('done')
