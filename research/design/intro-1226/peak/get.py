# tiles of swissALTI3D (free geodata, source: Federal Office of Topography swisstopo):  get.py NAME E N HALF_KM RES
import sys,json,urllib.request as U,concurrent.futures as F,os,numpy as np
name,E,N,half,res=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])*1000,sys.argv[5]
def ll(e,n):
    y=(e-2600000)/1e6;x=(n-1200000)/1e6
    la=16.9023892+3.238272*x-.270978*y*y-.002528*x*x-.0447*y*y*x-.0140*x**3; lo=2.6779094+4.728982*y+.791484*y*x+.1306*y*x*x-.0436*y**3
    return lo*100/36,la*100/36
a=ll(E-half,N-half);b=ll(E+half,N+half); u=f"https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissalti3d/items?bbox={a[0]:.5f},{a[1]:.5f},{b[0]:.5f},{b[1]:.5f}&limit=100"
best={}
while u:
    d=json.load(U.urlopen(u,timeout=40))
    for f in d['features']:
        y,t=f['id'].split('_')[1:3]
        if t not in best or y>best[t][0]: best[t]=(y,next(v['href'] for k,v in f['assets'].items() if f'_{res}_' in k and k.endswith('.tif')))
    u=next((l['href'] for l in d.get('links',[]) if l['rel']=='next'),None)
def g(kv):
    t,(y,h)=kv;p=f'dem/{t}_{res}.tif'
    if not os.path.exists(p): open(p,'wb').write(U.urlopen(h,timeout=120).read())
    return t,p
L=list(F.ThreadPoolExecutor(12).map(g,best.items()))
import rasterio
r=float(res);n=int(2*half/r);A=np.full((n,n),-9999,np.float32);x0=E-half;y1=N+half
for t,p in L:
    with rasterio.open(p) as s: d=s.read(1).astype(np.float32);bx=s.bounds
    i=int(round((bx.left-x0)/r));j=int(round((y1-bx.top)/r));h,w=d.shape
    a,b=max(i,0),min(i+w,n);c,e=max(j,0),min(j+h,n)
    if a<b and c<e: A[c:e,a:b]=d[c-j:e-j,a-i:b-i]
A[A<0]=np.nan;k=np.nanargmax(A);j,i=divmod(k,n);print(name,len(L),'tiles',A.shape,'top',np.nanmax(A),'at',x0+i*r,y1-j*r,'missing',np.isnan(A).mean().round(3));A=np.where(np.isnan(A),np.nanmin(A),A).astype(np.float32);np.save(f'{name}_{res}.npy',A)
