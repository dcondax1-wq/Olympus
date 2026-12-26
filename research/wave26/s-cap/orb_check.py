"""s-cap: the opening-range rule with the stop moved closer (at most $250 on 1 micro), rebuilt, then put through the captain's account model.
    python -X utf8 research/wave26/s-cap/orb_check.py"""
import contextlib
import io
import json
import os

import numpy as np
import pandas as pd

import audit as A
import evalsim as E

with contextlib.redirect_stdout(io.StringIO()):
    import survivors as S

B = A.bars("NQ")
base = S.ibx(B)
i = np.searchsorted(B["t"], [s["t"] for s in base])


def capped(cap, slip_in=0.0):
    out = []
    for s, k in zip(base, i):
        d = min(abs(B["o"][k] - s["stop"]), cap / 2)
        out.append({"t": s["t"], "side": s["side"], "stop_d": d, "target": s["target"]})
    return out


def acct(tr, a, z, days=250, paths=8000):
    p = E.PLANS["Builder 25K"]
    d = tr.groupby("day")["usd"].sum().reindex(pd.bdate_range(a, min(pd.Timestamp(z), tr["day"].max())), fill_value=0.0).to_numpy()
    X = E.draw(d, paths, 2 * days)
    done, when = E.evaluate(X[:, :days], p)
    F = X.copy()                                             # one ticket, one year in all: funded days are what is left after the pass
    paid = np.zeros(paths)
    won = np.flatnonzero(done == 1)
    Y = np.zeros((len(won), days))
    for r, w in enumerate(won):
        n = days - when[w]
        Y[r, :n] = F[w, when[w]:when[w] + n]
    paid[won], cnt = E.funded(Y, p)
    return {"pass%": round(100 * float((done == 1).mean())), "fail%": round(100 * float((done == -1).mean())), "first_payout%": round(100 * float((paid > 0).mean())),
            "avg_paid": round(float(paid.mean())), "back_per_$1_fee": round(float(paid.mean()) / p["fee"], 2)}


out = {}
for lab, cap in (("no limit", 1e9), ("$250 closer stop", 250), ("$150 closer stop", 150)):
    tr = A.resim(B, capped(cap))
    slow = A.resim(B, capped(cap)).assign(usd=lambda x: x["usd"] - 3.5)          # 8 ticks in instead of 1
    out[lab] = {"1_micro": A.periods(tr), "bad_fills_net": round(float(slow["usd"].sum())), "random_later_days": A.random_entry_p(B, capped(cap), n=200),
                "month": A.boot_month(tr), "one 25K eval, 1 year": {n: acct(slow, a, z) for n, a, z in (("2021-25", "2021-11-15", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31"))}}
at = pd.DataFrame([r for v in json.load(open(os.path.join(A.ROOT, "research", "foundry", "s-live-cg1", "runs", "atlas_NQ_1.0.json"))).values() for r in v])
at["day"], at["usd"] = pd.to_datetime(at["day"]), at["pts"] * 2 - 1.9 - 3.5
out["ATLAS 1 micro, same model"] = {n: acct(at, a, z) for n, a, z in (("2021-25", "2021-11-15", "2025-12-31"), ("2026", "2026-01-01", "2026-12-31"))}
# a coin-flip control: the same rule's days with the average taken out
tr = A.resim(B, capped(250))
flat = tr.assign(usd=tr["usd"] - tr["usd"].mean())
out["$250 closer stop, edge removed"] = {"all years": acct(flat, "2021-11-15", "2026-12-31")}
json.dump(out, open(os.path.join(A.HERE, "orb_check.json"), "w"), indent=1)
for k, v in out.items():
    print(k, json.dumps(v))
