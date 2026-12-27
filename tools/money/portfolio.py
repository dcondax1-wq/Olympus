#!/usr/bin/env python3
"""SPIDER PICKS (owner 2026-12-21: "the stocks I need to be good ... It shouldn't be paper. You can have a paper background, like in the
background learning and seeing what the results would be, but I need accurate data of what the spiders are thinking").

Real tickers the owner may buy himself in his own brokerage, each with: a buy zone, a stop, a target (as % of the entry price), the horizon,
a suggested weight (% of an investing account, at most 10% a pick) and the risk to the stop, a conviction 0-100 and WHY, with the exact
data behind it (spider, source, date, the actual number, the spider's graded hit rate and n, or the stock lab's tested factor record).
We never place orders and never connect a broker. In the background every pick is followed on paper (end-of-day closes) as proof:
"Followed every pick since <date>: +x% vs QQQ +y%, n picks, win rate z%". Picks can lose money · every pick has a stop.

    python -X utf8 tools/money/portfolio.py                        real run -> tools/web_public/nq/hubs/portfolio.json
    python -X utf8 tools/money/portfolio.py --fixture --out x.json  offline: the bundled samples + synthetic closes
    python -X utf8 tools/money/portfolio.py --selftest

Reads
  nq/hubs/spider_signals.json (the spiders, v1: signals + graded records + lessons; hit rates / strength / weight may be 0-1 or 0-100),
  money/stock_factors.json (the stock lab, v1: walk-forward factor tests + current ranks; status "pending_prices" = the picks it backs
  say "not price-tested yet"), the earnings / rates / intermarket / research / edge / crawler hubs (risk notes and context only: they have
  no graded direction record), and its own last file (the ledger: a pick is never rewritten once entered).
  Missing inputs = "no pick yet", never invented picks; the samples are used only with --fixture.
Prices (end of day only, never real time, never Yahoo, never a CFD, never a browser disguise or a way around a block)
  NQ / ES = data/NQ_1d.csv, data/ES_1d.csv (TradingView NQ1!/ES1! futures exports) - also the benchmark.
  stocks / ETFs (the picks' own closes + QQQ, the benchmark) = Tiingo's free API (api.tiingo.com; the network proxy adds the owner's key:
  we send "Authorization: Token PROXY"), then the Nasdaq historical-quotes JSON (honest UA), then Stooq's CSV (now a bot check: fails
  gracefully). At most 25 requests a night, 1 s apart, 90 days per ticker, nothing cached in git. None = the pick stays, price "pending".
Rules (all in the file's "method")
  * a spider counts only with a graded record of n >= MIN_N and a hit rate >= MIN_HIT that beats its own base rate; a stock-lab factor
    counts only with verdict "works". Everything else goes to "watching" with its exact numbers.
  * signals are grouped by asset and overlapping windows; opposite sides that are close = "the spiders disagree" (watching).
  * conviction = the backers' weighted hit rate x how much record backs them; a pick needs >= MIN_CONV.
  * levels from the asset's usual daily move (robust, 60 days; a typical move when no price yet): buy within ~0.75 day's move of the
    entry close, stop 2 x the usual move over min(horizon, 10) sessions (4-15%), target 2 x the stop. Weight = conviction x 0.15, at most 10%.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import random
import re
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WEB = os.path.join(ROOT, "tools", "web_public")
HUBS = os.path.join(WEB, "nq", "hubs")
OUT = os.path.join(HUBS, "portfolio.json")   # public (tools/web_public/money/ is the owner's private money folder)
FACTORS = (os.path.join(HUBS, "stock_factors.json"), os.path.join(WEB, "money", "stock_factors.json"))   # hubs first: money/ is gitignored
FIX_SIGNALS = os.path.join(HERE, "fixtures", "spider_signals.sample.json")
FIX_FACTORS = os.path.join(HERE, "fixtures", "stock_factors.sample.json")
FIX_TODAY = "2026-12-21"

TITLE = "Spider Picks"
RISK_LINE = "Picks can lose money \u00b7 every pick has a stop"
UA = "Olympus-research/1.0"
TIMEOUT = 10
MIN_N, MIN_HIT, MIN_CONV = 12, 0.53, 35
MAX_OPEN, CAP_W, W_PER_CONV, SMALL_N = 8, 10.0, 0.15, 20
FUTURES = {"NQ": "NQ_1d.csv", "ES": "ES_1d.csv"}
BENCHES = ("QQQ", "NQ")   # QQQ when its closes come, else NQ futures from data/
MAX_REQ, REQ_GAP = 25, 1.0   # polite: at most ~25 requests a night, 1 s apart, only the picks' own closes
NAMES = {"NQ": "Nasdaq-100 (QQQ in a stock account)", "ES": "S&P 500 (SPY in a stock account)", "QQQ": "Nasdaq-100 ETF", "SPY": "S&P 500 ETF",
         "AVGO": "Broadcom", "NVDA": "NVIDIA", "MSFT": "Microsoft", "AAPL": "Apple", "AMZN": "Amazon", "META": "Meta", "GOOGL": "Alphabet",
         "TSLA": "Tesla", "SMH": "Chip makers ETF", "IEF": "7-10 year Treasuries ETF", "TLT": "20+ year Treasuries ETF", "GLD": "Gold ETF",
         "XLK": "Tech sector ETF", "GFS": "GlobalFoundries"}
ETFS = {"QQQ", "SPY", "SMH", "IEF", "TLT", "GLD", "XLK", "NQ", "ES"}


# ------------------------------------------------------------------ small helpers
def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def _d(s) -> str | None:
    try:
        return dt.date.fromisoformat(str(s)[:10]).isoformat()
    except Exception:
        return None


def _add_days(s: str, n: int) -> str:
    return (dt.date.fromisoformat(s) + dt.timedelta(days=int(n))).isoformat()


def _short_date(s: str) -> str:
    d = dt.date.fromisoformat(s)
    return d.strftime("%b ") + str(d.day)


def _frac(x, default=None):
    """A rate given as 0-1 or 0-100 -> 0-1."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return v / 100.0 if v > 1.0 else v


def no_dollars(text) -> str:
    """Percent-only site: '$2.1bn' -> '2.1bn USD', any other '$' dropped."""
    s = re.sub(r"\$\s?([\d][\d.,]*\s?(?:bn|b|m|k|million|billion|trillion)?)", r"\1 USD", str(text or ""))
    return s.replace("$", "")


def norm_dir(x) -> int:
    s = str(x or "").lower()
    if s in ("long", "up", "bull", "bullish", "buy", "+1", "1"):
        return 1
    if s in ("short", "down", "bear", "bearish", "sell", "-1"):
        return -1
    return 0


def horizon_word(days: int) -> str:
    return "this week" if days <= 7 else "this month" if days <= 31 else "this quarter"


def _pct(x, nd=1):
    return None if x is None else round(x * 100.0, nd)


# ------------------------------------------------------------------ prices (end of day only)
def futures_closes(sym: str, data_dir: str) -> dict:
    out = {}
    try:
        with open(os.path.join(data_dir, FUTURES[sym]), encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                d = dt.datetime.fromtimestamp(int(float(row["time"])), dt.timezone.utc).date().isoformat()
                out[d] = float(row["close"])
    except Exception:
        return {}
    return out


_REQ = {"n": 0, "t": 0.0, "tiingo": True}


def _get(url: str, headers=None) -> bytes | None:
    if _REQ["n"] >= MAX_REQ:
        return None
    wait = REQ_GAP - (time.time() - _REQ["t"])
    if wait > 0:
        time.sleep(wait)
    _REQ["n"] += 1
    _REQ["t"] = time.time()
    try:
        h = {"User-Agent": UA, "Accept": "application/json"}
        h.update(headers or {})
        with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=TIMEOUT) as r:
            return r.read()
    except Exception:
        return None


def tiingo_closes(sym: str, start: str, end: str) -> dict:
    """Tiingo's free end-of-day API; the network proxy puts the owner's key in place of the dummy token. No answer once = no key tonight."""
    if not _REQ["tiingo"]:
        return {}
    raw = _get(f"https://api.tiingo.com/tiingo/daily/{sym.lower()}/prices?startDate={start}&endDate={end}&format=json",
               {"Authorization": "Token PROXY", "Content-Type": "application/json"})
    out = {}
    try:
        for r in json.loads(raw or b"[]"):
            c = r.get("adjClose", r.get("close"))
            if c is not None and _d(r.get("date")):
                out[_d(r["date"])] = float(c)
    except Exception:
        out = {}
    if not out:
        _REQ["tiingo"] = False
    return out


def nasdaq_closes(sym: str, start: str, end: str) -> dict:
    """The Nasdaq historical-quotes JSON, honest UA, one call per ticker (the other asset class only when the first is empty)."""
    for cls in (("etf", "stocks") if sym in ETFS else ("stocks", "etf")):
        raw = _get(f"https://api.nasdaq.com/api/quote/{sym}/historical?assetclass={cls}&fromdate={start}&todate={end}&limit=500")
        try:
            rows = ((json.loads(raw or b"{}").get("data") or {}).get("tradesTable") or {}).get("rows") or []
        except Exception:
            rows = []
        out = {}
        for r in rows:
            try:
                out[dt.datetime.strptime(r["date"], "%m/%d/%Y").date().isoformat()] = float(str(r["close"]).replace("$", "").replace(",", ""))
            except Exception:
                continue
        if out:
            return out
    return {}


def stooq_closes(sym: str) -> dict:
    """Stooq's CSV: last fallback. It now answers with a bot check page: that is not a CSV, so it fails gracefully (never worked around)."""
    raw = _get(f"https://stooq.com/q/d/l/?s={sym.lower()}.us&i=d")
    out = {}
    if not raw or not raw[:4].lower().startswith(b"date"):
        return out
    for row in csv.DictReader(raw.decode("utf-8", "ignore").splitlines()):
        try:
            out[_d(row["Date"])] = float(row["Close"])
        except Exception:
            continue
    return out


def synthetic_closes(sym: str, start: str, end: str) -> dict:
    """--fixture only: a seeded random walk (no real stock price series is kept in git)."""
    rnd = random.Random(sum(map(ord, sym)) * 7919)
    d, p, out = dt.date.fromisoformat(start), 100.0 + rnd.random() * 200, {}
    vol = 0.012 if sym in ETFS else 0.022
    while d.isoformat() <= end:
        if d.weekday() < 5:
            p *= 1 + rnd.gauss(0.0006, vol)
            out[d.isoformat()] = round(p, 2)
        d += dt.timedelta(days=1)
    return out


class Prices:
    def __init__(self, fixture: bool, data_dir: str, start: str, end: str, nasdaq=True):
        self.fixture, self.data_dir, self.start, self.end, self.nasdaq = fixture, data_dir, start, end, nasdaq
        self.cache, self.src = {}, {}

    def closes(self, sym: str) -> dict:
        if sym in self.cache:
            return self.cache[sym]
        if sym in FUTURES:
            c, src = futures_closes(sym, self.data_dir), "NQ/ES futures export (data/)"
        elif self.fixture:
            c, src = synthetic_closes(sym, self.start, self.end), "synthetic (test fixture)"
        else:
            c, src = tiingo_closes(sym, self.start, self.end), "Tiingo end of day"
            if not c and self.nasdaq:
                c, src = nasdaq_closes(sym, self.start, self.end), "Nasdaq end of day"
            if not c:
                c, src = stooq_closes(sym), "Stooq end of day"
        self.cache[sym], self.src[sym] = c, (src if c else "pending")
        return c


def close_on(c: dict, day: str):
    ks = [k for k in c if k <= day]
    return (max(ks), c[max(ks)]) if ks else (None, None)


def daily_vol(c: dict, upto: str, n: int = 60):
    ks = sorted(k for k in c if k <= upto)[-(n + 1):]
    r = [c[b] / c[a] - 1 for a, b in zip(ks, ks[1:]) if c[a]]
    if len(r) < 10:
        return None
    m = sorted(r)[len(r) // 2]
    return 1.4826 * sorted(abs(x - m) for x in r)[len(r) // 2]   # robust: one earnings gap does not set the usual move


def levels(dvol: float, hdays: int) -> dict:
    sess = max(1, min(10, round(hdays * 5 / 7)))
    stop = min(15.0, max(4.0, 100 * 2 * dvol * math.sqrt(sess)))
    return {"buy_within_pct": round(max(0.5, 75 * dvol), 1), "stop_pct": round(stop, 1), "target_pct": round(2 * stop, 1)}


# ------------------------------------------------------------------ hubs: context + risk (no conviction: no graded direction record)
def hub_context(hubs_dir: str) -> dict:
    H = {k: _read_json(os.path.join(hubs_dir, k + ".json"), {}) or {} for k in ("earnings", "rates", "intermarket", "research", "edge", "crawler")}
    ctx = {"risk_all": [], "risk_index": [], "earn": {}, "context": [], "used": []}
    e = H["earnings"]
    s = e.get("summary") or {}
    nx = s.get("next") or {}
    if nx.get("tick") and nx.get("d"):
        x = s.get("x_base")
        ctx["risk_index"].append(f"Big-tech earnings: {nx['tick']} and peers report around {_short_date(_d(nx['d']))}"
                                 + (f"; NQ has moved about {x}x a normal night after one ({s.get('prints')} reports)" if x else ""))
        ctx["used"].append("earnings")
    for co in e.get("cos") or []:
        t = co.get("tick")
        nxt = co.get("next") or co.get("next_d")
        if t:
            ctx["earn"][t] = nxt if isinstance(nxt, str) else (nxt or {}).get("d") if isinstance(nxt, dict) else None
    r = H["rates"]
    rs = r.get("summary") or {}
    if rs:
        fomc = r.get("fomc") or {}
        nxt = fomc.get("next") if isinstance(fomc, dict) else None
        nxt_d = (nxt or {}).get("d") if isinstance(nxt, dict) else nxt if isinstance(nxt, str) else None
        line = f"Rates: 10-year {rs.get('y10')}%, {rs.get('bp10_wk'):+d} bp this week" if isinstance(rs.get("bp10_wk"), int) else f"Rates: 10-year {rs.get('y10')}%"
        if nxt_d and _d(nxt_d):
            line += f"; next Fed decision {_short_date(_d(nxt_d))}"
        ctx["risk_all"].append(line)
        ctx["used"].append("rates")
    im = H["intermarket"]
    fc = im.get("forecast") or {}
    if fc.get("range"):
        ctx["risk_index"].append(f"Cross-market: next session's expected NQ range about {fc['range']} points (80%: {fc.get('range_lo')}-{fc.get('range_hi')})")
        ctx["used"].append("intermarket")
    ed = H["edge"]
    if ed.get("status"):
        ctx["context"].append(f"Edge hub: {ed.get('status')} (no skip or size rule has passed its test yet)")
        ctx["used"].append("edge")
    rc = (H["research"].get("counts") or {})
    if rc:
        ctx["context"].append(f"Research: {rc.get('kept', 0)} ideas kept, {rc.get('rejected', 0)} rejected after testing")
        ctx["used"].append("research")
    cr = H["crawler"]
    for c in (cr.get("catches") or [])[:3]:
        if c.get("text"):
            ctx["context"].append("Crawler: " + no_dollars(c["text"]))
    if cr:
        ctx["used"].append("crawler")
    ctx["lessons"] = [no_dollars(m.get("t")) for m in (cr.get("memory") or [])[:3] if m.get("t")]
    return ctx


# ------------------------------------------------------------------ the spiders + the stock lab -> candidate picks
def load_signals(path: str):
    doc = _read_json(path)
    if not isinstance(doc, dict) or doc.get("id") != "spider_signals" or not isinstance(doc.get("signals"), list):
        return None
    return doc


def load_factors(paths):
    for p in paths:
        doc = _read_json(p)
        if isinstance(doc, dict) and doc.get("id") == "stock_factors":
            return doc
    return None


def grade_of(g: dict) -> dict:
    """A spider's graded record, normalised: n, hits, hr (0-1), base (0-1 or None), weight (0-1), ok."""
    n = int(g.get("n") or 0)
    hr = _frac(g.get("hit_rate"))
    base = _frac(g.get("base"))
    w = _frac(g.get("weight"), 1.0)
    hits = int(g.get("hits") if g.get("hits") is not None else round((hr or 0) * n))
    ok = n >= MIN_N and hr is not None and hr >= MIN_HIT and (base is None or hr > base) and (w or 0) > 0
    return {"n": n, "hits": hits, "hr": hr, "base": base, "w": w or 0.0, "ok": ok}


def _val(s) -> str:
    v = s.get("value")
    if v is None or v == "":
        return ""
    try:
        v = f"{float(v):,.4g}" if abs(float(v)) < 1000 else f"{float(v):,.0f}"
    except (TypeError, ValueError):
        v = str(v)
    return no_dollars((v + " " + str(s.get("unit") or "")).strip())


def why_not(gr: dict) -> str:
    if gr["n"] < MIN_N:
        return f"not graded enough yet ({gr['n']} graded calls, needs {MIN_N})"
    if gr["hr"] is None or gr["hr"] < MIN_HIT:
        return f"graded hit rate {round(100 * (gr['hr'] or 0))}% (needs {int(MIN_HIT * 100)}%)"
    return f"hit rate {round(100 * gr['hr'])}% does not beat its base rate {round(100 * gr['base'])}%"


def factor_backers(fdoc):
    """ticker -> [(factor, rank row)] for factors with verdict 'works'."""
    if not fdoc:
        return {}, {}
    works = {f["id"]: f for f in fdoc.get("factors") or [] if isinstance(f, dict) and f.get("verdict") == "works" and f.get("id")}
    out = {}
    for r in fdoc.get("ranks") or []:
        t = str(r.get("ticker") or "").upper()
        fs = [works[x] for x in (r.get("top_factors") or []) if x in works]
        if t and fs:
            out[t] = (fs, r)
    return out, works


def factor_line(f: dict) -> str:
    bits = [f.get("name") or f.get("id")]
    ex, yrs = f.get("annual_excess_pct"), f.get("oos_years")
    if ex is not None:
        bits.append(f"{float(ex):+.1f}%/yr over the market" + (f" over {yrs} years out of sample" if yrs else ""))
    if f.get("hit_rate") is not None:
        bits.append(f"right {round(100 * _frac(f['hit_rate']))}% of {f.get('n')} tests")
    if f.get("sharpe") is not None:
        bits.append(f"Sharpe {f['sharpe']}")
    return ": ".join(bits[:1]) + (" (" + ", ".join(bits[1:]) + ")" if len(bits) > 1 else "")


def candidates(doc, fdoc, today: str):
    grades, kinds = (doc or {}).get("grades") or {}, (doc or {}).get("kinds") or {}
    by, watch = {}, []
    for s in (doc or {}).get("signals") or []:
        a, d0, dr = str(s.get("asset") or "").upper().strip(), _d(s.get("date")), norm_dir(s.get("direction"))
        if not a or not d0 or not dr or d0 > today:
            continue
        kg = kinds.get(f"{s.get('spider')}:{s.get('kind')}")   # the call's own kind's record when the spiders keep one
        gr = grade_of(kg if isinstance(kg, dict) and kg.get("n") else grades.get(s.get("spider")) or {})
        gr["label"] = (str(s.get("spider")) + " (" + str(s.get("kind")) + ")") if isinstance(kg, dict) and kg.get("n") else str(s.get("spider"))
        if not gr["ok"]:
            if _add_days(d0, int(s.get("horizon_days") or 7)) >= today:   # only what is still live
                watch.append({"asset": a, "direction": "long" if dr > 0 else "short", "spider": s.get("spider"), "why": no_dollars(s.get("why")),
                              "source": no_dollars(s.get("source")), "date": d0, "price": s.get("price"),
                              "reason": "not enough evidence yet: " + gr["label"] + ", " + why_not(gr), "ref": no_dollars(s.get("ref") or ""),
                              "value": _val(s)})
            continue
        by.setdefault(a, []).append((s, gr, dr, d0))
    picks = []
    for a, allrows in by.items():
        for rows in clusters(allrows):
            _group(a, rows, picks, watch)
    fb, _ = factor_backers(fdoc)
    pending = (fdoc or {}).get("status") == "pending_prices"
    for t, (fs, r) in fb.items():
        hit = max((_frac(f.get("hit_rate"), 0.5) for f in fs), default=0.5)
        n = sum(int(f.get("n") or 0) for f in fs)
        score = _frac(r.get("score"), 0.5)
        conv = int(round(max(0.0, min(95.0, 100 * hit * min(1.0, math.sqrt(n / 60.0)) * (0.75 + 0.25 * score)))))
        if r.get("conviction") is not None:
            conv = int(max(0, min(95, float(r["conviction"]))))
        ev = [{"src": "stock lab", "kind": "factor", "text": factor_line(f), "date": _d(fdoc.get("asof")) or today, "source": no_dollars(f.get("paper") or "walk-forward test"),
               "hit_rate": round(100 * _frac(f.get("hit_rate"), 0)), "n": int(f.get("n") or 0), "hits": None} for f in fs]
        for e in r.get("evidence") or []:
            if isinstance(e, dict):
                ev.append({"src": "stock lab", "kind": "data", "text": no_dollars(str(e.get("value") or "")), "date": _d(e.get("date")) or "",
                           "source": no_dollars(e.get("source") or ""), "ref": no_dollars(e.get("ref") or ""), "hit_rate": None, "n": None, "hits": None})
        if r.get("why"):
            ev.append({"src": "stock lab", "kind": "rank", "text": no_dollars(r["why"]), "date": _d(fdoc.get("asof")) or today, "source": "SEC EDGAR",
                       "hit_rate": None, "n": None, "hits": None})
        cur = next((p for p in picks if p["asset"] == t and p["dir"] == 1 and p["exit_by"] >= today), None)
        hd = int(r.get("horizon_days") or 63)
        lv = {k: abs(float(r[k])) for k in ("buy_zone", "stop", "target") if isinstance(r.get(k), (int, float))}
        lw = float(r["weight_pct"]) if isinstance(r.get("weight_pct"), (int, float)) else None
        if cur:   # spiders and the lab agree: the stronger case; the lab's own levels win
            cur["evidence"] += ev
            cur["conviction"] = min(95, max(cur["conviction"], conv) + 5)
            cur["untested"] = cur.get("untested") or pending
            cur["lab_levels"], cur["lab_weight"] = lv or None, lw
            continue
        if conv < MIN_CONV:
            watch.append({"asset": t, "direction": "long", "spider": "stock lab", "why": ev[0]["text"], "source": ev[0]["source"], "date": ev[0]["date"],
                          "reason": f"not enough evidence yet: conviction {conv} (needs {MIN_CONV})"})
            continue
        picks.append({"asset": t, "dir": 1, "conviction": conv, "entry_date": _d(fdoc.get("asof")) or today, "exit_by": _add_days(today, hd),
                      "horizon_days": hd, "evidence": ev, "untested": pending, "lab_levels": lv or None,
                      "lab_weight": lw})
    picks.sort(key=lambda x: -x["conviction"])
    return picks, watch


def clusters(rows):
    """Signals on one asset whose windows overlap (date .. date + horizon) form one pick; a gap starts a new one."""
    rows = sorted(rows, key=lambda r: r[3])
    out, cur, end = [], [], None
    for r in rows:
        e = _add_days(r[3], int(r[0].get("horizon_days") or 7))
        if cur and r[3] <= end:
            cur.append(r)
            end = max(end, e)
        else:
            if cur:
                out.append(cur)
            cur, end = [r], e
    if cur:
        out.append(cur)
    return out


def _edge(gr):
    return gr["hr"] - (gr["base"] if gr["base"] is not None else 0.5)


def _group(a, rows, picks, watch):
    mass = {1: 0.0, -1: 0.0}
    for s, gr, dr, _ in rows:
        mass[dr] += max(0.0, _frac(s.get("strength"), 0.5)) * max(0.0, _edge(gr)) * math.sqrt(min(1.0, gr["n"] / 50.0)) * gr["w"]
    side = 1 if mass[1] >= mass[-1] else -1
    hi, lo = mass[side], mass[-side]
    if hi <= 0:
        return
    agree = [r for r in rows if r[2] == side]
    if lo > 0.4 * hi:
        watch.append({"asset": a, "direction": "both sides", "spider": ", ".join(sorted({str(r[0].get('spider')) for r in rows})),
                      "why": " ".join(no_dollars(r[0].get("why")).strip() for r in rows[:3]), "source": "", "date": max(r[3] for r in rows),
                      "reason": "not enough evidence yet: the graded spiders disagree"})
        return
    wsum = sum(_frac(r[0].get("strength"), 0.5) * r[1]["n"] for r in agree) or 1.0
    hit_w = sum(_frac(r[0].get("strength"), 0.5) * r[1]["n"] * r[1]["hr"] for r in agree) / wsum
    n_tot = sum(g["n"] for g in {str(r[0].get("spider")): r[1] for r in agree}.values())
    backing = min(1.0, math.sqrt(n_tot / 60.0)) * (1.0 - (lo / hi) * 0.5) * min(1.0, 0.75 + 0.25 * len(agree))
    conv = int(round(max(0.0, min(95.0, 100.0 * hit_w * backing))))
    ev = [{"src": str(s.get("spider")), "kind": str(s.get("kind") or ""), "text": no_dollars(s.get("why")), "date": d0,
           "source": no_dollars(s.get("source")), "ref": no_dollars(s.get("ref") or ""), "value": _val(s),
           "hit_rate": round(100 * gr["hr"]), "n": gr["n"], "hits": gr["hits"], "graded_as": gr.get("label"),
           "base": round(100 * gr["base"]) if gr["base"] is not None else None, "price": s.get("price")}
          for s, gr, _, d0 in sorted(agree, key=lambda r: r[3])]
    item = {"asset": a, "dir": side, "conviction": conv, "entry_date": min(r[3] for r in agree),
            "exit_by": max(_add_days(r[3], int(r[0].get("horizon_days") or 7)) for r in agree),
            "horizon_days": max(int(r[0].get("horizon_days") or 7) for r in agree), "evidence": ev}
    if conv < MIN_CONV:
        watch.append({"asset": a, "direction": "long" if side > 0 else "short", "spider": ", ".join(sorted({e["src"] for e in ev})),
                      "why": ev[-1]["text"], "source": ev[-1]["source"], "date": ev[-1]["date"],
                      "reason": f"not enough evidence yet: conviction {conv} (needs {MIN_CONV})"})
        return
    picks.append(item)


# ------------------------------------------------------------------ the ledger (a pick is never rewritten once entered)
def merge_ledger(old: list, cands: list, today: str, watch: list) -> list:
    led = [dict(x) for x in old if isinstance(x, dict) and x.get("asset")]
    for c in sorted(cands, key=lambda c: c["entry_date"]):
        for x in led:   # a window that ended before this signal is closed, not stretched
            if not x.get("exit_date") and x["asset"] == c["asset"] and x["exit_by"] < c["entry_date"]:
                x["exit_date"], x["closed_why"] = x["exit_by"], "its time window ended"
        cur = next((x for x in led if x["asset"] == c["asset"] and not x.get("exit_date")), None)
        if cur and cur["dir"] == c["dir"]:
            cur["exit_by"] = max(cur["exit_by"], c["exit_by"])
            cur["evidence"], cur["untested"] = c["evidence"], c.get("untested", False)
            cur["lab_levels"], cur["lab_weight"] = c.get("lab_levels"), c.get("lab_weight")
            continue
        if cur:
            cur["exit_date"], cur["closed_why"] = today, "the graded spiders flipped to the other side"
        if any(x["asset"] == c["asset"] and x["entry_date"] == c["entry_date"] and x["dir"] == c["dir"] for x in led):
            continue
        if c["exit_by"] > today and sum(1 for x in led if not x.get("exit_date") and x["exit_by"] > today) >= MAX_OPEN:
            watch.append({"asset": c["asset"], "direction": "long" if c["dir"] > 0 else "short", "spider": c["evidence"][-1]["src"],
                          "why": c["evidence"][-1]["text"], "source": c["evidence"][-1].get("source", ""), "date": c["entry_date"],
                          "reason": f"the list is full ({MAX_OPEN} picks)"})
            continue
        led.append(dict(c, id=f"{c['asset'].lower()}-{c['entry_date']}"))
    return led


def weight_of(conv: int) -> float:
    return round(min(CAP_W, conv * W_PER_CONV), 1)


def build(fixture=False, signals_path=None, factors_path=None, hubs_dir=HUBS, data_dir=None, old_path=OUT, today=None, nasdaq=True) -> dict:
    data_dir = data_dir or os.path.join(ROOT, "data")
    today = today or (FIX_TODAY if fixture else dt.date.today().isoformat())
    doc = load_signals(signals_path or (FIX_SIGNALS if fixture else os.path.join(hubs_dir, "spider_signals.json")))
    fdoc = load_factors([factors_path] if factors_path else ([FIX_FACTORS] if fixture else list(FACTORS)))
    ctx = hub_context(hubs_dir)
    src_kind = "sample" if fixture else "spiders"
    old = (_read_json(old_path, {}) if old_path else {}) or {}
    old_led = old.get("ledger") or [] if old.get("book_source") == src_kind else []
    cands, watch = candidates(doc, fdoc, today)
    led = merge_ledger(old_led, cands, today, watch)

    start = min([x["entry_date"] for x in led] or [today])
    P = Prices(fixture, data_dir, _add_days(start, -90), today, nasdaq=nasdaq)
    bench, bc = "NQ", {}
    for b in BENCHES:
        bc = P.closes(b)
        if bc:
            bench = b
            break
    last_day = max(bc) if bc else today
    for x in led:
        if not x.get("exit_date") and x["exit_by"] <= last_day:
            x["exit_date"], x["closed_why"] = x["exit_by"], "its time window ended"
    opened, closed = [], []
    for x in led:
        c = P.closes(x["asset"])
        if x.get("entry_ref") is None and c:
            x["entry_ref_date"], x["entry_ref"] = close_on(c, x["entry_date"])
        end_day = min(x.get("exit_date") or last_day, last_day)
        dl, lp = close_on(c, end_day) if c else (None, None)
        res = (x["dir"] * (lp / x["entry_ref"] - 1)) if (lp and x.get("entry_ref")) else None
        x["result_pct"], x["price"], x["last"], x["last_date"] = _pct(res, 2), ("ok" if res is not None else "pending"), lp, dl
        (closed if x.get("exit_date") else opened).append(x)

    # in the background: every pick followed at its suggested weight (the rest in cash), end-of-day closes, vs NQ futures
    days = sorted(d for d in bc if d >= start) if bc else []
    curve, nav, bnav = [], 1.0, 1.0
    for i, d in enumerate(days):
        if i:
            p = days[i - 1]
            r = 0.0
            for x in led:
                if x["entry_date"] <= p and (x.get("exit_date") or "9999") >= d:
                    c = P.closes(x["asset"])
                    _, a0 = close_on(c, p) if c else (None, None)
                    _, a1 = close_on(c, d) if c else (None, None)
                    if a0 and a1:
                        r += weight_of(x["conviction"]) / 100.0 * x["dir"] * (a1 / a0 - 1)
            nav *= 1 + r
            bnav *= bc[d] / bc[p]
        curve.append([d, round(nav * 100, 3), round(bnav * 100, 3)])

    out = []
    for x in sorted(opened, key=lambda x: -x["conviction"]):
        c = P.closes(x["asset"])
        v = daily_vol(c, last_day) if c else None
        typical = v is None
        v = v if v is not None else (0.012 if x["asset"] in ETFS else 0.022)
        hd = x.get("horizon_days") or 7
        lv = levels(v, hd)
        if x.get("lab_levels"):   # the stock lab's own levels win where it gives them
            lv = {"buy_within_pct": round(x["lab_levels"].get("buy_zone", lv["buy_within_pct"]), 1), "stop_pct": round(x["lab_levels"].get("stop", lv["stop_pct"]), 1),
                  "target_pct": round(x["lab_levels"].get("target", lv["target_pct"]), 1)}
            typical = False
        w = min(CAP_W, x["lab_weight"]) if x.get("lab_weight") else weight_of(x["conviction"])
        long_ = x["dir"] > 0
        risk = []
        if x["asset"] in ("NQ", "ES", "QQQ", "SPY", "SMH", "XLK"):
            risk += ctx["risk_index"][:1]
        if ctx["earn"].get(x["asset"]) and _d(ctx["earn"][x["asset"]]):
            risk.append(f"{x['asset']} reports around {_short_date(_d(ctx['earn'][x['asset']]))}")
        risk += ctx["risk_all"][:1]
        f4 = next((e.get("price") for e in x["evidence"] if e.get("price")), None)
        out.append({
            "id": x["id"], "ticker": x["asset"], "asset": x["asset"], "name": NAMES.get(x["asset"], x["asset"]),
            "direction": "long" if long_ else "short", "action": "Buy" if long_ else "Sell / avoid",
            "horizon": horizon_word(hd), "horizon_days": hd, "conviction": x["conviction"], "weight_pct": w,
            "buy_within_pct": lv["buy_within_pct"], "stop_pct": lv["stop_pct"], "target_pct": lv["target_pct"],
            "risk_to_stop_pct": round(w * lv["stop_pct"] / 100.0, 2), "levels_from": "the stock lab" if x.get("lab_levels") else "a typical move (no price yet)" if typical else "its usual daily move, last 60 sessions",
            "evidence": x["evidence"], "untested": bool(x.get("untested")),
            "wrong_if": (f"it closes {lv['stop_pct']}% {'below' if long_ else 'above'} the entry close (the stop), or the backers flip"),
            "risk": "; ".join(risk) or "no hub risk note tonight", "entry_date": x["entry_date"], "entry_ref": x.get("entry_ref"),
            "form4_price": f4, "exit_by": x["exit_by"], "last": x["last"], "last_date": x["last_date"], "result_pct": x["result_pct"],
            "price": x["price"], "price_src": P.src.get(x["asset"], "pending")})
    out_closed = [{"id": x["id"], "ticker": x["asset"], "name": NAMES.get(x["asset"], x["asset"]), "direction": "long" if x["dir"] > 0 else "short",
                   "entry_date": x["entry_date"], "exit_date": x["exit_date"], "result_pct": x["result_pct"], "why_closed": x.get("closed_why"),
                   "conviction": x["conviction"]} for x in sorted(closed, key=lambda x: x["exit_date"], reverse=True)]
    graded = [c["result_pct"] for c in out_closed if c["result_pct"] is not None]
    wins = sum(1 for r in graded if r > 0)
    sign = lambda v: ("+" if v > 0 else "\u2212" if v < 0 else "") + f"{abs(v):.1f}%"
    fpct = round(curve[-1][1] - 100, 2) if curve else None
    bpct = round(curve[-1][2] - 100, 2) if curve else None
    priced = sum(1 for x in led if x.get("entry_ref"))
    track = {"since": curve[0][0] if curve else None, "followed_pct": fpct, "bench": bench, "bench_pct": bpct, "picks": len(led),
             "priced": priced, "closed_n": len(graded), "wins": wins, "win_rate": round(100.0 * wins / len(graded)) if graded else None,
             "avg_pct": round(sum(graded) / len(graded), 2) if graded else None}
    if curve and led:
        track["line"] = (f"Followed every pick since {_short_date(curve[0][0])}: {sign(fpct)} vs {bench} {sign(bpct)}, {len(led)} pick{'s' if len(led) != 1 else ''}"
                         + (f", win rate {track['win_rate']}% ({len(graded)} closed)" if graded else ", none closed yet"))
    else:
        track["line"] = "Followed in the background from the first pick on"
    small = len(graded) < SMALL_N
    track["note"] = (f"small sample ({len(graded)} closed): not proof yet" if small else f"{len(graded)} closed picks") + (
        f"; {len(led) - priced} of {len(led)} picks have no price yet and count as flat" if led and priced < len(led) else "")
    n = len(out)
    nw = len(watch)
    if n:
        line = f"{n} pick{'s' if n != 1 else ''} \u00b7 " + ", ".join(p["ticker"] for p in out[:3]) + (f" +{n - 3}" if n > 3 else "")
        status, note = "ok", f"{n} pick{'s' if n != 1 else ''} backed by graded spiders or tested factors; {nw} more watched"
    else:
        line = f"Not enough evidence yet \u00b7 {nw} signal{'s' if nw != 1 else ''} watched" if nw else "Not enough evidence yet \u00b7 waiting on the spiders"
        status = "thin"
        note = ("Not enough evidence yet: no spider with a long enough graded record and no tested factor backs one tonight. Below is exactly what each "
                "spider is thinking and why it does not count yet." if (doc or fdoc) else "Not enough evidence yet: the spiders' file is not here yet.")
    grades = []
    for k, g in sorted(((doc or {}).get("grades") or {}).items()):
        gr = grade_of(g)
        grades.append({"spider": k, "n": gr["n"], "hits": gr["hits"], "hit_rate": round(100 * gr["hr"]) if gr["hr"] is not None else None,
                       "base": round(100 * gr["base"]) if gr["base"] is not None else None, "used": gr["ok"],
                       "why": "counts toward picks" if gr["ok"] else why_not(gr)})
    seen, wl = set(), []
    for w in sorted(watch, key=lambda w: w.get("date") or "", reverse=True):
        k = (w["asset"], w["direction"], w.get("spider"))
        if k not in seen:
            seen.add(k)
            wl.append(w)
    fv = {f.get("id"): f for f in ((fdoc or {}).get("factors") or []) if isinstance(f, dict)}
    lab_w = []   # the stock lab's top names that no 'works' factor backs: shown with the lab's own numbers (owner 12-21)
    for r in ((fdoc or {}).get("ranks") or [])[:5]:
        t = str(r.get("ticker") or "").upper()
        if not t or any(p["ticker"] == t for p in out):
            continue
        f = fv.get((r.get("top_factors") or [""])[0]) or {}
        ex = f.get("annual_excess_pct")
        ev = (r.get("evidence") or [{}])[0] if isinstance((r.get("evidence") or [{}])[0], dict) else {}
        lab_w.append({"asset": t, "direction": "long", "spider": "stock lab", "why": no_dollars(str(r.get("why") or ""))[:240],
                      "source": ev.get("source") or "SEC filings", "date": ev.get("date"), "price": None, "ref": ev.get("ref"),
                      "value": ev.get("value"),
                      "reason": (f"not enough evidence yet: stock lab, {f.get('name') or 'its factor'} is '{f.get('verdict') or 'untested'}'"
                                 + (f" ({ex:+.1f}%/yr vs the market 2019-26)" if isinstance(ex, (int, float)) else "")
                                 + ("; not price-tested yet" if r.get("price_tested") is False else ""))})
    wl = wl[:max(0, 12 - len(lab_w))] + lab_w
    if not n and wl:
        line = f"Not enough evidence yet \u00b7 {len(wl)} signal{'s' if len(wl) != 1 else ''} watched"
    factors = [{"id": f.get("id"), "name": f.get("name"), "verdict": f.get("verdict"), "tested": f.get("tested", f.get("n", 0) > 0),
                "annual_excess_pct": f.get("annual_excess_pct"), "oos_years": f.get("oos_years"), "n": f.get("n"),
                "hit_rate": round(100 * _frac(f["hit_rate"])) if f.get("hit_rate") is not None else None}
               for f in ((fdoc or {}).get("factors") or []) if isinstance(f, dict)]
    return {
        "v": 2, "id": "portfolio", "title": TITLE, "asof": today + "T00:00:00Z" if fixture else dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "today": today, "risk_line": RISK_LINE, "orders": "never: we never place orders or connect a broker", "status": status, "note": note,
        "book_source": src_kind,
        "signals": {"file": "nq/hubs/spider_signals.json" if not fixture else "sample (tools/money/fixtures)", "asof": (doc or {}).get("asof"),
                    "n": len((doc or {}).get("signals") or [])},
        "lab": {"status": (fdoc or {}).get("status") or "missing", "asof": (fdoc or {}).get("asof"), "universe": (fdoc or {}).get("universe"),
                "works": sum(1 for f in factors if f["verdict"] == "works"), "factors": factors[:12],
                "note": no_dollars((fdoc or {}).get("why_pending") or (fdoc or {}).get("note") or "")},
        "summary": {"picks": n, "line": line, "track_line": track["line"], "last_close": last_day,
                    "weight_pct": round(sum(p["weight_pct"] for p in out), 1), "risk_to_stops_pct": round(sum(p["risk_to_stop_pct"] for p in out), 2)},
        "picks": out, "watching": wl[:12], "closed": out_closed[:20], "track": track, "curve": curve,
        "grades": grades, "lessons": [no_dollars(x) for x in ((doc or {}).get("lessons") or [])][:5] + ctx.get("lessons", [])[:2],
        "context": ctx["context"][:5], "hubs_used": ctx["used"],
        "method": (f"A spider counts only with {MIN_N}+ graded calls, right {int(MIN_HIT * 100)}%+ of the time and more often than chance; a "
                   "stock-lab factor only with the verdict 'works'. Conviction = how often its backers were right, weighed by how long their record is; a pick "
                   f"needs {MIN_CONV}+. Suggested weight = conviction x {W_PER_CONV}, at most {int(CAP_W)}% of an investing account. Stop = 2x the "
                   "usual move over the first 10 sessions (4-15%), target = 2x the stop, buy within about 3/4 of a usual day's move of the entry close. "
                   "Every pick is followed on paper at its weight with end-of-day closes, against QQQ (NQ futures until QQQ closes come). We never place orders."),
        "ledger": led,
    }


def write(doc: dict, out: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(out)), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, out)


def selftest() -> int:
    fails = []

    def ok(name, cond):
        print(("[PASS] " if cond else "[FAIL] ") + name)
        if not cond:
            fails.append(name)

    with tempfile.TemporaryDirectory() as td:
        d = build(fixture=True, old_path=os.path.join(td, "none.json"))
        txt = json.dumps(d, ensure_ascii=False)
        ok("schema: Spider Picks with summary, picks, watching, track, curve", d["id"] == "portfolio" and d["title"] == TITLE and isinstance(d["picks"], list) and d["curve"])
        ok("picks from the sample (graded spiders + a 'works' factor)", 3 <= len(d["picks"]) <= MAX_OPEN)
        ok("risk line present, no 'not advice' banner", d["risk_line"] == RISK_LINE and "not advice" not in txt)
        ok("no dollar sign anywhere", "$" not in txt)
        ok("no Yahoo", "yahoo" not in txt.lower())
        ok("every pick: buy zone, stop, target, weight <= 10%, risk to stop, why with n and hit rate",
           all(p["stop_pct"] > 0 and p["target_pct"] > p["stop_pct"] and p["buy_within_pct"] > 0 and 0 < p["weight_pct"] <= CAP_W
               and p["risk_to_stop_pct"] == round(p["weight_pct"] * p["stop_pct"] / 100, 2) and p["evidence"] for p in d["picks"]))
        ok("thin spiders never make a pick", all((e["n"] or 0) >= MIN_N or e["src"] == "stock lab" for p in d["picks"] for e in p["evidence"]))
        ok("disagreeing spiders go to watching", any(w["asset"] == "AAPL" and "disagree" in w["reason"] for w in d["watching"]))
        ok("ungraded spiders are shown with their numbers in watching", any(w["spider"] == "jumper" and "graded" in w["reason"] for w in d["watching"]))
        ok("a factor pick from the lab says 'not price-tested yet' when the lab is pending", any(p["untested"] for p in d["picks"]) == (d["lab"]["status"] == "pending_prices"))
        ok("track line: followed every pick vs the benchmark", d["track"]["line"].startswith("Followed every pick since") and " vs " in d["track"]["line"])
        p = os.path.join(td, "p.json")
        write(d, p)
        d2 = build(fixture=True, old_path=p)
        ok("a second night keeps the ledger (same entries, same refs)", [x.get("entry_ref") for x in d2["ledger"]] == [x.get("entry_ref") for x in d["ledger"]])
        e = build(fixture=True, signals_path=os.path.join(td, "missing.json"), factors_path=os.path.join(td, "missing.json"), old_path=None)
        ok("no inputs = no invented picks: 'Not enough evidence yet \u00b7 waiting on the spiders'", not e["picks"] and e["summary"]["line"] == "Not enough evidence yet \u00b7 waiting on the spiders")
    print("selftest:", "OK" if not fails else f"{len(fails)} FAILED")
    return 0 if not fails else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Spider Picks: real tickers from the spiders' graded signals + the stock lab (we never place orders)")
    ap.add_argument("--fixture", action="store_true", help="offline: the bundled samples + synthetic closes")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default=None, help=f"output path (default {os.path.relpath(OUT, ROOT)}; --fixture prints unless --out)")
    ap.add_argument("--signals", default=None, help="a spider_signals.json path")
    ap.add_argument("--factors", default=None, help="a stock_factors.json path")
    ap.add_argument("--no-nasdaq", action="store_true", help="skip the Nasdaq historical-quotes JSON (Tiingo, then Stooq only)")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    out = a.out or (None if a.fixture else OUT)
    doc = build(fixture=a.fixture, signals_path=a.signals, factors_path=a.factors, old_path=out if out and os.path.exists(out) else None, nasdaq=not a.no_nasdaq)
    if out:
        write(doc, out)
        print(f"spider picks: {doc['summary']['line']} | {doc['track']['line']} ({doc['status']}) -> {os.path.relpath(out, ROOT) if out.startswith(ROOT) else out}")
    else:
        print(json.dumps({k: doc[k] for k in ("status", "note", "summary", "track")}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
