"""Free paper log for the two WATCH rules, frozen on 2026-12-29: only sessions after 2026-12-23 (the last day anyone here had seen) count.
Never trades. Run after the data refresh:  python -X utf8 paper.py  -> paper.json   (refuses to score if a frozen rule was edited)"""
import hashlib, inspect, json, os, sys
import core as K, ten as X
START = "2026-12-24"; F = os.path.join(K.HERE, "paper_frozen.json"); RULES = {"R7": ("Keltner break, 1-hour", X.r7), "R1": ("Fisher ACD A", X.r1)}
h = lambda fn: hashlib.sha256("".join(inspect.getsource(f) for f in (fn, X.M, X.first, X.trades, K.walk, K.usd)).encode()).hexdigest()
now = {k: h(v[1]) for k, v in RULES.items()}
if not os.path.exists(F): json.dump(dict(start=START, sha256=now, look_at_trade=250, pass_if="PF >= 1.10 at trade 250, one look", fills_check_at=60), open(F, "w"), indent=1)
fz = json.load(open(F))
if fz["sha256"] != now: sys.exit("A frozen rule changed: this is a new rule, it needs a new log from today.")
m = X.M("NQ"); out = {"data_to": m.B.days[-1], "start": START}
for k, (nm, fn) in RULES.items():
    T = [t for t in X.trades(m, fn) if m.B.days[t["k"]] >= START]; v = [K.usd(t) for t in T]; e = dd = p = 0.0
    for u in v: e += u; p = max(p, e); dd = max(dd, p - e)
    out[k] = dict(rule=nm, trades=len(T), of=250, net=round(e, 2), pf=round(K.pf(v), 2) if v else None, worst_drop=round(dd, 2), log=[[m.B.days[t["k"]], "long" if t["d"] == 1 else "short", t["e"], t["x"], t["why"], round(u, 2)] for t, u in zip(T, v)])
    print(f"{k} {nm}: {len(T)} of 250 paper trades since {START}, net ${e:+,.0f}, worst drop ${dd:,.0f}")
json.dump(out, open(os.path.join(K.HERE, "paper.json"), "w"), indent=1); print("data to", out["data_to"])
