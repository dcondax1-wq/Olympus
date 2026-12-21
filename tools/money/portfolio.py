#!/usr/bin/env python3
"""PORTFOLIO (owner 2026-12-21: "I want a portfolio card on the main screen ... everything the spyders learn should be pushed to give
the best investments for the time possible"). A PAPER book of 4-8 research ideas, built only from what the spiders and hubs learned.
It never trades, never asks for a key, never shows dollars: percentages only. "Paper portfolio · research, not advice".

    python -X utf8 tools/money/portfolio.py                       real run: spider_signals.json + hubs + end-of-day prices
    python -X utf8 tools/money/portfolio.py --fixture --out x.json offline: the bundled sample signals + frozen closes
    python -X utf8 tools/money/portfolio.py --selftest

Reads
  tools/web_public/nq/hubs/spider_signals.json (the spiders' contract, v1: signals + graded records + lessons;
      missing = "not enough evidence yet", the sample is never used outside --fixture), earnings.json, rates.json, intermarket.json,
      research.json, edge.json, crawler.json (risk notes and context lines; the hubs carry no graded direction record, so they add no
      conviction), and its own last tools/web_public/nq/hubs/portfolio.json (the ledger: ideas are never rewritten once entered).
Prices (end of day only, never real time, never Yahoo, never a CFD)
  NQ / ES  = data/NQ_1d.csv, data/ES_1d.csv (TradingView NQ1!/ES1! futures exports)
  stocks / ETFs = the free Nasdaq historical-quotes JSON (no key), then Stooq's CSV; both fail = the idea stays, price "pending".
Rules (all printed in the file's "method")
  * a spider counts only with a graded record of n >= MIN_N calls and a hit rate >= MIN_HIT; others go to "watching".
  * signals are grouped by asset; each counts strength x (hit rate - 50%) x sqrt(n/50) x the spider's weight; opposite sides
    that are close (the weaker side > 40% of the stronger) = "spiders disagree" (watching).
  * conviction 0-100 = the agreeing spiders' weighted hit rate x how much record backs it; entry needs >= MIN_CONV.
  * weight % of the paper book = conviction / max(sum of open convictions, 400), capped at 25%; the rest is cash.
  * entry = the close on the first agreeing signal's day; exit = its last horizon day (or the spiders flip). One idea per asset,
    8 open at most. The curve is recomputed every night from the ledger + closes, so it can be checked by hand.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
WEB = os.path.join(ROOT, "tools", "web_public")
HUBS = os.path.join(WEB, "nq", "hubs")
OUT = os.path.join(HUBS, "portfolio.json")   # public research file (tools/web_public/money/ is gitignored: the owner's private money)
FIX_SIGNALS = os.path.join(HERE, "fixtures", "spider_signals.sample.json")
FIX_PRICES = os.path.join(HERE, "fixtures", "prices.sample.json")
FIX_TODAY = "2026-12-21"

HONESTY = "Paper portfolio \u00b7 research, not advice"
UA = "Olympus-research/1.0"
TIMEOUT = 10
MIN_N, MIN_HIT, MIN_CONV = 12, 0.53, 35
MAX_OPEN, MIN_BOOK, CAP_W, DENOM = 8, 4, 25.0, 400.0
FUTURES = {"NQ": "NQ_1d.csv", "ES": "ES_1d.csv"}
NAMES = {"NQ": "Nasdaq-100 futures", "ES": "S&P 500 futures", "QQQ": "Nasdaq-100 ETF", "SPY": "S&P 500 ETF", "AVGO": "Broadcom",
         "NVDA": "NVIDIA", "MSFT": "Microsoft", "AAPL": "Apple", "AMZN": "Amazon", "META": "Meta", "GOOGL": "Alphabet",
         "TSLA": "Tesla", "SMH": "Chip makers ETF", "IEF": "7-10 year Treasuries ETF", "TLT": "20+ year Treasuries ETF",
         "GLD": "Gold ETF", "XLK": "Tech sector ETF"}
BENCHES = ("QQQ", "NQ")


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


def _get(url: str) -> bytes | None:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json,text/csv"})
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.read()
    except Exception:
        return None


def nasdaq_closes(sym: str, start: str, end: str) -> dict:
    for cls in ("stocks", "etf"):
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


class Prices:
    """sym -> {date: close}. Fixture mode = the frozen file only (no network)."""

    def __init__(self, fixture: bool, data_dir: str, start: str, end: str):
        self.fixture, self.data_dir, self.start, self.end = fixture, data_dir, start, end
        self.cache, self.src = {}, {}
        self.fix = (_read_json(FIX_PRICES, {}) or {}).get("closes", {}) if fixture else {}

    def closes(self, sym: str) -> dict:
        if sym in self.cache:
            return self.cache[sym]
        if self.fixture:
            c, src = dict(self.fix.get(sym) or {}), "fixture"
        elif sym in FUTURES:
            c, src = futures_closes(sym, self.data_dir), "futures export (data/)"
        else:
            c, src = nasdaq_closes(sym, self.start, self.end), "Nasdaq end of day"
            if not c:
                c, src = stooq_closes(sym), "Stooq end of day"
        self.cache[sym], self.src[sym] = c, (src if c else "pending")
        return c


def close_on(c: dict, day: str):
    """The close on `day`, or the last one before it (a weekend / holiday entry uses the prior close)."""
    ks = [k for k in c if k <= day]
    return (max(ks), c[max(ks)]) if ks else (None, None)


def daily_vol(c: dict, upto: str, n: int = 60):
    ks = sorted(k for k in c if k <= upto)[-(n + 1):]
    r = [c[b] / c[a] - 1 for a, b in zip(ks, ks[1:]) if c[a]]
    if len(r) < 10:
        return None
    m = sorted(r)[len(r) // 2]
    mad = sorted(abs(x - m) for x in r)[len(r) // 2]
    return 1.4826 * mad   # robust: one earnings gap does not set the usual move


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


# ------------------------------------------------------------------ the spiders -> candidate ideas
def load_signals(path: str):
    doc = _read_json(path)
    if not isinstance(doc, dict) or doc.get("id") != "spider_signals" or not isinstance(doc.get("signals"), list):
        return None
    return doc


def grade_ok(g: dict) -> bool:
    try:
        return int(g.get("n", 0)) >= MIN_N and float(g.get("hit_rate", 0)) >= MIN_HIT and float(g.get("weight", 1)) > 0
    except Exception:
        return False


def candidates(doc: dict, today: str):
    """Group the graded spiders' signals by asset -> (ideas, watching)."""
    grades = doc.get("grades") or {}
    by, watch = {}, []
    for s in doc.get("signals") or []:
        a, d0, dr = str(s.get("asset") or "").upper().strip(), _d(s.get("date")), norm_dir(s.get("direction"))
        if not a or not d0 or not dr or d0 > today:
            continue
        g = grades.get(s.get("spider")) or {}
        if not grade_ok(g):
            n = int(g.get("n", 0) or 0)
            why = ("graded record too short (" + str(n) + " calls)" if n < MIN_N else
                   "graded hit rate " + str(round(float(g.get("hit_rate", 0)) * 100)) + "% (needs " + str(int(MIN_HIT * 100)) + "%)")
            watch.append({"asset": a, "direction": "long" if dr > 0 else "short", "spider": s.get("spider"),
                          "why": no_dollars(s.get("why")), "reason": "not enough evidence yet: " + why, "date": d0})
            continue
        by.setdefault(a, []).append((s, g, dr, d0))
    ideas = []
    for a, allrows in by.items():
        for rows in clusters(allrows):
            _group(a, rows, ideas, watch)
    ideas.sort(key=lambda x: -x["conviction"])
    return ideas, watch


def clusters(rows):
    """Signals on one asset whose windows overlap (date .. date + horizon) form one idea; a gap starts a new one."""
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


def _group(a, rows, ideas, watch):
    if True:
        mass = {1: 0.0, -1: 0.0}
        for s, g, dr, _ in rows:
            hr, n = float(g["hit_rate"]), int(g["n"])
            mass[dr] += max(0.0, float(s.get("strength", 0.5) or 0)) * (hr - 0.5) * math.sqrt(min(1.0, n / 50.0)) * float(g.get("weight", 1) or 1)
        side = 1 if mass[1] >= mass[-1] else -1
        hi, lo = mass[side], mass[-side]
        if hi <= 0:
            return
        agree = [r for r in rows if r[2] == side]
        if lo > 0.4 * hi:
            watch.append({"asset": a, "direction": "long" if side > 0 else "short", "spider": ", ".join(sorted({str(r[0].get('spider')) for r in rows})),
                          "why": " ".join(no_dollars(r[0].get("why")).strip() for r in rows[:2]), "reason": "not enough evidence yet: the spiders disagree", "date": max(r[3] for r in rows)})
            return
        wsum = sum(float(r[0].get("strength", 0.5) or 0.5) * int(r[1]["n"]) for r in agree) or 1.0
        hit_w = sum(float(r[0].get("strength", 0.5) or 0.5) * int(r[1]["n"]) * float(r[1]["hit_rate"]) for r in agree) / wsum
        n_tot = sum(int(r[1]["n"]) for r in {id(r[1]): r for r in agree}.values())
        backing = min(1.0, math.sqrt(n_tot / 60.0)) * (1.0 - (lo / hi if hi else 0) * 0.5) * min(1.0, 0.75 + 0.25 * len(agree))
        conv = int(round(max(0.0, min(95.0, 100.0 * hit_w * backing))))
        entry = min(r[3] for r in agree)
        exit_by = max(_add_days(r[3], int(r[0].get("horizon_days") or 7)) for r in agree)
        hdays = max(int(r[0].get("horizon_days") or 7) for r in agree)
        ev = []
        for s, g, _, d0 in sorted(agree, key=lambda r: r[3]):
            ev.append({"src": str(s.get("spider")), "kind": str(s.get("kind") or ""), "text": no_dollars(s.get("why")), "date": d0,
                       "source": no_dollars(s.get("source")), "hit_rate": round(float(g["hit_rate"]) * 100), "n": int(g["n"]), "hits": int(g.get("hits", round(float(g["hit_rate"]) * int(g["n"]))))})
        item = {"asset": a, "dir": side, "conviction": conv, "entry_date": entry, "exit_by": exit_by, "horizon_days": hdays, "evidence": ev}
        if conv < MIN_CONV:
            watch.append({"asset": a, "direction": "long" if side > 0 else "short", "spider": ", ".join(sorted({e["src"] for e in ev})),
                          "why": ev[-1]["text"], "reason": f"not enough evidence yet: conviction {conv} (needs {MIN_CONV})", "date": ev[-1]["date"]})
            return
        ideas.append(item)


# ------------------------------------------------------------------ the ledger (ideas are never rewritten once entered)
def merge_ledger(old: list, cands: list, today: str, watch: list) -> list:
    led = [dict(x) for x in old if isinstance(x, dict) and x.get("asset")]
    for c in sorted(cands, key=lambda c: c["entry_date"]):
        for x in led:   # a window that ended before this signal is closed, not stretched
            if not x.get("exit_date") and x["asset"] == c["asset"] and x["exit_by"] < c["entry_date"]:
                x["exit_date"], x["closed_why"] = x["exit_by"], "its time window ended"
        cur = next((x for x in led if x["asset"] == c["asset"] and not x.get("exit_date")), None)
        if cur and cur["dir"] == c["dir"]:
            cur["exit_by"] = max(cur["exit_by"], c["exit_by"])
            cur["evidence"] = c["evidence"]
            continue
        if cur:   # the spiders flipped: close it today, enter the other side
            cur["exit_date"], cur["closed_why"] = today, "the graded spiders flipped to the other side"
        if any(x["asset"] == c["asset"] and x["entry_date"] == c["entry_date"] and x["dir"] == c["dir"] for x in led):
            continue
        is_open = c["exit_by"] > today
        if is_open and sum(1 for x in led if not x.get("exit_date") and x["exit_by"] > today) >= MAX_OPEN:
            watch.append({"asset": c["asset"], "direction": "long" if c["dir"] > 0 else "short", "spider": c["evidence"][-1]["src"],
                          "why": c["evidence"][-1]["text"], "reason": "the book is full (8 ideas)", "date": c["entry_date"]})
            continue
        led.append(dict(c, id=f"{c['asset'].lower()}-{c['entry_date']}"))
    return led


def weights_for(active: list) -> dict:
    tot = max(sum(x["conviction"] for x in active), DENOM)
    return {x["id"]: min(CAP_W, 100.0 * x["conviction"] / tot) / 100.0 for x in active}


def build(fixture=False, signals_path=None, hubs_dir=HUBS, data_dir=None, old_path=OUT, today=None) -> dict:
    data_dir = data_dir or os.path.join(ROOT, "data")
    today = today or (FIX_TODAY if fixture else dt.date.today().isoformat())
    spath = signals_path or (FIX_SIGNALS if fixture else os.path.join(hubs_dir, "spider_signals.json"))
    doc = load_signals(spath)
    ctx = hub_context(hubs_dir)
    src_kind = "sample" if fixture else "spiders"
    old = _read_json(old_path, {}) if old_path else {}
    old_led = (old or {}).get("ledger") or [] if (old or {}).get("book_source") == src_kind else []
    cands, watch = candidates(doc, today) if doc else ([], [])
    led = merge_ledger(old_led, cands, today, watch)

    start = min([x["entry_date"] for x in led] or [today])
    P = Prices(fixture, data_dir, _add_days(start, -100), today)
    bench, bc = None, {}
    for b in BENCHES:
        bc = P.closes(b)
        if bc:
            bench = b
            break
    last_day = max(bc) if bc else today
    # close what ran out
    for x in led:
        if not x.get("exit_date") and x["exit_by"] <= last_day:
            x["exit_date"], x["closed_why"] = x["exit_by"], "its time window ended"
    ideas, closed = [], []
    for x in led:
        c = P.closes(x["asset"])
        if x.get("entry_ref") is None and c:
            dref, ref = close_on(c, x["entry_date"])
            x["entry_ref"], x["entry_ref_date"] = ref, dref
        end_day = min(x.get("exit_date") or last_day, last_day)
        dl, lp = close_on(c, end_day) if c else (None, None)
        res = (x["dir"] * (lp / x["entry_ref"] - 1)) if (lp and x.get("entry_ref")) else None
        x["result_pct"] = _pct(res, 2)
        x["price"] = "ok" if res is not None else "pending"
        x["last"], x["last_date"] = lp, dl
        (closed if x.get("exit_date") else ideas).append(x)

    # the curve: every day from the first entry, the active ideas' weighted daily moves (missing price = flat)
    days = sorted(d for d in bc if d >= start) if bc else []
    curve, nav, bnav = [], 1.0, 1.0
    for i, d in enumerate(days):
        if i:
            p = days[i - 1]
            act = [x for x in led if x["entry_date"] <= p and (x.get("exit_date") or "9999") >= d]
            w = weights_for(act)
            r = 0.0
            for x in act:
                c = P.closes(x["asset"])
                _, a0 = close_on(c, p) if c else (None, None)
                _, a1 = close_on(c, d) if c else (None, None)
                if a0 and a1:
                    r += w[x["id"]] * x["dir"] * (a1 / a0 - 1)
            nav *= 1 + r
            bnav *= bc[d] / bc[p]
        curve.append([d, round(nav * 100, 3), round(bnav * 100, 3)])

    wnow = weights_for(ideas)
    vol_cache = {}
    out_ideas = []
    for x in sorted(ideas, key=lambda x: -x["conviction"]):
        c = P.closes(x["asset"])
        if x["asset"] not in vol_cache:
            vol_cache[x["asset"]] = daily_vol(c, last_day) if c else None
        v = vol_cache[x["asset"]]
        hd = x.get("horizon_days") or 7
        move = v * math.sqrt(min(hd, 63) * 5 / 7) if v else None
        word = "falls" if x["dir"] > 0 else "rises"
        wrong = (f"{x['asset']} {word} more than {abs(_pct(1.5 * move, 1))}% from the entry close (1.5x its usual move over the window), "
                 "or the graded spiders flip" if move else "the graded spiders flip to the other side (price pending)")
        risk = []
        if move:
            risk.append(f"Usual move over {hd} days: about \u00b1{_pct(move, 1)}%")
        if x["asset"] in ("NQ", "ES", "QQQ", "SPY", "SMH", "XLK"):
            risk += ctx["risk_index"][:1]
        if ctx["earn"].get(x["asset"]):
            risk.append(f"{x['asset']} reports around {_short_date(_d(ctx['earn'][x['asset']]))}")
        risk += ctx["risk_all"][:1]
        out_ideas.append({
            "id": x["id"], "asset": x["asset"], "name": NAMES.get(x["asset"], x["asset"]), "direction": "long" if x["dir"] > 0 else "short",
            "horizon": horizon_word(hd), "horizon_days": hd, "conviction": x["conviction"], "weight_pct": round(wnow[x["id"]] * 100, 1),
            "evidence": x["evidence"], "wrong_if": wrong, "risk": "; ".join(risk) or "no hub risk note tonight",
            "entry_date": x["entry_date"], "entry_ref": x.get("entry_ref"), "exit_by": x["exit_by"],
            "last": x["last"], "last_date": x["last_date"], "result_pct": x["result_pct"], "price": x["price"],
            "price_src": P.src.get(x["asset"], "pending")})
    out_closed = [{"id": x["id"], "asset": x["asset"], "name": NAMES.get(x["asset"], x["asset"]), "direction": "long" if x["dir"] > 0 else "short",
                   "entry_date": x["entry_date"], "exit_date": x["exit_date"], "result_pct": x["result_pct"], "why_closed": x.get("closed_why"),
                   "conviction": x["conviction"]} for x in sorted(closed, key=lambda x: x["exit_date"], reverse=True)]
    graded = [c["result_pct"] for c in out_closed if c["result_pct"] is not None]
    wins = sum(1 for r in graded if r > 0)
    record = {"closed_n": len(graded), "wins": wins, "win_rate": round(100.0 * wins / len(graded)) if graded else None,
              "avg_pct": round(sum(graded) / len(graded), 2) if graded else None}
    invested = round(sum(i["weight_pct"] for i in out_ideas), 1)
    paper = round(curve[-1][1] - 100, 2) if curve else None
    bpct = round(curve[-1][2] - 100, 2) if curve else None
    n = len(out_ideas)
    if not doc:
        status, note = "thin", "not enough evidence yet: the spiders' graded signals file is not here yet, so the book holds no ideas"
    elif n == 0:
        status, note = "thin", "not enough evidence yet: no graded spider signal is strong enough tonight"
    elif n < MIN_BOOK:
        status, note = "thin", f"not enough evidence yet for a full book: {n} idea{'s' if n != 1 else ''}, the rest stays in cash"
    else:
        status, note = "ok", f"{n} ideas backed by graded spiders; {round(100 - invested, 1)}% in cash"
    sign = lambda v: ("+" if v > 0 else "\u2212" if v < 0 else "") + f"{abs(v):.1f}%"
    if curve and n:
        line = f"{n} idea{'s' if n != 1 else ''} \u00b7 paper {sign(paper)} vs {bench} {sign(bpct)} since {_short_date(curve[0][0])}"
    elif curve and closed:
        line = f"No open ideas \u00b7 paper {sign(paper)} vs {bench} {sign(bpct)} since {_short_date(curve[0][0])}"
    else:
        line = "Not enough evidence yet \u00b7 waiting on the spiders"
    grades = []
    for k, g in sorted(((doc or {}).get("grades") or {}).items()):
        try:
            grades.append({"spider": k, "n": int(g.get("n", 0)), "hits": int(g.get("hits", 0)), "hit_rate": round(float(g.get("hit_rate", 0)) * 100),
                           "weight": g.get("weight"), "used": grade_ok(g)})
        except Exception:
            continue
    seen, wl = set(), []
    for w in sorted(watch, key=lambda w: w.get("date") or "", reverse=True):
        k = (w["asset"], w["reason"])
        if k not in seen:
            seen.add(k)
            wl.append(w)
    return {
        "v": 1, "id": "portfolio", "asof": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds") if not fixture else today + "T00:00:00Z",
        "today": today, "honesty": HONESTY, "mode": "paper", "status": status, "note": note, "book_source": src_kind,
        "signals": {"file": "nq/hubs/spider_signals.json" if not fixture else "sample (tools/money/fixtures)", "asof": (doc or {}).get("asof"),
                    "n": len((doc or {}).get("signals") or [])},
        "summary": {"ideas": n, "line": line, "since": curve[0][0] if curve else None, "paper_pct": paper, "bench": bench, "bench_pct": bpct,
                    "invested_pct": invested, "cash_pct": round(100 - invested, 1), "last_close": last_day},
        "ideas": out_ideas, "watching": wl[:8], "closed": out_closed[:20], "record": record, "curve": curve,
        "grades": grades, "lessons": [no_dollars(x) for x in ((doc or {}).get("lessons") or [])][:5] + ctx.get("lessons", [])[:2],
        "context": ctx["context"][:5], "hubs_used": ctx["used"],
        "method": (f"Only spiders with a graded record of {MIN_N}+ calls and a hit rate of {int(MIN_HIT * 100)}%+ count. Conviction = their "
                   f"weighted hit rate x how much record backs it; an idea needs {MIN_CONV}+. Weight = conviction / max(sum, 400), at most "
                   f"{int(CAP_W)}% each, the rest is cash. Entry = the close on the first agreeing signal's day; exit when its window ends or the "
                   "spiders flip. End-of-day prices only: NQ/ES futures exports, stocks from free end-of-day quotes; percentages only."),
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
        ok("schema: v1 portfolio with summary, ideas, curve, record", d["v"] == 1 and d["id"] == "portfolio" and isinstance(d["ideas"], list) and d["curve"])
        ok("4-8 ideas from the sample", MIN_BOOK <= len(d["ideas"]) <= MAX_OPEN)
        ok("honesty line present", d["honesty"] == HONESTY)
        ok("no dollar sign anywhere", "$" not in txt)
        ok("no Yahoo", "yahoo" not in txt.lower())
        ok("thin spiders (n < 12, hit < 53%) never make an idea", all(e["n"] >= MIN_N for i in d["ideas"] for e in i["evidence"]))
        ok("disagreeing spiders go to watching", any(w["asset"] == "AAPL" and "disagree" in w["reason"] for w in d["watching"]))
        ok("weights <= 25% each and <= 100% in all", all(i["weight_pct"] <= 25 for i in d["ideas"]) and d["summary"]["invested_pct"] <= 100)
        ok("closed ideas graded", d["record"]["closed_n"] >= 1)
        p = os.path.join(td, "p.json")
        write(d, p)
        d2 = build(fixture=True, old_path=p)
        ok("a second night keeps the ledger (same entries, same refs)", [x["entry_ref"] for x in d2["ledger"]] == [x["entry_ref"] for x in d["ledger"]])
        e = build(fixture=True, signals_path=os.path.join(td, "missing.json"), old_path=None)
        ok("no signals file = no invented picks, says not enough evidence", not e["ideas"] and "not enough evidence" in e["note"])
    print("selftest:", "OK" if not fails else f"{len(fails)} FAILED")
    return 0 if not fails else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Paper portfolio from the spiders' graded signals (research, not advice)")
    ap.add_argument("--fixture", action="store_true", help="offline: the bundled sample signals + frozen closes")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--out", default=None, help=f"output path (default {os.path.relpath(OUT, ROOT)}; --fixture prints unless --out)")
    ap.add_argument("--signals", default=None, help="a spider_signals.json path (default nq/hubs/spider_signals.json)")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    out = a.out or (None if a.fixture else OUT)
    doc = build(fixture=a.fixture, signals_path=a.signals, old_path=out if out and os.path.exists(out) else None)
    if out:
        write(doc, out)
        print(f"portfolio: {doc['summary']['line']} ({doc['status']}) -> {os.path.relpath(out, ROOT) if out.startswith(ROOT) else out}")
    else:
        print(json.dumps({k: doc[k] for k in ("status", "note", "summary", "record")}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
