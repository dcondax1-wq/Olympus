"""Makes history.json and history.js (the same data for pages opened from a folder) for the candle reader. READ ONLY research, nothing trades.

    git fetch https://github.com/dcondax1-wq/Olympus refs/heads/of-days:refs/remotes/w/of-days     (bought / sold per candle, Sep 27 to Nov 26)
    python -X utf8 build_history.py [--of w/of-days]

Prices data/NQ_5m.csv and NQ_1m.csv (joined contracts, so old prices are shifted: only differences are used). Levels as ATLAS's planner makes them
(tools/second_sr.levels). The kinds come from reader.js itself through classify_all.js."""
import argparse, base64, gzip, io, json, os, subprocess, sys, tempfile
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, *[".."] * 4)); os.chdir(ROOT)
ap = argparse.ArgumentParser(); ap.add_argument("--of", default="w/of-days"); A = ap.parse_args()
DAYS = ["2026-11-20", "2026-11-25", "2026-12-22", "2026-12-23"]
IDS = ["pdh", "pdl", "onh", "onl", "ash", "asl", "loh", "lol", "orh", "orl", "pwh", "pwl"]
NAME = dict(onh="the overnight high", onl="the overnight low", ash="the Asia high", asl="the Asia low", loh="the London high", lol="the London low",
            orh="the first half hour's high", orl="the first half hour's low", pwh="last week's high", pwl="last week's low")
BEFORE, AFTER, NRAND, SLOTS = 6, 12, 20, 276
rng = np.random.default_rng(1226)

def load(f, sec):
    d = pd.read_csv(f).drop_duplicates("time").sort_values("time")
    w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["w"] = w.astype("datetime64[s]").astype("int64"); d["sess"] = (d.w + 6 * 3600) // 86400
    d["m"] = (d.w + 6 * 3600 - d.sess * 86400) // sec
    return d
five = load("data/NQ_5m.csv", 300); five = five[five.m < SLOTS]
date = lambda s: str(np.datetime64(int(s), "D")); wday = lambda s: pd.Timestamp(date(s)).day_name()

# ---- bought / sold per 5-minute candle
flow = {}                                                                   # wall t -> (bought, sold, o, h, l, c)
def git(p): return subprocess.run(["git", "show", p], capture_output=True, check=True).stdout
gap = [r for r in json.load(open("data/NQ_rolls.json"))["rolls"] if (r["from"], r["to"]) == ("NQZ26", "NQH27")][0]["gap"]
for p in git(f"{A.of}:research/orderflow/real_days").decode().split():
    if not p[:2] == "20": continue
    b = pd.read_csv(io.BytesIO(gzip.decompress(git(f"{A.of}:research/orderflow/real_days/{p.strip('/')}/NQ_bars5m.csv.gz"))))
    w = pd.to_datetime(b.t, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).astype("datetime64[s]").astype("int64")
    for t, r in zip(w, b.itertuples()): flow[int(t)] = (int(r.buy), int(r.sell), r.o + gap, r.h + gap, r.l + gap, r.c + gap)
for f in ("w/c10-xray:research/design/chart-1225/c10/xray/src/strip_2026-12-22.json", None):
    s = json.loads(git(f)) if f else json.load(open("tools/web_public/nq/of_strip.json"))
    for x in s["bars"]:
        t = int(pd.Timestamp(f"{s['day']} {x['t']}").timestamp()); B = sum(c[1] for c in x["cells"]); S = sum(c[2] for c in x["cells"])
        flow[t] = (B, S, x["o"], x["h"], x["l"], x["c"])

# ---- the usual size of each clock time: median range over the 60 sessions before
five["r"] = five.high - five.low
piv = five.pivot(index="sess", columns="m", values="r").reindex(columns=range(SLOTS))
med = piv.shift(1).rolling(60, min_periods=30).median()
G = {s: g for s, g in five.groupby("sess")}
dayr = pd.Series({s: g.high.max() - g.low.min() for s, g in G.items()}); dayr = dayr.shift(1).rolling(60, min_periods=30).median()

# ---- levels, exactly the planner's
def levels(order):
    wk, out, prev, rth = {}, {}, None, {}
    key = lambda s: pd.Timestamp(date(s)).isocalendar()[:2]
    for s in order:
        g = G[s]; x = wk.setdefault(key(s), [-1e9, 1e9]); x[0] = max(x[0], g.high.max()); x[1] = min(x[1], g.low.min())
        q = g[(g.m >= 186) & (g.m < 264)]
        if len(q): rth[s] = (q.high.max(), q.low.min())
    ks = sorted(wk)
    for s in order:
        g = G[s]; L = []
        def box(a, b, n):
            q = g[(g.m >= a) & (g.m < b)]
            if len(q) >= 2: L.extend([(n + "h", q.high.max(), b), (n + "l", q.low.min(), b)])
        if prev in rth: L += [("pdh", rth[prev][0], 0), ("pdl", rth[prev][1], 0)]
        box(0, 186, "on"); box(24, 72, "as"); box(96, 132, "lo"); box(186, 192, "or")
        i = ks.index(key(s))
        if i: L += [("pwh", wk[ks[i - 1]][0], 0), ("pwl", wk[ks[i - 1]][1], 0)]
        out[s] = (L, wday(prev) if prev is not None else ""); prev = s
    return out
order = sorted(G); LV = levels(order)

# ---- kinds: reader.js over everything
def lv(s):
    t0 = s * 86400 - 6 * 3600
    return [{"id": i, "name": NAME.get(i) or f"{LV[s][1]}'s {'high' if i == 'pdh' else 'low'}", "px": float(p), "from": int(t0 + k * 300)} for i, p, k in LV[s][0]]
nn = lambda a: [None if x != x else round(float(x), 3) for x in a]
use = [s for s in order if med.loc[s].notna().any()]
tmp = tempfile.mkdtemp(); fi, fo = f"{tmp}/in.json", f"{tmp}/out.json"
json.dump({"sessions": [{"t0": int(s * 86400 - 21600), "levels": lv(s), "med": nn(med.loc[s]),
    "bars": [[int(r.w), r.open, r.high, r.low, r.close, *(flow[r.w][:2] if r.w in flow else (None, None))] for r in G[s].itertuples()]} for s in use]}, open(fi, "w"))
subprocess.run(["node", os.path.join(HERE, "classify_all.js"), fi, fo], check=True); K = json.load(open(fo))
KIND = ["Breakout", "Fake-out", "Bounce", "Big push", "Soaked up", "Tug of war", "Quiet", "Steady"]
rows = []                                                                   # sess, day part, kind, on?, set (0 = no flow, all years; 1 = with flow)
for s, k in zip(use, K):
    m, c = G[s].m.values, G[s].close.values; at = {int(x): j for j, x in enumerate(m)}
    for which, codes in enumerate(k):
        for j, z in enumerate(codes):
            q = at.get(int(m[j]) + 6)
            if z is None or q is None or z % 3 == 1: continue
            part = "day" if 186 <= m[j] < 264 else "night"
            if part == "day" and m[j] + 6 >= 264: continue                   # its 30 minutes must end by 4 PM
            rows.append((s, part, KIND[z // 3], (c[q] - c[j]) * (z % 3 - 1) > 0, which))
R = pd.DataFrame(rows, columns=["s", "part", "kind", "on", "set"])
def rate(x):
    g = x.groupby("s").on.agg(["sum", "size"]); n, k = int(g["size"].sum()), int(g["sum"].sum()); p = k / n
    D = len(g); se = np.sqrt((((g["sum"] - p * g["size"]) ** 2).sum()) * D / max(1, D - 1)) / n        # candles of one day move together: the day is the unit
    return {"n": n, "on": k, "pct": round(p * 100, 1), "lo": round((p - 1.96 * se) * 100, 1), "hi": round((p + 1.96 * se) * 100, 1), "days": D}
kinds = {}
for part in ("day", "night"):
    a = R[(R.part == part) & (R.set == 0)]; f = R[(R.part == part) & (R.set == 1)]
    kinds[part] = {k: rate(a[a.kind == k]) for k in KIND if k != "Soaked up"}
    if (f.kind == "Soaked up").any(): kinds[part]["Soaked up"] = rate(f[f.kind == "Soaked up"])
    kinds[part]["_all"], kinds[part]["_flow"] = rate(a), rate(f)

# ---- how far it went next: the 30 minutes after each candle, top to bottom, against the usual for that clock (60 sessions before)
P = {c: five.pivot(index="sess", columns="m", values=c).reindex(columns=range(SLOTS)) for c in ("high", "low")}
roll = lambda c, f: f([P[c].shift(-k, axis=1).values for k in range(1, 7)])
ahead = pd.DataFrame(roll("high", np.maximum.reduce) - roll("low", np.minimum.reduce), index=piv.index, columns=piv.columns)   # a missing candle = no answer
ratio, size = ahead / ahead.shift(1).rolling(60, min_periods=30).median(), piv / med
reach = {}; EDGE = [0, .6, 1, 1.5, 2, 3, None]
for part, (x, y) in dict(day=(186, 258), night=(0, 180)).items():
    z, t = size.loc[:, x:y - 1].values.ravel(), ratio.loc[:, x:y - 1].values.ravel(); ok = np.isfinite(z) & np.isfinite(t); z, t = z[ok], t[ok]
    reach[part] = [{"from": a, "to": b, "n": int(g.sum()), "mid": round(float(np.median(t[g])), 2), "lo": round(float(np.quantile(t[g], .1)), 2), "hi": round(float(np.quantile(t[g], .9)), 2)}
        for a, b in zip(EDGE, EDGE[1:]) for g in [(z >= a) & (z < (b or 1e9))]]

# ---- the first touch of each level, and one hour later. The same for random prices
X = {s: tuple(G[s][c].values.astype(float) for c in ("open", "high", "low", "close")) + (G[s].m.values.astype(int),) for s in use}
def first(s, side, px, k0):
    """-> (touch index, past?, speed) ; None = never touched, or no full hour after it"""
    o, h, l, c, m = X[s]; a = int(np.searchsorted(m, k0))
    if a >= len(m) or (px - o[a]) * side <= 0: return None                  # price already past it when it became known
    hit = (h[a:] >= px) if side > 0 else (l[a:] <= px); j = int(hit.argmax())
    if not hit[j]: return None
    j += a
    if j + AFTER >= len(m) or m[j + AFTER] != m[j] + AFTER: return None
    q = max(0, j - BEFORE); u = med.at[s, m[j]]
    return j, (c[j + AFTER] - px) * side > 0, max(0.0, (px - o[q]) * side / u) if u == u and u > 0 else 0.0
T, dist, seen = [], {i: [] for i in IDS}, 0
for s in use:
    done = {}
    for i, px, k0 in LV[s][0]:
        side = 1 if i[-1] == "h" else -1; a = int(np.searchsorted(X[s][4], k0))
        if a >= len(X[s][4]) or not dayr[s] > 0: continue
        dd = (px - X[s][0][a]) * side
        if dd <= 0: continue
        dist[i].append((s, k0, dd / dayr[s])); seen += 1
        r = first(s, side, px, k0)
        if r: T.append((s, i, side, px, *r))
SP = np.array([t[6] for t in T]); FAST = round(float(np.quantile(SP, 2 / 3)), 1)
cnt = {}
for i in IDS:
    ds = np.array([x[2] for x in dist[i]]); side = 1 if i[-1] == "h" else -1
    for s, k0, _ in dist[i]:
        o, m = X[s][0], X[s][4]; a = int(np.searchsorted(m, k0))
        for d in rng.choice(ds, NRAND):
            px = round((o[a] + side * d * dayr[s]) * 4) / 4; r = first(s, side, px, k0)
            if r is None: continue
            e = cnt.setdefault((IDS.index(i), int((m[r[0]] * 5 // 60 + 18) % 24), int(round(r[2], 1) >= FAST)), [0, 0]); e[0] += 1; e[1] += int(r[1])
dates = sorted({t[0] for t in T}); di = {s: k for k, s in enumerate(dates)}; rowsT, buf = [], bytearray()
for s, i, side, px, j, past, sp in T:
    c, m = X[s][3], X[s][4]; v = np.array([(c[max(0, q)] - px) * side for q in range(j - BEFORE, j + AFTER + 1)]); u = max(1, int(np.ceil(np.abs(v).max() / 127 * 100)))
    buf += np.round(v / (u / 100)).astype(np.int8).tobytes(); rowsT.append([di[s], IDS.index(i), int(m[j]), int(round(sp * 10)), int(past), u])

years = {}                                                                  # does any number hold year after year?
for y in sorted({date(s)[:4] for s in use}):
    yy = np.array([date(s)[:4] == y for s in piv.index]); z, w = size.loc[yy, 186:257].values.ravel(), ratio.loc[yy, 186:257].values.ravel(); ok = np.isfinite(z) & np.isfinite(w)
    k = R[(R.set == 0) & (R.part == "day") & (R.s.map(lambda s: date(s)[:4]) == y)]; t = [z for z in T if date(z[0])[:4] == y]
    years[y] = {"reach2": round(float(np.median(w[ok & (z >= 2)])), 2), "reachAny": round(float(np.median(w[ok])), 2), "touches": len(t), "past": round(float(np.mean([z[5] for z in t])) * 100, 1), "kinds": {q: [int((k.kind == q).sum()), round(float(k[k.kind == q].on.mean()) * 100, 1)] for q in KIND if (k.kind == q).any()}}

# ---- the four recorded days
one = load("data/NQ_1m.csv", 60); days = {}
for day in DAYS:
    s = int(pd.Timestamp(day).timestamp()) // 86400; g = G[s]; t0 = s * 86400 - 21600; base = float(np.floor(g.low.min())) - 20; q = lambda v: int(round((v - base) * 4))
    m1 = {int(r.w): int(np.sign(r.close - r.open)) for r in one[one.sess == s].itertuples()}
    days[day] = {"t0": t0, "base": base, "levels": lv(s), "med": nn(med.loc[s]), "bars": [[int(r.m), q(r.open), q(r.high), q(r.low), q(r.close), m1.get(int(r.w) + 240),
        *([flow[r.w][0], flow[r.w][1], *map(q, flow[r.w][2:])] if r.w in flow else [])] for r in g.itertuples()]}
    print(day, len(g), "candles,", sum(r.w in flow for r in g.itertuples()), "with bought and sold")
fs = sorted(t for t in flow)
doc = {"v": 1, "about": "Recorded NQ history for the candle reader. Counts of what happened, never a forecast.", "since": date(use[0]), "to": date(use[-1]), "sessions": len(use), "flowSince": date(fs[0] // 86400), "flowDays": int(R[R.set == 1].s.nunique()),
       "kinds": kinds, "years": years, "reach": reach, "touch": {"ids": IDS, "before": BEFORE, "after": AFTER, "width": BEFORE + AFTER + 1, "fast": FAST, "dates": [date(d) for d in dates], "rows": rowsT, "paths": base64.b64encode(bytes(buf)).decode(),
       "random": [[*k, *v] for k, v in sorted(cnt.items())]}, "days": days}
txt = json.dumps(doc, separators=(",", ":"))
open(os.path.join(HERE, "history.json"), "w").write(txt); open(os.path.join(HERE, "history.js"), "w").write("/* made by build_history.py: history.json for pages opened from a folder */\nwindow.CHART_HISTORY=" + txt + ";\n")
print(len(txt) // 1024, "KB", len(use), "sessions", seen, "levels", len(T), "first touches, past", round(np.mean([t[5] for t in T]) * 100, 1), "% random", round(sum(v[1] for v in cnt.values()) / sum(v[0] for v in cnt.values()) * 100, 1), "%", "fast from", FAST)
for p in kinds: print(p, {k: (v["n"], v["pct"], v["lo"], v["hi"]) for k, v in kinds[p].items()})
for p in reach: print("reach", p, [(g["from"], g["n"], g["mid"], g["lo"], g["hi"]) for g in reach[p]])
for y in years: print(y, years[y])
