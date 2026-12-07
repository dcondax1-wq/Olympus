"""Idea 4 (2026-12-07): the 15-minute drive. Paper / research only.
Not in TESTED_AND_REJECTED: ORB 5/15/30 there are range-BREAK stop entries; '10:05/10:10 entry', 'first-hour drive at 10:30'
and 'confirm bars' were tested; an EARLIER market entry on a shorter drive was not.
Rule: at 09:45 ET, M = close(09:40 bar) - open(09:30). If |M| >= thr x daily ATR(14), market with M at 09:45; stop k x ATR;
flat 15:55. No other filter. Costs 1.45 pts RT per micro, 1 MNQ.
PRE-REGISTERED (fixed before any number was printed): 6 variants thr {0.10, 0.15, 0.20} x k {0.4, 0.6}; pick the best
2026 Jan-Jun net $ with >= 1.5 trades/wk; check untouched on 2026 Jul-Dec 3 and 2021-25; pass = PF >= 1.1 and net > 0 in
BOTH checks AND random-direction placebo (same days, 300 draws) p < 0.05 on the check periods; also report how many of
its days Drive-T trades anyway (if it is the same trade earlier, it adds nothing).
"""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import drivelib as d  # noqa: E402

GRID = [dict(win=3, thr=t, k=k) for t in (0.10, 0.15, 0.20) for k in (0.4, 0.6)]


def main():
    best = None
    for r in GRID:
        s = d.stats(d.drive(r, day_from="2026-01-01", day_to="2026-06-30"), "H1-26")
        print("H1", r, d.fmt(s))
        if s["tpw"] >= 1.5 and (best is None or s["net"] > best[1]["net"]): best = (r, s)
    r = best[0]; tr = d.drive(r)
    print("PICK", r)
    for p in ("H1-26", "H2-26", "2021-25", "all"): print(p, d.fmt(d.stats(tr, p)))
    dt = {t["day"]: t["side"] for t in d.drive(dict(thr=0.15, k=0.6))}
    same = sum(1 for t in tr if dt.get(t["day"]) == t["side"]); opp = sum(1 for t in tr if t["day"] in dt and dt[t["day"]] != t["side"])
    own = [t for t in tr if t["day"] not in dt]
    print(f"days Drive-T also trades: same side {same}, opposite {opp}, of {len(tr)}; on its own days only:")
    for p in ("H1-26", "H2-26", "2021-25"): print("  own", p, d.fmt(d.stats(own, p)))
    real = {p: d.stats(tr, p)["net"] for p in ("H2-26", "2021-25")}
    cnt = {p: 0 for p in real}
    for sd in range(300):
        rng = random.Random(7 + sd); fl = {}
        def sf(lab, s): return fl.setdefault(lab, rng.choice((-1, 1)))
        pt = d.drive(r, side_fn=sf)
        for p in real: cnt[p] += d.stats(pt, p)["net"] >= real[p]
    print("placebo p", {p: round((1 + c) / 301, 3) for p, c in cnt.items()})


if __name__ == "__main__":
    main()
