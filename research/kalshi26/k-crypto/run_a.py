#!/usr/bin/env python3
"""A: the last minute. Rules as in PREREG.md. -> results_a.json, bets rows in data/bets_a_raw.json.gz"""
import json, os, sys, random, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
NY = ZoneInfo("America/New_York"); day = lambda t: dt.datetime.fromtimestamp(t, NY).strftime("%m-%d")
SPL = dt.datetime(2026, 12, 8, tzinfo=dt.timezone.utc).timestamp()
M = []
import glob
for l in [l for f in sorted(glob.glob(os.path.join(DAT, "last_*.jsonl"))) for l in open(f)]:
    m = json.loads(l)
    if None in m["cb"] or None in m["prev"]: continue
    # cb = price at c-62..c ; the 60 samples of the settlement: c-59..c (index 3..62)
    m["gap"] = m["k"] / np.mean(m["prev"][3:]) - 1; m["err"] = m["ev"] / (np.mean(m["cb"][3:]) * (1 + m["gap"])) - 1; M.append(m)
M.sort(key=lambda m: m["c"]); dis = [m for m in M if m["c"] < SPL]
ERR = {s: float(np.sqrt(np.mean([m["err"] ** 2 for m in dis if m["sym"] == s]))) for s in ("BTC", "ETH")}
print("markets", len(M), "discovery", len(dis), "stand-in error (rms, bp)", {k: round(v * 1e4, 2) for k, v in ERR.items()})
def fair(m, s, k=None):
    cb = np.array(m["cb"]) * (1 + m["gap"]); now = 62 - s; known = cb[3:now + 1]; n = 60 - len(known)
    mean = (known.sum() + n * cb[now]) / 60; sd = m["sg"] / math.sqrt(60) * math.sqrt(n ** 3 / 3) / 60
    return Phi((math.log(mean / (k or m["k"]))) / math.sqrt(sd ** 2 + ERR[m["sym"]] ** 2))
def go(m, s, d, mg, f=None, flip=False):
    f = fair(m, s) if f is None else f; best = None; t = -s + d
    if m["from"] > t or m["to"] < t + 1: return None
    for side, fs in ((1, f), (0, 1 - f)):
        pr = next((x for x in m["P"] if x[0] >= t and x[1] == side), None)
        if not pr or pr[0] > t + 5: continue
        p = pr[2] if side else round(1 - pr[2], 4)
        if not .005 <= p <= .995: continue
        e = fs - p - fee(p)
        if e >= mg and (best is None or e > best[0]): best = (e, side, p, pr, fs)
    if not best: return None
    e, side, p, pr, fs = best; size = sum(x[3] for x in m["P"] if t <= x[0] <= t + 5 and x[1] == side and (x[2] if side else 1 - x[2]) <= p + 1e-9)
    if flip:
        side = 1 - side; pr = next((x for x in m["P"] if x[0] >= t and x[1] == side), None)
        if not pr or pr[0] > t + 5: return None
        p = pr[2] if side else round(1 - pr[2], 4)
    win = int((m["res"] == "yes") == bool(side))
    return dict(t=m["t"], side="yes" if side else "no", p=p, fee=fee(p), win=win, ct=m["c"], day=day(m["c"]), at=round(m["c"] + pr[0], 3), dec=m["c"] - s, fair=round(fs, 4), size=round(size, 2))
R, RAW = [], {}
for s in (45, 30, 20, 12):
    for d in (1, 3):
        for mg in (.02, .05):
            b = [x for x in (go(m, s, d, mg) for m in M) if x]; n = "A s%d d%d m%d" % (s, d, mg * 100); RAW[n] = b; r = row(b, SPL, n)
            r["med_size"] = float(np.median([x["size"] for x in b])) if b else 0; r["seen"] = sum(m["from"] <= -s + d and m["to"] >= -s + d + 1 for m in M); R.append(r)
rng = random.Random(1)
for s in (30, 12):
    fs = [fair(m, s) for m in M]; zz = fs[:]; rng.shuffle(zz)
    R.append(row([x for x in (go(m, s, 1, .05, f=z) for m, z in zip(M, zz)) if x], SPL, "placebo shuffled fair s%d" % s))
    R.append(row([x for x in (go(m, s, 1, .05, flip=True) for m in M) if x], SPL, "other side s%d" % s))
def fav(m, s):                       # H, added about 18:14: no model at all, just buy the side the crowd likes, first print after 1 s, 60 to 97c
    t = -s + 1
    if m["from"] > t or m["to"] < t + 1: return None
    c = [(p, side, x) for side in (1, 0) for x in [next((x for x in m["P"] if t <= x[0] <= t + 5 and x[1] == side), None)] if x for p in [x[2] if side else round(1 - x[2], 4)] if .6 <= p <= .97]
    if not c: return None
    p, side, x = max(c); return dict(t=m["t"], side="yes" if side else "no", p=p, fee=fee(p), win=int((m["res"] == "yes") == bool(side)), ct=m["c"], day=day(m["c"]), at=round(m["c"] + x[0], 3), dec=m["c"] - s, size=x[3])
for s in (45, 30, 20, 12): RAW["H s%d" % s] = b = [x for x in (fav(m, s) for m in M) if x]; R.append(row(b, SPL, "H favourite 60-97c s%d" % s))
cal = []
for s in (45, 30, 20, 12):
    z = []
    for m in M:
        pr = [x for x in m["P"] if -s - 4 <= x[0] <= -s]
        if pr: y = m["res"] == "yes"; z.append(((fair(m, s) - y) ** 2, (pr[-1][2] - y) ** 2))
    if z: a = np.mean(z, 0); cal.append([s, len(z), round(float(a[0]), 4), round(float(a[1]), 4)]); print("squared error at", s, "s: model %.4f  last Kalshi print %.4f  n %d" % (a[0], a[1], len(z)))
json.dump(dict(markets=len(M), err_bp={k: v * 1e4 for k, v in ERR.items()}, rows=R, sq_err=cal), open(os.path.join(HERE, "results_a.json"), "w"), indent=1)
json.dump(RAW, gzip.open(os.path.join(DAT, "bets_a_raw.json.gz"), "wt"))
