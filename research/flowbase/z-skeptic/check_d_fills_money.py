"""d-fills: the $ a month with other fair choices, from the lane's own measured tables.  python -X utf8 check_d_fills_money.py <folder of d-fills>
The tests charge 1 tick on both fills. A target limit pays 0, so the test is too hard there; LIT stops sit past swings, where slips were bigger."""
import json, sys, os, numpy as np
H = sys.argv[1]; A = os.path.abspath(os.path.join(H, "..", "..", "anatomy")); r = json.load(open(H+"/results.json"))["mnq"]; X = [1, 2, 5, 10, 20, 40]
B = [('Asia 18:00-02:00',18,26),('London 02:00-08:00',26,32),('08:00-09:30',32,33.5),('09:30-10:00',33.5,34),('10:00-12:00',34,36),('12:00-16:00',36,40),('16:00-17:00',40,41)]
def band(m): h = m/60; h += 24*(h < 18); return next((n for n, a, b in B if a <= h < b), B[0][0])
ip = lambda n, f: float(np.interp(n, X, [f(str(i)) for i in X]))
for bot in ("lit", "atlas"):
    t = json.load(open(f"{A}/trades_{bot}.json")); C = t["cols"].index; rows = [q for q in t["rows"] if q[C("day")] >= "2026"]
    out = {}; usd = 0
    for lt in ("5ms", "0ms"):
        S = r["stops"][lt]
        for kind in ("band", "swing per order", "swing per trigger"):
            s = 0
            for q in rows:
                n = min(20 if bot == "atlas" else 40, max(1, q[C("qty")] if bot == "lit" else int(250/(2*q[C("risk_pts")])))); b, be = band(q[C("mod")]), band((q[C("mod")]+q[C("mins")]) % 1440); e = q[C("exit")]
                s += n*.5*(ip(n, lambda i: r["market_vs_mid_ticks"][b][i])-1)
                if e == "TARGET": s -= n*.5
                elif e in ("STOP", "BE"):
                    f = (lambda i: S["by band"][be][i]["mean"]) if kind == "band" or e == "BE" else (lambda i: S["headline swing stop"][i]["per_order" if "order" in kind else "per_trigger"]["mean"])
                    s += n*.5*(ip(n, f)-1)
                else: s += n*.5*(ip(n, lambda i: r["market_vs_mid_ticks"][be][i])-1)
            out[f"{lt} {kind}"] = round(s/9.5)
    print(bot, len(rows), "trades; extra $ a month:", out)
    print("  cols", t["cols"]) if bot == "lit" else None
