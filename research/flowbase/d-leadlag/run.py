"""One command. python run.py --smoke  : a few seconds, no download: hand-made book + two made-up markets with a known 300 us lag.
python run.py <temp folder>            : downloads both samples (1.5 GB, needs ~5 GB free and ~8 GB memory, about 2 minutes), rebuilds, writes *.json here.
Raw records and rebuilt books stay in the temp folder and are never committed (license)."""
import os,sys,subprocess as sp,tempfile,ctypes as C,numpy as np
H=os.path.dirname(os.path.abspath(__file__)); PY=[sys.executable,'-I']; U='https://huggingface.co/datasets/ticksstart/cme-%s-futures-order-book-mbo-tick-data-1-day/resolve/main/%s-mbo-2026-11-09.parquet'
def smoke():
    d=tempfile.mkdtemp(); so=d+'/book.so'; sp.check_call(['g++','-O2','-fopenmp','-shared','-fPIC','-o',so,H+'/book.cpp']); L=C.CDLL(so); L.bk_new.restype=C.c_void_p; L.bk_nq.restype=C.c_int64; L.bk_nt.restype=C.c_int64
    # bid 100.00 x1, ask 100.25 x2, partial fill of the ask, rest cancelled, ask 100.50 is best
    ev=[(1,'A','B',100,1,1,128),(2,'A','A',100.25,2,2,128),(3,'A','A',100.5,1,3,128),(4,'T','B',100.25,1,9,0),(4,'F','A',100.25,1,2,0),(4,'M','A',100.25,1,2,128),(5,'C','A',100.25,1,2,128)]
    a=lambda i,t,f=lambda x:x:np.array([f(e[i]) for e in ev],t); P=lambda x:x.ctypes.data_as(C.c_void_p); B=C.c_void_p(L.bk_new()); te=a(0,np.uint64)
    v=[te,te,a(1,np.uint8,ord),a(2,np.uint8,ord),a(3,np.int64,lambda x:int(x*1e9)),a(4,np.uint32),a(5,np.uint64),a(6,np.uint8)]; L.bk_feed(B,C.c_int64(len(ev)),*map(P,v)); q=np.empty((L.bk_nq(B),6),np.int64); t=np.empty((L.bk_nt(B),7),np.int64); L.bk_get(B,P(q),P(t))
    assert q[:,3].tolist()==[401,401,402] and q[:,5].tolist()==[2,1,1] and t[0,4]==1 and t[0,6]==401,q
    sys.argv=['x','','','','']; import importlib.util as iu; sys.argv=['x',d,d,so,d+'/x.json']; s=iu.spec_from_file_location('jump',H+'/jump.py'); J=iu.module_from_spec(s); s.loader.exec_module(J)
    r=np.random.default_rng(0); t=np.sort(r.integers(J.T0,J.T0+600*10**9,20000)); x=20000+np.cumsum(r.choice([-1,1],20000))*.5
    for lag,lo,hi in ((300_000,.97,1.03),(-300_000,-.03,.03)):
        M,*n=J.mass((t,x),(t+lag,x*3.7),J.T0+10**10,J.T0+590*10**9,20); g=J.rep(M,n)['share_ES_first_within']['1ms'][0]; print('known lag',lag/1e3,'us -> ES-first share',g); assert lo<g<hi
    print('smoke ok')
def full(w):
    for k,n in (('es','es'),('mnq','mnq')):
        os.makedirs(f'{w}/raw_{k}',exist_ok=True); os.makedirs(f'{w}/b_{k}',exist_ok=True); f=f'{w}/raw_{k}/{n}.parquet'
        if not os.path.exists(f): sp.check_call(['curl','-sSfL','-o',f,U%(n,n)])
        sp.check_call(PY+[H+'/build.py',f,f'{w}/b_{k}/b.npz']); sp.check_call(PY+[H+'/prep.py',f'{w}/b_{k}/b.npz',f'{w}/b_{k}'])
    e,m,so=f'{w}/b_es',f'{w}/b_mnq',f'{w}/b_es/book.so'
    jobs=[sp.Popen([sys.executable,H+'/bars.py',H+'/bars.json'])]   # independent, so side by side
    for c in (['clock.py',e+'/b.npz',m+'/b.npz',H+'/clock.json'],['lag.py',e,m,so,H+'/lag.json'],['jump.py',e,m,so,H+'/jump.json'],['events.py',e,m,H+'/events.json'],['robust.py',e,m,so,H+'/robust.json']): jobs.append(sp.Popen(PY+[H+'/'+c[0]]+c[1:]))
    assert not any([j.wait() for j in jobs])
if __name__=='__main__': smoke() if '--smoke' in sys.argv else full(sys.argv[1])
