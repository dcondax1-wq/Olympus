"""s-own (PREREG.md): the same cash in ATLAS micros, LIT micros, an index fund or evals, 12 months, after costs and tax. Paper research only.
    python -X utf8 research/wave26/s-own/own.py  -> results.json (about 1 min, 3 processes)"""
import json, os, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE))); sys.path.insert(0, ROOT); os.chdir(ROOT)
from tools.quant import money_plan as MP  # noqa: E402
SP = {"all": ("2021-11-01", "2026-12-17"), "2021-25": ("2021-11-01", "2025-12-31"), "2026 Jan-Jun": ("2026-01-01", "2026-06-30"), "2026 Jul-Oct 16": ("2026-07-01", "2026-10-16"), "Oct 19-Dec 17": ("2026-10-19", "2026-12-17")}
CASH, DAYS, BLOCK, N, NE = (1000, 5000, 10000), 252, 5, 20000, 1500
SE = 0.153 * .9235
TAX = {"12%": {"futures": .4 * .12, "index": 0., "evals": .12 * (1 - SE / 2) + SE}, "22%": {"futures": .6 * .15 + .4 * .22, "index": .15, "evals": .22 * (1 - SE / 2) + SE}}


def stream(strat):
    """per session: up to 2 trades of (full stop $, result $, worst open $) for 1 micro."""
    D = MP.setup()._D; A = np.zeros((len(D["S"]), 2, 3))
    for i, ts in enumerate(D["base"]):
        x = [t for t in ts if t["strat"] == strat][:2]
        for j, t in enumerate(x):
            pnl = t["pts"] * 2 - 1.9; A[i, j] = (t["risk"] * 2 + .5 + 1.9, pnl, min(0., t["w1"] * 2 - 1.9, pnl))
    return D["S"], A


def paths(idx, n, days, block, seed):
    rng = np.random.default_rng(seed); st = rng.integers(0, max(1, len(idx) - block + 1), (n, days // block + 1))
    return np.asarray(idx)[(st[:, :, None] + np.arange(block)).reshape(n, -1)[:, :days]]


def own(A, P, cash, margin, always):
    n = len(P); b = np.full(n, float(cash)); lo = b.copy(); out = np.zeros(n, bool); taken = np.zeros(n); ko = max(150., float(margin))
    for d in range(P.shape[1]):
        for j in (0, 1):
            l, pnl, w = A[P[:, d], j].T; q = np.where(l > 0, 1. if always else np.floor(.02 * b / np.where(l > 0, l, 1)), 0.)
            if not always: q = np.where((q < 1) & (l > 0) & (l <= .05 * b), 1., q)
            q = np.where(out, 0., np.minimum(q, np.floor(b / margin))); lo = np.minimum(lo, b + q * w); b = b + q * pnl; taken += q > 0; out |= b < ko
    return b, lo, out, taken


def summ(b, cash, kind, lo=None, out=None, taken=None):
    g = b - cash; r = {"middle": np.median(g), "p10": np.percentile(g, 10), "p90": np.percentile(g, 90), "mean": g.mean(), "lose_money_pct": 100 * (g < 0).mean(), "lose_half_pct": 100 * ((lo if lo is not None else b) <= cash / 2).mean()}
    if out is not None: r["knocked_out_pct"] = 100 * out.mean()
    if taken is not None: r["trades_a_month"] = taken.mean() / 12
    for t, v in TAX.items():
        x = g - np.maximum(g, 0) * v[kind]; r["after_tax_" + t] = {"middle": round(float(np.median(x))), "p10": round(float(np.percentile(x, 10))), "mean": round(float(x.mean()))}
    return {k: (v if isinstance(v, dict) else round(float(v), 1 if "pct" in k or "month" in k else 0)) for k, v in r.items()}


def capped(pool, PE, n):
    """{cash: rows}: the $10,000 run is reused for a smaller amount wherever that amount never ran short; the rest runs again."""
    run = lambda Q, c: np.array(sum(pool.map(evals, [(q, c, n) for q in np.array_split(Q, 9) if len(q)]), []))
    big = run(PE, 10000); out = {10000: big}
    for c in (1000, 5000):
        e = big.copy(); e[:, :2] += c - 10000; short = np.flatnonzero(e[:, 1] < 63)
        if len(short): e[short] = run(PE[short], c)
        out[c] = e
    return out


def evals(a):
    """n Builder 25K ATLAS accounts one after the other from the same cash; money only leaves for fees and only enters as payouts."""
    seqs, cash0, n = a; FS = MP.setup(); base = FS._D["base"]; spec, out = ("b25", "eval", ("ATLAS",), 1.0), []
    for seq in seqs:
        cash, low, accts, nb, npass, npay = float(cash0), float(cash0), [None] * n, 0, 0, 0
        for si in seq:
            ts = [t for t in base[si] if t["strat"] == "ATLAS"]
            for i in range(n):
                x = accts[i]
                if x is None:
                    if cash < 63: continue
                    cash -= 63; nb += 1; x = accts[i] = MP.make_acct(FS, "X", spec); low = min(low, cash)
                for t in ts:
                    q = x.want(t)
                    if q > 0: x.book_trade(t, q)
                ev = x.end_day()
                if ev is None and x.stage == "eval" and x.bal - x.floor < 200: ev = "stuck"   # live bot's line (Addendum C)
                if ev is None: continue
                if isinstance(ev, tuple):
                    cash += ev[1]; npay += 1
                    if ev[2]: accts[i] = None
                elif ev == "pass": accts[i] = MP.make_acct(FS, "X", ("b25", "funded", ("ATLAS",), 1.0)); accts[i].wait = FS.GAP; npass += 1
                else: accts[i] = None
        out.append((cash, low, nb, npass, npay))
    return out


def index():
    d = pd.read_csv("data/NQ_1d.csv"); r = json.load(open("data/NQ_rolls.json"))["rolls"]; day = pd.to_datetime(d.time, unit="s").dt.strftime("%Y-%m-%d").to_numpy(); c = d.close.to_numpy(float)
    gap = [(x["switch_day"], float(x["gap"])) for x in r]; real = c - np.array([sum(g for s, g in gap if s > q) for q in day])
    return day, np.r_[0., real[1:] / real[:-1] - 1], real   # the level itself (what a fund holder gets, dividends left out)


def main():
    S, AT = stream("ATLAS"); _, LI = stream("LIT"); S = np.array(S); out = {"cash": {}, "evals_detail": {}}; day, ret, real = index()
    out["index_check"] = {"first_real_close": round(float(real[0]), 2), "last_real_close": round(float(real[-1]), 2), "growth_from_returns": round(float(np.prod(1 + ret)), 3), "growth_from_levels": round(float(real[-1] / real[0]), 3)}
    pool = Pool(3)
    for s, (a, z) in SP.items():
        ix = np.flatnonzero((S >= a) & (S <= z)); P = paths(ix, N, DAYS, BLOCK, 4); j = np.flatnonzero((day >= a) & (day <= z)); PI = paths(j, N, DAYS, min(21, len(j)), 6); gr = np.cumprod(1 + ret[PI], 1); C = {}
        PE = paths(ix, NE, DAYS, BLOCK, 5); ev = {n: capped(pool, PE, n) for n in (1, 2)}
        for cash in CASH:
            o = {}
            for nm, A, m, al in (("ATLAS 2% risk", AT, 100, False), ("ATLAS always 1 micro", AT, 100, True), ("ATLAS 2% risk, $500 margin", AT, 500, False), ("ATLAS always 1 micro, $500 margin", AT, 500, True), ("LIT 2% risk", LI, 100, False)):
                b, lo, k, tk = own(A, P, cash, m, al); o[nm] = summ(b, cash, "futures", lo, k, tk)
            o["index fund"] = summ(cash * gr[:, -1], cash, "index", cash * gr.min(1))
            for n in (1, 2): o[f"evals, {n} at a time"] = summ(ev[n][cash][:, 0], cash, "evals", ev[n][cash][:, 1])
            C[str(cash)] = o
        out["cash"][s] = C
        out["evals_detail"][s] = {f"{c}, {n} at a time": {"bought": round(float(e[:, 2].mean()), 1), "passed": round(float(e[:, 3].mean()), 1), "payouts": round(float(e[:, 4].mean()), 1), "no_payout_pct": round(100 * float((e[:, 4] == 0).mean()), 1), "fees": round(63 * float(e[:, 2].mean()))} for n in ev for c, e in ev[n].items()}
    out["verdict"] = {}
    for c in map(str, CASH):
        for A in ("ATLAS 2% risk", "ATLAS always 1 micro", "LIT 2% risk", "evals, 1 at a time", "evals, 2 at a time"):
            for B in ("index fund", "evals, 1 at a time", "evals, 2 at a time"):
                if A.startswith("evals") and B != "index fund": continue
                w = [out["cash"][s][c][A]["after_tax_" + t][k] > out["cash"][s][c][B]["after_tax_" + t][k] for s in ("all", "2021-25") for t in TAX for k in ("mean", "p10")]
                out["verdict"][f"{c}: {A} beats {B}"] = "YES" if all(w) else f"NO ({sum(w)} of 8)"
    pool.close(); json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=1); return out


if __name__ == "__main__":
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()): r = main()
    print(r["index_check"])
    for s, C in r["cash"].items():
        print("##", s, r["evals_detail"][s])
        for c, o in C.items():
            for n, x in o.items(): print(f"  {c:>6} {n:34s}", {k: v for k, v in x.items() if not isinstance(v, dict)}, x["after_tax_12%"], x["after_tax_22%"]["mean"])
