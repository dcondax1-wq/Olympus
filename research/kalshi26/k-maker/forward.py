"""k-maker, part D: tonight's paper queue. Bids at the best price behind the size REALLY shown, filled only by the public tape that followed. Offline (files from live.py).
Also C2: the reward orders chosen from the first books, held against the books and trades that came later.
    python forward.py            -> results.json["D"], ["C2"]"""
import bisect, glob, json, os, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../../.."), "/home/user/kshare"]
import fetch, rewards, sim  # noqa: E402
from kalshilab.models import maker as mk  # noqa: E402
LIVE, ts = fetch.OUT + "/live", fetch.ts
J = lambda n: json.load(open(f"{LIVE}/{n}.json"))        # noqa: E731


def best(x):
    x = [(float(p), float(s)) for p, s in x if float(s) >= 1]
    return max(x) if x else None


def part_d(every=4, size=10):
    B = [json.load(open(f)) for f in sorted(glob.glob(LIVE + "/fw_*.json"))]; tape, S, M = J("tape"), fetch.series(), J("mk1"); out = []
    for tk in B[0]:
        if tk not in tape or tk not in M: continue
        snaps = [b[tk] for b in B if tk in b]; at = [x[1] for x in snaps]; tr = sorted((ts(x["created_time"]), x) for x in tape[tk]) if tape[tk] else []; close = ts(M[tk]["close_time"])
        s = S.get(tk.split("-")[0], ("?", "", 1)); g = sim.GROUP.get(s[0], "politics+rest")
        mids = [((best(x[2])[0] + 1 - best(x[3])[0]) / 2 if best(x[2]) and best(x[3]) else None) for x in snaps]
        for i in range(0, len(snaps) - 1, every):
            for side, k in (("yes", 2), ("no", 3)):
                b, o = best(snaps[i][k]), best(snaps[i][5 - k])
                if not b or not o or b[0] + o[0] >= 1 or at[i] >= close: continue
                p, q = b; t0, t1 = at[i], min(close, at[i] + 3600, at[-1])
                shown = [(x[0], sum(float(n) for pp, n in x[k] if abs(float(pp) - p) < 1e-9)) for x in snaps[i + 1:] if x[1] <= t1]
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
    ch, P, later = J("chosen"), J("programs"), sorted(glob.glob(LIVE + "/rw_[1-9]*.json")); R = {}
    tape = J("rtape") if os.path.exists(LIVE + "/rtape.json") else {}
    first = J("rw_0")
    for name, G in ch.items():
        q = []
        for f in later:
            B = json.load(open(f)); now = min(b[0] for b in B.values()); pot = rewards.pots(P, now)
            q.append({"minutes_later": round((now - min(b[0] for b in first.values())) / 60), "usd_day": round(sum(rewards.rate(B[k], pot[k], o[2]) for k, o in G.items() if k in B and k in pot), 2)})
        fills = cost = 0.0; nf = 0; last = json.load(open(later[-1])) if later else {}
        for k, o in G.items():
            t0 = first[k][1]; tr = sorted((ts(x["created_time"]), x) for x in tape.get(k, []))
            for side, c in (("yes", 2), ("no", 3)):
                for p, n in o[2][side]:
                    ahead = sum(float(s) for pp, s in first[k][c] if float(pp) >= p - 1e-9); r = mk.fill([x for x in tr if x[0] > t0], side, p, n, ahead); got = sum(x[1] for x in r["fills"])
                    if got and k in last:
                        nf += 1; cost += got * p; b = best(last[k][c]); fills += got * ((b[0] if b else 0) - p)
        R[name] = {"first": round(sum(o[1] for o in G.values()), 2), "later": q, "orders_filled": nf, "filled_cost": round(cost, 2), "fills_marked_at_bid": round(fills, 2)}
    return R


def main():
    f = HERE + "/results.json"; R = json.load(open(f)) if os.path.exists(f) else {}
    if os.path.exists(LIVE + "/tape.json"):
        R["D"], out = part_d(); json.dump(out, open(LIVE + "/d_orders.json", "w")); print(json.dumps(R["D"]))
    if os.path.exists(LIVE + "/chosen.json"): R["C2"] = part_c2(); print(json.dumps(R["C2"], indent=0))
    json.dump(R, open(f, "w"), indent=1)


if __name__ == "__main__":
    main()
