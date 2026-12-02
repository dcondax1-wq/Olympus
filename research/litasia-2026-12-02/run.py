"""LIT by session slot (research-litasia 2026-12-02). Report only: nothing live is touched.

Pre-registered (written before any number was seen):
  runs   A = live LIT (live_model.json "lit", window 02:00-15:30, 1 a day)
         B = the lit_asia paper shadow (second_model.json lit_asia overrides: all hours from 18:00, max 2 a day, 1 per
             session part, Asia banked at 3R) = what "LIT trading from 18:00" would be
  slots  by entry time ET: Asia 18:00-02:00, London 02:00-08:00, NY 08:00-15:30 (+ NY PM 12:00-15:30 split shown)
  spans  2026 H1 (Jan-Jun), 2026 H2 (Jul 1 - Nov 27, the last whole session in data/), 2021-25 (5m reference)
  money  the engine's LIT size rule ($800 risk up to a 20-pt stop), costs in ($1.40 a micro + 1 tick slip, as run lit_live)
  test   a slot "loses after costs" = net < 0 on BOTH 2026 halves; t-test of mean R vs 0 per slot, Holm over the slots x runs
"""
import collections, json, math, os, sys, datetime as dt
from zoneinfo import ZoneInfo
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools import lit_all_hours as AH  # noqa: E402
from tools import lit_final as F  # noqa: E402

ET = ZoneInfo("America/New_York")
LAST = "2026-11-27"          # data/NQ_1m.csv ends 2026-11-30 06:19 ET: the last whole session is 11-27
_M, _ = AH.market()
AH.SESS = [str(d[0]) for d in _M.days if str(d[0]) <= LAST]   # the research baseline's list stops at 2026-10-16
SM = json.load(open(os.path.join(ROOT, "second_model.json")))
def find(d):
    if isinstance(d, dict):
        if "lit_asia" in d: return d["lit_asia"]
        for v in d.values():
            r = find(v)
            if r: return r
OV = find(SM)["overrides"]
RUNS = {"A_live": dict(AH.LIVE), "B_asia_slot": {**AH.LIVE, **OV}}
SPANS = {"2026 H1": ("2026-01-01", "2026-06-30"), "2026 H2": ("2026-07-01", "2026-12-31"), "2021-25": ("2021-01-01", "2025-12-31")}

def slot(ts):
    x = dt.datetime.fromtimestamp(int(ts), ET); m = x.hour * 60 + x.minute
    if m >= 1080 or m < 120: return "Asia 18-02"
    if m < 480: return "London 02-08"
    if m < 720: return "NY AM 08-12"
    return "NY PM 12-15:30"

def months(a, z, T):
    ds = sorted({t["day"] for t in T if a <= t["day"] <= z})
    if not ds: return 1.0
    d0 = max(dt.date.fromisoformat(a), dt.date.fromisoformat(ds[0])); d1 = min(dt.date.fromisoformat(z), dt.date.fromisoformat(ds[-1]))
    return max(1.0, (d1 - d0).days / 30.44)

def stats(TT, mo):
    pnl = [t["pnl"] for t in TT]; r = [t["pnl"] / max(1e-9, t.get("risk_usd") or (t["risk_pts"] * 2.0 * t["qty"])) for t in TT]
    w = sum(p for p in pnl if p > 0); l = -sum(p for p in pnl if p < 0)
    eq = pk = dd = 0.0
    for p in pnl:
        eq += p; pk = max(pk, eq); dd = min(dd, eq - pk)
    n = len(r); mu = sum(r) / n if n else 0.0
    sd = math.sqrt(sum((x - mu) ** 2 for x in r) / (n - 1)) if n > 2 else 0.0
    tt = mu / (sd / math.sqrt(n)) if sd > 0 else 0.0
    p = math.erfc(abs(tt) / math.sqrt(2))
    return {"n": n, "net": round(sum(pnl)), "per_month": round(sum(pnl) / mo), "pf": round(w / l, 2) if l else None,
            "win": round(100.0 * sum(x > 0 for x in pnl) / n, 1) if n else None, "mean_r": round(mu, 2), "dd": round(dd),
            "t": round(tt, 2), "p": round(p, 4)}

out = {"design": __doc__, "data_to": None, "runs": {}}
for nm, P in RUNS.items():
    T = AH.run(P)
    out["data_to"] = max(t["day"] for t in T)
    res = {}
    for sp, (a, z) in SPANS.items():
        TT = [t for t in T if a <= t["day"] <= z]; mo = months(a, z, T)
        g = collections.defaultdict(list)
        for t in TT: g[slot(t["entry_t"])].append(t)
        res[sp] = {"all": stats(TT, mo), "months": round(mo, 1), **{k: stats(v, mo) for k, v in sorted(g.items())}}
    out["runs"][nm] = res
    print(nm, json.dumps(res, indent=0)[:3000], flush=True)
# Holm over the 2026 slot tests (both runs, both halves)
tests = [(nm, sp, k, v["p"], v["mean_r"]) for nm, R in out["runs"].items() for sp, S in R.items() if sp != "2021-25"
         for k, v in S.items() if isinstance(v, dict) and k != "all" and v["n"] >= 5]
tests.sort(key=lambda x: x[3]); m = len(tests); holm = []; run_max = 0.0
for i, (nm, sp, k, p, mr) in enumerate(tests):
    run_max = max(run_max, min(1.0, p * (m - i)))           # Holm step-down (monotone)
    holm.append({"run": nm, "span": sp, "slot": k, "p": p, "holm_p": round(run_max, 4), "mean_r": mr})
out["holm"] = holm
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "result.json"), "w"), indent=1)
print("done", out["data_to"])
