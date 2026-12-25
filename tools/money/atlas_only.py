"""ATLAS ONLY, LIT OFF (2026-12-25): the Money plan's $ for the plan the owner really has while LIT is paused. PAPER RESEARCH ONLY.

money_plan.py / payday_plan.py assume both bots trade, so the page could only say ON HOLD. This plays the five accounts he holds from
their 12-23 balances with ATLAS alone from Jan 5, 126 sessions, on research/quant/x-team/run.py's variant A: the bot's OWN size functions
(funded 25K at 20% of the room, evals x0.5, Rapid ATLAS lane), fees + $2 slippage a contract, NO re-buys. A measurement: no variants, no
pick, nothing live changes. Writes tools/web_public/business/atlas_only.json (the page reads it while plan.json carries "hold").

    python3 -X utf8 tools/money/atlas_only.py            # 2,000 runs a market (a few minutes)
    python3 -X utf8 tools/money/atlas_only.py --n 100 --no-save
Rerun after ANY sizing change or when the balances in research/foundry/s-size/run.py NOW / s-size-live START change.
"""
import argparse
import importlib.util
import json
import os
import sys
from multiprocessing import Pool

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
XT = os.path.join(ROOT, "research", "quant", "x-team", "run.py")
OUT = os.path.join(ROOT, "tools", "web_public", "business", "atlas_only.json")
H, JAN, MONTHS, TAX = 126, 18, 6, 0.3
MARKETS = [["H2", "2026H2", "Jul-Dec 2026 (fair)"], ["H1", "2026H1", "Jan-Jun 2026 (good)"], ["REF", "2021-25", "2021-25 (bad)"]]
SHOW = {"ATLAS funded": "ATLAS 25K (funded)", "Zlarior B50": "Zlarior 50K", "Rapid EOD 25K": "Rapid EOD 25K",
        "Rapid EOD 25K #2": "Rapid EOD 25K #2", "Zlarior 25K #2": "Zlarior 25K #2"}


def sim():
    if "xteam_run" in sys.modules:
        return sys.modules["xteam_run"]
    s = importlib.util.spec_from_file_location("xteam_run", XT)
    m = importlib.util.module_from_spec(s)
    sys.modules["xteam_run"] = m
    s.loader.exec_module(m)
    return m


def job(a):
    """One market: every account on the same ATLAS trades. The same loop and seed as x-team's variant A, plus the spread and first payouts."""
    split, n = a
    X = sim()
    np, R = X.np, X.R
    days, ns, info = X.table(split, True)
    rng = np.random.default_rng(X.SEED)
    cash = np.zeros((n, len(X.NAMES)))
    first = np.full((n, len(X.NAMES)), 10 ** 6)
    lost = np.zeros((n, len(X.NAMES)), bool)
    passed = np.zeros((n, len(X.NAMES)), bool)
    for p in range(n):
        idx = R.block_indices(H, ns, rng, 5)
        F = [X.Account(m, False) for m in X.NAMES]
        for k, i in enumerate(idx):
            for x in F:
                x.begin(k, 0)
            for raw in days[i]:
                tr = (raw[0], raw[1], raw[2] - X.SLIP, *raw[3:7], raw[7] - X.SLIP, raw[8])
                risk, rr = info[raw[8]][:2]
                for x in F:
                    x.book(tr, x.want(tr, risk, rr))
            for j, x in enumerate(F):
                was = x.cash
                x.end()
                if x.cash > was and first[p, j] > H:
                    first[p, j] = k
        for j, x in enumerate(F):
            cash[p, j], lost[p, j], passed[p, j] = x.cash, x.lost, bool(x.passed)
    tot, fa = cash.sum(1), first.min(1)
    pc = lambda m: round(100 * float(m.mean()), 1)       # noqa: E731
    acc = {}
    for j, m in enumerate(X.NAMES):
        acc[m] = {"name": SHOW[m], "usd_6m": round(float(cash[:, j].mean())), "pay_jan": pc(first[:, j] < JAN), "pay_6m": pc(first[:, j] < H),
                  "lost_6m": pc(lost[:, j]), "pass_6m": None if m == "ATLAS funded" else pc(passed[:, j])}
    q = [round(float(np.percentile(tot, x))) for x in (10, 50, 90)]
    return split, {"usd_6m": round(float(tot.mean())), "usd_month": round(float(tot.mean()) / MONTHS),
                   "net_month": round(float(tot.mean()) * (1 - TAX) / MONTHS), "p10_6m": q[0], "p50_6m": q[1], "p90_6m": q[2],
                   "pay_jan": pc(fa < JAN), "no_pay_6m": pc(fa >= H), "accounts": acc}


def check(rows):
    """The means must equal x-team's own variant A (same seed, 2,000 runs): else this copy of the loop drifted."""
    ref = json.load(open(os.path.join(os.path.dirname(XT), "results.json"), encoding="utf-8"))["results"]
    bad = []
    for _, split, _t in MARKETS:
        a, b = rows[split]["usd_6m"], ref[f"{split}|A|{H}"]["usd"]
        if abs(a - b) > 1:
            bad.append(f"{split}: {a} here, {b} in x-team")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--no-save", action="store_true")
    a = ap.parse_args(argv)
    with Pool(3) as p:
        rows = dict(p.map(job, [(s, a.n) for _, s, _t in MARKETS]))
    for s, r in rows.items():
        print(s, json.dumps(r))
    if a.n == 2000:
        bad = check(rows)
        if bad:
            sys.exit("DRIFT vs x-team, nothing written: " + "; ".join(bad))
        print("matches x-team variant A")
    if a.no_save or a.n != 2000:
        return 0
    doc = {"v": 1, "kind": "olympus-atlas-only", "made": __import__("datetime").date.today().isoformat(), "balances": "2026-12-23", "from": "2027-01-05",
           "sessions": H, "n": a.n, "tax": TAX, "built_by": "tools/money/atlas_only.py",
           "markets": [[k, t] for k, _, t in MARKETS], "rows": {k: rows[s] for k, s, _ in MARKETS}}
    with open(OUT + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    os.replace(OUT + ".tmp", OUT)
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
