#!/usr/bin/env python3
"""C (15-minute markets by hour of day) and D (hourly ladders) on the data already in the repo. -> results_cd.json"""
import json, os, sys, datetime as dt
from zoneinfo import ZoneInfo
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model import *
NY = ZoneInfo("America/New_York"); day = lambda t: dt.datetime.fromtimestamp(t, NY).strftime("%m-%d"); hr = lambda t: dt.datetime.fromtimestamp(t, NY).hour
SPL = dt.datetime(2026, 10, 29, tzinfo=dt.timezone.utc).timestamp(); R = []; SP = {}; GAP = {}; ROWS = {}
for sym in ("BTC", "ETH"):
    s = SP[sym] = Spot(sym); ROWS[sym] = gz(REPO + "/research/kalshi_edge_K4/data/crypto_%s.json.gz" % sym); g = GAP[sym] = {}
    for r in ROWS[sym]:
        i = s.i(r["close"])
        if 0 < i < s.n and r["ev"]: g[int(r["close"])] = r["ev"] / s.o4[i] - 1      # settlement average against Coinbase in the same minute
def fairp(sym, t, k, close):
    s = SP[sym]; g = GAP[sym].get(int(t // 900 * 900))
    if s.i(t - 15 * 86400) < 1 or g is None: return None
    v = s.var15(t, close - t)
    return v and p_above(s.px(t) * (1 + g), k, v, close - t, extra=(5e-5) ** 2)
def quotes(r): return {int(round((r["close"] - c[0]) / 60)): (c[1], c[2]) for c in r["c"] or [] if c[1] is not None and c[2] is not None and 0 < c[2] < 1 and 0 < c[1] < c[2]}
def bet(r, side, q, win): p = q[1] if side == "yes" else 1 - q[0]; return dict(t=r["t"], side=side, p=round(p, 4), fee=fee(p), win=int(win == (side == "yes")), ct=r["close"], day=day(r["close"]))
B = {}
for sym in SP:
    for r in ROWS[sym]:
        q = quotes(r); yes = r["res"] == "yes"; r["close"] = int(r["close"])
        for m in (10, 5):
            if m not in q: continue
            f = fairp(sym, r["close"] - m * 60, r["k"], r["close"])
            if f is None: continue
            b, a = q[m]
            for mg in (.03, .06):
                for side, e in (("yes", f - a - fee(a)), ("no", b - f - fee(1 - b))):
                    if e > mg:
                        B.setdefault(("C1", m, mg), []).append(bet(r, side, q[m], yes))
                        if m - 1 in q: B.setdefault(("C1late", m, mg), []).append(bet(r, side, q[m - 1], yes))
        if 8 in q:
            b, a = q[8]; bl = ("0-8", "8-12", "12-16", "16-24")[(hr(r["close"]) >= 8) + (hr(r["close"]) >= 12) + (hr(r["close"]) >= 16)]; fav = "yes" if a + b >= 1 else "no"
            B.setdefault(("C2 fav", bl), []).append(bet(r, fav, q[8], yes)); B.setdefault(("C2 dog", bl), []).append(bet(r, "no" if fav == "yes" else "yes", q[8], yes))
for k in sorted(B, key=str): R.append(row(B[k], SPL, " ".join(map(str, k))))
# how good is the chance itself, against the price (Brier, 10 minutes left)
br = []
for sym in SP:
    for r in ROWS[sym]:
        q = quotes(r).get(10); f = q and fairp(sym, r["close"] - 600, r["k"], r["close"])
        if f: y = r["res"] == "yes"; br.append(((f - y) ** 2, ((q[0] + q[1]) / 2 - y) ** 2, .25))
print("Brier model, price, coin flip", np.mean(br, 0).round(4), len(br)); cal = np.mean(br, 0).round(5).tolist()
# E, added after C and D were seen (4 more variants, counted): 2 and 1 minutes left, just before the 60-second average starts
E = {}
for sym in SP:
    for r in ROWS[sym]:
        q = quotes(r)
        for m in (2, 1):
            f = m in q and fairp(sym, r["close"] - m * 60, r["k"], r["close"])
            if not f: continue
            b, a = q[m]
            for mg in (.02, .05):
                for side, e in (("yes", f - a - fee(a)), ("no", b - f - fee(1 - b))):
                    if e > mg:
                        x = bet(r, side, q[m], r["res"] == "yes"); E.setdefault(("E", m, mg), []).append(x); E.setdefault(("E only " + sym, m, mg), []).append(x)
                        if m == 2 and 1 in q: E.setdefault(("Elate", m, mg), []).append(bet(r, side, q[1], r["res"] == "yes"))
# H at 60 s, added about 18:10 (1 more, total 68): buy the crowd's favourite at 60 to 97c with one minute left, the last quote before the average starts
for sym in SP:
    for r in ROWS[sym]:
        q = quotes(r).get(1)
        for side, p in (("yes", q[1]), ("no", 1 - q[0])) if q else ():
            if .6 <= p <= .97:
                E.setdefault(("H favourite 60-97c", 60), []).append(bet(r, side, q, r["res"] == "yes")); E.setdefault(("H band %s" % ("60-80" if p < .8 else "80-90" if p < .9 else "90-97"), 60), []).append(bet(r, side, q, r["res"] == "yes"))
for k in sorted(E, key=str): R.append(row(E[k], SPL, " ".join(map(str, k))))
D = {}; ev = []
for sym in SP:
    for r in gz(REPO + "/research/kalshi_edge_B/data/KX%sD.json.gz" % sym):
        q = quotes(r); r["close"] = int(r["close"]); ev.append(r["close"])
        for m in (25, 10):
            if m not in q or q[m][1] - q[m][0] > .051: continue
            f = fairp(sym, r["close"] - m * 60, r["k"], r["close"])
            if f is None: continue
            b, a = q[m]
            for mg in (.03, .06):
                for side, e in (("yes", f - a - fee(a)), ("no", b - f - fee(1 - b))):
                    if e > mg and m - 1 in q:
                        D.setdefault(("D", m, mg), []).append(bet(r, side, q[m], r["res"] == "yes")); D.setdefault(("Dlate", m, mg), []).append(bet(r, side, q[m - 1], r["res"] == "yes"))
sd = min(ev) + .6 * (max(ev) - min(ev))
for k in sorted(D, key=str): R.append(row(D[k], sd, " ".join(map(str, k))))
json.dump(dict(rows=R, brier_model_price_flip=cal, n=len(br)), open(os.path.join(HERE, "results_cd.json"), "w"), indent=1)
json.dump({" ".join(map(str, k)): v for k, v in list(B.items()) + list(D.items()) + list(E.items())}, gzip.open(os.path.join(DAT, "bets_cd_raw.json.gz"), "wt"))
