"""Build LIT units (tools/second_mix.lit_units on the live LIT run) into this lane's cache, for the ATLAS no-hedge rule."""
import os, sys, pickle, time, logging
sys.path.insert(0, '/tmp/claude-0/-home-user/1c5df1a3-c52b-5e3b-a05e-7ae8d672b70d/scratchpad/research-night')
logging.getLogger("engine.sizing").setLevel(logging.ERROR)
HERE = os.path.dirname(os.path.abspath(__file__))
from tools import lit_final as F
F.CACHE = os.path.join(HERE, "cache")
from tools import lit_adopt_combo as AC
from tools import second_mix as M
t0 = time.time()
T = F.run(AC.LIVE | {"t_check": AC.T15, "be_off": AC.BE_OFF})
print("lit trades", len(T), time.time() - t0, flush=True)
U = [u | {"src": "LIT"} for u in M.lit_units(T)]
print("units", len(U), U[0]["day"], U[-1]["day"], time.time() - t0, flush=True)
pickle.dump({"LIT": U, "sessions": list(F.SESS)}, open(os.path.join(HERE, "cache", "lit_units.pkl"), "wb"))
