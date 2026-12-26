"""The numbers. Everything here follows rules.json; no network. Days are whole UTC days since 1970."""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np

from memelab import costs, loader

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = 86400


def rules():
    with open(os.path.join(HERE, "rules.json"), encoding="utf-8") as f:
        return json.load(f)


def day(s):
    return (dt.date.fromisoformat(s) - dt.date(1970, 1, 1)).days


def iso(d):
    return (dt.date(1970, 1, 1) + dt.timedelta(days=int(d))).isoformat()


def week(d):
    return (int(d) + 3) // 7                     # 1970-01-01 was a Thursday: weeks run Monday to Sunday


class Coin:
    """One coin's days on an unbroken calendar; a missing day is nan."""

    def __init__(self, sym, bars, dead=False, close_only=False, views=None):
        self.sym, self.dead, self.close_only = sym, dead, close_only
        self.first, self.last = bars[0][0] // DAY, bars[-1][0] // DAY
        n = self.last - self.first + 1
        self.o, self.c, self.usd = (np.full(n, np.nan) for _ in range(3))
        for t, o, h, l, c, v in bars:
            i = t // DAY - self.first
            self.o[i], self.c[i], self.usd[i] = o, c, v * c
        if close_only:                           # one price near midnight = the day's close; the next day opens there
            self.o[1:], self.o[0] = self.c[:-1].copy(), np.nan
        self.v = np.full(n, np.nan)
        for d, x in (views or {}).items():
            if 0 <= d - self.first < n:
                self.v[d - self.first] = x
        self.views = views or {}

    def open_at(self, d, slack=3):
        for k in range(slack + 1):
            i = d + k - self.first
            if 0 <= i < len(self.o) and np.isfinite(self.o[i]):
                return self.o[i]
        return None

    def net(self, d, hold, usd=100):
        """$ won or lost on `usd` bought at the open of day d. None = could not be bought. 'open' = not finished."""
        p0 = self.open_at(d, 0)
        if p0 is None:
            return None
        p1 = self.open_at(d + hold)
        if p1 is None:
            if not self.dead or d + hold <= self.last:
                return "open"
            p1 = 0.0
        return costs.listed_round_trip(usd, p0, p1)["pnl"]

    def close(self, d):
        i = d - self.first
        return self.c[i] if 0 <= i < len(self.c) else np.nan


def jumps(series, times, base_days, present, gap, floor=0.0):
    """Days where series[d] >= times x the middle of the base_days before it. Uses nothing after d. {day: value} in, [day] out."""
    out = []
    for d in sorted(series):
        base = [series[k] for k in range(d - base_days, d) if k in series]
        if len(base) < present:
            continue
        m = float(np.median(base))
        if m > 0 and m >= floor and series[d] >= times * m and (not out or d - out[-1] > gap):
            out.append(d)
    return out


def events(coins, R):
    """{family: [(symbol, event day, entry day)]}. No outcome is looked at here."""
    J, V = R["view_jump"], R["volume_burst"]
    ev = {k: [] for k in ("views", "quiet", "joke", "volume", "listing")}
    for s, c in coins.items():
        if s == "BTC":
            continue
        for fam, group in (("views", "coins_own_page"), ("joke", "coins_joke_page")):
            if s not in R[group]:
                continue
            for d in jumps(c.views, J["times"], J["base_days"], J["base_days_present"], J["quiet_days_after"], J["base_median_min"]):
                if not c.first <= d <= c.last or c.open_at(d + 2, 0) is None:
                    continue
                ev[fam].append((s, d, d + 2))
                a = c.close(d - R["quiet_jump"]["days"])
                if fam == "views" and abs(c.close(d) / a - 1) <= R["quiet_jump"]["max_move"]:
                    ev["quiet"].append((s, d, d + 2))
        if not c.close_only:
            usd = {c.first + i: x for i, x in enumerate(c.usd) if np.isfinite(x)}
            ev["volume"] += [(s, d, d + 1) for d in jumps(usd, V["times"], V["base_days"], V["base_days_present"], V["quiet_days_after"]) if c.open_at(d + 1, 0) is not None]
            if not day("2025-01-04") <= c.first <= day("2025-01-06") and c.open_at(c.first + 1, 0) is not None:
                ev["listing"].append((s, c.first, c.first + 1))
    return ev


def split_day(evs):
    """The day that puts half the events on each side (events ON it belong to the newer half)."""
    return int(sorted(e[1] for e in evs)[len(evs) // 2]) if evs else 0


def boot(x, weeks, draws, seed):
    """95% range of the mean, whole weeks drawn at a time."""
    x, w = np.asarray(x, float), np.asarray(weeks)
    u, k = np.unique(w, return_inverse=True)
    if len(u) < 2:
        return [None, None]
    s, n = np.bincount(k, x), np.bincount(k)
    pick = np.random.default_rng(seed).integers(0, len(u), (draws, len(u)))
    m = s[pick].sum(1) / n[pick].sum(1)
    return [round(float(q), 2) for q in np.percentile(m, [2.5, 97.5])]


def t_week(x, weeks):
    """Mean over its error, a week counted as one."""
    x = np.asarray(x, float)
    if len(x) < 3:
        return 0.0
    _, k = np.unique(np.asarray(weeks), return_inverse=True)
    e = np.bincount(k, x - x.mean())
    g = len(e)
    if g < 3:
        return 0.0
    se = (g / (g - 1) * (e ** 2).sum()) ** .5 / len(x)
    return float(x.mean() / se) if se > 0 else 0.0


class Book:
    """Net result of every coin, every entry day, every hold, worked out once."""

    def __init__(self, coins, holds, usd=100):
        self.n = {}
        for s, c in coins.items():
            for h in holds:
                a = np.full(c.last - c.first + 1, np.nan)
                for i in range(len(a)):
                    r = c.net(c.first + i, h, usd)
                    if r is not None and r != "open":
                        a[i] = r
                self.n[s, h] = a
        self.first = {s: c.first for s, c in coins.items()}

    def at(self, s, d, h):
        a, i = self.n[s, h], d - self.first[s]
        return float(a[i]) if 0 <= i < len(a) else float("nan")


def trade(evs, h, fam, book, R, split):
    done = [(s, d, e, book.at(s, e, h)) for s, d, e in evs]
    open_ = sum(not np.isfinite(x[3]) for x in done)
    done = [x for x in done if np.isfinite(x[3])]
    n = len(done)
    if not n:
        return dict(hold=h, n=0, weeks=0, not_finished=open_), None
    net = np.array([x[3] for x in done])
    wk = np.array([week(x[2]) for x in done])
    if fam == "listing":
        pool = np.concatenate([book.n[s, h][28:] for s in sorted({e[0] for e in evs})])
        base = np.full(n, np.nanmean(pool))
        base_up = float(np.nanmean(pool[np.isfinite(pool)] > 0))
    else:
        per, up = {}, {}
        for s in {x[0] for x in done}:
            a = book.n[s, h].copy()
            for x in done:
                if x[0] == s:
                    a[x[2] - book.first[s]] = np.nan
            a = a[np.isfinite(a)]
            per[s], up[s] = a.mean(), (a > 0).mean()
        base = np.array([per[x[0]] for x in done])
        base_up = float(np.mean([up[x[0]] for x in done]))
    btc = np.array([book.at("BTC", x[2], h) for x in done])
    new = np.array([x[1] >= split for x in done])
    m = lambda a: round(float(np.mean(a)), 2) if len(a) else None
    b = R["range"]
    top = np.sort(net)[::-1]
    r = dict(hold=h, n=n, weeks=len(np.unique(wk)), coins=len({x[0] for x in done}), not_finished=open_, net=m(net), median=round(float(np.median(net)), 2),
             up_pct=round(100 * float((net > 0).mean())), base=m(base), base_up_pct=round(100 * base_up), diff=m(net - base), bitcoin=m(btc[np.isfinite(btc)]),
             range=boot(net, wk, b["draws"], b["seed"]), diff_range=boot(net - base, wk, b["draws"], b["seed"]),
             older=dict(n=int((~new).sum()), net=m(net[~new]), base=m(base[~new])), newer=dict(n=int(new.sum()), net=m(net[new]), base=m(base[new])),
             no_best=m(top[1:]), no_best5pct=m(top[max(1, round(n * .05)):]), t=round(t_week(net - base, wk), 2))
    return r, (done, base)


def luck(raw, book, draws, seed):
    """The best score the 15 tests reach when every event week is moved to a random other week (events of one week stay together). Returns the draws, biggest score each."""
    rng, best, plan = np.random.default_rng(seed), np.full(draws, -9.0), []
    for (fam, h), pack in raw.items():
        if pack is None:
            continue
        done, base = pack
        if len(done) < 3:
            continue
        syms = [x[0] for x in done]
        lens = np.array([len(book.n[s, h]) for s in syms])
        big = np.full((len(done), lens.max()), np.nan)
        for i, s in enumerate(syms):
            big[i, :lens[i]] = book.n[s, h]
        pos = np.array([x[2] - book.first[x[0]] for x in done])
        plan.append((big, lens, pos, np.unique([week(x[2]) for x in done], return_inverse=True)[1], base))
    for j in range(draws):
        slide = rng.integers(0, 10 ** 6, 5000)
        for big, lens, pos, k, base in plan:
            p = (pos + 7 * slide[k]) % lens
            x = big[np.arange(len(pos)), p]
            ok = np.isfinite(x)
            best[j] = max(best[j], t_week((x - base)[ok], k[ok]))
    return best


def marks(r, bar):
    if not r["n"]:
        return [False] * 6
    a, b = r["older"], r["newer"]
    both = all(p["net"] is not None and p["net"] > 0 and p["net"] > p["base"] for p in (a, b))
    return [r["n"] >= 30 and r["weeks"] >= 20, r["net"] > 0, both, r["range"][0] is not None and r["range"][0] > 0, r["no_best"] is not None and r["no_best"] > 0, r["t"] > bar]


def rank(a):
    """Ranks inside one coin, middle 0, spread 1; nan stays nan; equal values share a rank."""
    ok = np.isfinite(a)
    out = np.full(len(a), np.nan)
    if ok.sum() < 30:
        return out
    _, k, n = np.unique(a[ok], return_inverse=True, return_counts=True)
    r = (np.cumsum(n) - (n - 1) / 2)[k]
    out[ok] = (r - r.mean()) / r.std() if r.std() else np.nan
    return out


def panel(coins, own):
    """[(symbol, first day, x, return, size)] on each coin's own calendar."""
    out = []
    for s in own:
        c = coins.get(s)
        if c is None or np.isfinite(c.v).sum() < 60:
            continue
        x, y = np.full(len(c.v), np.nan), np.full(len(c.v), np.nan)
        x[1:] = np.diff(np.log(c.v + 1))
        y[1:] = c.c[1:] / c.c[:-1] - 1
        out.append((s, c.first, rank(x), rank(y), rank(np.abs(y))))
    return out


def corr(p, lag, which, lo=None, hi=None, slide=0):
    """Pooled rank tie between views on day D and the coin's day D + lag. which: 3 = return, 4 = its size."""
    a = b = ab = 0.0
    n = 0
    for row in p:
        x, y, L = row[2], row[which], len(row[2])
        if slide:
            k = slide % L
            x = np.roll(x, min(max(k, 14), L - 14))
        i = np.arange(max(0, -lag), min(L, L - lag))
        if lo is not None:
            i = i[(row[1] + i >= lo) & (row[1] + i < hi)]
        u, v = x[i], y[i + lag]
        ok = np.isfinite(u) & np.isfinite(v)
        u, v = u[ok], v[ok]
        ab, a, b, n = ab + u @ v, a + u @ u, b + v @ v, n + len(u)
    return (float(ab / (a * b) ** .5) if a * b > 0 else 0.0), n


def lead_lag(p, R, split, draws=500, seed=1226):
    lo, hi = R["lead_lag"]["lags"]
    lags = list(range(lo, hi + 1))
    rng = np.random.default_rng(seed)
    big = [max(abs(corr(p, k, w, slide=int(s))[0]) for k in lags for w in (3, 4)) for s in rng.integers(14, 10 ** 6, draws)]
    band = float(np.percentile(big, 95))
    rows = []
    for k in lags:
        r = dict(lag=k)
        for name, w in (("ret", 3), ("size", 4)):
            c, n = corr(p, k, w)
            old, new = corr(p, k, w, 0, split)[0], corr(p, k, w, split, 10 ** 7)[0]
            r[name] = dict(c=round(c, 3), older=round(old, 3), newer=round(new, 3), out=bool(abs(c) > band and old * new > 0 and c * old > 0))
            r["n"] = n
        rows.append(r)
    return dict(band=round(band, 3), rows=rows, coins=[x[0] for x in p])


def shares(coins, evs, R):
    S = R["shares"]
    out = {}
    for name, a, b in (("before", -S["days"], 0), ("after", 0, S["days"])):
        hit, base, by, wk = [], [], {}, []
        for s, d, _ in evs:
            c = coins[s]
            m = c.close(d + b) / c.close(d + a) - 1
            if not np.isfinite(m):
                continue
            if s not in by:
                skip = {x[1] for x in evs if x[0] == s}
                ds = [k for k in range(c.first + S["days"], c.last - S["days"] + 1) if k not in skip and np.isfinite(c.v[k - c.first])]
                q = np.array([c.close(k + b) / c.close(k + a) - 1 for k in ds])
                by[s] = float((np.abs(q[np.isfinite(q)]) >= S["move"]).mean())
            hit.append(100.0 * (abs(m) >= S["move"]))
            base.append(100 * by[s])
            wk.append(week(d))
        n = len(hit)
        out[name] = dict(n=n, weeks=len(set(wk)), pct=round(float(np.mean(hit))), base_pct=round(float(np.mean(base))), range=boot(hit, wk, R["range"]["draws"], R["range"]["seed"])) if n else dict(n=0)
    return out


def path(coins, evs):
    """Average day return around the event, -7 to +7 (a picture, not a test)."""
    out = []
    for k in range(-7, 8):
        r = [coins[s].close(d + k) / coins[s].close(d + k - 1) - 1 for s, d, _ in evs]
        r = [x for x in r if np.isfinite(x)]
        out.append(round(100 * float(np.mean(r)), 2) if r else None)
    return out


def load_coins(views):
    """views: {page title: {day: count}}"""
    R, out = rules(), {}
    pages = {**R["coins_own_page"], **R["coins_joke_page"]}
    idx = loader.listed()
    v2 = idx.get("SAFEMOON", {}).get("first", 0) // DAY
    for s, m in idx.items():
        if m["kind"] != "meme" and s != "BTC":
            continue
        b = loader.bars(s, "1d")
        if not b:
            continue
        v = views.get(pages.get(s), {})
        if s == "SAFEMOON1":
            v = {d: x for d, x in v.items() if d < v2}
        out[s] = Coin(s, b, m["dead"], m.get("close_only", False), v)
    return out


def added_after(coins, evs, R):
    """Not in rules.json: two checks written after the first results, to read them right.
    clean_before = the 3 days that END the day before the jump, so the jump day itself is out.
    twins = the 3 days after a view jump beside the 3 days after the 10 days of the same coin with the most alike move that day and no jump."""
    S, out = R["shares"], {}
    big = lambda c, a, b: abs(c.close(b) / c.close(a) - 1)
    hit, base, wk, h2, tw, w2, same, moved = [], [], [], [], [], [], [], []
    for s, d, _ in evs:
        c = coins[s]
        near = {x[1] + k for x in evs if x[0] == s for k in range(-3, 4)}
        ds = [k for k in range(c.first + 4, c.last - 3) if k not in near and np.isfinite(c.v[k - c.first])]
        q = big(c, d - 4, d - 1)
        if np.isfinite(q):
            p = np.array([big(c, k - 4, k - 1) for k in ds])
            hit.append(100.0 * (q >= S["move"])), base.append(100 * float((p[np.isfinite(p)] >= S["move"]).mean())), wk.append(week(d))
        day0, q = big(c, d - 1, d), big(c, d, d + 3)
        if np.isfinite(day0):
            m = np.array([big(c, k - 1, k) for k in ds])
            same.append(100.0 * (day0 >= .10)), moved.append(100 * float((m[np.isfinite(m)] >= .10).mean()))
            if np.isfinite(q):
                near10 = sorted((abs(x - day0), k) for x, k in zip(m, ds) if np.isfinite(x))[:10]
                a = [big(c, k, k + 3) for _, k in near10]
                h2.append(100.0 * (q >= S["move"])), tw.append(100 * float(np.mean([x >= S["move"] for x in a if np.isfinite(x)]))), w2.append(week(d))
    r = lambda x: round(float(np.mean(x)))
    b = R["range"]
    out["clean_before"] = dict(n=len(hit), pct=r(hit), base_pct=r(base), diff_range=boot(np.subtract(hit, base), wk, b["draws"], b["seed"]))
    out["jump_day"] = dict(n=len(same), pct=r(same), base_pct=r(moved), words="days with a move of 10% or more")
    out["twins"] = dict(n=len(h2), pct=r(h2), twin_pct=r(tw), diff_range=boot(np.subtract(h2, tw), w2, b["draws"], b["seed"]))
    return out
