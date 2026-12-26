"""Independent rebuild of the gold / silver clock from Kalshi's public trades (not the engine's tape). Frozen legs only; plus the same bet 15 minutes
earlier and later as a placebo. Entry = volume-weighted price of what buyers of our side really paid from +15 s to +60 s, first 5 contracts, at most 70c."""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
import numpy as np
sys.path.insert(0, os.path.dirname(__file__)); import kx
ET, LON = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
LEGS = [("KXGOLD15M", LON, 10, 15, "no"), ("KXGOLD15M", ET, 16, 45, "yes"), ("KXSILVER15M", ET, 16, 45, "yes")]
SKIP = {"2026-11-26", "2026-12-25"}
def run(shift, first=15, a=dt.date(2026, 11, 19), b=dt.date(2026, 12, 24)):
    return score(windows(shift, a, b), first)
def windows(shift, a, b):
    rows, d = [], a
    while d <= b:
        if d.weekday() < 5 and str(d) not in SKIP:
            for s, z, h, m, side in LEGS:
                o = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=z) + dt.timedelta(minutes=shift); t0 = o.timestamp()
                c = (o + dt.timedelta(minutes=15)).astimezone(ET); tk = f"{s}-{c.strftime('%y%b%d%H%M').upper()}-{c.strftime('%M')}"
                rows.append((str(d), s, side, tk, t0))
        d += dt.timedelta(1)
    return rows
def score(W, first):
    res = {}
    for i in range(0, len(W), 50):
        r = kx.get("markets", tickers=",".join(sorted(w[3] for w in W[i:i + 50])), limit=200) or {}
        res.update({m["ticker"]: m.get("result") for m in r.get("markets", [])})
    rows = []
    for d, s, side, tk, t0 in W:
        if res.get(tk) not in ("yes", "no"): rows.append((d, s, side, None)); continue
        T = [x for x in kx.trades(tk, t0 + 15, t0 + 60) if dt.datetime.fromisoformat(x["created_time"].replace("Z", "+00:00")).timestamp() >= t0 + first]
        k = side + "_price_dollars"; got = cost = room = 0
        for x in T:
            if (x.get("taker_side") or x.get("taker_outcome_side")) != side or float(x[k]) > .70: continue
            q = float(x["count_fp"]); room += q; use = min(5 - got, q)
            if use > 0: got += use; cost += use * float(x[k])
        if got < 5: rows.append((d, s, side, None)); continue
        rows.append((d, s, side, res[tk] == side, cost / 5, room))
    return rows
def stat(R):
    R = [r for r in R if r[3] is not None]; pn = [r[3] - r[4] - kx.fee(r[4], 5) / 5 for r in R]
    e = kx.boot(pn, [r[4] for r in R], [r[0] for r in R]); s = w = 0
    for r in R: s = 0 if r[3] else s + 1; w = max(w, s)
    return dict(n=len(R), days=len({r[0] for r in R}), won=round(np.mean([r[3] for r in R]), 3), price=round(np.mean([r[4] for r in R]), 3), cents=round(100 * np.mean(pn), 1),
                roi=[round(x, 3) for x in e], worst_streak=w, median_room=float(np.median([r[5] for r in R])))
if __name__ == "__main__":
    out = {}
    for name, sh, f in (("frozen", 0, 15), ("frozen, 30 s late", 0, 30), ("15 min earlier", -15, 15), ("15 min later", 15, 15)):
        R = run(sh, f); out[name] = stat(R); out[name]["missed"] = sum(r[3] is None for r in R); print(name, out[name], flush=True)
        if not sh and f == 15:
            for l in {(r[1], r[2]) for r in R}: out[" ".join(l)] = stat([r for r in R if (r[1], r[2]) == l]); print(l, out[" ".join(l)])
            out["newest 14 days"] = stat([r for r in R if r[0] >= "2026-12-07"]); print("new", out["newest 14 days"])
            out["rows"] = R
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "clock.json"), "w"), indent=0)
