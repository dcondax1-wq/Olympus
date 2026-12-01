"""Generate ES ATLAS-member trades for one k (python gen.py <k> <out>). Reuses tools/atlas_es.members with K patched and span end extended."""
import sys, os, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from tools import atlas_es as A
from tools import second_ema as SE
k = float(sys.argv[1]); A.K = k
_orig = SE.trades_of
SE.trades_of = lambda E, X, span=None, **kw: _orig(E, X, span=("2021-11-01", "2026-11-30"), **kw)
A.members("ES", sys.argv[2])
