"""parquet (ticksstart MBO) -> compact binary of the front month, scratch only. python -I convert.py in.parquet SYMBOL out.bin"""
import sys, numpy as np, pyarrow.parquet as pq, pyarrow.compute as pc
src, sym, out = sys.argv[1:4]
dt = np.dtype([('ts','<u8'),('oid','<u8'),('px','<i4'),('sz','<i4'),('act','S1'),('side','S1'),('fl','u1'),('pad','u1',(5,))])
f = pq.ParquetFile(src); n = 0
with open(out, 'wb') as o:
    for b in f.iter_batches(1 << 20, columns=['ts_event','action','side','price','size','order_id','flags','symbol']):
        b = b.filter(pc.equal(b['symbol'], sym))
        a = np.zeros(len(b), dt)
        a['ts'] = b['ts_event']; a['oid'] = b['order_id']; a['sz'] = b['size'].to_numpy().astype('i4'); a['fl'] = b['flags']
        p = b['price'].to_numpy(); a['px'] = np.where(p == 2**63 - 1, 0, p // 250000000)
        a['act'] = np.array(b['action'].to_pylist(), 'S1'); a['side'] = np.array(b['side'].to_pylist(), 'S1')
        a.tofile(o); n += len(a)
print(sym, n)
