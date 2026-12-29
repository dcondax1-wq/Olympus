"""S: bet size and stops for K8 at $55 and $500. 20,000 paths of 3 months (63 trading days, 5-day blocks), whole contracts, fee rounded up to the cent. -> sizing.json"""
import csv, json, sys, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
HON = float(sys.argv[1]) if len(sys.argv) > 1 else .63                 # honest win rate, from L (see REPORT)
R = [dict(r, price=float(r["price"]), won=r["won"] == "True") for r in csv.DictReader(open(HERE + "/k8_bets.csv")) if r["live"] == "True"]; LEG = ["gold_0530_down", "gold_1700_up", "silver_1700_up"]
def tab(a, b):
    ds = sorted({r["day"] for r in R if a <= r["day"] <= b}); P = np.full((len(ds), 3), np.nan); W = np.zeros((len(ds), 3), bool)
    for r in R:
        if a <= r["day"] <= b: P[ds.index(r["day"]), LEG.index(r["leg"])] = r["price"]; W[ds.index(r["day"]), LEG.index(r["leg"])] = r["won"]
    return P, W
ALL, NEWT = tab(FIND[0], NEW[1]), tab(*NEW); allw = float(ALL[1][~np.isnan(ALL[0])].mean()); mp = float(np.nanmean(ALL[0])); DAYS, PATHS = 63, 20000
def world(w, g):
    P, W = NEWT if w == "NEW repeats" else ALL; n = len(P); s = g.integers(0, n - 4, (PATHS, DAYS // 5 + 1)); ix = (s[:, :, None] + np.arange(5)).reshape(PATHS, -1)[:, :DAYS]; p, x = P[ix], W[ix].copy()
    if w != "NEW repeats":
        tgt = HON if w == "honest" else mp; keep = tgt / allw      # turn some wins into losses; gold and silver of one evening share the draw
        u = g.random((PATHS, DAYS, 2)); x &= np.stack([u[:, :, 0], u[:, :, 1], u[:, :, 1]], 2) < keep
    return p, x
STOP = {"today's stops": (.15, .25, .35), "no stops": None, "half as wide": (.075, .125, .175)}
def run(B0, rule, stop, w, seed=28):
    g = np.random.default_rng(seed); p, x = world(w, g); eq = np.full(PATHS, float(B0)); top = eq.copy(); off = np.zeros(PATHS, bool); fall = np.zeros(PATHS); wk = eq.copy(); nb = np.zeros(PATHS)
    for d in range(DAYS):
        if d % 5 == 0: wk = eq.copy()
        day0 = eq.copy(); pend = np.zeros(PATHS); openr = np.zeros(PATHS)
        for l in range(3):
            if l == 1: eq = eq + pend; pend = np.zeros(PATHS); openr = np.zeros(PATHS); top = np.maximum(top, eq); fall = np.maximum(fall, top - eq)
            pr = p[:, d, l]; ok = ~np.isnan(pr) & ~off & (eq > 1); q = np.where(ok, pr, .5); c = q + .07 * q * (1 - q)
            if rule == "flat 4.5%": st = np.full(PATHS, max(1.0, round(B0 * .045 * 2) / 2))
            else: st = np.maximum(0, (HON - c) / (1 - c)) * (.25 if rule[0] == "q" else .5) * eq
            n = np.floor(st / q + 1e-9); n = np.where(ok & (st > 0), np.maximum(n, np.where(st >= .5 * q, 1, 0)), 0); fe = np.ceil(7 * n * q * (1 - q) - 1e-9) / 100; risk = n * q + fe
            if stop:
                base = B0 if rule == "flat 4.5%" else top; now = eq - openr - risk
                dd = top - now > stop[2] * base + 1e-9; n = np.where((day0 - now > stop[0] * base + 1e-9) | (wk - now > stop[1] * base + 1e-9) | dd, 0, n)
                one = q + np.ceil(7 * q * (1 - q) - 1e-9) / 100; off |= ok & (openr == 0) & (top - eq + (one if rule != "flat 4.5%" else risk) > stop[2] * base + 1e-9)
            n = np.where(eq - openr - risk < 0, 0, n); fe = np.ceil(7 * n * q * (1 - q) - 1e-9) / 100; pend += np.where(x[:, d, l], n, 0) - n * q - fe; openr += n * q + fe; nb += n > 0
        eq = eq + pend; top = np.maximum(top, eq); fall = np.maximum(fall, top - eq)
    e = (eq - B0) / 3; return dict(mean_month=round(float(e.mean()), 2), middle_month=round(float(np.median(e)), 2), bad_month_1in20=round(float(np.percentile(e, 5)), 2), down_after_3m=round(float((eq < B0).mean()), 3), switched_off=round(float(off.mean()), 3), worst_fall_1in20=round(float(np.percentile(fall, 95)), 2), bets_a_day=round(float(nb.mean() / DAYS), 2))
out = dict(honest_win_rate=HON, all_days_win_rate=round(allw, 4), mean_price=round(mp, 4), paths=PATHS)
for B0 in (55, 500):
    for rule in ("flat 4.5%", "quarter Kelly", "half Kelly"):
        for sn, sv in STOP.items(): out[f"${B0} | {rule} | {sn}"] = {w: run(B0, rule, sv, w) for w in ("NEW repeats", "honest", "no edge")}
json.dump(out, open(HERE + "/sizing.json", "w"), indent=1)
for k, v in out.items(): print(k, v if not isinstance(v, dict) else ""); [print("    ", a, b) for a, b in v.items()] if isinstance(v, dict) else None
