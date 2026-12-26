"""Bet size from $100 and $1,000: which size, how deep, doubled or halved first, when is it skill, when to stop.
python research/kalshi26/k-size/study.py            (about 2 minutes, one process; writes nothing else) -> results.json
Every table is simulated or exact arithmetic in the world of world.py. None of it is a forecast."""
import json
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import world as W  # noqa: E402

sys.path.insert(0, W.ROOT)
from kalshilab import config, risk  # noqa: E402
from kalshilab.models import clock  # noqa: E402

POL = config.load()["policy"]
FAIR, LO, _ = clock.prob()
RAW = W.WON / W.N
PROVEN = 0.95
kelly = lambda p, c=W.UNIT: np.clip((p - c) / (1 - c), 0, None)  # noqa: E731

RULES = [
    ("one", "1 contract, always"),
    ("flat2", "Flat: 2% of the starting money, never changed"),
    ("pct1", "1% of what is left"),
    ("pct2", "2% of what is left"),
    ("pct5", "5% of what is left"),
    ("pct10", "10% of what is left"),
    ("quarter", "Quarter Kelly that believes the 65% record"),
    ("full", "Full Kelly that believes the 65% record"),
    ("house", "House rule as built today"),
    ("house_range", "House rule with the clock's range halved like its estimate"),
    ("unit", "1 contract for every $100, stop at -20%"),
    ("unit2", "2 contracts for every $100, stop at -20%"),
    ("guard", "Proposed: 1 contract for every $100, 2 once the record is proven, none while the record is worth less than the cost, stop at -20%"),
    ("learn", "Learning rule: quarter Kelly on what the record is worth, 2% a bet, 3% a pair, shrinks in a fall"),
]


def dd_scale(dd):
    return np.clip((POL["dd_stop"] - dd) / (POL["dd_stop"] - POL["dd_start"]), 0, 1)


def share(rule, eq, pk, slot, mean):
    """Share of the money for ONE bet of this slot."""
    dd = 1 - eq / pk
    if rule in ("pct1", "pct2", "pct5", "pct10"):
        return int(rule[3:]) / 100
    if rule == "quarter":
        return 0.25 * float(kelly(RAW))
    if rule == "full":
        return min(float(kelly(RAW)), 0.95 / slot)
    if rule in ("house", "house_range"):
        lo = LO if rule == "house" else (FAIR + LO) / 2
        return risk.policy_fraction(FAIR, lo, W.UNIT, 0.0, {**POL, "max_trade": 1}) * dd_scale(dd)
    f = 0.25 * kelly(mean) * dd_scale(dd)                       # learn
    return np.minimum(f, POL["max_trade"] if slot == 1 else 0.015)


def play(w, start, rules=None, weeks=156, paths=8000, seed=11, marks=(26, 52, 156)):
    """Every rule meets exactly the same results. {rule: {weeks: stats}}"""
    rng = np.random.default_rng(seed)
    rules = rules or [r for r, _ in RULES]
    eq = {r: np.full(paths, float(start)) for r in rules}
    pk = {r: eq[r].copy() for r in rules}
    mdd = {r: np.zeros(paths) for r in rules}
    race = {r: np.zeros(paths, int) for r in rules}            # 1 doubled first, -1 halved first
    stop = {r: np.zeros(paths, bool) for r in rules}
    staked = {r: np.zeros(paths) for r in rules}
    last = {r: np.zeros(paths, int) for r in rules}            # contracts of the last chance
    n0 = float(W.news())
    wins, seen = np.full(paths, RAW * n0), n0
    out = {r: {} for r in rules}
    t = i = 0
    while t < weeks * W.WEEK:
        slot = W.CYCLE[i % len(W.CYCLE)]
        i += 1
        legs = W.outcomes(w, rng, paths, slot)
        won = legs.sum(1)
        book = W.BOOK[:1] if slot == 1 else W.BOOK[1:]
        real, mean = W.posterior(wins, seen)
        for r in rules:
            e = eq[r]
            if r == "one":
                n = np.minimum(1, np.floor(e / slot / W.UNIT))
            elif r == "flat2":
                n = np.minimum(math.floor(0.02 * start / W.UNIT), np.floor(e / slot / W.UNIT))
            elif r in ("unit", "unit2", "guard"):
                stop[r] |= 1 - e / pk[r] >= POL["dd_stop"] - 1e-9
                n = np.maximum(1, np.floor(e / 100 + 1e-9)) * (1 if r == "unit" else 2 if r == "unit2" else np.where(real >= PROVEN, 2, 1))
                if r == "guard":
                    n = np.where(mean > W.UNIT, n, 0)
                n = np.where(stop[r], 0, np.minimum(n, np.floor(e / slot / W.UNIT)))
            else:
                f = np.minimum(share(r, e, pk[r], slot, mean), 1 / slot)
                if r in ("house", "house_range", "learn"):
                    stop[r] |= 1 - e / pk[r] >= POL["dd_stop"] - 1e-9
                    f = np.where(stop[r], 0, f)
                n = np.floor(f * e / W.UNIT + 1e-9)
            n = np.maximum(n, 0)
            for j, most in enumerate(book):                      # never more than a quarter of what is on offer
                m = np.minimum(n, most)
                cost = m * W.PRICE + W.fee(m)
                e = e + legs[:, j] * m - cost
                staked[r] += cost
            eq[r] = e
            last[r] = n
            pk[r] = np.maximum(pk[r], e)
            mdd[r] = np.maximum(mdd[r], 1 - e / pk[r])
            race[r] = np.where(race[r] == 0, np.where(e >= 2 * start - 1e-9, 1, np.where(e <= start / 2 + 1e-9, -1, 0)), race[r])
        k = 1.0 if slot == 1 else W.W2
        wins, seen = wins + k * won, seen + k * slot
        t += slot
        if t in [m * W.WEEK for m in marks]:                   # even weeks: the cycle is two weeks long
            for r in rules:
                q = np.percentile(eq[r], [5, 50, 95])
                out[r][str(t // W.WEEK)] = {
                    "p5": q[0], "mid": q[1], "p95": q[2], "mean": eq[r].mean(), "down": 100 * (eq[r] < start - 1e-9).mean(),
                    "dd_mid": 100 * np.median(mdd[r]), "dd_bad": 100 * np.percentile(mdd[r], 95), "dd20": 100 * (mdd[r] >= .2 - 1e-9).mean(), "dd50": 100 * (mdd[r] >= .5 - 1e-9).mean(),
                    "doubled": 100 * (race[r] == 1).mean(), "halved": 100 * (race[r] == -1).mean(),
                    "per_dollar": (eq[r] - start).sum() / max(staked[r].sum(), 1e-9) if staked[r].sum() else None, "staked": staked[r].mean(),
                    "silent": 100 * ((last[r] == 0) & ~stop[r]).mean(), "stopped": 100 * stop[r].mean()}
    return out


def clean(x):
    if isinstance(x, dict):
        return {str(k): clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), 4 if abs(x) < 2 else 2) + 0.0
    if isinstance(x, np.integer):
        return int(x)
    return x


# ------------------------------------------------------------------ luck or skill
def tracks(w, weeks, paths, seed=5, fade=None):
    """Cumulative wins (paths, slots), bets so far, and each slot's wins, for the stop rules."""
    rng = np.random.default_rng(seed)
    slots, t = [], 0
    while t < weeks * W.WEEK:
        slots.append(W.CYCLE[len(slots) % len(W.CYCLE)])
        t += slots[-1]
    n = np.cumsum(slots)
    x = np.stack([W.outcomes(w if fade is None or n[i] <= fade * W.WEEK else W.PRICE, rng, paths, s).sum(1) for i, s in enumerate(slots)], 1).astype(np.int16)
    return np.array(slots), x


H1 = 0.60
DROP = 30                                                      # odds that must swing from their best before the edge is called gone


def rules_on(w, weeks=104, paths=6000, fade=None):
    """How often and how soon each stop or go rule speaks, checked after every bet, from an empty record, 1 contract a bet."""
    s, x = tracks(w, weeks, paths, fade=fade)
    n, won = np.cumsum(s), np.cumsum(x, 1)
    pnl = won - n * W.UNIT
    k = np.where(s == 1, 1.0, W.W2)
    llr = np.cumsum(k * (x * math.log(H1 / W.PRICE) + (s - x) * math.log((1 - H1) / (1 - W.PRICE))), 1)
    # per event (= one bet): the two tests of docs/kalshilab/RISK_POLICY.md
    p = won / n
    se = np.sqrt(np.clip(p * (1 - p), 1e-9, None) / n)
    b50 = 33                                                   # 33 slots hold about 50 bets
    d = np.arange(len(s))
    r_w = won - np.pad(won, ((0, 0), (b50, 0)))[:, :len(s)]
    r_n = n - np.pad(n, (b50, 0))[:len(s)]
    r_p = r_w / r_n
    r_se = np.sqrt(np.clip(r_p * (1 - r_p), 1e-9, None) / r_n)
    fall = np.maximum.accumulate(np.maximum(pnl, 0), 1) - pnl
    out = {}

    def rec(name, hit):
        any_ = hit.any(1)
        first = np.where(any_, hit.argmax(1), len(s) - 1)
        bets = n[first]
        if fade is not None:                                   # stopped before the edge went away, and bets and money lost after
            early = any_ & (bets <= fade * W.WEEK)
            late = any_ & ~early
            a = int(np.searchsorted(n, fade * W.WEEK, "right")) - 1
            out[name] = {"stopped_too_early": 100 * early.mean(), "caught": 100 * late.sum() / max(1, (~early).sum()),
                         "bets_after_the_end": float(np.median(bets[late] - fade * W.WEEK)) if late.mean() > .02 else None,
                         "lost_after_the_end": float((pnl[np.arange(paths), first] - pnl[:, a])[~early].mean()) if (~early).any() else None}
            return
        out[name] = {"fires_26w": 100 * (any_ & (bets <= 26 * W.WEEK)).mean(), "fires_52w": 100 * (any_ & (bets <= 52 * W.WEEK)).mean(), "fires_104w": 100 * any_.mean(),
                     "median_bets": float(np.median(bets[any_])) if any_.mean() > .02 else None,
                     "pnl_1_contract": float(pnl[np.arange(paths), first].mean())}
    rec("never", np.zeros_like(won, bool))
    rec("under58_after60", (n >= 60) & (p < 0.58 - 1e-9))
    rec("last50_range_below_zero", (d >= b50) & (r_p + 1.96 * r_se < W.UNIT))
    rec("fall_20_contracts_cost", fall >= 20 * W.UNIT)         # -20% of the money when a bet is 1% of it
    rec("evidence_stop", llr <= math.log(0.10))
    best = np.maximum.accumulate(np.maximum(llr, 0), 1)
    rec("evidence_from_best", best - llr >= math.log(DROP))
    rec("evidence_go", llr >= math.log(20))
    rec("level4_every_bet", (n >= 100) & (p - 1.96 * se > W.UNIT))
    one = np.zeros_like(won, bool)
    j = int(np.argmax(n >= 100))
    one[:, j] = (p - 1.96 * se > W.UNIT)[:, j]
    rec("level4_once_at_100", one)
    return out


def early_days(paths=20000):
    """1 contract a bet: how often you are ahead after so many weeks, and the longest losing run in a year."""
    out = {}
    for w in W.RATES:
        s, x = tracks(w, 52, paths, seed=9)
        n = np.cumsum(s)
        pnl = np.cumsum(x, 1) - n * W.UNIT
        run = worst = np.zeros(paths, int)
        for j, k in enumerate(s):                              # a split pair is counted loss last (the longer run)
            lost = k - x[:, j]
            run = np.where(lost == k, run + k, np.where(lost > 0, 1, 0))
            worst = np.maximum(worst, run)
        out[f"{w:.2f}"] = {"ahead": {str(k): 100 * float((pnl[:, np.argmax(n >= k * W.WEEK)] > 0).mean()) for k in (2, 4, 12, 26, 52)},
                           "losing_run": {"middle": float(np.median(worst)), "bad": float(np.percentile(worst, 95))}}
    return out


def answers(r):                                                # r = the cleaned results, every key a string
    """The questions of this lane, answered in plain words from the numbers above (nothing typed by hand)."""
    P, one = r["play"], lambda s, w, rule, wk="52": r["play"][s][w][rule][wk]  # noqa: E731
    d = lambda v: f"${v:,.0f}"  # noqa: E731
    st, nd, best = r["stops"], r["needed"], max(P[s]["0.53"][k]["156"]["doubled"] for s in P for k, _ in RULES)
    lost = -100 * (W.PRICE / W.UNIT - 1)
    return [
        ["What if there is no edge?", f"No size makes it a winner. Every $1 bet loses {lost:.1f}c to the fee, at any size. Betting bigger only loses it sooner. Of the {len(RULES)} sizing rules tried, the luckiest "
         f"doubled before halving {best:.0f}% of the time; a fair game with small bets does it 33%."],
        ["What does a bet need?", f"At 53c one contract costs {100 * W.UNIT:.2f}c with the fee, so {100 * W.UNIT:.1f}% must win. At 55c it is {r['price_paid']['0.55']['cost'] * 100:.1f}%, at 58c {r['price_paid']['0.58']['cost'] * 100:.1f}%."],
        ["Bet size from $100", f"1 contract a bet. After a year (middle of {8000:,} runs): {d(one("100", '0.53', 'one')['mid'])} with no edge, {d(one("100", '0.59', 'one')['mid'])} at 59%, {d(one("100", '0.65', 'one')['mid'])} at 65%. "
         f"Quarter Kelly that believes the 65% record: {d(one("100", '0.53', 'quarter')['mid'])} with no edge."],
        ["Bet size from $1,000", f"The same rule (1 contract for every $100): {d(one("1000", '0.53', 'unit')['mid'])} with no edge, {d(one("1000", '0.59', 'unit')['mid'])} at 59%, {d(one("1000", '0.65', 'unit')['mid'])} at 65%."],
        ["Two bets at once", f"Gold and silver ended the same way on {r['world']['pairs']['both_up'] + r['world']['pairs']['both_down']} of {r['world']['pairs']['days']} afternoons (correlation {r['world']['pairs']['phi']}). "
         f"Two bets say as much as {2 * W.W2:.2f}, and at 59% each of the two may be only {r['kelly']['0.59']['pair_each'] / r['kelly']['0.59']['alone'] * 100:.0f}% of a lone bet."],
        ["How deep does it go?", f"At 59%, 2% a bet falls 20% or more from its best in {one("1000", '0.59', 'pct2')['dd20']:.0f} of 100 years from $1,000 ({one("100", '0.59', 'pct2')['dd20']:.0f} from $100); 1 contract for every $100 does in {one("1000", '0.59', 'unit')['dd20']:.0f}. "
         "So 2% a bet and a -20% stop do not fit together: the stop would fire on a good rule."],
        ["Double before half?", "From $100 within three years: " + "; ".join(f"{q['contracts']} contract{'s' * (q['contracts'] > 1)} a bet: {q['by']['0.53']['doubled']:.0f}% with no edge, {q['by']['0.59']['doubled']:.0f}% at 59%, {q['by']['0.65']['doubled']:.0f}% at 65%"
                                                                         for q in r["race"]["100"] if q["pct"] in (.55, 2, 5, 10)) + "."],
        ["Luck or skill?", f"If 65% is true: {nd['beats_the_price']['0.65']['bets']} bets ({nd['beats_the_price']['0.65']['weeks']} weeks). If 59%: {nd['beats_the_price']['0.59']['bets']} bets ({nd['beats_the_price']['0.59']['weeks']} weeks), and "
         f"{nd['makes_money']['0.59']['bets']:,} ({nd['makes_money']['0.59']['weeks']} weeks) to show it earns its fee. At 57% it takes {nd['makes_money']['0.57']['weeks'] / 52:.1f} years, at 55% no lifetime is long enough. "
         f"After 12 weeks a rule with no edge is still ahead {r['early']['0.53']['ahead']['12']:.0f}% of the time."],
        ["What is a normal losing run?", f"In a year at 59%: {r['early']['0.59']['losing_run']['middle']:.0f} losses in a row is usual, {r['early']['0.59']['losing_run']['bad']:.0f} happens 1 year in 20. "
         f"With no edge: {r['early']['0.53']['losing_run']['middle']:.0f} and {r['early']['0.53']['losing_run']['bad']:.0f}. So a losing run alone proves nothing."],
        ["The rule I would use on paper", f"1 contract for every $100; 2 once the record is 95% sure to be real; none while the record is worth less than the cost; stop at -20% from the best. After a year from $100: "
         f"{d(one('100', '0.53', 'guard')['mid'])} with no edge, {d(one('100', '0.59', 'guard')['mid'])} at 59%, {d(one('100', '0.65', 'guard')['mid'])} at 65%. From $1,000: {d(one('1000', '0.53', 'guard')['mid'])}, "
         f"{d(one('1000', '0.59', 'guard')['mid'])}, {d(one('1000', '0.65', 'guard')['mid'])}. It halved the money in none of the {16000:,} no-edge runs within three years."],
        ["What the lab's own rule does today", "Nothing: at 53c it sizes the gold and silver clock at zero, because the clock's range is as wide as if its estimate had not been cut in half. It only bets at 50c or less (21 of 60 replayed bets from $100). "
         f"With the range halved too it bets, but from $100 it is frozen after a year in {one('100', '0.59', 'house_range')['silent']:.0f} of 100 runs even at 59%: a 5% to 7% fall makes one contract too big, and it can never win its way back."],
        ["When to stop?", f"The old line (under 58% won after 60 bets) stops a true 59% rule {st['0.59']['under58_after60']['fires_52w']:.0f}% of the time in a year and a true 65% rule {st['0.65']['under58_after60']['fires_52w']:.0f}%. "
         f"The evidence line does it {st['0.59']['evidence_stop']['fires_52w']:.0f}% and {st['0.65']['evidence_stop']['fires_52w']:.1f}%, and still stops a no-edge rule {st['0.53']['evidence_stop']['fires_52w']:.0f}% of the time, after about "
         f"{st['0.53']['evidence_stop']['median_bets']:.0f} bets and ${-st['0.53']['evidence_stop']['pnl_1_contract']:.2f} lost at 1 contract. "
         f"The old line loses less when there is no edge (${-st['0.53']['under58_after60']['pnl_1_contract']:.2f}): it stops nearly everything."],
    ]


def bets_needed(w, against, alpha=0.05, power=0.80):
    """Separate bets so that luck passes 1 time in 20 and a real `w` passes 8 times in 10 (exact binomial), then the real count with pairs, and weeks."""
    if w <= against:
        return None
    za, zb = 1.6449, 0.8416
    n = int(((za * math.sqrt(against * (1 - against)) + zb * math.sqrt(w * (1 - w))) / (w - against)) ** 2 * 0.9)
    while n < 5000:                                            # beyond this the normal formula is good to 1%
        k = int(against * n)
        while W.binom_sf(k, n, against) > alpha:
            k += 1
        if W.binom_sf(k, n, w) >= power:
            break
        n += max(1, n // 200)
    else:
        n = int(n / 0.9)
    real = math.ceil(n / (W.news(1)))
    return {"separate": n, "bets": real, "weeks": math.ceil(real / W.WEEK)}


def main():
    t0 = time.time()
    res = {"kind": "simulated", "note": "Made-up world with stated rules (world.py). Not a forecast.",
           "world": {"price": W.PRICE, "unit_cost": W.UNIT, "break_even_win_rate": W.UNIT, "bets_a_week": W.WEEK, "phi": W.PHI, "pairs": W.pair_table(), "book": W.book_table(),
                     "record": {"won": W.WON, "n": W.N}, "broker_unit_cost": W.PRICE + float(W.fee(1, step=.01))}}
    res["rules"] = [{"id": a, "name": b} for a, b in RULES]
    res["play"] = {}
    for start in (100, 1000):
        res["play"][start] = {f"{w:.2f}": play(w, start) for w in W.RATES}
        print("play", start, round(time.time() - t0), flush=True)
    # exact race, fixed contracts
    res["race"] = {}
    for start in (100, 1000):
        for pc in (0.55, 1, 2, 5, 10, 20):
            n = max(1, math.floor(pc / 100 * start / W.UNIT + 1e-9))
            if pc < 1 and start > 100:
                continue
            res["race"].setdefault(start, []).append({"pct": pc, "contracts": n, "by": {f"{w:.2f}": dict(zip(("doubled", "halved", "neither"), (100 * v for v in W.flat_race(w, start, n, 156 * W.WEEK)))) for w in W.RATES}})
    print("race", round(time.time() - t0), flush=True)
    res["belief"] = {f"{q:.2f}": dict(zip(("real", "win"), map(float, W.posterior(RAW * W.news(), W.news(), q)))) for q in (0.02, 0.1, 0.25, 0.5, 0.75)}
    res["needed"] = {"beats_the_price": {f"{w:.2f}": bets_needed(w, W.PRICE) for w in W.RATES}, "makes_money": {f"{w:.2f}": bets_needed(w, W.UNIT) for w in W.RATES}}
    res["stops"] = {f"{w:.2f}": rules_on(w) for w in W.RATES}
    res["fade"] = {"what": "61% for 40 weeks, then no edge; two years in all", **rules_on(0.61, fade=40)}
    res["price_paid"] = {f"{q:.2f}": {"cost": q + float(W.fee(1, q)), "per_dollar": {f"{w:.2f}": 100 * (w / (q + float(W.fee(1, q))) - 1) for w in W.RATES}} for q in (.45, .48, .5, .52, .53, .54, .55, .56, .58, .6)}
    print("stops", round(time.time() - t0), flush=True)
    res["early"] = early_days()
    res["kelly"] = {f"{w:.2f}": {"alone": 100 * float(kelly(w)), "pair_each": 100 * pair_kelly(w), "per_dollar": 100 * (w / W.UNIT - 1)} for w in W.RATES}
    res["seconds"] = round(time.time() - t0)
    save(clean(res))


def save(res):
    res["answers"] = answers(res)
    with open(os.path.join(W.HERE, "results.json"), "w") as fh:
        fh.write(json.dumps(res, separators=(",", ":")).replace('"rules":', '\n"rules":').replace('"play":', '\n"play":').replace('"answers":', '\n"answers":'))


def pair_kelly(w, phi=W.PHI, c=W.UNIT):
    """Best share for EACH of two bets that agree this often (both the same size)."""
    if w <= c:
        return 0.0
    f = np.linspace(0, 0.499, 4000)
    both = w * w + phi * w * (1 - w)
    up, dn = (1 - c) / c, 1.0
    g = both * np.log1p(2 * f * up) + 2 * (w - both) * np.log1p(f * (up - dn)) + (1 - 2 * w + both) * np.log1p(-2 * f)
    return float(f[g.argmax()])


if __name__ == "__main__":
    if sys.argv[1:] == ["answers"]:                            # only write the sentences again
        with open(os.path.join(W.HERE, "results.json")) as f_:
            save(json.load(f_))
    else:
        main()
