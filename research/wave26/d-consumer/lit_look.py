"""PREREG "the next question": LIT's saved trades by the oil report hour and by the saving rate. python -X utf8 research/wave26/d-consumer/lit_look.py"""
import datetime as dt
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.join(ROOT, "tools", "hubs"))
import barrel_build as BB  # noqa: E402
import shopkit as K  # noqa: E402
import wallet_build as WB  # noqa: E402

j = json.load(open(os.path.join(ROOT, "research", "runs", "lit_live.json"), encoding="utf-8"))
c = j["trade_cols"]; T = [dict(zip(c, t)) for t in j["trades"]]; tk = next(k for k in c if "entry" in k or k in ("t0", "in")); rk = next(k for k in c if k.lower() in ("r", "net_r", "r_net"))
save = K.load("wallet.json")["series"]["save"]; R = np.array([t[rk] for t in T], float); Z = [dt.datetime.fromtimestamp(t[tk], ZoneInfo("America/New_York")) for t in T]


def oil(z):
    f = (z.date() - dt.timedelta(days=5)).isoformat()
    return z.weekday() == 2 and BB.report_day(f)[1] and 625 <= z.hour * 60 + z.minute <= 690


def sv(z):
    m = WB.plus(z.strftime("%Y-%m"), -2); return save[m] > save[WB.plus(m, -3)]


def line(x):
    w, l = x[x > 0].sum(), -x[x < 0].sum(); return {"n": len(x), "avg_r": round(float(x.mean()), 3) if len(x) else None, "pf": round(float(w / l), 2) if l else None}


out = {"cols": c, "used": [tk, rk], "looks": {}}
for name, fn in (("A oil report hour", oil), ("B saving rate rising", sv)):
    q = np.array([bool(fn(z)) for z in Z]); gap = abs(R[q].mean() - R[~q].mean()); al = [abs(R[s].mean() - R[~s].mean()) for s in (np.roll(q, k) for k in range(5, len(q) - 5))]
    per = {n: [line(R[q & p]), line(R[~q & p])] for n, p in (("2021-25", np.array([z.year < 2026 for z in Z])), ("2026 H1", np.array([z.year == 2026 and z.month < 7 for z in Z])), ("2026 H2", np.array([z.year == 2026 and z.month > 6 for z in Z])))}
    out["looks"][name] = {"yes": line(R[q]), "no": line(R[~q]), "p": round(float(1 + sum(a >= gap - 1e-12 for a in al)) / (1 + len(al)), 3), "periods_yes_no": per}
h = K.holm([v["p"] for v in out["looks"].values()])
for v, x in zip(out["looks"].values(), h):
    v["holm"] = x
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lit_look.json"), "w"), indent=1); print(json.dumps(out, indent=0))
