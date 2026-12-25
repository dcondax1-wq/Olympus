"""atlas-levels: his funded 25K (from +$429.18, floor -$117) with each S/R drop, sized by the bot's real function. Same loop as
research/foundry/s-size-live/run.py (version CODED = today's code), only the trade list changes. Research only.

    ATL_TMP=<scratch> python3 -X utf8 research/foundry/atlas-levels/account.py      # after run.py book -> account.json
STORED = s-size-live's own trade list: must give its published numbers (parity of this copy).
"""
import importlib.util
import json
import os
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_s = importlib.util.spec_from_file_location("size_live", os.path.join(ROOT, "research", "foundry", "s-size-live", "run.py"))
SL = importlib.util.module_from_spec(_s)          # liveq = engine.account_b.qty, START, SLIP; it imports s-size/run.py as "run"
_s.loader.exec_module(SL)
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

R = SL.R
TMP = os.environ["ATL_TMP"]
POOLS = {"2021-25": ("2021-10-18", "2025-12-31"), "2024-25": ("2024-01-01", "2025-12-31"), "2026H1": ("2026-01-01", "2026-06-30"),
         "2026H2": ("2026-07-01", "2026-12-22")}
_B = {}


def table(name):
    """(trades of the variant, sessions, info: trade id -> (stop pts, target pts))"""
    if name == "STORED":
        t, sess, _ = R.load(True)
        return t, sess, {int(r.Index): (float(r.risk_pts), round(float(r.risk_pts) * SL.RR[r.entry_t], 1) if SL.RR.get(r.entry_t) else None)
                         for r in t.itertuples() if r.bot == "atlas"}
    if "b" not in _B:
        _B["b"] = pd.read_pickle(os.path.join(TMP, "books.pkl"))
    U = _B["b"][name]
    t = pd.DataFrame([{"bot": "atlas", "day": u["day"], "entry_t": u["entry_t"], "risk_pts": u["risk"], "usd": u["pts"] * 2 - 1.9,
                       "mu": min(u["w1"] * 2 - 1.9, u["pts"] * 2 - 1.9, 0.0), "su": u["risk"] * 2 + 1.9, "qty_base": 20, "lit_stop": 0} for u in U])
    return t, sorted(set(_B["b"]["sessions"]) | set(t.day)), {i: (u["risk"], round(u["tgt"], 1) if u["tgt"] else None) for i, u in enumerate(U)}


def job(a):
    pool, name, H = a
    t, sess, info = table(name)
    days, ss = R.day_table(t, sess, *POOLS[pool], {"lit": 1.0, "atlas": 1.0})
    rng = np.random.default_rng(SL.SEED)
    V, first, lost, got, ntr = R.vparams("A20"), 0, 0, [], 0
    for _ in range(SL.N):
        idx = R.block_indices(H, len(ss), rng, 5)
        f = R.Funded(R.ES.ACCTS["B25"], V, R.Gate(), "B25")
        f.bal, f.peak, f.k, f.first_k = SL.START["bal"], SL.START["peak"], 30, 1
        f.cyc_pnl, f.cyc_best, f.cyc_days, f.since = SL.START["bal"], SL.START["best"], SL.START["days"], SL.START["bal"]
        cash, streak = 0.0, SL.START["streak"]
        for k, i in enumerate(idx):
            f.begin(k // 5)
            nt = 0
            for tr in days[i]:
                if tr[0] != "atlas" or nt >= 2:
                    continue
                tr = (tr[0], tr[1], tr[2] - SL.SLIP, *tr[3:7], tr[7] - SL.SLIP, tr[8])
                risk, tgt = info[tr[8]]
                room = f.bal + f.dp - f.floor
                if f.stop or room < 100:
                    f.stop = True
                    break
                q = min(SL.liveq(risk, tgt, round(room / 5) * 5, round(f.dp / 5) * 5, min(streak, 3)), int((room - 1) / tr[1]))
                if q > 0:
                    ntr += 1
                    nt += 1
                    streak = 0 if tr[2] > 0 else streak + 1
                f.book(tr, q)
            ev, x = f.end()
            cash += x
            if ev is None and f.bal - min(f.peak - R.ES.ACCTS["B25"]["mll"], 100.0) < 100:
                ev = "lost"
            if ev == "lost":
                lost += 1
                break
            if ev == "grad":
                break
        first += cash > 0
        got.append(cash)
    m = float(np.mean(got))
    return f"{pool}|{name}|{H}", {"first": round(100 * first / SL.N, 1), "lost": round(100 * lost / SL.N, 1), "usd": round(m),
                                  "net": round(m - 63 * lost / SL.N), "trades": round(ntr / SL.N, 1)}


if __name__ == "__main__":
    names = [k for k in pd.read_pickle(os.path.join(TMP, "books.pkl")) if k != "sessions"]
    J = [(p, n, h) for h in (18, 126) for p in POOLS for n in names] + [(p, "STORED", h) for h in (18, 126) for p in ("2021-25", "2026H1", "2026H2")]
    out = {}
    with Pool(3) as P:
        for k, v in P.imap(job, J):
            out[k] = v
            print(k, v, flush=True)
            json.dump(out, open(os.path.join(HERE, "account.json"), "w"), indent=1)
    sl = json.load(open(os.path.join(ROOT, "research/foundry/s-size-live/results.json")))
    for p in ("2021-25", "2026H1", "2026H2"):
        for h in (18, 126):
            print("parity", p, h, {k: (out[f"{p}|STORED|{h}"][k], sl[f"{p}|CODED|{h}"][k]) for k in ("first", "lost", "usd")})
