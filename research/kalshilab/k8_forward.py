"""Forward check of the frozen gold / silver clock rule (K8) on every settled window after its last study (Dec 7 - Dec 24 2026).
Rule, legs and entry price are the ones frozen before: $2.50 taker order walking the public trades from +20 s, 70c cap, hold to settle.
Nothing is chosen here. Public GET only."""
import datetime as dt, json, os, shutil, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT)
from engine import kalshi_adapt as KA, kalshi_clock as KC
from tools.kalshi_k8_feed import walk_from
OUT = os.environ.get("KLAB_OUT", "/tmp/klab_out"); TP = f"{OUT}/k8_tape.jsonl"
if not os.path.exists(TP):
    with open(TP, "w") as o:
        for p in ("research/kalshi_k8_cond/data/tape.jsonl", "research/kalshi_k8_day/data/tape.jsonl"):
            o.write(open(os.path.join(ROOT, p)).read())
cfg = KC.load_config()[0]
pub = KA.Public(gap=1.05)
if "--fetch" in sys.argv: print(KA.fetch_tape(pub, TP, dt.date(2026, 11, 16), dt.date(2026, 12, 24), cfg))
tape = KA.read_tape(TP)
LEGS = {"gold_0530_down": 1, "gold_1700_up": 1, "silver_1700_up": 1, "silver_0530_down": 0, "silver_1615_down": 0}
rows = []
cur = dt.date(2026, 8, 3)
fee_new = lambda p, n: np.ceil(0.07 * n * p * (1 - p) * 1e4 - 1e-9) / 1e4        # direct member, $0.0001 (docs.kalshi.com fee_rounding)
fee_old = lambda p, n: np.ceil(0.07 * n * p * (1 - p) * 100 - 1e-9) / 100
for t, o in KA.wanted_tickers(cur, dt.date(2026, 12, 24), cfg):
    x = tape.get(t)
    if not x: continue
    et = dt.datetime.fromtimestamp(o, dt.timezone.utc).astimezone(__import__("zoneinfo").ZoneInfo("America/New_York"))
    m = "gold" if "GOLD" in t else "silver"
    leg = next((l for l in LEGS if l.startswith(m) and ((et.hour < 12) == ("0530" in l)) and (("1615" in l) == (et.hour == 16 and et.minute == 0))), None)
    side = "no" if leg.endswith("down") else "yes"
    n, p, first = walk_from(x["tr"], side, 20.0, 2.5)
    if not n or n * p < 1.25: rows.append((str(et.date()), leg, None)); continue
    w = x["res"] == side
    rows.append((str(et.date()), leg, w, p, n, (n if w else 0) - n * p - float(fee_new(p, n)), (n if w else 0) - n * p - float(fee_old(p, n))))


def stat(R):
    b = [r for r in R if r[2] is not None]
    if not b: return {"n": 0}
    days = sorted({r[0] for r in b}); pn = {d: sum(r[5] for r in b if r[0] == d) for d in days}; co = {d: sum(r[3] * r[4] for r in b if r[0] == d) for d in days}
    rng = np.random.default_rng(7); A = np.array([pn[d] for d in days]); C = np.array([co[d] for d in days]); ix = rng.integers(0, len(days), (4000, len(days)))
    e = A[ix].sum(1) / C[ix].sum(1)
    eq = np.cumsum([r[5] for r in b]); dd = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    return dict(n=len(b), no_fill=len(R) - len(b), days=len(days), won=round(np.mean([r[2] for r in b]), 4), price=round(np.mean([r[3] for r in b]), 4), net=round(sum(r[5] for r in b), 2),
                net_old_fee=round(sum(r[6] for r in b), 2), roi=round(A.sum() / C.sum(), 4), ci95=[round(float(x), 4) for x in np.percentile(e, [2.5, 97.5])], maxdd=round(dd, 2))


per = {"pick Aug 3-Oct 2": ("2026-08-03", "2026-10-02"), "check Oct 5-Dec 4": ("2026-10-05", "2026-12-04"), "forward Dec 7-24 (new, read once)": ("2026-12-07", "2026-12-24"),
       "after discovery Nov 19-Dec 24": ("2026-11-19", "2026-12-24")}
res = {"rule": "K8 live legs, $2.50, +20 s walk, 70c cap, new $0.0001 fee rounding", "stake": 2.5, "live3": {}, "legs": {}}
for k, (a, b) in per.items():
    res["live3"][k] = stat([r for r in rows if a <= r[0] <= b and LEGS[r[1]]])
    for l in LEGS: res["legs"].setdefault(l, {})[k] = stat([r for r in rows if a <= r[0] <= b and r[1] == l])
json.dump(res, open(os.path.join(ROOT, "research/kalshilab/k8_forward.json"), "w"), indent=1)
for k, v in res["live3"].items(): print(k, v)
for l in LEGS: print(l, res["legs"][l]["forward Dec 7-24 (new, read once)"])
