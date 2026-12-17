"""Near-floor Monte Carlo: ATLAS research trades (costs in, 1 micro), MFFU EOD trailing floor. Research only."""
import json, random, datetime as dt, sys
import os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..") + os.sep
MEM = {"EMA": "research/second/ema_best.json", "MACD": "research/second/md_best.json", "S/R": "research/second/sr_best.json"}
trades = []
for name, p in MEM.items():
    for t in json.load(open(ROOT + p, encoding="utf-8"))["trades"]:
        if not t.get("qty"): continue
        trades.append({"m": name, "day": t["day"], "et": t["entry_t"], "xt": t["exit_t"], "usd": t["pnl_usd"] / t["qty"]})
by = {}
for t in sorted(trades, key=lambda t: t["et"]):
    by.setdefault(t["day"], []).append(t)
def days_in(a, b):
    d0, d1 = dt.date.fromisoformat(a), dt.date.fromisoformat(b); out = []
    while d0 <= d1:
        if d0.weekday() < 5:
            s = d0.isoformat(); raw = by.get(s, []); took = []; last_x = 0
            for t in raw:                      # one position at a time, max 2 entries a day (ATLAS rules)
                if t["et"] >= last_x and len(took) < 2:
                    took.append(t["usd"]); last_x = t["xt"]
            out.append(took)
        d0 += dt.timedelta(days=1)
    return out
WIN = {"2026 Jan-Oct": days_in("2026-01-02", "2026-10-13"), "2021-25": days_in("2021-01-04", "2025-12-31")}
ACCT = {"Zlarior 25K #2 (eval)": dict(p=338.0, fl=-119.0, tgt=1500.0),
        "ATLAS funded (1st payout)": dict(p=532.0, fl=-117.0, tgt=1350.0)}
MLL, LOCK, STUCK, NEAR = 1000.0, 100.0, 100.0, 600.0
def run(days, a, policy, n=20000, horizon=120, seed=7):
    rnd = random.Random(seed); win = brk = 0; dts = []
    for _ in range(n):
        p, fl = a["p"], a["fl"]; done = None
        for d in range(horizon):
            day = days[rnd.randrange(len(days))]
            near = (p - fl) < NEAR
            took = 0
            for usd in day:
                if near and policy == "1/day" and took >= 1: break
                p += usd; took += 1
                if p <= fl: done = "breach"; break
                if p >= a["tgt"]: done = "win"; break
                if near and policy == "stop_after_loss" and usd < 0: break
            if done: break
            fl = min(LOCK, max(fl, p - MLL))   # EOD trailing, locks at +$100
            if p - fl < STUCK: done = "breach"; break
        if done == "win": win += 1; dts.append(d + 1)
        elif done == "breach": brk += 1
    dts.sort()
    return win / n, brk / n, (dts[len(dts) // 2] if dts else None)
for wname, days in WIN.items():
    per_day = sum(len(x) for x in days) / len(days)
    print(f"== window {wname}: {len(days)} weekdays, {per_day:.2f} trades/day")
    for aname, a in ACCT.items():
        for pol in ("now", "1/day", "stop_after_loss"):
            w, b, med = run(days, a, pol)
            print(f"  {aname:26} {pol:16} reach target {w:5.1%}  blow/stuck {b:5.1%}  (median {med} weekdays to target)")
