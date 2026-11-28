"""LIT regime meter builder (nightly). Writes tools/web_public/nq/lit_regime.json.
Today's 5m ATR vs 2026's normal (data/NQ_5m.csv via the engine's ATR), % of the last 20 sessions' LIT candidates killed by the
stop rule, LIT trades/week vs the 2-4 design. Same funnel logic as research/lit/drought-2026-11-27 (RESULT.md).
Run: python tools/lit_regime.py            (about 30 s)   Test: python -X utf8 -m tests.test_lit_regime"""
import collections, datetime as dt, json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "research", "lit", "drought-2026-11-27"))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "lit_regime.json")
NORMAL_FROM, NORMAL_TO = "2026-01-01", "2026-10-14"   # 2026 before the drought = "normal"
LINE = "LIT waits for calmer swings; ATLAS carries the accounts meanwhile"


def verdict(ratio):
    if ratio is None: return "unknown"
    return "calm" if ratio < 1.25 else "busy" if ratio < 1.7 else "wide"


def build(path=OUT):
    import common as c
    lit, lf = c.lit, c.lf
    import funnel as fn
    P = {**lit.DEFAULTS, **c.live_P()}
    S = c.sessions(); M, C = lf.market(P["ref"], P["extra_boxes"]); B1 = lf.bars(M, "1m"); B5 = lf.bars(M, "5m")
    byd = collections.defaultdict(list)          # 5m ATR (pts) at each LIT setup, the same number the funnel study used
    for z in C: byd[z["day"]].append(float(z["atr"]))
    med = {d: float(np.median(v)) for d, v in byd.items() if d in set(S)}
    normal_atr = float(np.median([x for d, v in byd.items() if NORMAL_FROM <= d <= NORMAL_TO for x in v]))
    last = S[-1]; recent = [x for d in S[-5:] for x in byd.get(d, [])]
    today = float(np.median(recent)) if recent else None; ratio = round(today / normal_atr, 2) if today else None
    last20 = set(S[-20:]); n = 0; stopfail = 0
    for z in C:
        if z["day"] in last20:
            _, fails, _ = fn.stage_flags(M, z, P, B1, B5); n += 1; stopfail += "stop_range" in fails
    killed = round(100 * stopfail / n, 1) if n else None
    trades = lf.run(P, sessions=S)
    t20 = [t for t in trades if t["day"] in last20]
    tpw = round(len(t20) / (len(last20) / 5), 2)
    out = {"asof": last, "built": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "atr_today": round(today, 1) if today else None, "atr_basis": "median of the last 5 sessions", "atr_normal": round(normal_atr, 1), "atr_ratio": ratio,
           "regime": verdict(ratio), "atr_series": [[d, round(med[d], 1)] for d in S[-20:] if d in med],
           "sessions": len(last20), "candidates": n, "killed_pct": killed, "killed_normal_pct": 24.0, "killed_drought_pct": 40.2,
           "trades_20": len(t20), "tpw": tpw, "design_lo": 2, "design_hi": 4, "line": LINE}
    tmp = path + ".tmp"
    with open(tmp, "w") as f: json.dump(out, f, indent=1)
    os.replace(tmp, path); return out


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
