"""BLITZ lab 2026-12-02 (research only, no live file touched): (1) the stored BLITZ backtest (research/runs/blitz_2026_backtest.json
+ research/strats_refresh/blitz.json to 2026-11-26, never opposite LIT / ATLAS, $150 a trade, $1.90 a micro + 1 tick a fill) per span;
(2) overlap with LIT (research/lab/backtest_live.json + refresh) and ATLAS (research/anatomy/trades_atlas.json + refresh);
(3) MFFU 25K fit (daily $, best-day share, $1,000 trailing floor at $150 a trade); (4) the graduation gate of engine/blitz_grad
replayed on resampled BLITZ trade streams (sequential looks, as the code checks after every trade).
    python -X utf8 research/blitzlab-2026-12-02/lab.py  -> research/blitzlab-2026-12-02/lab.json"""
import collections, datetime as dt, json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from engine import blitz_grad as G
J = lambda p: json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
OUT = {}

# ---------------------------------------------------------------- trades
st = J("research/runs/blitz_2026_backtest.json"); c = st["trade_cols"]
BL = [dict(zip(c, r)) for r in st["trades"]]
rf = J("research/strats_refresh/blitz.json"); BL += [dict(zip(rf["cols"], r)) for r in rf["trades"]]
BL.sort(key=lambda t: t["entry_t"])
LI = [{"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"] or t["entry_t"]), "dir": 1 if t["side"].upper() == "LONG" else -1,
       "pnl": float(t["pnl"])} for t in J("research/lab/backtest_live.json")["trades"] + J("research/strats_refresh/lit.json")["trades"]]
A = J("research/anatomy/trades_atlas.json"); ac = {k: i for i, k in enumerate(A["cols"])}
AT = [{"day": r[ac["day"]], "entry_t": int(r[ac["entry_t"]]), "exit_t": int(r[ac["exit_t"]]), "dir": int(r[ac["dir"]]), "pnl": float(r[ac["usd"]])} for r in A["rows"]]
AT += [{"day": t["day"], "entry_t": int(t["entry_t"]), "exit_t": int(t["exit_t"]), "dir": int(t["dir"]), "pnl": float(t["usd"])} for t in J("research/strats_refresh/atlas.json")["trades"]]

SPANS = {"2026 H1 (Jan-Jun)": ("2026-01-01", "2026-06-30"), "2026 H2 (Jul-Nov 26)": ("2026-07-01", "2026-11-26"),
         "2021-25 (5m bars)": ("2021-11-01", "2025-12-31"), "2026 Oct 17-Nov 26 (fresh)": ("2026-10-17", "2026-11-26")}

def sess_days(a, b):
    # weekday sessions in the span (the stored day list of the backtest + weekdays after it)
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    return sum(1 for i in range((d1 - d0).days + 1) if (d0 + dt.timedelta(i)).weekday() < 5)

def span_stats(rows, a, b):
    r = [t for t in rows if a <= t["day"] <= b]
    u = [float(t["pnl"]) for t in r]
    if not u: return None
    days = sess_days(max(a, r[0]["day"]), min(b, r[-1]["day"]) if b > r[-1]["day"] else b)
    gw, gl = sum(x for x in u if x > 0), -sum(x for x in u if x < 0)
    eq = np.cumsum(u); dd = float(np.min(eq - np.maximum.accumulate(np.r_[0, eq])[1:])) if len(eq) else 0
    dd = min(dd, float(np.min(eq)))
    daily = collections.defaultdict(float)
    for t in r: daily[t["day"]] += float(t["pnl"])
    months = days / 21.0
    return {"n": len(r), "per_week": round(len(r) / (days / 5), 1), "win": round(100 * sum(x > 0 for x in u) / len(u), 1), "pf": round(gw / gl, 2),
            "net": round(sum(u)), "per_month": round(sum(u) / months), "max_dd": round(dd), "avg_r": round(float(np.mean([t["r"] for t in r])), 3),
            "days_traded_pct": round(100 * len(daily) / days, 1), "worst_day": round(min(daily.values())), "best_day": round(max(daily.values())),
            "avg_risk_usd": round(float(np.mean([t["risk_usd"] for t in r])), 0)}

OUT["spans"] = {k: span_stats(BL, *v) for k, v in SPANS.items()}
OUT["years"] = {y: span_stats(BL, f"{y}-01-01", f"{y}-12-31") for y in ("2022", "2023", "2024", "2025", "2026")}
# stress: one more tick each way ($1 a micro)
OUT["stress_pf"] = {}
for k, (a, b) in SPANS.items():
    u = [float(t["pnl"]) - 1.0 * int(t["qty"]) for t in BL if a <= t["day"] <= b]
    OUT["stress_pf"][k] = round(sum(x for x in u if x > 0) / -sum(x for x in u if x < 0), 2)

# ---------------------------------------------------------------- overlap with LIT / ATLAS
def daymap(rows):
    m = collections.defaultdict(float); dirs = collections.defaultdict(set)
    for t in rows: m[t["day"]] += t["pnl"]; dirs[t["day"]].add(t["dir"])
    return m, dirs

def overlap(other, name, a, b):
    bl = [t for t in BL if a <= t["day"] <= b]; ot = [t for t in other if a <= t["day"] <= b]
    bm, bd = daymap(bl); om, od = daymap(ot)
    both = sorted(set(bm) & set(om))
    same = sum(1 for d in both if bd[d] & od[d] and not (bd[d] ^ od[d]))   # every trade both sides same direction
    opp_any = sum(1 for d in both if any(-x in od[d] for x in bd[d]))
    # time overlap: BLITZ trades while the other holds a position
    conc_same = conc_opp = 0
    byday = collections.defaultdict(list)
    for t in ot: byday[t["day"]].append(t)
    for t in bl:
        for o in byday.get(t["day"], ()):
            if o["entry_t"] < t["exit_t"] and t["entry_t"] < o["exit_t"]:
                if o["dir"] == t["dir"]: conc_same += 1
                else: conc_opp += 1
                break
    alld = sorted({d for d in list(bm) + list(om)} | set())
    # correlation over all sessions in span where either trades + zero days: use every weekday of the span
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    wd = [(d0 + dt.timedelta(i)).isoformat() for i in range((d1 - d0).days + 1) if (d0 + dt.timedelta(i)).weekday() < 5]
    x = np.array([bm.get(d, 0.0) for d in wd]); y = np.array([om.get(d, 0.0) for d in wd])
    corr = float(np.corrcoef(x, y)[0, 1])
    # BLITZ $ on the other's losing days / winning days
    on_ol = sum(bm[d] for d in both if om[d] < 0); on_ow = sum(bm[d] for d in both if om[d] > 0)
    bothlose = sum(1 for d in both if bm[d] < 0 and om[d] < 0)
    return {"blitz_days": len(bm), "other_days": len(om), "shared_days": len(both), "pct_blitz_days_shared": round(100 * len(both) / max(1, len(bm)), 1),
            "shared_same_dir_only": same, "shared_some_opposite": opp_any, "blitz_trades_while_other_open_same": conc_same,
            "blitz_trades_while_other_open_opp": conc_opp, "daily_usd_corr": round(corr, 3), "blitz_usd_on_other_losing_days": round(on_ol),
            "blitz_usd_on_other_winning_days": round(on_ow), "both_lose_days": bothlose}

OUT["overlap"] = {f"{nm} {k}": overlap(o, nm, *v) for nm, o in (("LIT", LI), ("ATLAS", AT)) for k, v in SPANS.items() if "fresh" not in k}

# ---------------------------------------------------------------- MFFU 25K fit at $150 a trade (funded) / consistency
def mffu(a, b):
    r = [t for t in BL if a <= t["day"] <= b]
    daily = collections.defaultdict(float)
    for t in r: daily[t["day"]] += float(t["pnl"])
    days = sorted(daily); v = np.array([daily[d] for d in days])
    # funded 25K at $150 a trade from every start day: floor -$1,000 trailing EOD (locks at +$100), first payout when profit >= $1,350
    # with best day <= 50% of profit (MFFU consistency), else keep trading; ends at breach or payout (max 120 traded days)
    res = collections.Counter(); tdays = []
    for s in range(len(days)):
        eq = 0.0; peak = 0.0; best = 0.0; out = "open"
        for k in range(s, min(len(days), s + 120)):
            eq += v[k]; best = max(best, v[k])
            floor = min(100.0, peak - 1000.0)
            if eq <= floor: out = "breach"; break   # EOD close (open losses intraday ignored: optimistic)
            peak = max(peak, eq)
            if eq >= 1350 and best <= 0.5 * eq: out = "payout"; tdays.append(k - s + 1); break
        res[out] += 1
    n = sum(res.values())
    big = sum(1 for x in v if x >= 0.5 * max(1.0, v[v > 0].sum() / max(1, len(set(d[:7] for d in days)))))
    return {"traded_days": len(days), "worst_day": round(float(v.min())), "days_below_-600_soft_dll": int((v <= -600).sum()),
            "days_below_-450": int((v <= -450).sum()), "best_day_share_of_month_net_median": round(float(np.median(
                [max(0.0, max(daily[d] for d in days if d[:7] == m)) / s for m in sorted(set(d[:7] for d in days))
                 for s in [sum(daily[d] for d in days if d[:7] == m)] if s > 0])), 2),
            "funded25k_150_from_each_traded_day": {k: round(100 * c / n, 1) for k, c in res.items()},
            "median_traded_days_to_first_payout": float(np.median(tdays)) if tdays else None}

OUT["mffu_25k"] = {k: mffu(*v) for k, v in SPANS.items() if "fresh" not in k}

# ---------------------------------------------------------------- the graduation gate on resampled streams
def gate_run(pool_days, rng, n_max=200, slip=0.0):
    """Draw whole trading days (BLITZ trades cluster on trend days) until n_max trades; check the gate after every trade (as the
    tracker does). slip = extra ticks each way per trade ($0.50 a tick a micro) charged to pnl. -> (state, n at decision)"""
    tr = []
    while len(tr) < n_max:
        tr += pool_days[rng.integers(len(pool_days))]
    tr = tr[:n_max]
    rows = []
    for i, t in enumerate(tr):
        pnl = t["pnl"] - slip * 2 * 0.5 * t["qty"]
        rows.append({"status": "closed", "filled": int(t["qty"]), "pnl": pnl, "R": t["r"], "entry_t": i, "day": "2026-01-01",
                     "slip_in": slip, "slip_out": slip})
        if i + 1 < 10: continue
        v = G.verdict(G.stats(rows))
        if v["state"] != "collecting": return v["state"], i + 1
    return "collecting", n_max

def gate_sim(rows, label, n=2000, seed=7, slip=0.0, shift_r=0.0, n_max=200):
    byd = collections.defaultdict(list)
    for t in rows:
        q = dict(t)
        if shift_r: q["pnl"] = q["pnl"] - shift_r * q["risk_usd"]; q["r"] = q["r"] - shift_r
        byd[t["day"]].append(q)
    pool = list(byd.values()); rng = np.random.default_rng(seed)
    out = collections.Counter(); at = []
    for _ in range(n):
        s, k = gate_run(pool, rng, n_max, slip)
        out[s] += 1
        if s == "graduated": at.append(k)
    return {"label": label, "graduated_pct": round(100 * out["graduated"] / n, 1), "shelved_pct": round(100 * out["shelved"] / n, 1),
            "still_collecting_pct": round(100 * out["collecting"] / n, 1), "median_trades_to_graduate": float(np.median(at)) if at else None}

def single_look(rows, label, n=40, sims=4000, seed=11, shift_r=0.0):
    byd = collections.defaultdict(list)
    for t in rows:
        q = dict(t)
        if shift_r: q["pnl"] = q["pnl"] - shift_r * q["risk_usd"]; q["r"] = q["r"] - shift_r
        byd[t["day"]].append(q)
    pool = list(byd.values()); rng = np.random.default_rng(seed); ok = 0
    for _ in range(sims):
        tr = []
        while len(tr) < n: tr += pool[rng.integers(len(pool))]
        tr = tr[:n]
        rows2 = [{"status": "closed", "filled": int(t["qty"]), "pnl": t["pnl"], "R": t["r"], "entry_t": i, "day": "2026-01-01", "slip_in": 0.0}
                 for i, t in enumerate(tr)]
        v = G.verdict(G.stats(rows2))
        ok += all(c[1] for c in v["checks"])
    return {"label": label, "pass_pct_at_exactly_n": round(100 * ok / sims, 1), "n": n}

y26 = [t for t in BL if "2026-01-01" <= t["day"] <= "2026-11-26"]
y2125 = [t for t in BL if "2021-11-01" <= t["day"] <= "2025-12-31"]
mean_r_2125 = float(np.mean([t["r"] for t in y2125]))
OUT["gate"] = {"code_rule": {"gate": G.GATE, "shelve": G.SHELVE, "slip_budget": G.SLIP_BUDGET},
    "sequential_to_200": [gate_sim(y26, "2026 edge (PF ~1.6)"), gate_sim(y2125, "2021-25 edge (PF ~1.05)"),
                          gate_sim(y2125, "no edge (2021-25 shifted to mean 0R)", shift_r=mean_r_2125),
                          gate_sim(y26, "2026 edge + 2 ticks slippage each way", slip=2.0)],
    "single_look_40": [single_look(y26, "2026 edge"), single_look(y2125, "2021-25 edge"),
                       single_look(y2125, "no edge", shift_r=mean_r_2125)],
    "single_look_100": [single_look(y26, "2026 edge", n=100), single_look(y2125, "2021-25 edge", n=100),
                        single_look(y2125, "no edge", n=100, shift_r=mean_r_2125)]}
json.dump(OUT, open(os.path.join(os.path.dirname(__file__), "lab.json"), "w"), indent=1, default=float)
print(json.dumps(OUT, indent=1, default=float))
