"""s-days: Builder 50K eval on ATLAS's trades alone, a start on every day (tools/quant/events_study.eval_sim, its stock settings). -> evals.json"""
import json
import os
import sys

import pandas as pd

import run as R

sys.path.insert(0, R.ROOT)
from tools.quant import events_study as E  # noqa: E402

b = pd.read_pickle(os.path.join(os.environ["ATL_TMP"], "books.pkl"))
out = {}
for k in ("live", "month_last3", "selector"):
    t = pd.DataFrame([{"day": u["day"], "entry_t": u["entry_t"], "r": (u["pts"] * 2 - 1.9) / (u["risk"] * 2)} for u in b[k]])
    out[k] = {p[0]: E.eval_sim(t, p[0]) for p in E.PERIODS}
    print(k, out[k])
json.dump(out, open(os.path.join(R.HERE, "evals.json"), "w"), indent=1)
