"""Coach data (READ ONLY on the repo): writes data_coach.js = window.COACH_DATA

record   how often each setup had won BEFORE each of the three trades and WITH it, at the fills ATLAS really gets (engine/costs.py: 3 points on the
         way in, 10 ticks on a stop). Rows: history.json, made by history() of the shared plan builder (every trade of the live settings since 2021).
avg      the 4-hour average (50-bar average of 5-minute closes) under each step of a London pullback, and how many recent highs were taken by then.
facts    the numbers behind a pass: how far past the last high it went, how far the nearest smaller high was, and what the rule allows.
level    the level ATLAS really traded on Dec 22 at 4:10 AM (the shared plan keeps the name of the first one).

normal   per recorded day and 5-minute slot (minutes since 6 PM, wall time): the middle (median) high-to-low range of the SAME slot in the
         last 60 sessions before that day, from data/NQ_5m.csv. So "2.0 times normal" means against that.
whatif   every ATLAS trade in our own record (research/wave1211/exits/ledger_exits.json, to Dec 3 2026) from before that trade's day, walked again
         on the 5-minute bars (1-minute bars where we have them) for ONE micro at the same real fills as the record, three ways:
         as it is, the stop to even (+1.25 points) once it is as far ahead as its risk, and half off there with the stop left alone."""
import json, os, sys, bisect
import numpy as np, pandas as pd
ROOT = "/home/user/olympus"; HERE = os.path.dirname(os.path.abspath(__file__))
def load(f):
    d = pd.read_csv(f"{ROOT}/data/{f}").drop_duplicates("time").sort_values("time").reset_index(drop=True)
    w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["w"] = w.astype("datetime64[s]").astype("int64"); d["sess"] = ((d.w + 6 * 3600) // 86400); d["slot"] = (d.w + 6 * 3600) % 86400 // 300
    return d
five, one = load("NQ_5m.csv"), load("NQ_1m.csv")
five["rng"] = five.high - five.low
DAYS = ["2026-11-20", "2026-11-25", "2026-12-22", "2026-12-23"]
cnt = five.groupby("sess").size(); good = sorted(cnt[cnt >= 200].index)              # whole sessions only (no half holidays)
normal = {}
for d in DAYS:
    s = int(pd.Timestamp(d).timestamp()) // 86400; prev = [x for x in good if x < s][-60:]
    g = five[five.sess.isin(prev)].groupby("slot").rng.median()
    normal[d] = [round(float(g.get(i, np.nan)), 2) if i in g.index else None for i in range(264)]
    print(d, "sessions", len(prev), "9:40", normal[d][188], "10:15", normal[d][195], "3:45", normal[d][117], "4:10", normal[d][122])
def rng(d, hm):
    t = int(pd.Timestamp(f"{d} {hm}").timestamp()); r = five[five.w == t].iloc[0]; return r.rng
print("Dec 23 9:40 range", rng("2026-12-23", "09:40"), "x", rng("2026-12-23", "09:40") / normal["2026-12-23"][188], " 10:15", rng("2026-12-23", "10:15"), "x", rng("2026-12-23", "10:15") / normal["2026-12-23"][195])

# ---------------------------------------------------------------- every trade of our own record, three ways
TICK, PV, COMM = .25, 2.0, 1.9; STEPS = (.25, .5, .75, 1)
led = [x for x in json.load(open(f"{ROOT}/research/wave1211/exits/ledger_exits.json")) if x["strat"] == "ATLAS"]
KIND = {"london_ema": "ema", "macd_sweep": "macd", "ny_level_reclaim": "sr"}
T5 = five.time.values; O5, H5, L5, C5, W5 = (five[k].values for k in ("open", "high", "low", "close", "w"))
T1 = one.time.values; O1, H1, L1, C1 = (one[k].values for k in ("open", "high", "low", "close"))
MOD5 = (W5 // 60) % 1440
def bars(i0, ones):
    out = []; mod0 = MOD5[i0]
    for i in range(i0, min(i0 + 400, len(T5))):
        if out and (T5[i] - T5[i0]) > 82800: break
        j = np.searchsorted(T1, T5[i]) if ones else 0
        if ones and j + 5 <= len(T1) and T1[j] == T5[i] and T1[j + 4] == T5[i] + 240:
            for q in range(5): out.append((O1[j + q], H1[j + q], L1[j + q], C1[j + q], T1[j + q] + 60, MOD5[i] + q))
        else: out.append((O5[i], H5[i], L5[i], C5[i], T5[i] + 300, MOD5[i]))
        if 960 <= MOD5[i] < 1080: break
    return out
def walk(P, dr, e, stop, tg, five_, check, be, k1=1.0, ks=1.0):
    """the planner's own walk(): -> (exit price, how, first step reached before the exit)"""
    risk = (e - stop) * dr; cur = stop; moved = False; mfe = 0; cut = checked = False; step = False; t0 = P[0][4] - (300 if five_ or len(P) < 2 or P[1][4] - P[0][4] >= 300 else 60)
    for k, (O, H, L, C, end, mod) in enumerate(P):
        hi, lo, op = (H, L, O) if dr > 0 else (-L, -H, -O)
        if not five_ and 955 <= mod < 1080: return (P[k - 1][3] - dr * TICK, "flat", step) if k else None
        if cut: return (O - dr * TICK, "time", step)
        if lo <= cur * dr: return ((min(op, cur * dr) if k else cur * dr) * dr - dr * TICK, "be" if moved else "stop", step)
        if hi >= e * dr + ks * risk: step = True
        if hi >= tg * dr: return ((max(op, tg * dr) if k else tg * dr) * dr, "target", True)
        mfe = max(mfe, (hi - e * dr) / risk)
        if five_ and 955 <= mod + 5 < 1080: return (C - dr * TICK, "flat", step)
        if check and not checked and end >= t0 + 900:
            checked = True
            if mfe < .5 and (C - e) * dr < -.3 * risk: cut = True
        if be is not None and not moved and hi >= e * dr + k1 * risk: cur = e + dr * be; moved = True
    return None
idx = {int(t): i for i, t in enumerate(T5)}; res = {}; GAP = json.load(open(f"{ROOT}/data/NQ_rolls.json"))["rolls"][-1]["gap"]   # the bar file was lifted to the new contract after the ledger was written
bad = 0
for x in led:
    k = KIND[x["member"]]; dr = 1 if x["side"] == "long" else -1; ts = pd.Timestamp(x["entry_t"])
    utc = int(ts.tz_localize("UTC").timestamp()); i = idx.get(utc)
    if i is None or abs(O5[i] + dr * TICK - x["entry"] - GAP) > .01: bad += 1; continue
    e, st, tg = x["entry"] + GAP, x["stop"] + GAP, x["target"] + GAP; risk = (e - st) * dr
    P = bars(i, k == "macd"); be0 = 1.25 if k == "ema" else None; F = k != "macd"; C = k != "ema"
    usd = lambda px: (px - e) * dr * PV - COMM; row = []
    a = walk(P, dr, e, st, tg, F, C, be0)
    if a is None: bad += 1; continue
    ok = True
    for ks in STEPS:                                              # the first step = ks x the risk
        if k == "ema" and ks == 1: z = walk(P, dr, e, st, tg, F, C, None)      # its own rule already moves the stop there: the other way is leaving it alone
        else: z = walk(P, dr, e, st, tg, F, C, 1.25, ks)
        h = walk(P, dr, e, st, tg, F, C, be0, 1.0, ks)
        if z is None or h is None: ok = False; break
        row.append((usd(z[0]), z[1], usd(h[0]), h[1], h[2], ks * risk * PV - COMM))
    if not ok: bad += 1; continue
    res.setdefault(k, []).append([x["day"], usd(a[0]), row, a[1], x["R"], (a[0] - e) * dr / risk])
print("not matched", bad)
# ---------------------------------------------------------------- the fills ATLAS really gets, the same for the record and for the what if
sys.path.insert(0, ROOT)
from engine import costs
IN = (costs.entry_slip("ATLAS") - TICK) * PV; OUT = (costs.stop_slip_ticks("ATLAS") - 1) * TICK * PV      # dollars a trade costs more than the one-tick test
real = lambda usd, how: usd - IN - (0 if how.lower().startswith("target") else OUT)
TRADES = [("2026-11-20", "ema4", "ema"), ("2026-12-22", "macd1", "macd"), ("2026-12-22", "sr3", "sr")]
HIST = json.load(open(HERE + "/history.json")); record = {}; base = {}
for d, i, k in TRADES:
    def rec(rows):
        u = [real(x[2], x[3]) for x in rows]; return {"n": len(u), "won": sum(v > 0 for v in u), "avg": round(float(np.mean(u)), 2), "even": sum(x[3] == "BE" for x in rows)}
    assert HIST[k][-1][0] >= d or k != "ema"; mine = [x for x in HIST[k] if x[0] == d]; assert len(mine) == 1, (d, k, mine)
    record[d + "|" + i] = {"before": rec([x for x in HIST[k] if x[0] < d]), "with": rec([x for x in HIST[k] if x[0] <= d])}
    v = [r for r in res[k] if r[0] < d]; o = base[d + "|" + i] = {"n": len(v), "keep": round(float(np.mean([real(r[1], r[3]) for r in v])), 2), "steps": {}}
    for j, ks in enumerate(STEPS):
        q = [r[2][j] for r in v]; o["steps"][str(ks)] = {"stop": round(float(np.mean([real(a, b) for a, b, *_ in q])), 2), "half": round(float(np.mean([(.5 * (st - IN) + .5 * real(h, how)) if got else real(h, how) for _, _, h, how, got, st in q])), 2), "got": int(sum(bool(x[4]) for x in q))}
    print(d, i, "before", record[d + "|" + i]["before"], "with", record[d + "|" + i]["with"], "| what if over", o["n"], "as it is", o["keep"], {a: (b["stop"], b["half"]) for a, b in o["steps"].items()})

# ---------------------------------------------------------------- the 4-hour average, the recent highs, the numbers behind a pass
W0 = T5[-1] - 90 * 86400; q0 = int(np.searchsorted(T5, W0)); E = np.zeros(len(T5)); A = np.zeros(len(T5)); e, a, pc = C5[q0], 20., C5[q0]
for i in range(q0, len(T5)):
    e += 2 / 51 * (C5[i] - e); a += (max(H5[i] - L5[i], abs(H5[i] - pc), abs(L5[i] - pc)) - a) / 14; pc = C5[i]; E[i], A[i] = e, a
at = lambda d, h, m: int(np.searchsorted(W5, int(pd.Timestamp(f"{d} {h:02d}:{m:02d}").timestamp())))
swing = lambda i: H5[i] > H5[i - 1] and H5[i] > H5[i - 2] and H5[i] >= H5[i + 1] and H5[i] >= H5[i + 2]
def climbs(a, b):
    """each candle of a London pullback, short side: (where the climb began, the turn level, its top)"""
    act = None; pb = -9; out = {}
    for i in range(a, b):
        if C5[i] > O5[i]:
            if act is None: act = [i, O5[i], H5[i]]
            elif i != pb + 1 and H5[i] > act[2]: act[1] = O5[i]
            pb = i; act[2] = max(act[2], H5[i]); out[i] = tuple(act); continue
        if act is None: continue
        act[2] = max(act[2], H5[i])
        if i - act[0] > 24: act = None; continue
        out[i] = tuple(act)
        if C5[i] < act[1]: act = None
    return out
def highs(i, act):
    """recent highs under the top: near enough for the rule (1.5 normal candles), and the nearest one this climb went through"""
    q0_, _, top = act; ok, near, seen = 0, None, 0
    for q in range(i - 2, i - 49, -1):
        if swing(q):
            seen += 1
            if seen > 20: break
            if q + 2 < q0_ and H5[q] < top:
                ok += top - H5[q] < 1.5 * A[i]
                if max(H5[q + 1:q0_], default=0) <= H5[q]: near = min(near or 1e9, top - H5[q])
    return int(ok), near
avg, facts = {}, {}
for d, prev, end in (("2026-11-20", "2026-11-19", (3, 45)), ("2026-11-25", "2026-11-24", (8, 40)), ("2026-12-23", "2026-12-22", (4, 0))):
    tr = climbs(at(prev, 18, 0), at(d, *end)); avg[d] = {}
    for i in range(at(d, 2, 55), at(d, *end)):
        if i in tr: k, near = highs(i, tr[i]); avg[d][str(int(MOD5[i]) + 5)] = [round(E[i], 2), k]
for d, i, h, m in (("2026-11-20", "ema3", 3, 35), ("2026-11-25", "ema2", 4, 10), ("2026-11-25", "ema4", 8, 35), ("2026-12-23", "ema2", 3, 5), ("2026-12-23", "ema3", 3, 20), ("2026-12-23", "ema4", 3, 40)):
    j = at(d, h, m) - 1; prev = str((pd.Timestamp(d) - pd.Timedelta(days=1)).date()); act = climbs(at(prev, 18, 0), j + 1)[j]; k, near = highs(j, act); assert k == 0, (d, i, k)      # the rule found none near enough: that is why it passed
    facts[d + "|" + i] = {"past": round(float(near), 2) if near else None, "room": round(1.5 * A[j], 2)}
for d, i, px_, h, m in (("2026-11-25", "sr8", 25671, 10, 10), ("2026-12-23", "sr9", 27936.25, 9, 55), ("2026-12-23", "sr11", 27976.25, 10, 20)):
    b = at(d, h, m); j = next(x for x in range(at(d, 10, 0) if i == "sr11" else at(d, 9, 30), b) if C5[x - 1] < px_ < H5[x]); s = [px_ - H5[q] for q in range(j - 36, j - 2) if swing(q) and H5[q] < px_]
    assert not [x for x in s if x <= A[j - 1]], (d, i, s); facts[d + "|" + i] = {"under": round(float(min(s)), 2) if s else None, "room": round(A[j - 1], 2)}
print("average", {d: {k: v for k, v in list(x.items())[:3]} for d, x in avg.items()}); print("facts", facts)
# Dec 22, 4:10 AM: Monday's low (first broken 2:00 AM) is only good for two hours. The candle that signalled traded the two equal lows of 2:05 and 2:25 AM.
lows = [at("2026-12-22", 2, 5), at("2026-12-22", 2, 25)]; lv = float(min(L5[i] for i in lows)); first = next(i for i in range(lows[1] + 1, lows[1] + 40) if L5[i] < lv); low = first + int(np.argmin(L5[first:at("2026-12-22", 4, 10)]))
level = {"2026-12-22|macd1": {"name": "two equal lows", "px": lv, "from": 4 * 60 + 5, "taken": int(MOD5[first]), "ext": float(L5[low]), "extAt": int(MOD5[low])}}; print("level", level)
doc = {"made": "coach/build_data.py", "normal": normal, "record": record, "all": base, "avg": avg, "facts": facts, "level": level, "lift": GAP, "lifted": ["2026-11-20", "2026-11-25"], "paused": ["2026-12-22|sr3"], "since": 2021, "to": max(r[0] for v in res.values() for r in v)}
open(HERE + "/data_coach.js", "w").write("/* made by build_data.py from data/NQ_5m.csv, data/NQ_1m.csv and our own trade record. Read only. */\n(function (r) { r.COACH_DATA = " + json.dumps(doc, separators=(",", ":")) + "; if (typeof module !== 'undefined' && module.exports) module.exports = r.COACH_DATA; })(typeof window !== 'undefined' ? window : globalThis);\n")
