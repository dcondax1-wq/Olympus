"""Prop speed (helper research 2026-12-15, lane propspeed). PAPER RESEARCH ONLY: reads stored backtest trades, buys nothing,
changes nothing live.

Question: which MFFU account (Builder 50K $91.80, Builder 25K $63, Rapid EOD 25K $97.20; Rapid EOD 50K $165 for the
plan-rapid50k card) with which bot mix (LIT only / ATLAS only / both) turns the edge into owner cash fastest, net of the owner's
real fees and re-buys.

Engine (reused, not rewritten): research/fleet/fleet.py spec(key, book, "P4") -> research/onebook/book.py -> research/plans/
rank.py: real fills, costs in (ATLAS at 10 ticks a side, LIT stored costs), MFFU rules from research/lit/mffu_rules.json,
eval sizing two_week room_f 0.4, funded sizing as the live presets, Builder closed after payout 4 (never the 5th = live move),
Rapid: daily payouts, $500 min above the $1,100 buffer + the bot's $500 keep, $250 net since the last, 90%, news window flat.

A SLOT = one account bought on day 0; when the eval fails / gets stuck, or the funded account is lost, or a Builder closes after
payout 4, the owner buys the same plan again the next session (fee counted). 126 sessions = 6 months.
Markets: H1 = Jan-Jun 2026, H2 = Jul-Oct 16 2026 (honest base case), REF = Nov 2021-Dec 2025 (bad market).
Paths: (a) 5-session block bootstrap, 1,000 paths per market (seed 23, the repo's usual); (b) REAL start dates: every session
of the span used as a start, then the real following 126 sessions in order (2026 starts Jan 2 - Apr 13; REF every 3rd session).

    python -X utf8 research/night-1215/propspeed/propspeed.py [--n 1000] [--jobs 4]   -> results.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "research", "fleet"))
import logging  # noqa: E402
logging.getLogger("engine.sizing").setLevel(logging.ERROR)
import fleet as F  # noqa: E402

B, R, U, SOA = F.B, F.R, F.U, F.SOA
OUT = os.path.join(HERE, "results.json")
LEN = 126
PRICE = {"B50": 91.80, "B25": 63.00, "R25": 97.20, "R50": 165.00}       # owner's real prices
LABEL = {"B50": "Builder 50K", "B25": "Builder 25K", "R25": "Rapid EOD 25K", "R50": "Rapid EOD 50K"}
BOOKS = {"LIT": "B01 LIT only", "ATLAS": "B02 ATLAS only", "BOTH": "B03 LIT + ATLAS first-come",
         "LIT>BOTH": "B09 LIT eval, LIT + ATLAS once funded", "HALF": "B08 ATLAS x0.5 in the eval, full funded",
         "NY930": "B05 time split: ATLAS NY only (from 09:30)", "R50LIT.5": "B11 size split: LIT x0.5 in the eval"}
MAXEV = 0          # 0 = re-buy forever; 3 = the plan-rapid50k card (at most 2 re-buys, then the slot stops)
RTEAM = 0.0        # > 0: MFFU's Risk team moves a Rapid live once it has paid this much (gross); the slot then stops (live valued $0)
CELLS = [(k, b) for k in ("B50", "B25", "R25", "R50") for b in ("LIT", "ATLAS", "BOTH", "LIT>BOTH", "HALF", "NY930")
         if not (b in ("LIT>BOTH", "HALF", "NY930") and k not in ("B50", "B25"))] + [("R50", "R50LIT.5")]
SPANS = ("H1", "H2", "REF")


def spec(key, bk):
    sp = F.spec(key, BOOKS[bk], "P4")
    sp = dict(sp)
    sp["price"] = PRICE[key]
    return sp


def slot(sp, seq):
    """One slot over len(seq) sessions. Returns a per-path record."""
    cost, owner, evals, lost, pays = sp["price"], 0.0, 1, 0, 0
    first_pay = first_pass = None
    first_eval = None                       # ('pass'|'fail', session) of the FIRST eval bought
    cum = np.zeros(len(seq))
    e, f, wait = sp["ev"](), None, 0
    B.CFG.clear()
    B.CFG.update(sp["knobs"])
    for k, si in enumerate(seq):
        if e is not None:
            r, _ = e.step(sp["BYe"][si])
            if r == "pass":
                first_pass = first_pass or k + 1
                if first_eval is None:
                    first_eval = ("pass", k + 1)
                e, wait = None, R.GAP
            elif r in ("fail", "stuck"):
                if first_eval is None:
                    first_eval = ("fail", k + 1)
                if MAXEV and evals >= MAXEV:
                    e = None; wait = 10 ** 9
                else:
                    e = sp["ev"](); cost += sp["price"]; evals += 1
        elif f is None:
            wait -= 1
            if wait <= 0:
                f = sp["fund"]()
        else:
            ev, x, _ = f.step(sp["BYf"][si])
            if ev in ("paid", "grad"):
                owner += x; pays += 1
                first_pay = first_pay or k + 1
            if RTEAM and sum(f.pays) >= RTEAM:
                ev, wait = "live", 10 ** 9
            if ev in ("lost", "grad", "live"):
                lost += ev == "lost"
                f = None
                if ev == "live" or (MAXEV and evals >= MAXEV):
                    wait = 10 ** 9
                else:
                    e = sp["ev"](); cost += sp["price"]; evals += 1
        cum[k] = owner - cost
    B.CFG.clear()
    return {"owner": owner, "cost": cost, "evals": evals, "lost": lost, "pays": pays, "fp": first_pay, "fpass": first_pass,
            "fe": first_eval, "cum": cum}


def summarize(rows, n_sess):
    n = len(rows)
    net = np.array([r["owner"] - r["cost"] for r in rows])
    fe = [r["fe"] for r in rows]
    pas = [d for x in fe if x and x[0] == "pass" for d in [x[1]]]
    fp = [r["fp"] for r in rows if r["fp"]]
    m = n_sess / 21.0
    return {"n": n,
            "eval_pass": round(100.0 * len(pas) / n, 1),
            "eval_fail": round(100.0 * sum(1 for x in fe if x and x[0] == "fail") / n, 1),
            "eval_pass_10d": round(100.0 * sum(1 for d in pas if d <= 10) / n, 1),
            "eval_pass_20d": round(100.0 * sum(1 for d in pas if d <= 20) / n, 1),
            "days_to_pass_med": float(np.median(pas)) if pas else None,
            "paid_any": round(100.0 * len(fp) / n, 1),
            "days_to_first_pay_med": float(np.median(fp)) if fp else None,
            "payouts": round(float(np.mean([r["pays"] for r in rows])), 2),
            "owner": round(float(np.mean([r["owner"] for r in rows]))),
            "fees": round(float(np.mean([r["cost"] for r in rows])), 1),
            "fees_p90": round(float(np.percentile([r["cost"] for r in rows], 90)), 1),
            "evals_bought": round(float(np.mean([r["evals"] for r in rows])), 2),
            "funded_lost": round(float(np.mean([r["lost"] for r in rows])), 2),
            "net": round(float(net.mean())), "net_p10": round(float(np.percentile(net, 10))),
            "net_p50": round(float(np.percentile(net, 50))),
            "net_per_month": round(float(net.mean()) / m),
            "p_net_below_0": round(100.0 * float((net < 0).mean()), 1),
            "per_fee_dollar": round(float(np.mean([r["owner"] for r in rows]) / max(1e-9, np.mean([r["cost"] for r in rows]))), 2)}


_P = {}


def paths(kind, span, n):
    key = (kind, span, n)
    if key not in _P:
        S = SOA.data()["S"]
        if kind == "mc":
            _P[key] = U.mc_paths(S, span, n, length=LEN, seed=23)
        else:                                                       # real start dates, the real days that followed
            a, _ = U.span_ix(S, "H1" if span == "2026" else "REF")
            z = U.span_ix(S, "H2")[1] if span == "2026" else U.span_ix(S, "REF")[1]
            step = 1 if span == "2026" else 3
            _P[key] = [list(range(s, s + LEN)) for s in range(a, z - LEN + 1, step)]
    return _P[key]


def job(args):
    global MAXEV, RTEAM
    key, bk, kind, span, n, MAXEV, RTEAM = args
    sp = spec(key, bk)
    rows = [slot(sp, seq) for seq in paths(kind, span, n)]
    cums = np.array([r["cum"] for r in rows])
    return (key, bk, kind, span), summarize(rows, LEN), cums


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--cells", default="")
    ap.add_argument("--maxev", type=int, default=0)
    ap.add_argument("--rteam", type=float, default=0.0)
    ap.add_argument("--tag", default="")
    a = ap.parse_args(argv)
    t0 = time.time()
    cells = CELLS if not a.cells else [tuple(c.split(":")) for c in a.cells.split(",")]
    grid = [(k, b, "mc", s, a.n, a.maxev, a.rteam) for k, b in cells for s in SPANS] + \
        [(k, b, "start", s, 0, a.maxev, a.rteam) for k, b in cells for s in ("2026", "REF")]
    global OUT
    if a.tag:
        OUT = os.path.join(HERE, f"results_{a.tag}.json")
    out, cum = {"n": a.n, "len": LEN, "price": PRICE, "maxev": a.maxev, "rteam": a.rteam, "rows": {}}, {}
    with Pool(a.jobs) as pool:
        for (k, b, kind, s), res, cums in pool.imap_unordered(job, grid):
            out["rows"].setdefault(f"{k}:{b}", {})[f"{kind}:{s}"] = res
            cum[f"{k}:{b}:{kind}:{s}"] = cums.astype(np.float32)
            print(f"{k}:{b:8s} {kind}:{s:4s} pass {res['eval_pass']:5.1f}% fail {res['eval_fail']:5.1f}% d2p {res['days_to_pass_med']} "
                  f"paid {res['paid_any']:5.1f}% d2pay {res['days_to_first_pay_med']} pays {res['payouts']} net ${res['net']} "
                  f"(${res['net_per_month']}/mo) p10 ${res['net_p10']} fees ${res['fees']} [{time.time() - t0:.0f}s]", flush=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=float)
    np.savez_compressed(os.path.join(HERE, f"cum_paths{'_' + a.tag if a.tag else ''}.npz"), **cum)
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
