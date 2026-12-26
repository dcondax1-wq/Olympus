"""step 4: every stored ATLAS and LIT trade replayed on the raw bars (1m from 2025-12-29, else 5m)"""
import gzip, io, json, collections
from step1_rules import *
m1 = Mkt("NQ", "1m")
rows = list(csv.DictReader(io.TextIOWrapper(gzip.open(os.path.join(ROOT, "research/discretion/d-risk/trades.csv.gz")), encoding="utf-8")))
an = json.load(open(os.path.join(ROOT, "research/anatomy/trades_atlas.json"))); an = {r[an["cols"].index("entry_t")]: dict(zip(an["cols"], r)) for r in an["rows"]}
out = {"rows": len(rows)}
seen = collections.Counter((r["bot"], r["entry_t"]) for r in rows); out["duplicates"] = sum(v - 1 for v in seen.values())
L = []
for r in rows:
    t0, t1, s, e, k = int(r["entry_t"]), int(r["exit_t"]), int(r["dir"]), float(r["entry"]), float(r["risk_pts"])
    B = m1 if t0 >= m1.T[0] + 86400 else m
    bs = 60 if B is m1 else 300
    i = int(np.searchsorted(B.T, t0, "right")) - 1; j = max(i, int(np.searchsorted(B.T, t1, "right")) - 1)
    pts = (float(r["usd"]) + FEE) / 2; x = e + s * pts; st = e - s * k
    lo, hi = B.L[i:j + 1], B.H[i:j + 1]
    q = {"bot": r["bot"], "day": r["day"], "t0": t0, "t1": t1, "s": s, "exit": r["exit"], "pts": pts, "risk": k, "usd": float(r["usd"]), "e": e, "yr": r["day"][:4],
         "mem": an.get(t0, {}).get("member", "?") if r["bot"] == "atlas" else "LIT"}
    q["entry_off"] = max(0.0, B.L[i] - TICK - e, e - B.H[i] - TICK)
    w = 6 if bs == 60 else 1
    a, b = max(i, j - w), min(len(B.T), j + w + 1)                                   # exits are stamped on 5-minute bars: look 6 minutes either side
    q["exit_off"] = max(0.0, B.L[a:b].min() - 2 * TICK - x, x - B.H[a:b].max() - 2 * TICK)
    adv = (e - lo.min()) if s == 1 else (hi.max() - e); fav = (hi.max() - e) if s == 1 else (e - lo.min())
    q["fav"], q["adv"] = fav, adv
    q["too_good"] = pts > fav + 2 * TICK                                              # made more than price ever gave
    hit = np.flatnonzero((lo <= st) if s == 1 else (hi >= st))
    q["stop_first"] = bool(len(hit) and r["exit"] != "STOP" and i + hit[0] < j - (6 if bs == 60 else 1))   # stop traded well before the stated exit, not inside its own bar
    q["roll"] = bool(B.S[i] != B.S[min(j, len(B.T) - 1)])
    q["label"] = ds(B.D[i]) == r["day"]
    L.append(q)
for b in ("atlas", "lit"):
    X = [q for q in L if q["bot"] == b]; X.sort(key=lambda q: q["t0"])
    o = {"n": len(X), "net_1micro": round(sum(q["usd"] for q in X)), "entry_not_on_chart": sum(q["entry_off"] > 0 for q in X), "exit_not_on_chart": sum(q["exit_off"] > 0 for q in X),
         "won_more_than_price_gave": sum(q["too_good"] for q in X), "stop_was_hit_first": sum(q["stop_first"] for q in X), "across_switch": sum(q["roll"] for q in X),
         "day_label_wrong": sum(not q["label"] for q in X), "two_at_once": sum(y["t0"] < x["t1"] for x, y in zip(X, X[1:])),
         "over_2_a_day": sum(v > 2 for v in collections.Counter(q["day"] for q in X).values())}
    out[b] = o; print(b, o)
    for key in ("too_good", "stop_first"):
        Y = [q for q in X if q[key]]
        o[key] = {"by_exit": dict(collections.Counter(q["exit"] for q in Y)), "by_year": dict(collections.Counter(q["yr"] for q in Y)), "booked_1micro": round(sum(q["usd"] for q in Y), 1),
                  "if_stopped_1micro": round(sum(-(q["risk"] + TICK) * 2 - FEE for q in Y), 1)}
        print("  ", key, o[key])
    Y = sorted([q for q in X if q["exit_off"] > 0], key=lambda q: -q["exit_off"])
    print("   exit off:", collections.Counter(q["exit"] for q in Y), [(q["day"], q["mem"], q["s"], q["exit"], round(q["pts"], 1), q["risk"], round(q["fav"], 1), round(q["adv"], 1), round(q["exit_off"], 1), round(q["entry_off"], 1)) for q in Y[:14]])
    print("   exits:", {k: (len(v), round(sum(v))) for k, v in sorted(((k, [q["usd"] for q in X if q["exit"] == k]) for k in {q["exit"] for q in X}))})
import pickle; pickle.dump(L, open(os.path.join(CACHE, "L.pkl"), "wb"))
json.dump(out, open("step4.json", "w"), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
