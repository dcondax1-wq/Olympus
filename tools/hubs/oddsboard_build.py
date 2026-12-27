"""Data hub "Odds board" (wave 12-26, lane d-odds): what the crowd on Kalshi pays for the next Fed meetings, inflation, unemployment, jobs and the
Nasdaq-100 at year end, next to how often each thing really happened, and how good the crowd has been.

  ask      six open questions. A yes contract at 88 cents = the crowd says 88 in 100. Middle of the best bid and ask; a quote wider than 8 cents is
           not used. "Above x" ladders are made to fall in order (weighted least squares), then cut into three answers: lower, same, higher than the
           last print. Same = the same published decimal (inflation, unemployment), within 25,000 (jobs), within 1% (Nasdaq-100).
  days     the same three numbers at midnight ET on each of the last 90 days.
  base     how often it really went lower / same / higher than the time before: Fed meetings since 2023, inflation since 2022, unemployment since 2021
           and jobs since 2023, as first published (the numbers Kalshi settled on); NQ futures daily closes since 2021 over the same number of days.
  record   every settled Fed, inflation, unemployment and jobs question: the crowd's price at midnight ET before the news against what happened.
           Written once per event and kept, so a nightly run only asks for the new ones.
  nq       NQ futures 8:30 to 8:35 and 8:30 to 4 PM ET after a print above, in or below the crowd's top answer (data/NQ_5m.csv), with every other
           weekday at the same clock time as the base rate. p = 4,000 shuffles of the labels.

    python -X utf8 tools/hubs/oddsboard_build.py             # nightly: about 25 small public GETs (the first run asks for every settled one)
    python -X utf8 tools/hubs/oddsboard_build.py --offline   # no network: keep the crowd's numbers on file, redo NQ

Public market data only: no key, no login, no order. Source: Kalshi public API. Checked by tests/test_w26_d-odds.py.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "oddsboard.json")
ET = ZoneInfo("America/New_York")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
K = "https://api.elections.kalshi.com/trade-api/v2"
GAP, WIDE, DAYS = 0.6, 0.08, 90
SERIES = {"fed": "KXFEDDECISION", "cpi": "KXCPIYOY", "u3": "KXU3", "jobs": "KXPAYROLLS"}
_last, _dead = [0.0], [0]


class Down(Exception):
    """nothing at all comes back: stop at once, the last good board stays (waiting it out took over 4 minutes a night)"""


def http(url: str, tries: int = 9):
    """GET as JSON; 429 and 5xx wait and try again, 403 / 404 are taken as a no"""
    for i in range(tries):
        time.sleep(max(0.0, _last[0] + GAP - time.monotonic()))
        _last[0] = time.monotonic()
        h = {"User-Agent": UA, "Accept": "application/json"}
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as r:
                d = json.loads(r.read())
            _dead[0] = 0
            return d
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404):
                _dead[0] = 0
                return None
        except (OSError, ValueError):
            pass
        time.sleep(1.2 * (i + 1))
    _dead[0] += 1
    if _dead[0] >= 2:                                       # two questions in a row, nine tries each
        raise Down(url.split("?")[0])
    return None


def kal(path: str, **q):
    return http(K + path + ("?" + urllib.parse.urlencode(q) if q else ""))


def ts(s: str) -> int:
    return int(dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def mid(bid, ask):
    """(price, weight) from the best bid and ask in $, None when nobody makes a real market"""
    b, a = f(bid), f(ask)
    if a is None or a <= 0 or (b or 0) >= 1:
        return None
    b = b or 0.0
    w = a - b
    return None if w > WIDE + 1e-9 or w < 0 else ((a + b) / 2, 1 / (w + 0.01) ** 2)


def fall(p, w):
    """weighted least squares fit that never rises (pool adjacent violators): P(above x) can only fall as x climbs"""
    out = []
    for v, k in zip(p, w):
        out.append([v, k, 1])
        while len(out) > 1 and out[-2][0] < out[-1][0]:
            b, a = out.pop(), out.pop()
            out.append([(a[0] * a[1] + b[0] * b[1]) / (a[1] + b[1]), a[1] + b[1], a[2] + b[2]])
    return [v for v, _, n in out for _ in range(n)]


def ladder(q):
    """{strike: (price, weight)} -> [(strike, P(above strike))], strikes going up"""
    ks = sorted(q)
    return list(zip(ks, fall([q[k][0] for k in ks], [q[k][1] for k in ks]))) if ks else []


def above(L, x):
    """P(above x): on a strike as quoted, between two strikes a straight line, outside the ladder None"""
    ks = [k for k, _ in L]
    if not L or x < ks[0] - 1e-9 or x > ks[-1] + 1e-9:
        return None
    i = bisect.bisect_left(ks, x - 1e-9)
    if abs(ks[i] - x) < 1e-9:
        return L[i][1]
    (a, p), (b, r) = L[i - 1], L[i]
    return p + (r - p) * (x - a) / (b - a)


def three(L, lo, hi):
    """[lower, same, higher] from a ladder: same = above lo and not above hi"""
    a, b = above(L, lo), above(L, hi)
    if L and a is None:
        a = 1.0 if lo < L[0][0] and L[0][1] > 0.97 else 0.0 if lo > L[-1][0] and L[-1][1] < 0.03 else None
    if L and b is None:
        b = 0.0 if hi > L[-1][0] and L[-1][1] < 0.03 else None
    return None if a is None or b is None else [round(1 - a, 4), round(a - b, 4), round(b, 4)]


def bins(L):
    """the ladder as separate answers: [(low, high, p)], None = open end"""
    if not L:
        return []
    o = [(None, L[0][0], 1 - L[0][1])] + [(L[i][0], L[i + 1][0], L[i][1] - L[i + 1][1]) for i in range(len(L) - 1)] + [(L[-1][0], None, L[-1][1])]
    return [(a, b, round(p, 4)) for a, b, p in o]


def fed_side(m) -> int:
    s = (m.get("yes_sub_title") or m.get("title") or "").lower()
    if "maintain" in s or "0bps" in s.split() or "no c" in s:            # "Hike 0bps" and "No cut/hike" were the older words for a hold
        return 0
    return -1 if "cut" in s else 1 if "hike" in s else 0


def norm(v):
    s = sum(v)
    return [round(x / s, 4) for x in v] if s > 0 else None


# ------------------------------------------------------------------------------------------------ settled questions
def night(m, hist: bool):
    """best bid / ask at the last midnight ET before the market closed"""
    c = ts(m["close_time"])
    q = {"start_ts": c - 3 * 86400, "end_ts": c, "period_interval": 1440}
    if hist:
        r = (kal("/historical/markets/%s/candlesticks" % m["ticker"], **q) or {}).get("candlesticks", [])
    else:
        r = ((kal("/markets/candlesticks", market_tickers=m["ticker"], **q) or {}).get("markets") or [{}])[0].get("candlesticks", [])
    r = [x for x in r if x["end_period_ts"] < c]
    if not r:
        return None
    g = lambda d: d.get("close_dollars", d.get("close"))  # noqa: E731
    return mid(g(r[-1]["yes_bid"]), g(r[-1]["yes_ask"]))


NEAR = {"cpi": 0.31, "u3": 0.21, "jobs": 150500}
SHUT = {"2025-09", "2025-10"}                               # the government was closed: late or no release, the market's close is not the release


def ym(e: str) -> str:
    return dt.datetime.strptime(re.search(r"\d\d[A-Z]{3}", e).group(0), "%y%b").strftime("%Y-%m")


def prints(ms) -> dict:
    """{month: the number as first published}, from what Kalshi settled on; jobs in thousands"""
    o = {}
    for m in ms:
        v = f(re.sub(r"[%,]", "", m.get("expiration_value") or ""))
        if v is None:                                       # one month says "Above 3.3%"
            y = re.match(r"Above ([\d.]+)%", m.get("expiration_value") or "")
            v = round(f(y.group(1)) + 0.1, 1) if y else None
        e = ym(m["event_ticker"])
        if v is not None and e not in SHUT:
            o[e] = v / 1000 if "ROLLS" in m["event_ticker"] else v
    return o


def near(q, e, M):
    """the strikes worth asking for: those around the print BEFORE this one (known in advance), so 1,900 requests become 800"""
    S = M.get(q)
    if q == "fed" or not S:
        return None
    m = back(ym(e), 1)
    x = next((S[k] for k in (m, back(m, 1), back(m, 2)) if k in S), None)
    return None if x is None else (x * (1000 if q == "jobs" else 1), NEAR[q])


def settled(old: list, M: dict, log=print, save=None) -> list:
    """one row per settled event: {q, e, t (close, epoch), k: [[strike or side, price, result]]}; events already on file are not asked again"""
    have = {r["e"]: r for r in old}
    for q, s in SERIES.items():
        ms = [(m, True) for m in (kal("/historical/markets", series_ticker=s, limit=1000) or {}).get("markets", [])]
        ms += [(m, False) for m in (kal("/markets", series_ticker=s, status="settled", limit=1000) or {}).get("markets", [])]
        ev: dict = {}
        for m, h in ms:
            if m.get("result") in ("yes", "no"):
                ev.setdefault(m["event_ticker"], {})[m["ticker"]] = (m, h)
        if q != "fed":
            M[q] = prints([m for m, _ in ms])
        for e, group in sorted(ev.items(), reverse=True):
            if e in have or e == "FEDDECISION-24JAN" or q != "fed" and ym(e) in SHUT:       # a duplicate of the Jan 31 meeting that closed before it
                continue
            rows, box = [], near(q, e, M)
            for m, h in group.values():
                x = fed_side(m) if q == "fed" else f(m.get("floor_strike"))
                if q == "fed" and ">" in (m.get("yes_sub_title") or "") and m["result"] == "no" or q != "fed" and (not box or x is None or abs(x - box[0]) > box[1]):
                    continue                                # the jumbo moves traded at 1 cent; they are asked for only where one came
                p = night(m, h)
                if x is not None and p and (q == "fed" or m.get("strike_type", "greater").startswith("greater")):
                    rows.append([x, round(p[0], 4), int(m["result"] == "yes"), round(p[1], 1)])
            c = max(ts(m["close_time"]) for m, _ in group.values())
            have[e] = {"q": q, "e": e, "t": c, "k": sorted(rows, key=lambda r: r[0])}
            if save:
                save(list(have.values()))
        log(q, len(ev), "settled events")
    return sorted(have.values(), key=lambda r: r["t"])


def judge(r):
    """the crowd's top answer against what happened: {top, p, hit, side (-1 below / 0 / +1 above the top answer)}; None when the row cannot say"""
    if r["q"] == "fed":
        s = {x: [0.0, 0] for x in (-1, 0, 1)}
        for x, p, y, _ in r["k"]:
            s[x][0] += p
            s[x][1] |= y
        if sum(y for _, y in s.values()) != 1 or not 0.8 < sum(p for p, _ in s.values()) < 1.25:
            return None
        top = max(s, key=lambda x: s[x][0])
        act = next(x for x in s if s[x][1])
        return {"top": top, "p": s[top][0] / sum(p for p, _ in s.values()), "hit": int(act == top), "side": (act > top) - (act < top)}
    L = ladder({x: (p, w) for x, p, _, w in r["k"]})
    if len(L) < 3:
        return None
    B = bins(L)
    yes = [x for x, _, y, _ in r["k"] if y]
    no = [x for x, _, y, _ in r["k"] if not y]
    if yes and no and max(yes) > min(no):
        return None
    act = (bisect.bisect_right([x for x, _ in L], max(yes)) if yes else 0)
    top = max(range(len(B)), key=lambda i: B[i][2])
    return {"top": top, "p": B[top][2], "hit": int(act == top), "side": (act > top) - (act < top)}


def record(rows: list) -> dict:
    """how right the crowd was: its top answer by question, and every price against what happened"""
    out = {}
    for q in SERIES:
        j = [x for x in (judge(r) for r in rows if r["q"] == q) if x]
        if j:
            out[q] = {"n": len(j), "hit": sum(x["hit"] for x in j), "said": round(float(np.mean([x["p"] for x in j])), 3)}
    prices = []
    for r in rows:
        if r["q"] != "fed":
            prices += [(p, y) for _, p, y, _ in r["k"]]
        else:                                               # the Fed counts as three answers: a jumbo cut is a cut
            prices += [(min(1.0, sum(p for x, p, _, _ in r["k"] if x == s)), max((y for x, _, y, _ in r["k"] if x == s), default=0)) for s in (-1, 0, 1)]
    pts = np.array(prices, float).reshape(-1, 2)
    cal = []
    for a, b in ((0, .05), (.05, .2), (.2, .4), (.4, .6), (.6, .8), (.8, .95), (.95, 1.01)):
        m = (pts[:, 0] >= a) & (pts[:, 0] < b)
        if m.sum():
            cal.append({"lo": a, "hi": min(b, 1), "n": int(m.sum()), "said": round(float(pts[m, 0].mean()), 3), "was": round(float(pts[m, 1].mean()), 3)})
    return {"by": out, "cal": cal, "events": len(rows), "prices": int(len(pts)), "from": min((r["t"] for r in rows), default=0)}


# ------------------------------------------------------------------------------------------------ history and NQ
def back(m: str, n: int) -> str:
    y, k = int(m[:4]), int(m[5:]) - 1 - n
    return "%04d-%02d" % (y + k // 12, k % 12 + 1)


def moves(M: dict, tol: float) -> dict:
    """how often the next month came in lower / same / higher"""
    d = [round(v - M[back(m, 1)], 6) for m, v in M.items() if back(m, 1) in M]
    n = len(d)
    return {"n": n, "v": [round(sum(x < -tol for x in d) / n, 3), round(sum(abs(x) <= tol for x in d) / n, 3), round(sum(x > tol for x in d) / n, 3)], "from": min(M)}


def nq5():
    """{date: {HH:MM: (open, close)}} of NQ 5-minute bars, New York time, 8:30 to 15:55"""
    o: dict = {}
    with open(os.path.join(ROOT, "data", "NQ_5m.csv"), encoding="utf-8") as h:
        for r in csv.DictReader(h):
            t = dt.datetime.fromtimestamp(int(r["time"]), ET)
            if t.weekday() < 5 and (8, 30) <= (t.hour, t.minute) < (16, 0):
                o.setdefault(t.strftime("%Y-%m-%d"), {})[t.strftime("%H:%M")] = (float(r["open"]), float(r["close"]))
    return o


def side_study(rows: list, bars: dict, seed: int = 7) -> dict:
    """NQ after a number above / in / below the crowd's top answer. Inflation only and jobs only: a hot and a cold number are not the same news"""
    def mv(d):
        b = bars.get(d, {})
        if "08:30" not in b or "15:55" not in b:
            return None
        o = b["08:30"][0]
        return 100 * (b["08:30"][1] / o - 1), 100 * (b["15:55"][1] / o - 1)

    def cell(v):
        v = [x for x in v if x]
        return {"n": len(v), **({"up5": round(100 * np.mean([a > 0 for a, _ in v])), "avg5": round(float(np.mean([a for a, _ in v])), 3), "size5": round(float(np.mean([abs(a) for a, _ in v])), 3),
                                 "upd": round(100 * np.mean([b > 0 for _, b in v])), "avgd": round(float(np.mean([b for _, b in v])), 3)} if v else {})}
    out, used = {}, set()
    for q in ("cpi", "jobs"):
        S = {-1: [], 0: [], 1: []}
        for r in rows:
            j = judge(r) if r["q"] == q else None
            d = dt.datetime.fromtimestamp(r["t"], ET).strftime("%Y-%m-%d")
            used.add(d) if r["q"] in ("cpi", "jobs", "u3") else None
            if j and mv(d):
                S[j["side"]].append(mv(d))
        lo, hi = [a for a, _ in S[-1]], [a for a, _ in S[1]]
        o = {"below": cell(S[-1]), "in": cell(S[0]), "above": cell(S[1])}
        if len(lo) > 2 and len(hi) > 2:
            rng, a = np.random.default_rng(seed), np.array(lo + hi)
            real = abs(np.mean(lo) - np.mean(hi))
            c = 0
            for _ in range(4000):
                x = rng.permutation(a)
                c += abs(x[:len(lo)].mean() - x[len(lo):].mean()) >= real - 1e-12
            o["p"] = round((c + 1) / 4001, 4)
        out[q] = o
    a0 = dt.datetime.fromtimestamp(min((r["t"] for r in rows), default=0), ET).strftime("%Y-%m-%d")
    out["usual"] = cell([mv(d) for d in bars if d not in used and d >= a0])
    return out


def ndx_base(n: int) -> dict:
    """NQ daily closes since 2021: how often the next n trading days ended more than 1% lower / within 1% / more than 1% higher"""
    with open(os.path.join(ROOT, "data", "NQ_1d.csv"), encoding="utf-8") as h:
        c = [float(r["close"]) for r in csv.DictReader(h)]
    m = [100 * (c[i + n] / c[i] - 1) for i in range(len(c) - n)]
    return {"n": len(m), "v": [round(sum(x < -1 for x in m) / len(m), 3), round(sum(abs(x) <= 1 for x in m) / len(m), 3), round(sum(x > 1 for x in m) / len(m), 3)], "from": "2021", "days": n, "q": [round(float(x), 2) for x in np.percentile(m, [10, 90])]}


def middle(B: list, share: float = 0.8):
    """the range that holds the middle `share` of the crowd's money, a straight line inside a range; an open end counts as 500 points wide"""
    B = [(a if a is not None else b - 500, b if b is not None else a + 500, p) for a, b, p in B]
    tot, out = sum(p for *_, p in B), []
    for t in ((1 - share) / 2, (1 + share) / 2):
        c = 0.0
        for a, b, p in B:
            if c + p / tot >= t - 1e-12:
                out.append(round(a + (b - a) * (t - c) * tot / p))
                break
            c += p / tot
    return out


def trading_days(a: dt.date, b: dt.date) -> int:
    """weekdays after a up to b, Christmas out"""
    return sum((a + dt.timedelta(i)).weekday() < 5 and (a + dt.timedelta(i)).strftime("%m-%d") not in ("12-25", "01-01") for i in range(1, (b - a).days + 1))


# ------------------------------------------------------------------------------------------------ the six open questions
def quote_map(ms, q):
    """live quotes -> what three() reads: a ladder {strike: (p, w)} or the Fed's three sides"""
    if q == "fed":
        return {m["ticker"]: (fed_side(m), mid(m["yes_bid_dollars"], m["yes_ask_dollars"])) for m in ms}
    return {m["ticker"]: (f(m.get("floor_strike")), mid(m["yes_bid_dollars"], m["yes_ask_dollars"])) for m in ms}


def fed3(Q):
    v = [0.0, 0.0, 0.0]
    for x, p in Q.values():
        if p:
            v[x + 1] += p[0]
    return norm(v) if 0.75 < sum(v) < 1.3 else None


def year3(ms, get, ref):
    """the year-end question is sold in ranges: add the ranges up, split a range that crosses a line by its share"""
    lo, hi, v, tot = ref * 0.99, ref * 1.01, [0.0, 0.0, 0.0], 0.0
    for m in ms:
        p = get(m)
        a, b = f(m.get("floor_strike")), f(m.get("cap_strike"))
        if not p or p[0] <= 0.005:                          # offered at 1 cent, no bid: nobody believes it
            continue
        a = a if a is not None else (b or 0) - 500
        b = b if b is not None else a + 500
        w, tot = max(b - a, 1e-9), tot + p[0]
        v[0] += p[0] * max(0, min(b, lo) - a) / w if a < lo else 0
        v[2] += p[0] * max(0, b - max(a, hi)) / w if b > hi else 0
        v[1] += p[0] * max(0, min(b, hi) - max(a, lo)) / w
    return norm(v) if 0.6 < tot < 1.5 else None


def live(M: dict, log=print) -> list:
    out, now = [], int(time.time())
    month = lambda e: dt.datetime.strptime(re.search(r"(\d\d[A-Z]{3})", e).group(1), "%y%b")  # noqa: E731

    def opened(s):
        g: dict = {}
        for m in (kal("/markets", series_ticker=s, status="open", limit=1000) or {}).get("markets", []):
            g.setdefault(m["event_ticker"], []).append(m)
        return sorted(g.items(), key=lambda q: q[1][0]["close_time"])

    def add(kid, q, e, ms, three_of, base, last, extra=None):
        Q = quote_map(ms, q)
        v = three_of({t: (x, p) for t, (x, p) in Q.items()})
        if not v:
            log(kid, "no real market right now")
            return
        days = []
        T = list(Q)
        got: dict = {}
        for i in range(0, len(T), 40):
            r = kal("/markets/candlesticks", market_tickers=",".join(T[i:i + 40]), start_ts=now - DAYS * 86400, end_ts=now, period_interval=1440) or {}
            for m in r.get("markets", []):
                for c in m.get("candlesticks", []):
                    got.setdefault(c["end_period_ts"], {})[m.get("market_ticker") or m.get("ticker")] = mid(c["yes_bid"].get("close_dollars"), c["yes_ask"].get("close_dollars"))
        for t in sorted(got):
            if t > now:
                continue
            w = three_of({k: (Q[k][0], p) for k, p in got[t].items() if k in Q})
            if w:
                days.append([dt.datetime.fromtimestamp(t - 60, ET).strftime("%Y-%m-%d"), *w])
        close = ts(ms[0]["close_time"])
        out.append({"id": kid, "q": q, "e": e, "v": v, "base": base, "last": last, "close": dt.datetime.fromtimestamp(close, ET).strftime("%Y-%m-%dT%H:%M"),
                    "traded": round(sum(f(m.get("volume_fp")) or 0 for m in ms)), "days": days, **(extra or {})})

    def lad(lo, hi):
        return lambda Q: three(ladder({x: p for x, p in Q.values() if x is not None and p}), lo, hi)

    done = M.get("fed_base")
    for i, (e, ms) in enumerate(opened(SERIES["fed"])[:2]):
        add("fed%d" % (i + 1), "fed", e, ms, fed3, done, None, {"m": month(e).strftime("%Y-%m"), "split": sorted([[m["yes_sub_title"], round((mid(m["yes_bid_dollars"], m["yes_ask_dollars"]) or (0,))[0], 3)] for m in ms], key=lambda r: -r[1])})
    for kid, tol in (("cpi", 0.05), ("u3", 0.05), ("jobs", 25)):
        ev = opened(SERIES[kid])
        S = M.get(kid)
        if not ev or not S:
            continue
        e, ms = ev[0]
        lm = max(S)
        x = S[lm]
        lo, hi = (round(x - 0.1, 1), x) if kid != "jobs" else ((x - 25) * 1000, (x + 25) * 1000)
        L = ladder({f(m.get("floor_strike")): p for m in ms if (p := mid(m["yes_bid_dollars"], m["yes_ask_dollars"])) and f(m.get("floor_strike")) is not None})
        add(kid, kid, e, ms, lad(lo, hi), moves(S, tol), {"m": lm, "x": x}, {"m": month(e).strftime("%Y-%m"), "bins": bins(L)})
    ev = opened("KXNASDAQ100Y")
    past = [m for m in (kal("/markets", series_ticker="KXNASDAQ100", status="settled", limit=200) or {}).get("markets", []) if f(m.get("expiration_value"))]
    if ev and past:
        z = max(past, key=lambda m: m["close_time"])
        ref, day = f(z["expiration_value"]), dt.datetime.fromtimestamp(ts(z["close_time"]), ET).date()
        e, ms = ev[0]
        by = {m["ticker"]: m for m in ms}
        end = dt.datetime.fromtimestamp(ts(ms[0]["close_time"]), ET).date()
        n = max(1, trading_days(day, end))
        B = sorted(([f(m.get("floor_strike")), f(m.get("cap_strike")), round(p[0], 4)] for m in ms if (p := mid(m["yes_bid_dollars"], m["yes_ask_dollars"])) and p[0] > 0.005), key=lambda r: r[0] or 0)
        add("ndx", "ndx", e, ms, lambda Q: year3([by[t] for t in Q], lambda m: Q[m["ticker"]][1], ref), ndx_base(n), {"m": day.isoformat(), "x": ref}, {"m": end.isoformat(), "bins": B, "rng": middle(B)})
    return out


NAME = {"fed1": "the Fed", "fed2": "the Fed", "cpi": "inflation", "u3": "unemployment", "jobs": "jobs", "ndx": "the Nasdaq-100"}


def headline(ask: list) -> str:
    """the answer the crowd is surest of among the next Fed meeting and the next prints"""
    a = next((x for x in ask if x["id"] == "fed1"), None)
    if not a:
        return "The crowd's prices are on the board."
    w = ["cuts", "holds", "raises rates"][int(np.argmax(a["v"]))]
    m = dt.datetime.strptime(a["m"], "%Y-%m").strftime("%B")
    b = a["base"]
    return "The crowd says %d in 100 that the Fed %s in %s. It did that at %d of the last %d meetings." % (round(100 * max(a["v"])), w, m, round(b["v"][int(np.argmax(a["v"]))] * b["n"]), b["n"])


def main(argv=None) -> int:
    try:
        return run(argv)
    except Down as e:
        print("Kalshi did not answer, the last good board stays:", e)
        return 0 if os.path.isfile(OUT) else 1


def run(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args(argv)
    try:
        old = json.load(open(OUT, encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    part = OUT + ".part"                                    # the first run asks for ~1,900 settled prices: what is in is never asked twice
    try:
        rows = json.load(open(part, encoding="utf-8"))
    except (OSError, ValueError):
        rows = old.get("settled", [])
    r = dict(old)
    if not a.offline:
        def save(x):
            json.dump(x, open(part, "w", encoding="utf-8"))
        M: dict = {}
        rows = settled(rows, M, save=save)
        fed = [j for j in ((x, judge(x)) for x in rows if x["q"] == "fed")]
        act = [next((k[0] for k in x["k"] if k[2]), None) for x, _ in fed]
        act = [x for x in act if x is not None]
        M2 = {**M, "fed_base": {"n": len(act), "v": [round(sum(x == s for x in act) / max(1, len(act)), 3) for s in (-1, 0, 1)], "from": dt.datetime.fromtimestamp(min((x["t"] for x, _ in fed), default=0), ET).strftime("%Y-%m")}}
        ask = live(M2)
        if len(ask) >= 4:
            r.update(ask=ask, asof=dt.datetime.now(ET).strftime("%Y-%m-%dT%H:%M"), headline=headline(ask))
        else:
            print("only %d open questions answered: the board on file stays" % len(ask))
        r["months"] = {k: dict(sorted(v.items())[-14:]) for k, v in M.items() if v}
    r["settled"] = rows
    r["record"] = record(rows)
    r["nq"] = side_study(rows, nq5())
    r["src"] = "Kalshi public market data (no login), which settles on the Fed's and the Bureau of Labor Statistics' own releases; NQ futures 5-minute and daily bars"
    if not r.get("ask"):
        print("no board yet: run once with a connection")
        return 1
    s = json.dumps(r, separators=(",", ":"))
    open(OUT, "w", encoding="utf-8").write(s)
    if os.path.exists(part):
        os.remove(part)
    print(r["headline"])
    print({x["id"]: (x["v"], x["base"]["v"], x["base"]["n"], len(x["days"])) for x in r["ask"]})
    print(r["record"], r["nq"], len(s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
