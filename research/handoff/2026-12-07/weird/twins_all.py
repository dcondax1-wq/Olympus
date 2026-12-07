import sys, json, os, time
sys.path.insert(0, os.getcwd())
from tools import livegap as G
t0=time.time()
lt, ss = G.lit_twin(since="2021-01-01")
print('lit', len(lt), time.time()-t0, flush=True)
at = G.atlas_twin(since="2021-01-01")
print('atlas', len(at), time.time()-t0)
json.dump({"lit": lt, "atlas": at, "sessions": ss}, open(sys.argv[1], "w"), default=str)
