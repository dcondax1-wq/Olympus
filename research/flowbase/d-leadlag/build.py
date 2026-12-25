"""python -I build.py <parquet> <out.npz> [max_row_groups]  : front-month book -> quotes and trades (stays in the temp folder)."""
import sys,os,ctypes as C,numpy as np,pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc,subprocess,json
H=os.path.dirname(os.path.abspath(__file__)); f,out=sys.argv[1:3]; mx=int(sys.argv[3]) if len(sys.argv)>3 else 10**9
so=os.path.join(os.path.dirname(os.path.abspath(out)),'book.so'); subprocess.check_call(['g++','-O3','-march=native','-fopenmp','-shared','-fPIC','-o',so,H+'/book.cpp'])
L=C.CDLL(so); L.bk_new.restype=C.c_void_p; L.bk_nq.restype=L.bk_nt.restype=C.c_int64
P=lambda a:a.ctypes.data_as(C.c_void_p)
F=pq.ParquetFile(f); cols=['ts_event','ts_recv','action','side','price','size','order_id','flags','symbol']; B=C.c_void_p(L.bk_new())
sym={'es':'ESZ6','mn':'MNQZ6'}[os.path.basename(f)[:2]]
def b1(col): # one-byte strings -> uint8
    a=col.combine_chunks(); a=a.chunk(0) if isinstance(a,pa.ChunkedArray) else a
    return np.frombuffer(a.buffers()[2],np.uint8)[a.offset:a.offset+len(a)] if a.offset==0 else np.array([ord(v) for v in a.to_pylist()],np.uint8)
lat=[]
for g in range(min(F.metadata.num_row_groups,mx)):
    t=F.read_row_group(g,columns=cols); t=t.filter(pc.equal(t['symbol'],sym)).combine_chunks()
    if not len(t): continue
    v={c:t[c].to_numpy() for c in ('ts_event','ts_recv','price','size','order_id','flags')}; v={k:np.ascontiguousarray(a) for k,a in v.items()}
    a,s=b1(t['action']),b1(t['side']); assert len(a)==len(s)==len(t)
    L.bk_feed(B,C.c_int64(len(t)),P(v['ts_event']),P(v['ts_recv']),P(a),P(s),P(v['price']),P(v['size']),P(v['order_id']),P(v['flags']))
    ok=(v['flags']&40)==0; e=v['ts_event'][ok].astype(np.int64); d=v['ts_recv'][ok].astype(np.int64)-e; m=e//60_000_000_000
    o=np.argsort(m,kind='stable'); m,d=m[o],d[o]; u,i=np.unique(m,return_index=True)
    for q,x in zip(u,np.split(d,i[1:])): lat.append((q,len(x),x.min(),np.quantile(x,.01),np.median(x),np.quantile(x,.99),(x<0).sum()))
nq,nt=L.bk_nq(B),L.bk_nt(B); q=np.empty((nq,6),np.int64); t=np.empty((nt,7),np.int64); L.bk_get(B,P(q),P(t)); st=np.zeros(8,np.uint64); L.bk_stat(B,P(st))
r=dict(zip(['rows','nonmono','crossed','unknown_id','events','trades','trades_at_bbo','open_orders'],map(int,st))); r['quotes']=nq; print(sym,json.dumps(r))
np.savez(out,q=q,t=t,lat=np.array(lat,float),stat=json.dumps(r))
