"""Attack 2: is the gold / silver clock better than the best of ALL clocks? Every quarter hour x gold / silver x up / down, from Kalshi's own results.
Luck = every window's direction is a fair coin, but gold and silver keep moving together (one coin for both), 4,000 made-up histories, best cell of each kept.
Then the honest test: what did the clocks that looked best up to a date do AFTER that date?"""
import collections, datetime as dt, json, os
from zoneinfo import ZoneInfo
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get("KRED_OUT", "/tmp/kred"); ET, LD = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
LEGS = {("gold", "05:15"): "no", ("gold", "16:45"): "yes", ("silver", "16:45"): "yes", ("silver", "05:15"): "no", ("silver", "16:00"): "no", ("gold", "16:00"): "no"}
LIVE = [("gold", "05:15"), ("gold", "16:45"), ("silver", "16:45")]
ROWS = []
for m, s in (("gold", "KXGOLD15M"), ("silver", "KXSILVER15M")):
    for t, o, c, fs, ev, res, vol in json.load(open(f"{SRC}/{s}.json")):
        if res not in ("yes", "no"): continue
        x = dt.datetime.fromisoformat(o.replace("Z", "+00:00")); e = x.astimezone(ET)
        if e.weekday() > 4: continue
        h = e.strftime("%H:%M")
        if x.astimezone(LD).strftime("%H:%M") == "10:15": h = "05:15"          # the morning leg follows London; the odd week is moved there
        elif h == "05:15": h = "05:15 ET, odd week"
        try: mv = 1e4 * (float(ev) / float(fs) - 1)
        except (TypeError, ValueError, ZeroDivisionError): mv = np.nan
        ROWS.append((m, h, str(e.date()), res == "yes", mv, t))


def cells(a, b, least):
    C = collections.defaultdict(list)
    for m, h, d, up, mv, t in ROWS:
        if a <= d <= b: C[(m, h)].append((d, up, mv))
    return {k: v for k, v in C.items() if len(v) >= least}


def luck(C, B=4000, seed=3):
    """max over all cells and both sides of |z|, and of the average win rate of the best 3 cells, when nothing is real"""
    H = sorted({h for _, h in C}); rng = np.random.default_rng(seed); top1, top3, over = [], [], []
    P = []
    for h in H:
        G, S = ({d: u for d, u, _ in C.get((m, h), [])} for m in ("gold", "silver")); D = sorted(set(G) | set(S))
        P.append([(np.array([d in X for d in D]), np.array([X.get(d, False) for d in D])) for X in (G, S)] + [len(D)])
    for lo in range(0, B, 500):
        W = []
        for (g, gu), (s, su), n in P:
            f = rng.integers(0, 2, (500, n)).astype(bool)
            for has, up in ((g, gu), (s, su)):
                k = has.sum()
                if k: W.append((((f ^ up) & has).sum(1), k))
        z = np.stack([np.abs(2 * w - k) / np.sqrt(k) for w, k in W], 1); r = np.stack([np.maximum(w, k - w) / k for w, k in W], 1)
        top1 += list(z.max(1)); srt = np.sort(z, 1); top3 += list(srt[:, -3:].mean(1)); over += list(np.sort(r, 1)[:, -3:].mean(1))
    return np.array(top1), np.array(top3), np.array(over)


def zof(v, side=None):
    k, n = sum(u for _, u, _ in v), len(v); z = (2 * k - n) / n ** .5
    return z if side is None else z if side == "yes" else -z


out = {"windows": len(ROWS), "first": min(r[2] for r in ROWS), "last": max(r[2] for r in ROWS)}
SPL = {"pick half Aug 3-Oct 2": ("2026-08-03", "2026-10-02", 30), "find Aug 3-Nov 18": ("2026-08-03", "2026-11-18", 40), "after Nov 19-Dec 24": ("2026-11-19", "2026-12-24", 15), "newest Dec 7-24": ("2026-12-07", "2026-12-24", 9)}
for name, (a, b, least) in SPL.items():
    C = cells(a, b, least); t1, t3, w3 = luck(C); Z = {k: zof(v) for k, v in C.items()}; order = sorted(Z, key=lambda k: -abs(Z[k]))
    o = {"cells": len(C), "clocks counted (both sides)": 2 * len(C), "luck: best z, middle / 95% / 99%": [round(float(x), 2) for x in np.percentile(t1, [50, 95, 99])],
         "luck: best 3 win rate, middle / 99%": [round(float(x), 3) for x in np.percentile(w3, [50, 99])], "legs": {}}
    for k, side in LEGS.items():
        if k in C:
            z = zof(C[k], side); o["legs"][" ".join(k) + (" DOWN" if side == "no" else " UP")] = dict(n=len(C[k]), won=round(float(np.mean([u == (side == "yes") for _, u, _ in C[k]])), 3), z=round(z, 2),
                rank=1 + sum(abs(x) > abs(z) + 1e-9 for x in Z.values()), chance_best_of_all_is_luck=round(float((t1 >= z).mean()), 4), mean_move_bp=round(float(np.nanmean([x for *_, x in C[k]])), 2))
    lz = float(np.mean([zof(C[k], LEGS[k]) for k in LIVE if k in C])); o["live 3 mean z"] = round(lz, 2); o["live 3 vs best 3 of all"] = round(float((t3 >= lz).mean()), 4)
    o["top 12"] = [[*k, "UP" if Z[k] > 0 else "DOWN", len(C[k]), round(max(np.mean([u for _, u, _ in C[k]]), 1 - np.mean([u for _, u, _ in C[k]])), 3), round(abs(Z[k]), 2)] for k in order[:12]]
    out[name] = o
# what looked best before, how did it go after? (all clocks, picked by the first period only)
for nm, pick, chk in (("pick Aug 3-Oct 2, then Oct 5-Dec 24", ("2026-08-03", "2026-10-02", 30), ("2026-10-05", "2026-12-24", 20)), ("pick Aug 3-Nov 18, then Nov 19-Dec 24", ("2026-08-03", "2026-11-18", 40), ("2026-11-19", "2026-12-24", 15))):
    A, Bc = cells(*pick), cells(*chk); Z = {k: zof(v) for k, v in A.items() if k in Bc}; order = sorted(Z, key=lambda k: -abs(Z[k])); o = {}
    f = lambda ks: (lambda x: {"clocks": len(ks), "bets": len(x), "won after": round(float(np.mean(x)), 3) if x else None})([u == (Z[k] > 0) for k in ks for _, u, _ in Bc[k]])
    rest = [k for k in order if k not in LEGS]
    o["the friend's 6 legs"] = f([k for k in order if k in LEGS]); o["the 3 live legs"] = f([k for k in order if k in LIVE])
    for n in (3, 6, 12, 25): o[f"best {n} of the other clocks"] = f(rest[:n])
    o["all other clocks, their better side"] = f(rest); o["best 6 others, one by one"] = [[*k, "UP" if Z[k] > 0 else "DOWN", round(abs(Z[k]), 2), f([k])["won after"]] for k in rest[:6]]
    out[nm] = o
json.dump(out, open(f"{HERE}/clock_luck.json", "w"), indent=1)
if __name__ == "__main__": print(json.dumps(out, indent=0).replace("\n", " ").replace("}, ", "},\n"))
