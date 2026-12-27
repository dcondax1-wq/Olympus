"""k-maker, part C: what a $100 or $1,000 account could really earn from Kalshi's liquidity rewards, from the real books of tonight. Offline (books from live.py).
Scoring = the filed rule text (CFTC filing 2026-12-15, Appendix B): each side shares half the pot, whole levels from the best bid down to Target, x0.5 for every tick below the reference price.
    python rewards.py            -> results.json["C"], ~/.cache/kmaker/live/again.json (markets to look at again)"""
import collections, json, os, random, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, "../../.."), "/home/user/kshare"]
import fetch  # noqa: E402
from kalshilab.models import maker as mk  # noqa: E402
LIVE, ts = fetch.OUT + "/live", fetch.ts
STAKES = (.5, 1, 2, 3, 5, 7, 10, 15, 20, 30, 50, 75, 100, 150, 200, 300, 500)


def pots(P, now):
    """{ticker: (pot $ a day, days left, days in the whole period, target, discount, end)}"""
    out = {}
    for p in P:
        a, b = ts(p["start_date"]), ts(p["end_date"])
        if a <= now < b: out[p["market_ticker"]] = (p["period_reward"] / 1e4 / (b - a) * 86400, (b - now) / 86400, (b - a) / 86400, float(p["target_size_fp"]), p["discount_factor_bps"] / 1e4, b)
    return out


def lv(x): return sorted(((float(p), float(s)) for p, s in x if float(s) > 0), reverse=True)


def options(mine, other, target, disc, cap, back, crowd=0):
    """[(cost $, my share of this side, does the side count, [(price, size)])]; `back` = never at the best bid (only behind other bids)"""
    st = mk.side_state(mine, target, disc); out = [(0.0, 0.0, st is not None, [])]; have = sum(s for _, s in mine)
    best_other = other[0][0] if other else 0
    px = {round(p, 4) for p in ([mine[0][0]] if mine else []) + ([st[0], st[1]] if st else []) + [.01]}
    px |= {round(st[0] - .01, 4)} if st else set()
    for p in px:
        if p < .001 or p + best_other >= 1 or (back and mine and p >= mine[0][0] - 1e-9 and p > .011): continue
        if crowd and sum(s for q, s in mine if q >= p - 1e-9) < crowd: continue
        for usd in STAKES + ((max(0, target - have) * p,) if have < target else ()):
            n = int(usd / p + 1e-9)
            if usd > cap or n < 1: continue
            s = mk.side_state(mine + [(p, n)], target, disc)
            if s and p >= s[1] - 1e-9: out.append((n * p, n * disc ** max(0, round((s[0] - p) / .01)) / s[2], True, [(p, n)]))
    return out


def plans(y, n, pot, cap, days, minimum, back, crowd=0):
    """the efficient (cost, $ a day, orders) steps of one market"""
    t, d = pot[3], pot[4]; oy, on = options(y, n, t, d, cap, back, crowd), options(n, y, t, d, cap, back, crowd); best = {}
    for a in oy:
        for b in on:
            c = a[0] + b[0]
            if 0 < c <= cap + 1e-9 and a[2] and b[2] and (not a[3] or not b[3] or a[3][0][0] + b[3][0][0] < 1):
                r = pot[0] / 2 * (a[1] + b[1])
                if minimum and mk.paid(r * days) == 0: continue
                k = round(c, 2)
                if k not in best or r > best[k][1]: best[k] = (c, r, {"yes": a[3], "no": b[3]})
    hull = [(0.0, 0.0, None)]                     # upper hull: each next dollar earns less than the one before
    for q in sorted(best.values(), key=lambda q: q[:2]):
        if q[1] <= hull[-1][1]: continue
        while len(hull) > 1 and (q[1] - hull[-1][1]) / max(1e-9, q[0] - hull[-1][0]) >= (hull[-1][1] - hull[-2][1]) / max(1e-9, hull[-1][0] - hull[-2][0]): hull.pop()
        hull.append(q)
    return hull


def allocate(books, pot, bank, one=.1, minimum=True, back=False, left_min=.25, crowd=0):
    """spread `bank` over the best next dollars, at most `one` of it in one market -> (per market plans, $ parked, $ a day)"""
    steps = []
    for tk, b in books.items():
        if tk not in pot or pot[tk][1] < left_min: continue
        h = plans(lv(b[2]), lv(b[3]), pot[tk], bank * one, pot[tk][1], minimum, back, crowd)
        steps += [((h[i][1] - h[i - 1][1]) / max(1e-9, h[i][0] - h[i - 1][0]), tk, i, h[i][0] - h[i - 1][0], h[i]) for i in range(1, len(h))]
    steps.sort(key=lambda s: (-s[0], s[1], s[2])); left, got = bank, {}
    for _, tk, i, c, q in steps:
        if got.get(tk, (0,))[0] == i - 1 and c <= left + 1e-9: got[tk] = (i, q); left -= c
    return {k: v[1] for k, v in got.items()}, bank - left, sum(v[1][1] for v in got.values())


def rate(b, pot, o):
    """$ a day of fixed orders on a later book"""
    y, n = lv(b[2]), lv(b[3]); a, c = mk.side_state(y + o["yes"], pot[3], pot[4]), mk.side_state(n + o["no"], pot[3], pot[4])
    if not a or not c: return 0.0
    return sum(pot[0] / 2 * s * pot[4] ** max(0, round((st[0] - p) / .01)) / st[2] for st, q in ((a, o["yes"]), (c, o["no"])) for p, s in q if p >= st[1] - 1e-9)


def main():
    P = json.load(open(LIVE + "/programs.json")); B = json.load(open(LIVE + "/rw_0.json")); now = min(b[0] for b in B.values()); pot = pots(P, now); res, again = {}, {}
    both = sum(1 for k, b in B.items() if k in pot and mk.side_state(lv(b[2]), pot[k][3], pot[k][4]) and mk.side_state(lv(b[3]), pot[k][3], pot[k][4]))
    res["pots"] = {"programs": len(P), "live": len(pot), "usd_day_all": round(sum(p[0] for p in pot.values())), "books_read": len(B), "books_paying_now": both}
    for bank in (100, 1000):
        for name, kw in (("today", {}), ("from Dec 31 (no $1 minimum)", {"minimum": False}), ("behind the best bid only", {"back": True, "minimum": False}), ("crowd", {"crowd": 1000}), ("crowd from Dec 31", {"crowd": 1000, "minimum": False}), ("no 10% cap", {"one": 1.0})):
            G, used, usd = allocate(B, pot, bank, **kw)
            orders = [(k, s, p, n) for k, q in G.items() for s in ("yes", "no") for p, n in q[2][s]]
            res[f"${bank} {name}"] = {"parked": round(used, 2), "usd_day_before_fills": round(usd, 2), "pct_day": round(100 * usd / max(used, 1e-9), 2), "markets": len(G), "orders": len(orders),
                                     "parked_by_price": {b: round(sum(p * n for _, _, p, n in orders if lo <= p < hi), 2) for b, lo, hi in (("1c", 0, .015), ("2-14c", .015, .145), ("15-49c", .145, .495), ("50c+", .495, 1))}}
            if name != "no 10% cap": again[f"{bank}|{name}"] = {k: [q[0], q[1], q[2]] for k, q in G.items()}
            print(bank, name, res[f"${bank} {name}"], flush=True)
    rnd = json.load(open(LIVE + "/random.json"))
    for bank in (100, 1000):
        G, used, usd = allocate({k: B[k] for k in rnd if k in B}, pot, bank, crowd=1000); again[f"{bank}|crowd, random 150 markets"] = {k: [q[0], q[1], q[2]] for k, q in G.items()}
        print(bank, "crowd random", round(used, 2), round(usd, 2), len(G)); G, used, usd = allocate({k: B[k] for k in rnd if k in B}, pot, bank); again[f"{bank}|random 150 markets"] = {k: [q[0], q[1], q[2]] for k, q in G.items()}
        res[f"${bank} from 150 random markets"] = {"parked": round(used, 2), "usd_day_before_fills": round(usd, 2), "markets": len(G)}; print(bank, "random", res[f"${bank} from 150 random markets"])
    json.dump(again, open(LIVE + "/chosen.json", "w")); json.dump(sorted({k for v in again.values() for k in v}), open(LIVE + "/again.json", "w")); print("chosen markets", len({k for v in again.values() for k in v}))
    f = HERE + "/results.json"; R = json.load(open(f)) if os.path.exists(f) else {}; R["C"] = {**R.get("C", {}), **res}; json.dump(R, open(f, "w"), indent=1)


if __name__ == "__main__":
    main()
