"""The red team: give it a list of trades, it tries to kill the result.

    from memelab.guard import redteam
    r = redteam.attack(trades, bars, btc=btc_bars, tried=12)
    r["verdict"]   # "killed", "not proven" or "survived"
    r["killed_by"] # plain reasons
    print(redteam.text(r))

trades: list of dicts {coin, t_in, t_out, p_in, p_out}; times in UTC epoch seconds, prices WITHOUT costs. p_out None or 0 = the coin is dead (a full loss).
        Optional: liq_in and liq_out (USD in the pool; liq_in makes it a pool trade), chain, fee.
bars:   {coin: [(t, o, h, l, c, v), ...]} or a function coin -> that list. t = the bar's OPEN time.
btc:    the same list for bitcoin (optional, but without it the answer can never be "survived").
tried:  how many tests were run to find this one, ALL of them. The luck bar gets higher with every one.
usd:    dollars a trade (100).
dead_rate: extra full losses to add, as a share of trades. None = one coin death per ten coin-years held (ASSUMPTION, not measured), and always at least one.

An attack answers "ok", "killed" or "not run" (data missing or too little). One "killed" = killed. Any "not run" = at best "not proven".
Nobody can prove an edge here: "survived" only means these attacks did not break it.
"""
from __future__ import annotations

import math

import numpy as np

from memelab import costs

WEEK, YEAR, SHIFT = 7 * 86400, 365.25 * 86400, 3 * 86400     # SHIFT: weeks start on Monday (epoch was a Thursday)
MIN_TRADES, MIN_WEEKS, MIN_COINS = 30, 8, 3
LUCK = 0.05                                                  # shared by all tests tried
DEATHS_PER_COIN_YEAR = 0.10                                  # ASSUMPTION
NAMES = {
    "count": "Enough trades to judge", "prices": "Were those prices really there", "clean": "Without doubtful prices", "costs": "After normal costs", "costs2": "Costs doubled",
    "later": "Bought one bar later", "best1": "Without its best trade", "best5": "Without its best 5%", "coin": "Without any one coin",
    "week": "Without any one week", "halves": "Both halves of the time", "random": "Against random entries, same coins, same holding time",
    "boot": "Weeks reshuffled", "dead": "Some coins die", "btc": "Against holding bitcoin over the same hours",
}


def week(t):
    return int((t + SHIFT) // WEEK)


def gross_net(t, usd=100.0):
    """(return without costs, return with costs) of one trade. Pool costs include price impact from the pool's own liquidity."""
    p0, p1 = t["p_in"], t["p_out"] or 0
    if not p0 or p0 <= 0:
        raise ValueError("a trade without a buy price: %s" % t)
    g = p1 / p0 - 1
    if t.get("liq_in"):
        r = costs.pool_round_trip(usd, t["liq_in"], p0, t.get("liq_out"), p1, t.get("fee", costs.POOL_FEE), t.get("chain", "solana"))
        return g, (r["ret"] if r else -1.0)
    return g, costs.listed_round_trip(usd, p0, p1, t.get("fee", costs.LISTED_FEE))["ret"]


def _nets(trades, usd, times=1):
    a = np.array([gross_net(t, usd) for t in trades], float).reshape(-1, 2)
    return np.maximum(-1.0, a[:, 0] - times * (a[:, 0] - a[:, 1]))


class _Bars:
    def __init__(self, bars):
        self.get, self.memo = (bars if callable(bars) else (bars or {}).get), {}

    def __call__(self, coin):
        if coin not in self.memo:
            b = sorted(self.get(coin) or [])
            self.memo[coin] = np.array([(tuple(r) + (0,))[:6] for r in b], float) if b else None
        return self.memo[coin]


def _open_at(b, t):
    """(time, open) of the first bar starting at or after t, else None."""
    i = int(np.searchsorted(b[:, 0], t))
    return (b[i, 0], b[i, 1]) if i < len(b) else None


def spikes(b):
    """Bars whose price jumped 3 times or more and was back within two bars: more often a wrong print than a price anybody got."""
    c, out = np.asarray(b, float)[:, 4], set()
    for i in range(1, len(c) - 1):
        x = c[i] / c[i - 1]
        if (x >= 3 or x <= 1 / 3) and any(1 / 1.6 < y / c[i - 1] < 1.6 for y in c[i + 1:i + 3]):
            out.add(i)
    return out


def doubtful(b, bad, when, p):
    """Is this fill a wrong print, a coin's very first bar, or the tip of a needle (a bar with high / low over 5) far outside where it opened and closed?"""
    i = int(np.searchsorted(b[:, 0], when, "right")) - 1
    if i < 0 or not p:
        return False
    _, o, h, l, c = b[i, :5]
    return i in bad or i == 0 or (h / l > 5 and not min(o, c) * 0.7 <= p <= max(o, c) * 1.4)


def leaps(b, t):
    """Did the price file jump level while the trade was on? 3 times in one step with no volume to back it, 10 times with volume. (New coin numbering, two sources mixed.)"""
    i, j = (int(np.searchsorted(b[:, 0], w, "right")) - 1 for w in (t["t_in"], t["t_out"]))
    c = b[max(0, i - 1):j + 1]
    if len(c) < 2:
        return False
    x = np.abs(np.log(c[1:, 4] / c[:-1, 4]))
    return bool((x >= np.where(c[1:, 5] > 0, np.log(10), np.log(3))).any())


def _r(name, state, why, **num):
    return dict(attack=name, name=NAMES[name], state=state, why=why, **num)


def _money(x, usd):
    v = x * usd
    return ("-" if v < 0 else "+") + "$%.2f" % abs(v)


def attack(trades, bars=None, btc=None, tried=1, usd=100.0, dead_rate=None, runs=2000, seed=7):
    trades = sorted(trades, key=lambda t: (t["t_in"], t["coin"]))
    for t in trades:
        if t["t_out"] < t["t_in"]:
            raise ValueError("sold before it was bought: %s" % t)
    n, out = len(trades), []
    if not n:
        return dict(verdict="not proven", killed_by=[], not_run=["no trades"], attacks=[], n=0, tried=tried)
    B, rng = _Bars(bars), np.random.default_rng(seed)
    net = _nets(trades, usd)
    coins, weeks = np.array([t["coin"] for t in trades]), np.array([week(t["t_in"]) for t in trades])
    m = float(net.mean())
    sign = lambda x: "ok" if x > 0 else "killed"
    add = lambda name, x, tail="", **k: out.append(_r(name, sign(x), "%s a trade%s" % (_money(x, usd), tail), avg=round(float(x) * usd, 4), **k))

    # 1. enough to judge
    nw, nc = len(set(weeks)), len(set(coins))
    small = [s for s, bad in (("%d trades (need %d)" % (n, MIN_TRADES), n < MIN_TRADES), ("%d weeks (need %d)" % (nw, MIN_WEEKS), nw < MIN_WEEKS),
                              ("%d coins (need %d)" % (nc, MIN_COINS), nc < MIN_COINS)) if bad]
    out.append(_r("count", "not run" if small else "ok", "only " + ", ".join(small) if small else "%d trades, %d weeks, %d coins" % (n, nw, nc)))

    # 2. prices that were there: inside the bar that holds that moment
    seen = wrong = 0
    for t in trades:
        b = B(t["coin"])
        for when, p in ((t["t_in"], t["p_in"]), (t["t_out"], t["p_out"])):
            if b is None or not p:
                continue
            i = int(np.searchsorted(b[:, 0], when, "right")) - 1
            if i < 0:
                continue
            seen += 1
            wrong += not (b[i, 3] * (1 - 1e-6) <= p <= b[i, 2] * (1 + 1e-6))
    share = wrong / seen if seen else 0
    flat = sum(not t.get("liq_in") and B(t["coin"]) is not None and not B(t["coin"])[:, 5].any() for t in trades)
    out.append(_r("prices", "killed" if share > 0.01 else "not run" if not seen or flat > 0.1 * n else "ok", "no bars to check against" if not seen else
                  "%d trades on coins with one price a day and no volume: nobody can check those fills" % flat if share <= 0.01 and flat > 0.1 * n else "%d of %d prices were outside the bar" % (wrong, seen)))

    have = {c: B(c) for c in set(coins.tolist())}
    bad = {c: spikes(b) for c, b in have.items() if b is not None}
    odd = np.array([t["coin"] in bad and ((not t.get("liq_in") and leaps(have[t["coin"]], t)) or any(doubtful(have[t["coin"]], bad[t["coin"]], w, p) for w, p in ((t["t_in"], t["p_in"]), (t["t_out"], t["p_out"])))) for t in trades])
    if not bad or odd.all():
        out.append(_r("clean", "not run", "no bars to check against" if not bad else "every price is doubtful"))
    else:
        add("clean", float(net[~odd].mean()), ", %d trades taken out" % odd.sum(), taken_out=int(odd.sum()))

    # 3 to 6. costs, best trades
    add("costs", m, ", middle trade %s" % _money(float(np.median(net)), usd), median=round(float(np.median(net)) * usd, 4), win=round(float((net > 0).mean()), 4))
    add("costs2", float(_nets(trades, usd, 2).mean()))
    s = np.sort(net)
    if n > 1:
        add("best1", float(s[:-1].mean()))
        k = max(1, math.ceil(n * 0.05))
        add("best5", float(s[:n - k].mean()), ", %d trades taken out" % k)
    else:
        out += [_r("best1", "not run", "one trade"), _r("best5", "not run", "one trade")]

    # 7. later: one bar later at that bar's open; the sale stays where it was (pushed back too if it would come first)
    late = []
    for t in trades:
        b = B(t["coin"])
        if b is None:
            continue
        i = int(np.searchsorted(b[:, 0], t["t_in"], "right"))
        if i >= len(b):
            continue
        u = dict(t, t_in=b[i, 0], p_in=b[i, 1])
        if u["t_in"] >= t["t_out"] and t["p_out"]:
            nxt = _open_at(b, u["t_in"] + 1)
            if nxt is None:
                continue
            u["t_out"], u["p_out"] = nxt
        late.append(u)
    if len(late) >= 0.9 * n:
        add("later", float(_nets(late, usd).mean()))
    else:
        out.append(_r("later", "not run", "bars for only %d of %d trades" % (len(late), n)))

    # 8, 9. one coin out, one week out
    for name, key, many in (("coin", coins, nc), ("week", weeks, nw)):
        if many < 2:
            out.append(_r(name, "killed", "it is all one %s" % name))
            continue
        worst = min((float(net[key != k].mean()), str(k)) for k in set(key.tolist()))
        add(name, worst[0], ", worst case: %s out" % (worst[1] if name == "coin" else "one week"), without=worst[1])

    # 10. halves, by calendar time
    mid = (trades[0]["t_in"] + trades[-1]["t_in"]) / 2
    a = np.array([t["t_in"] <= mid for t in trades])
    if a.all() or not a.any():
        out.append(_r("halves", "not run", "all at one moment"))
    else:
        h = float(net[a].mean()), float(net[~a].mean())
        out.append(_r("halves", sign(min(h)), "first half %s, second half %s a trade" % (_money(h[0], usd), _money(h[1], usd)), avg=round(min(h) * usd, 4), n_halves=[int(a.sum()), int((~a).sum())]))

    # 11. random entries: same coin, same holding time, anywhere between the first and last trade
    runs = max(runs, int(math.ceil(3 * tried / LUCK)))
    total, moved, used = np.zeros(runs), np.zeros(runs), []
    ends = trades[0]["t_in"], max(t["t_out"] for t in trades)
    own = min(0.25, max(0.02, 2 * float(np.median([t["t_out"] - t["t_in"] for t in trades])) / max(1, ends[1] - ends[0])))
    shift = rng.uniform(own, 1 - own, runs)                  # never slid onto (nearly) its own place
    for i, t in enumerate(trades):
        b, hold = B(t["coin"]), t["t_out"] - t["t_in"]
        if b is None:
            continue
        w = np.flatnonzero((b[:, 0] >= ends[0]) & (b[:, 0] + hold <= min(ends[1], b[-1, 0])))
        if len(w) < 20:
            continue
        g = b[np.searchsorted(b[:, 0], b[w, 0] + hold), 1] / b[w, 1]
        # the same cost share as the real trade: what a flat price would have cost
        flat = gross_net(dict(t, p_out=t["p_in"], liq_out=t.get("liq_in")), usd)[1]
        g = np.maximum(-1, g * (1 + flat) - 1)
        total += g[rng.integers(0, len(w), runs)]
        moved += g[(int(np.searchsorted(b[w, 0], t["t_in"])) + (shift * len(w)).astype(int)) % len(w)]
        used.append(i)
    if len(used) >= 0.9 * n:
        r, me = total / len(used), net[used].mean()
        # twice: every buy anywhere, and the whole pattern slid along the calendar (keeps buys that came together together). The kinder one to luck counts.
        p = max((1 + int((x >= me - 1e-12).sum())) / (runs + 1) for x in (r, moved / len(used)))
        need = LUCK / max(1, tried)
        out.append(_r("random", "ok" if p <= need else "killed", "random buys made %s a trade; cannot be told from luck when the chance is high: %.2f%% of lucky draws reach this or more (must be under %.2f%% after %d tests)" % (
            _money(float(r.mean()), usd), 100 * p, 100 * need, tried), p=round(p, 5), need=round(need, 5), random_avg=round(float(r.mean()) * usd, 4)))
    else:
        out.append(_r("random", "not run", "bars for only %d of %d trades" % (len(used), n)))

    # 12. whole weeks drawn again with replacement
    if nw >= MIN_WEEKS:
        g = [net[weeks == k] for k in sorted(set(weeks))]
        S, C = np.array([x.sum() for x in g]), np.array([len(x) for x in g])
        pick = rng.integers(0, nw, (4000, nw))
        lo = float(np.quantile(S[pick].sum(1) / C[pick].sum(1), 0.05))
        out.append(_r("boot", sign(lo), "bad-luck case (1 in 20) %s a trade" % _money(lo, usd), avg=round(lo * usd, 4)))
    else:
        out.append(_r("boot", "not run", "only %d weeks" % nw))

    # 13. dead coins at a full loss, on top of those already in the list
    held = sum(t["t_out"] - t["t_in"] for t in trades) / YEAR
    k = max(1, math.ceil(n * dead_rate if dead_rate is not None else held * DEATHS_PER_COIN_YEAR))
    add("dead", float((net.sum() - k) / (n + k)), ", %d full losses added (it breaks at %d)" % (k, max(0, math.ceil(net.sum()))), added=k, already_dead=sum(not t["p_out"] for t in trades))

    # 14. bitcoin over the same hours, same exchange costs
    if btc:
        b, d = np.array([r[:5] for r in sorted(btc)], float), []
        for i, t in enumerate(trades):
            x, y = _open_at(b, t["t_in"]), _open_at(b, t["t_out"])
            if x and y and x[0] - t["t_in"] <= 86400 and y[0] - t["t_out"] <= 86400:
                d.append(net[i] - costs.listed_round_trip(usd, x[1], y[1])["ret"])
        if len(d) >= 0.9 * n:
            add("btc", float(np.mean(d)), " more than bitcoin" if np.mean(d) > 0 else " against bitcoin")
        else:
            out.append(_r("btc", "not run", "bitcoin bars for only %d of %d trades" % (len(d), n)))
    else:
        out.append(_r("btc", "not run", "no bitcoin bars given"))

    dead, miss = [x for x in out if x["state"] == "killed"], [x for x in out if x["state"] == "not run"]
    return dict(verdict="killed" if dead else "not proven" if miss else "survived", killed_by=["%s: %s" % (x["name"], x["why"]) for x in dead],
                not_run=["%s: %s" % (x["name"], x["why"]) for x in miss], attacks=out, n=n, weeks=nw, coins=nc, tried=tried, usd=usd, avg=round(m * usd, 4))


def text(r, title=""):
    head = "%s%s (%d trades, %d weeks, %d coins, %d tests tried)" % (title + ": " if title else "", r["verdict"].upper(), r["n"], r.get("weeks", 0), r.get("coins", 0), r["tried"])
    return "\n".join([head] + ["  %-8s %s: %s" % (x["state"], x["name"], x["why"]) for x in r["attacks"]])


def main(argv=None):
    """python -m memelab.guard.redteam trades.json [--tried 12] [--tf 1d] : trades = a list, or {name: list}. Bars from memelab.loader."""
    import argparse
    import json
    from memelab import loader
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--tried", type=int, default=1)
    ap.add_argument("--tf", default="1d")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    with open(a.file, encoding="utf-8") as f:
        d = json.load(f)
    d = d if isinstance(d, dict) else {"trades": d}
    res = {k: attack(v, lambda c: loader.bars(c, a.tf), loader.bars("BTC", a.tf), max(a.tried, len(d))) for k, v in d.items()}
    for k, r in res.items():
        print(text(r, k) + "\n")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
