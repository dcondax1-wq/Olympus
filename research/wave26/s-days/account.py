"""s-days: the ATLAS funded 25K with each day rule. Same loop and size code as research/foundry/atlas-levels/account.py. Research only.
    ATL_TMP=<scratch> python3 -X utf8 research/wave26/s-days/account.py [books.pkl keys...]     # after run.py -> account.json"""
import importlib.util
import json
import os
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
_s = importlib.util.spec_from_file_location("lv_account", os.path.join(ROOT, "research/foundry/atlas-levels/account.py"))
A = importlib.util.module_from_spec(_s)
sys.modules["lv_account"] = A
_s.loader.exec_module(A)


def job(a):
    return A.job(a)


if __name__ == "__main__":
    import pandas as pd
    names = sys.argv[1:] or [k for k in pd.read_pickle(os.path.join(A.TMP, "books.pkl")) if k != "sessions"]
    p = os.path.join(HERE, "account.json")
    out = json.load(open(p)) if os.path.exists(p) and sys.argv[1:] else {}
    with Pool(3) as P:
        for k, v in P.imap(job, [(q, n, h) for h in (18, 126) for q in A.POOLS for n in names]):
            out[k] = v
            print(k, v, flush=True)
    json.dump(out, open(p, "w"), indent=1)
    old = json.load(open(os.path.join(ROOT, "research/foundry/atlas-levels/account.json")))
    print("same live numbers as atlas-levels:", all(out[k] == old[k] for k in out if "|live|" in k and k in old))
