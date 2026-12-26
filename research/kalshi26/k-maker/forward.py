"""k-maker, part D: tonight's paper queue. Bids at the best price behind the size REALLY shown, filled only by the public tape that followed. Offline (files from live.py).
Also C2: the reward orders chosen from the first books, held against the books and trades that came later.
    python forward.py            -> results.json["D"], ["C2"]"""
import bisect, glob, json, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../../.."), "/home/user/kshare"]
import fetch, rewards, sim  # noqa: E402
from kalshilab.models import maker as mk  # noqa: E402
LIVE, ts = fetch.OUT + "/live", fetch.ts
J = lambda n: json.load(open(f"{LIVE}/{n}.json"))        # noqa: E731


def timed(T): return sorted(((ts(x["created_time"]), x) for x in T), key=lambda x: x[0])


def best(x):
    x = [(float(p), float(s)) for p, s in x if float(s) >= 1]
    return max(x) if x else None


def part_d(every=4, size=10):
    B = [json.load(open(f)) for f in sorted(glob.glob(LIVE + "/fw_*.json")) if os.path.getmtime(f) < os.path.getmtime(LIVE + "/mk1.json")]; tape, S, M = J("tape"), fetch.series(), J("mk1"); out = []
    for tk in B[0]:
        if tk not in tape or tk not in M: continue
        snaps = [b[tk] for b in B if tk in b]; at = [x[1] for x in snaps]; tr = timed(tape[tk]) if tape[tk] else []; close = ts(M[tk]["close_time"])
        s = S.get(tk.split("-")[0], ("?", "", 1)); g = sim.GROUP.get(s[0], "politics+rest")
        mids = [((best(x[2])[0] + 1 - best(x[3])[0]) / 2 if best(x[2]) and best(x[3]) else None) for x in snaps]
        for i in range(0, len(snaps) - 1, every):
            for side, k in (("yes", 2), ("no", 3)):
                b, o = best(snaps[i][k]), best(snaps[i][5 - k])
                if not b or not o or b[0] + o[0] >= 1 or at[i] >= close: continue
                p, q = b; t0, t1 = at[i], min(close, at[i] + 3600, at[-1])
                shown = [(x[0], best(x[k])[1]) for x in snaps[i + 1:] if x[1] <= t1 and best(x[k]) and abs(best(x[k])[0] - p) < 1e-9]      # only while my price is the best price
                T = [x for x in tr if t0 < x[0] <= t1]
                a, c = mk.fill(T, side, p, size, q, shown), mk.fill(T, side, p, size, q)
                r = dict(ticker=tk, side=side, t=t0, price=p, queue=q, group=g, band=sim.band(p), minutes=(t1 - t0) / 60, real=bool(a["fills"]), nocancel=bool(c["fills"]), touched=c["traded"] > 0, left=a["ahead"], day="tonight")
                if a["fills"]:
                    f = a["fills"][0][0]; r["wait"] = (f - t0) / 60; r["filled"] = f
                    for m in (1, 5, 30):
                        j = bisect.bisect_left(at, f + 60 * m)
                        if j < len(at) and mids[j] is not None: r[f"m{m}"] = (mids[j] if side == "yes" else 1 - mids[j]) - p
                        elif f + 60 * m >= close and M[tk].get("result") in ("yes", "no"): r[f"m{m}"] = float(M[tk]["result"] == side) - p
                out.append(r)
    n = len(out); R = {"snapshots": len(B), "markets": len({r["ticker"] for r in out}), "orders": n, "minutes_watched": round(st.mean(r["minutes"] for r in out), 1), "median_queue": st.median(r["queue"] for r in out),
                       "fill_odds": round(sum(r["real"] for r in out) / n, 3), "fill_odds_if_nobody_cancels": round(sum(r["nocancel"] for r in out) / n, 3)}
    fl = [r for r in out if r["real"]]; R["wait_min"] = round(st.median(r["wait"] for r in fl), 1) if fl else None
    for m in ("m1", "m5", "m30"):
        x = [r for r in fl if m in r]; R[m] = {"n": len(x), "markets": len({r["ticker"] for r in x}), "cents": round(100 * st.mean(r[m] for r in x), 2) if x else None}
    R["spread_cents"] = round(100 * st.median([1 - best(b[2])[0] - best(b[3])[0] for b in B[0].values() if best(b[2]) and best(b[3])]), 2)
    R["by_group"] = {g: {"orders": len(x), "fill_odds": round(sum(r["real"] for r in x) / len(x), 3), "median_queue": st.median(r["queue"] for r in x)} for g in sorted({r["group"] for r in out}) if (x := [r for r in out if r["group"] == g])}
    return R, out


def part_c2():
    """the reward orders frozen at the first books: share later tonight, fills in the 3 days before and tonight"""
    ch, P, R, first = J("chosen"), J("programs"), {}, J("rw_0"); later = sorted(glob.glob(LIVE + "/rw_[1-9]*.json"), key=os.path.getmtime)
    hist, since = (J(n) if os.path.exists(f"{LIVE}/{n}.json") else {} for n in ("rtape", "rlate")); t00 = min(b[0] for b in first.values())
    for name, G in ch.items():
        q = []
        for f in later:
            B = json.load(open(f)); now = min(b[0] for b in B.values()); pot = rewards.pots(P, now); k0 = [k for k in G if k in B and k in pot]
            q.append({"minutes_later": round((now - t00) / 60), "markets": len(k0), "usd_day": round(sum(rewards.rate(B[k], pot[k], G[k][2]) for k in k0), 2), "same_at_first": round(sum(G[k][1] for k in k0), 2)})
        d = {1: [0, 0.0], 2: [0, 0.0], 3: [0, 0.0]}; tn = [0, 0.0]; cost = orders = seen = 0; loss_mark = 0.0
        for k, o in G.items():
            for side, c in (("yes", 2), ("no", 3)):
                for p, n in o[2][side]:
                    orders += 1; ahead = sum(float(s) for pp, s in first[k][c] if float(pp) >= p - 1e-9)
                    if k in hist:                             # a very busy market's tape (1,000 trades) can end before 3 days: that part is then simply empty
                        seen += 1; cost += p * n; tr = timed(hist[k])
                        for j in d:                       # a fresh order at the start of each of the 3 days, at the back of today's queue
                            a = t00 - j * 86400; r = mk.fill([x for x in tr if a < x[0] <= a + 86400], side, p, n, ahead); got = sum(x[1] for x in r["fills"])
                            d[j][0] += got > 0; d[j][1] += got * p
                    if k in since:
                        r = mk.fill([x for x in timed(since[k]) if x[0] > first[k][1]], side, p, n, ahead); got = sum(x[1] for x in r["fills"]); tn[0] += got > 0; tn[1] += got * p
                        b = best(json.load(open(later[-1]))[k][c]) if got and later and k in json.load(open(later[-1])) else None; loss_mark += got * ((b[0] if b else 0) - p) if got else 0
        pot0 = rewards.pots(P, t00); left = {k: min(7, pot0[k][1]) for k in G}; whole = sum(o[1] * left[k] for k, o in G.items()); paid0 = sum(o[0] for o in G.values())
        nobig = sorted((o[1] for o in G.values()), reverse=True)
        R[name] = {"to_the_end_of_each_program": {"days_left_average": round(sum(left.values()) / len(left), 1), "reward": round(whole, 2), "net_if_every_order_is_filled_worthless_at_the_end": round(whole - paid0, 2), "net_if_that_happens_halfway": round(whole / 2 - paid0, 2)},
                   "usd_day_without_the_3_best_markets": round(sum(nobig[3:]), 2), "parked": round(sum(o[0] for o in G.values()), 2), "usd_day_first": round(sum(o[1] for o in G.values()), 2), "later": q, "orders": orders, "orders_with_3_days_of_trades": seen, "cost_of_those": round(cost, 2),
                   "filled_per_day_back": {str(j): {"orders": v[0], "usd_lost_if_worthless": round(v[1], 2)} for j, v in d.items()}, "tonight": {"orders_filled": tn[0], "usd_lost_if_worthless": round(tn[1], 2), "at_the_later_bid": round(loss_mark, 2)}}
    return R


def main():
    f = HERE + "/results.json"; R = json.load(open(f)) if os.path.exists(f) else {}
    if os.path.exists(LIVE + "/tape.json"):
        R["D"], out = part_d(); json.dump(out, open(LIVE + "/d_orders.json", "w")); print(json.dumps(R["D"]))
    if os.path.exists(LIVE + "/chosen.json"): R["C2"] = part_c2(); print(json.dumps(R["C2"], indent=0))
    json.dump(R, open(f, "w"), indent=1)


if __name__ == "__main__":
    main()
