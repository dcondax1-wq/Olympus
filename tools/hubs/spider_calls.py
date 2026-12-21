"""The spiders' learning loop (night-1221-spiders, owner 12-21: "everything the spyders learn should be pushed to give the best
investments ... we need to learn. You need to learn").

    python -X utf8 tools/hubs/spider_calls.py                  # calls -> log -> grade -> nq/hubs/spider_signals.json (no fetch but the stock prices)
    python -X utf8 tools/hubs/spider_calls.py --offline        # no network at all (single-stock calls stay ungraded)
    python -X utf8 tools/hubs/spider_calls.py --selftest       # offline fixtures, < 1 s
    python -X utf8 tools/hubs/spider_calls.py --out path.json

1. CALLS. Every spider turns what it caught into a dated, testable call {spider, asset, kind, direction up/down/flat, horizon_days,
   strength 0-100, why}. The rules are fixed in advance (written below, never tuned on the grades) and walk-forward: a call dated D
   uses only what was public by D (the COT report from its Friday release, CPI from mid next month, a close from that close).
   Re-running the rules over the cached histories (research/spiders/cache/, kept by tools/hubs/spiders_more.py and the crawler) is
   the backfill, so the grades start with real n; a call first logged more than 3 days after its date says "backfill": true.
2. LOG. research/spiders/calls.jsonl, append-only (a call id is never written twice, a line is never changed). Public-safe: market
   data and plain words only.
3. GRADE. When a call's horizon ends: NQ calls against the NQ futures daily closes (data/NQ_1d.csv, back-adjusted, futures only;
   never Yahoo / CFD); single-stock calls against the stock's daily close from Tiingo (the proxy adds the owner's key; until there
   is one they stay ungraded: "waiting for a price source"). Hit: up = the move was up, down = down, flat = within 1% x sqrt(horizon / 5). Per spider and per
   kind: n, hits, hit rate, average move in the call's direction, the base rate (what always calling the drift would have scored on
   the same windows) and the weight = hits shrunk toward 50% while n < 20: (hits + 0.5 k) / (n + k), k = max(0, 20 - n).
4. FEED. tools/web_public/nq/hubs/spider_signals.json: the open calls (horizon not ended), each spider's grade and up to 3 plain
   lessons; the Scout page and the Portfolio card read it. Hub-safe words only: no $ amount, no account word, no bot name, no URL.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "spider_signals.json")
LOG = os.path.join(ROOT, "research", "spiders", "calls.jsonl")
GRADES = os.path.join(ROOT, "research", "spiders", "grades.json")
CACHE = os.path.join(ROOT, "research", "spiders", "cache")
CRAWLER = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "crawler.json")
FIXTURE = os.path.join(HERE, "fixtures", "spider_signals.sample.json")
SHRINK_N = 20
BANNED = re.compile(r"\$|https?:|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|"
                    r"\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b", re.I)
NAMES = {"scout": "Scout", "jumper": "Jumper", "weaver": "Weaver", "runner": "Runner", "hunter": "Hunter", "diver": "Diver",
         "sentinel": "Sentinel", "courier": "Courier", "tracker": "Tracker", "mole": "Mole", "spinner": "Spinner", "watcher": "Watcher"}
KIND_WORDS = {"trend": "trend calls", "stretch": "snap-back calls", "yield_jump": "yield-jump calls", "core_cpi": "inflation-trend calls",
              "auction": "auction-demand calls", "am_flow": "asset-manager flow calls", "lev_crowd": "hedge-fund crowding calls",
              "fear": "put/call fear calls", "vix_term": "VIX stress calls", "credit": "credit-spread calls",
              "insider_breadth": "insider-breadth calls", "insider_cluster": "insider-cluster calls", "fed_move": "Fed-move calls",
              "revenue": "revenue-growth calls", "earnings": "earnings calls"}


def _d(s) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def _load(path: str):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def cache_rows(name: str, cache_dir: str = ""):
    j = _load(os.path.join(cache_dir or CACHE, f"{name}.json"))
    return (j or {}).get("rows") if isinstance(j, dict) else None


def call(spider, asset, kind, direction, horizon, strength, why, source, date, value=None, unit="", ref="") -> dict:
    """value = the real number behind the call (unit says what it is), ref = the report / filing / bar it came from (lead 12-21:
    "accurate data of what the spiders are thinking": no made-up or decorative numbers)"""
    cid = hashlib.sha1(f"{spider}|{kind}|{asset}|{date}".encode()).hexdigest()[:12]
    return {"id": cid, "spider": spider, "asset": asset, "kind": kind, "direction": direction, "horizon_days": int(horizon),
            "strength": int(max(0, min(100, round(strength)))), "why": re.sub(r"\s+", " ", why).strip(), "source": source,
            "date": str(date)[:10], "value": (round(value, 4) if isinstance(value, float) else value), "unit": unit, "ref": str(ref or date)[:60]}


def _pct(win: list, x: float) -> float:
    return 100.0 * sum(1 for v in win if v <= x) / len(win) if win else 50.0


def _next_weekday(d: dt.date) -> dt.date:
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


# ================================================================ the rules (fixed in advance; walk-forward)
def runner_calls(bars: list) -> list:
    """NQ futures closes. trend (Fridays): above the 50-day average and up over 20 days -> up 5 days; below and down -> down 5.
    stretch (daily): a 3-day move beyond 2 standard deviations (60-day) -> the other way for 3 days (snap-back)."""
    out = []
    c = [b["c"] for b in bars]
    for i in range(60, len(bars)):
        d = _d(bars[i]["d"])
        rets = [(c[k] - c[k - 1]) / bars[k - 1]["uc"] for k in range(i - 59, i + 1)]
        sd = statistics.pstdev(rets) or 1e-9
        if d.weekday() == 4 or (i + 1 < len(bars) and _d(bars[i + 1]["d"]).isocalendar()[1] != d.isocalendar()[1]):
            ma = sum(c[i - 49:i + 1]) / 50
            r20 = (c[i] - c[i - 20]) / bars[i - 20]["uc"]
            z = abs(r20) / (sd * math.sqrt(20))
            if c[i] > ma and r20 > 0:
                out.append(call("runner", "NQ", "trend", "up", 5, 40 + 20 * z, f"NQ is above its 50-day average and up {r20 * 100:.1f}% in "
                                "20 sessions: the trend is up.", "data/NQ_1d.csv", bars[i]["d"], r20 * 100, "% NQ 20-session change",
                                f"NQ close {bars[i]['d']}"))
            elif c[i] < ma and r20 < 0:
                out.append(call("runner", "NQ", "trend", "down", 5, 40 + 20 * z, f"NQ is below its 50-day average and down {abs(r20) * 100:.1f}% "
                                "in 20 sessions: the trend is down.", "data/NQ_1d.csv", bars[i]["d"], r20 * 100,
                                "% NQ 20-session change", f"NQ close {bars[i]['d']}"))
        r3 = (c[i] - c[i - 3]) / bars[i - 3]["uc"]
        lim = 2 * sd * math.sqrt(3)
        if abs(r3) > lim:
            up = r3 < 0
            out.append(call("runner", "NQ", "stretch", "up" if up else "down", 3, 40 + 25 * (abs(r3) / lim - 1) * 2,
                            f"NQ moved {r3 * 100:+.1f}% in 3 sessions, more than twice its usual swing: a snap-back "
                            f"{'up' if up else 'down'} is the call.", "data/NQ_1d.csv", bars[i]["d"], r3 * 100, "% NQ 3-session change",
                            f"NQ close {bars[i]['d']}"))
    return out


def weaver_calls(ust: list) -> list:
    """Treasury 10-year: up 20+ bp in 5 days -> NQ down 5 days; down 20+ bp -> NQ up 5 days."""
    out = []
    for i in range(5, len(ust)):
        ch = (ust[i]["y10"] - ust[i - 5]["y10"]) * 100
        if abs(ch) >= 20:
            up = ch < 0
            out.append(call("weaver", "NQ", "yield_jump", "up" if up else "down", 5, 40 + (abs(ch) - 20) * 2,
                            f"The 10-year Treasury yield moved {ch:+.0f} basis points in 5 days: {'falling rates help' if up else 'rising rates weigh on'} "
                            "growth stocks.", "home.treasury.gov", ust[i]["d"], round(ch), "bp 10-year 5-day change",
                            f"Treasury par curve {ust[i]['d']}"))
    return out


def hunter_calls(bls: dict) -> list:
    """Core CPI year-on-year lower than the month before -> NQ up 20 days; higher -> down 20 days. Dated the 15th of the next month
    (the next weekday): CPI is out by then, so no call uses a figure before it was public."""
    core = {(int(k[:4]), int(k[5:7])): v for k, v in ((bls or {}).get("core") or {}).items()}
    out = []
    for (y, m) in sorted(core):
        prev = (y - 1, m)
        p1 = (y, m - 1) if m > 1 else (y - 1, 12)
        p1y = (p1[0] - 1, p1[1])
        if prev not in core or p1 not in core or p1y not in core:
            continue
        a = (core[(y, m)] / core[prev] - 1) * 100
        b = (core[p1] / core[p1y] - 1) * 100
        if round(a, 1) == round(b, 1):
            continue
        rel = _next_weekday(dt.date(y + (m == 12), m % 12 + 1, 15))
        up = a < b
        out.append(call("hunter", "NQ", "core_cpi", "up" if up else "down", 20, 45 + abs(a - b) * 50,
                        f"Core inflation {'cooled' if up else 'heated up'}: {a:.1f}% a year, from {b:.1f}% the month before.",
                        "api.bls.gov", rel.isoformat(), round(a, 2), "% core CPI y/y", f"CPI {y}-{m:02d}"))
    return out


def courier_calls(auctions: list) -> list:
    """10- and 30-year Treasury auctions: bid-to-cover 0.15+ under the average of that term's 6 before -> NQ down 5 days (weak
    demand for bonds pushes yields up); 0.15+ over -> up 5 days."""
    out, by = [], {}
    for a in sorted(auctions or [], key=lambda r: r["d"]):
        hist = by.setdefault(a["term"], [])
        if len(hist) >= 6:
            avg = sum(h["btc"] for h in hist[-6:]) / 6
            diff = a["btc"] - avg
            if abs(diff) >= 0.15:
                up = diff > 0
                out.append(call("courier", "NQ", "auction", "up" if up else "down", 5, 40 + (abs(diff) - 0.15) * 150,
                                f"The {a['term'].lower()} auction drew a bid-to-cover of {a['btc']:.2f} against {avg:.2f} for the last six: "
                                f"{'strong' if up else 'weak'} demand for bonds.", "fiscaldata.treasury.gov", a["d"], a["btc"],
                                "bid-to-cover", f"{a['term']} auction {a['d']}"))
        hist.append(a)
    return out


def tracker_calls(cot: list) -> list:
    """CFTC (Nasdaq-100 E-mini, from the Friday release). am_flow: asset managers' weekly net change beyond 1 standard deviation of
    the last 52 weeks -> that way, 5 days. lev_crowd: leveraged funds' net in the top 10% of the last 3 years -> down 10 days
    (crowded), bottom 10% -> up 10 days."""
    from tools.hubs.spiders_more import cot_release
    out = []
    rows = sorted(cot or [], key=lambda r: r["d"])
    for i in range(53, len(rows)):
        r = rows[i]
        rel = cot_release(r["d"])
        chg = [(rows[k]["am_l"] - rows[k]["am_s"]) - (rows[k - 1]["am_l"] - rows[k - 1]["am_s"]) for k in range(i - 51, i + 1)]
        sd = statistics.pstdev(chg[:-1]) or 1e-9
        z = chg[-1] / sd
        if abs(z) >= 1:
            up = z > 0
            out.append(call("tracker", "NQ", "am_flow", "up" if up else "down", 5, 40 + (abs(z) - 1) * 25,
                            f"Asset managers {'added' if up else 'cut'} {abs(chg[-1]):,} net Nasdaq-100 E-mini contracts in the week "
                            "to " + f"{_d(r['d']):%b} {_d(r['d']).day}" + ": big money is moving " + ("in." if up else "out."), "cftc.gov", rel, chg[-1],
                            "contracts asset-manager net change", f"COT report {r['d']}"))
        win = [x["lev_l"] - x["lev_s"] for x in rows[max(0, i - 155):i + 1]]
        p = _pct(win, win[-1])
        if p >= 90 or p <= 10:
            up = p <= 10
            out.append(call("tracker", "NQ", "lev_crowd", "up" if up else "down", 10, 45 + (abs(p - 50) - 40) * 3,
                            f"Hedge funds are more net {'short' if up else 'long'} than {p if not up else 100 - p:.0f}% of the last "
                            f"{len(win)} weeks: a crowded bet often unwinds the other way.", "cftc.gov", rel, win[-1],
                            "contracts leveraged-fund net", f"COT report {r['d']}"))
    return out


def watcher_calls(pc: dict) -> list:
    """CBOE equity put/call, 5-day average against the last 120 days: top 10% (fear) -> NQ up 5 days, bottom 10% (calm) -> down 5."""
    from tools.hubs.spiders_more import pc_series
    s = pc_series(pc or {})
    out = []
    for i in range(64, len(s)):
        a5 = statistics.mean(v for _, v in s[i - 4:i + 1])
        win = [statistics.mean(v for _, v in s[k - 4:k + 1]) for k in range(max(4, i - 119), i + 1)]
        p = _pct(win, a5)
        if p >= 90 or p <= 10:
            up = p >= 90
            out.append(call("watcher", "NQ", "fear", "up" if up else "down", 5, 45 + (abs(p - 50) - 40) * 3,
                            f"Equity put/call averaged {a5:.2f} over 5 days, {'higher' if up else 'lower'} than {p if up else 100 - p:.0f}% "
                            f"of the last {len(win)} days: the crowd is {'scared (often near a low)' if up else 'calm (often near a top)'}.",
                            "cboe.com", s[i][0], round(a5, 3), "equity put/call 5-day average", f"CBOE daily {s[i][0]}"))
    return out


def spinner_calls(term: list, fred: dict | None = None) -> list:
    """VIX at or above 3-month VIX (fear now above fear later) -> NQ up 10 days (stress tends to snap back). (FRED's credit spread
    was dropped 12-21: its site refuses this container.)"""
    out = []
    for r in term or []:
        ratio = r["vix"] / r["vix3m"]
        if ratio >= 1.0:
            out.append(call("spinner", "NQ", "vix_term", "up", 10, 45 + (ratio - 1) * 300,
                            f"VIX {r['vix']:.1f} is at or above 3-month VIX {r['vix3m']:.1f}: short-term fear is extreme, and it tends to fade.",
                            "cboe.com", r["d"], round(ratio, 3), "VIX / 3-month VIX", f"CBOE close {r['d']}"))
    return out


def mole_calls(rows: list, today: str) -> list:
    """Form 4 open-market buys. insider_cluster: 2+ insiders of a Nasdaq-100 company in 30 days -> that stock up 60 days.
    insider_breadth (Fridays): companies with a cluster in the last 30 days at 1.5x their 26-week median and 5+ -> NQ up 20 days."""
    from tools.hubs.spiders_more import insider_clusters
    rows = rows or []
    if not rows:
        return []
    out, seen = [], set()
    first = _d(min(r["d"] for r in rows))
    d = first + dt.timedelta(days=(4 - first.weekday()) % 7)
    counts = []
    end = _d(today)
    while d <= end:
        iso = d.isoformat()
        for g in insider_clusters(rows, iso, ndx_only=True):
            key = (g["issuer"], g["last"][:7])
            if key not in seen:
                seen.add(key)
                out.append(call("mole", g["issuer"], "insider_cluster", "up", 60, 50 + 10 * (g["n"] - 2),
                                f"{g['n']} different insiders of {g['issuer']} bought shares on the open market within 30 days.",
                                "efts.sec.gov", g["last"], g["n"], "insiders buying in 30 days",
                                f"Form 4 {g['adsh'][-1]}" if g.get("adsh") else f"Form 4 {g['last']}"))
        n = len(insider_clusters(rows, iso, ndx_only=False))
        if len(counts) >= 26 and (d - first).days > 60:
            med = statistics.median(counts[-26:])
            if n >= 5 and n >= 1.5 * max(med, 1):
                out.append(call("mole", "NQ", "insider_breadth", "up", 20, 45 + min(40, (n / max(med, 1) - 1.5) * 30),
                                f"{n} companies had 2+ insiders buying on the open market in 30 days, against a usual {med:.0f}: "
                                "insiders see value.", "efts.sec.gov", iso, n, "companies with an insider-buying cluster",
                                f"Form 4 search to {iso}"))
        counts.append(n)
        d += dt.timedelta(days=7)
    return out


def crawler_calls(crawler: dict) -> list:
    """Calls from the crawler's own documents (live only, dated the day they were read): jumper (the Fed's move), scout (revenue
    growth of a heavyweight's latest quarter), diver (an earnings release)."""
    out = []
    for doc in (crawler or {}).get("docs") or []:
        did = doc.get("id", "")
        if did == "fomc":
            text = " ".join(b.get("x", "") for b in doc.get("blocks", []) if b.get("t") == "p")
            m = re.search(r"decided to (raise|lower|maintain)", text)
            if m and m.group(1) != "maintain":
                up = m.group(1) == "lower"
                out.append(call("jumper", "NQ", "fed_move", "up" if up else "down", 20, 60,
                                f"The Fed {'cut' if up else 'raised'} its policy rate on {doc.get('date')}: cheaper money helps growth stocks."
                                if up else f"The Fed raised its policy rate on {doc.get('date')}: dearer money weighs on growth stocks.",
                                "federalreserve.gov", doc.get("date") or doc.get("fetched"), None, "",
                                f"FOMC statement {doc.get('date')}"))
        elif did.startswith("sec-"):
            tick = did[4:].upper()
            for b in doc.get("blocks", []):
                if b.get("t") == "o" and b.get("id", "").endswith("-rev"):
                    m = re.match(r"([+-]?\d+)% y/y", b.get("l", ""))
                    if not m:
                        continue
                    g = int(m.group(1))
                    if g >= 20 or g < 0:
                        up = g >= 20
                        out.append(call("scout", tick, "revenue", "up" if up else "down", 60, 45 + min(40, abs(g) / 2),
                                        f"{tick} revenue {'grew' if up else 'shrank'} {abs(g)}% on the year in its latest filing.",
                                        "data.sec.gov", doc.get("fetched") or doc.get("date"), g, "% revenue y/y",
                                        f"{doc.get('short') or tick} period {doc.get('date')}"))
    earn = ((crawler or {}).get("facts") or {}).get("earn") or {}
    for tick, e in earn.items():
        g = e.get("growth") if isinstance(e, dict) else None
        if g is None or not e.get("filed"):
            continue
        if g >= 15 or g <= 0:
            up = g >= 15
            out.append(call("diver", tick, "earnings", "up" if up else "down", 20, 45 + min(40, abs(g) / 2),
                            f"{tick}'s earnings release showed growth of {g:+.0f}%.", "sec.gov EDGAR", e["filed"], g, "% growth in the release",
                            f"8-K {e.get('accn') or e['filed']}"))
    return out


def cooldown(calls: list, days_of: dict | None = None) -> list:
    """one open call per spider + kind + asset: a new one waits until the last one's horizon has run (no double counting)"""
    out, until = [], {}
    for c in sorted(calls, key=lambda c: (c["date"], c["spider"], c["kind"], c["asset"])):
        k = (c["spider"], c["kind"], c["asset"])
        if k in until and c["date"] <= until[k]:
            continue
        out.append(c)
        until[k] = (_d(c["date"]) + dt.timedelta(days=math.ceil(c["horizon_days"] * 7 / 5))).isoformat()
    return out


def all_calls(bars: list, today: str, cache_dir: str = "", crawler: dict | None = None, term: list | None = None) -> list:
    from tools.hubs.spiders_more import read_vix_term
    out = runner_calls(bars)
    out += weaver_calls(cache_rows("ust", cache_dir) or [])
    out += hunter_calls(cache_rows("bls", cache_dir) or {})
    out += courier_calls(cache_rows("auctions", cache_dir) or [])
    out += tracker_calls(cache_rows("cot_nq", cache_dir) or [])
    out += watcher_calls(cache_rows("putcall", cache_dir) or {})
    out += spinner_calls(read_vix_term() if term is None else term)
    out += mole_calls(cache_rows("insider_buys", cache_dir) or [], today)
    out += crawler_calls(crawler if crawler is not None else (_load(CRAWLER) or {}))
    first = bars[60]["d"] if len(bars) > 60 else today
    out = [c for c in out if first <= c["date"] <= today and not BANNED.search(c["why"])]
    return cooldown(out)


# ================================================================ the append-only log
def read_log(path: str = LOG) -> list:
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for ln in fh:
                ln = ln.strip()
                if ln:
                    try:
                        rows.append(json.loads(ln))
                    except ValueError:
                        continue
    except OSError:
        pass
    return rows


def append_log(calls: list, today: str, path: str = LOG) -> int:
    have = {r.get("id") for r in read_log(path)}
    new = [dict(c, logged=today, backfill=(_d(today) - _d(c["date"])).days > 3) for c in calls if c["id"] not in have]
    if new:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            for c in new:
                fh.write(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n")
    return len(new)


# ================================================================ grading
TIINGO = "https://api.tiingo.com/tiingo/daily/{t}/prices?startDate={s}"


def tiingo_closes(tick: str, start: str = "2021-01-01", fetch=None) -> dict:
    """{date: adjusted close} of a US stock from Tiingo's daily prices. The key is never here: the request carries the placeholder
    "Authorization: Token PROXY" and the environment's network proxy puts the owner's key in (lead 12-21). No key yet -> 401/403 ->
    raises, and the single-stock calls stay ungraded ("waiting for a price source")."""
    import urllib.request
    url = TIINGO.format(t=tick.lower().replace(".", "-"), s=start)
    if fetch is None:
        req = urllib.request.Request(url, headers={"User-Agent": "Olympus-research/1.0", "Authorization": "Token PROXY",
                                                   "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
    else:
        raw = fetch(url)
    rows = json.loads(raw.decode("utf-8"))
    if not isinstance(rows, list):
        raise ValueError("Tiingo: no price list")
    out = {}
    for r in rows:
        try:
            out[str(r["date"])[:10]] = float(r.get("adjClose") or r["close"])
        except (KeyError, TypeError, ValueError):
            continue
    if not out:
        raise ValueError("Tiingo: empty")
    return out


def flat_band(h: int) -> float:
    return 0.01 * math.sqrt(h / 5)


def grade_one(c: dict, series: list) -> dict | None:
    """series = [(date, close, denominator)] oldest first -> the grade, None while the horizon has not ended"""
    idx = None
    for i, (d, _, _) in enumerate(series):
        if d <= c["date"]:
            idx = i
        else:
            break
    if idx is None or idx + c["horizon_days"] >= len(series):
        return None
    d0, c0, u0 = series[idx]
    d1, c1, _ = series[idx + c["horizon_days"]]
    ret = (c1 - c0) / u0
    hit = ret > 0 if c["direction"] == "up" else ret < 0 if c["direction"] == "down" else abs(ret) < flat_band(c["horizon_days"])
    move = ret if c["direction"] == "up" else -ret if c["direction"] == "down" else -abs(ret)
    return {"entry": d0, "exit": d1, "ret": round(ret * 100, 3), "hit": bool(hit), "move": round(move * 100, 3)}


def base_up(series: list, h: int) -> float:
    """share of all h-day windows of the series that ended up (the drift a blind 'always up' call rides)"""
    n = len(series) - h
    if n <= 0:
        return 0.5
    return sum(1 for i in range(n) if series[i + h][1] > series[i][1]) / n


def weight(hits: int, n: int) -> float:
    k = max(0, SHRINK_N - n)
    return round(100 * (hits + 0.5 * k) / (n + k), 1) if n + k else 50.0


def grade_all(calls: list, bars: list, today: str, stock_fetch=None, offline: bool = False) -> tuple:
    """-> (graded {id: grade or {"pending"/"ungraded"}}, stock_note)"""
    nq = [(b["d"], b["c"], b["uc"]) for b in bars]
    stocks, note = {}, ""
    need = sorted({c["asset"] for c in calls if c["asset"] not in ("NQ", "ES")})
    if need and not offline:
        for t in need:
            try:
                s = tiingo_closes(t, fetch=stock_fetch)
                stocks[t] = [(d, v, v) for d, v in sorted(s.items())]
            except Exception:  # noqa: BLE001 - refused once (no key yet): do not knock on every ticker, never work around it
                note = "single-stock calls stay ungraded: waiting for a price source"
                break
    elif need:
        note = "single-stock calls stay ungraded: waiting for a price source"
    out = {}
    for c in calls:
        series = nq if c["asset"] == "NQ" else stocks.get(c["asset"])
        if series is None:
            out[c["id"]] = {"status": "ungraded"}
            continue
        g = grade_one(c, series)
        out[c["id"]] = dict(g, status="graded") if g else {"status": "pending"}
    return out, note


def summarize(calls: list, graded: dict, bars: list) -> dict:
    nq = [(b["d"], b["c"], b["uc"]) for b in bars]
    bu = {}
    agg: dict = {}
    for c in calls:
        g = graded.get(c["id"]) or {}
        if g.get("status") != "graded":
            continue
        for key in (c["spider"], f"{c['spider']}:{c['kind']}"):
            a = agg.setdefault(key, {"n": 0, "hits": 0, "moves": [], "base": []})
            a["n"] += 1
            a["hits"] += int(g["hit"])
            a["moves"].append(g["move"])
            if c["asset"] == "NQ":
                h = c["horizon_days"]
                if h not in bu:
                    bu[h] = base_up(nq, h)
                a["base"].append(bu[h] if c["direction"] == "up" else 1 - bu[h] if c["direction"] == "down" else 0.5)
    out = {}
    for k, a in agg.items():
        hr = 100 * a["hits"] / a["n"]
        base = 100 * statistics.mean(a["base"]) if a["base"] else 50.0
        out[k] = {"n": a["n"], "hits": a["hits"], "hit_rate": round(hr, 1), "weight": weight(a["hits"], a["n"]),
                  "avg_move": round(statistics.mean(a["moves"]), 2), "base": round(base, 1), "edge": round(hr - base, 1)}
    return out


def lessons(calls: list, graded: dict, summ: dict, today: str) -> list:
    total = sum(1 for g in graded.values() if g.get("status") == "graded")
    if total < 5:
        return ["Not enough graded calls yet: the spiders are still gathering their first results."]
    wk = (_d(today) - dt.timedelta(days=7)).isoformat()
    week = [(c, graded[c["id"]]) for c in calls if (graded.get(c["id"]) or {}).get("status") == "graded" and graded[c["id"]]["exit"] > wk]
    out = []
    if len(week) == 1:
        c, g = week[0]
        out.append(f"One call reached its end this week: {NAMES[c['spider']]}'s {KIND_WORDS.get(c['kind'], c['kind']).rstrip('s')} "
                   f"was {'right' if g['hit'] else 'wrong'} ({g['move']:+.1f}% its way).")
    elif week:
        h = sum(1 for _, g in week if g["hit"])
        best = max(week, key=lambda x: x[1]["move"])
        out.append(f"{len(week)} calls reached their end this week and {h} {'were' if h != 1 else 'was'} right; the best was "
                   f"{NAMES[best[0]['spider']]}'s {KIND_WORDS.get(best[0]['kind'], best[0]['kind']).rstrip('s')} ({best[1]['move']:+.1f}% its way).")
    else:
        out.append("No call reached its end this week, so the grades did not move.")
    kinds = [(k, v) for k, v in summ.items() if ":" in k and v["n"] >= SHRINK_N]
    kinds.sort(key=lambda kv: -abs(kv[1]["edge"]) * math.sqrt(kv[1]["n"]))
    for k, v in kinds:
        if len(out) >= 3:
            break
        sp, kind = k.split(":", 1)
        what = f"{NAMES.get(sp, sp)}'s {KIND_WORDS.get(kind, kind.replace('_', ' ') + ' calls')}"
        if v["edge"] >= 3:
            out.append(f"{what} were right {v['hit_rate']:.0f}% of {v['n']} times, {v['edge']:.0f} points better than always betting on "
                       f"the drift (average {v['avg_move']:+.2f}% their way): trusted more.")
        elif v["edge"] <= -3:
            out.append(f"{what} were right only {v['hit_rate']:.0f}% of {v['n']} times, {abs(v['edge']):.0f} points worse than always "
                       f"betting on the drift: trusted less.")
        else:
            out.append(f"{what} were right {v['hit_rate']:.0f}% of {v['n']} times, no better than the drift: no edge yet.")
    if len(out) < 3 and not kinds:
        out.append("No single kind of call has 20 graded results yet, so every weight is still pulled toward a coin flip.")
    return [x for x in out if not BANNED.search(x)][:3]


# ================================================================ the feed
def build(bars: list, today: str, cache_dir: str = "", log_path: str = LOG, crawler: dict | None = None, term: list | None = None,
          offline: bool = False, stock_fetch=None, now_iso: str = "") -> tuple:
    calls_now = all_calls(bars, today, cache_dir, crawler, term)
    added = append_log(calls_now, today, log_path)
    logged = read_log(log_path)
    graded, note = grade_all(logged, bars, today, stock_fetch, offline)
    summ = summarize(logged, graded, bars)
    grades = {sp: {k: summ[sp][k] for k in ("n", "hits", "hit_rate", "weight")} | {k: summ[sp][k] for k in ("avg_move", "base", "edge")}
              for sp in NAMES if sp in summ}
    for sp in NAMES:
        grades.setdefault(sp, {"n": 0, "hits": 0, "hit_rate": None, "weight": 50.0})
    kinds = {k: v for k, v in summ.items() if ":" in k}
    open_calls = [c for c in logged if (graded.get(c["id"]) or {}).get("status") in ("pending", "ungraded")
                  and (_d(today) - _d(c["date"])).days <= math.ceil(c["horizon_days"] * 7 / 5) + 3]
    signals = []
    for c in sorted(open_calls, key=lambda c: (c["date"], c["strength"]), reverse=True):
        w = (kinds.get(f"{c['spider']}:{c['kind']}") or {}).get("weight", grades[c["spider"]]["weight"])
        signals.append({k: c[k] for k in ("id", "spider", "asset", "kind", "direction", "horizon_days", "strength", "why", "source", "date")}
                       | {"value": c.get("value"), "unit": c.get("unit", ""), "ref": c.get("ref", c["date"]), "weight": w, "score": round(c["strength"] * (w or 50) / 100, 1),
                          "graded": (graded.get(c["id"]) or {}).get("status") != "ungraded"})
    out = {"v": 1, "id": "spider_signals", "asof": now_iso or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "signals": signals, "grades": grades, "lessons": lessons(logged, graded, summ, today),
           "kinds": kinds, "units": "hit_rate, weight, base, edge in percent (0-100); avg_move in percent of price, in the call's direction",
           "counts": {"logged": len(logged), "added": added, "graded": sum(1 for g in graded.values() if g.get("status") == "graded"),
                      "pending": sum(1 for g in graded.values() if g.get("status") == "pending"),
                      "ungraded": sum(1 for g in graded.values() if g.get("status") == "ungraded"),
                      "backfill": sum(1 for c in logged if c.get("backfill"))},
           "note": note, "names": NAMES,
           "thinks": thinks(crawler if crawler is not None else (_load(CRAWLER) or {}), logged, graded, grades, today)}
    full = {"asof": out["asof"], "summary": summ, "graded": graded}
    return out, full


DOC_SPIDER = {"nq-week": "runner", "fomc": "jumper", "ust": "weaver"}


def thinks(crawler: dict, logged: list, graded: dict, grades: dict, today: str) -> list:
    """What each spider thinks now (lead 12-21: "accurate data of what the spiders are thinking"): per spider, the newest thing it
    read (an observation from its newest document, with the figure as printed there, the document's date and source) and its newest
    call with the real number behind it, the report it came from and how it ended. Only numbers that are in the data; no filler."""
    docs = {}
    for d in (crawler or {}).get("docs") or []:
        sp = d.get("spider") or DOC_SPIDER.get(d.get("id"), "scout" if str(d.get("id", "")).startswith("sec-") else "")
        if sp and (sp not in docs or str(d.get("fetched") or d.get("date") or "") > str(docs[sp].get("fetched") or docs[sp].get("date") or "")):
            docs[sp] = d
    last = {}
    for c in logged:
        if c["spider"] not in last or (c["date"], c["id"]) > (last[c["spider"]]["date"], last[c["spider"]]["id"]):
            last[c["spider"]] = c
    out = []
    for sp, name in NAMES.items():
        row = {"spider": sp, "name": name, "n": grades.get(sp, {}).get("n", 0), "hit_rate": grades.get(sp, {}).get("hit_rate")}
        d = docs.get(sp)
        if d:
            ob = next((b for b in d.get("blocks", []) if b.get("t") == "o"), None)
            if ob and not BANNED.search(ob.get("x", "")):
                row.update(read=ob["x"], figure=ob.get("a", ""), read_date=str(d.get("asof") or d.get("date") or "")[:10],
                           source=d.get("src", ""), doc=d.get("short", ""))
        c = last.get(sp)
        if c:
            g = graded.get(c["id"]) or {}
            row["call"] = {k: c.get(k) for k in ("asset", "kind", "direction", "horizon_days", "strength", "why", "value", "unit", "ref", "date")}
            row["call"]["status"] = g.get("status", "pending")
            if g.get("status") == "graded":
                row["call"].update(hit=g["hit"], ret=g["ret"])
            elif g.get("status") == "ungraded":
                row["call"]["note"] = "waiting for a price source"
        if "read" not in row and "call" not in row:
            row["read"] = "Nothing read yet."
        out.append(row)
    return out


def read_bars() -> list:
    from tools.hubs.crawler_build import read_nq
    return read_nq()


def _write(path: str, obj, compact=True) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":") if compact else None, indent=None if compact else 1, sort_keys=False)
    os.replace(tmp, path)


# ================================================================ selftest
def _fake_bars(n=400, start=dt.date(2024, 1, 1), drift=0.001, seed=7):
    import random
    rnd = random.Random(seed)
    out, p, d = [], 20000.0, start
    while len(out) < n:
        if d.weekday() < 5:
            p *= 1 + drift + rnd.gauss(0, 0.012)
            out.append({"d": d.isoformat(), "o": p, "h": p, "l": p, "c": p, "uc": p})
        d += dt.timedelta(days=1)
    return out


def selftest() -> int:
    import tempfile
    res = []

    def check(name, ok, detail=""):
        res.append(bool(ok))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:300]}"))
    bars = _fake_bars()
    c = call("runner", "NQ", "trend", "up", 5, 70, "x", "s", bars[100]["d"])
    g = grade_one(c, [(b["d"], b["c"], b["uc"]) for b in bars])
    exp = (bars[105]["c"] - bars[100]["c"]) / bars[100]["uc"] * 100
    check("grade: entry = that close, exit = 5 bars later, hit = the sign", abs(g["ret"] - exp) < 1e-3 and g["hit"] == (exp > 0), g)
    late = call("runner", "NQ", "trend", "up", 5, 70, "x", "s", bars[-2]["d"])
    check("grade: a horizon not ended yet stays pending", grade_one(late, [(b["d"], b["c"], b["uc"]) for b in bars]) is None)
    check("weight: 0 graded -> 50; 10 of 10 -> shrunk to 75; 30 of 40 -> 75 (no shrink at n >= 20)",
          weight(0, 0) == 50.0 and weight(10, 10) == 75.0 and weight(30, 40) == 75.0, (weight(0, 0), weight(10, 10), weight(30, 40)))
    rc = runner_calls(bars)
    check("runner: trend + stretch calls, every one dated on a bar, none in the 60-bar warm-up",
          rc and {x["kind"] for x in rc} <= {"trend", "stretch"} and min(x["date"] for x in rc) >= bars[60]["d"], len(rc))
    # walk-forward: the calls dated up to day D are the same whether or not the later bars exist
    cut = bars[250]["d"]
    a = [x for x in runner_calls(bars[:251]) if x["date"] <= cut]
    b = [x for x in runner_calls(bars) if x["date"] <= cut]
    trend_only = lambda L: [x for x in L if x["kind"] != "trend" or x["date"] != cut]   # noqa: E731 (the last bar's week end is unknown)
    check("walk-forward: no call changes when later bars are added (no peeking)", trend_only(a) == trend_only(b), (len(a), len(b)))
    cot = [{"d": (dt.date(2023, 1, 3) + dt.timedelta(weeks=i)).isoformat(), "lev_l": 50000 + (i % 7) * 900, "lev_s": 50000,
            "am_l": 100000 + (i % 5) * 300 + (8000 if i == 70 else 0), "am_s": 30000} for i in range(80)]
    tc = tracker_calls(cot)
    check("tracker: dated on the Friday release, the week-70 asset-manager jump is an up call",
          any(x["kind"] == "am_flow" and x["direction"] == "up" and x["date"] == "2024-05-10" for x in tc), [x["date"] for x in tc][:5])
    hc = hunter_calls({"core": {"2025-01": 100, "2025-02": 100.2, "2026-01": 103.0, "2026-02": 103.1}})
    check("hunter: core CPI cooled -> up, dated the 15th of the next month (a weekday)", hc and hc[0]["direction"] == "up"
          and hc[0]["date"] == "2026-03-16", hc)
    with tempfile.TemporaryDirectory() as td:
        log = os.path.join(td, "calls.jsonl")
        out, _ = build(bars, bars[-1]["d"], cache_dir=os.path.join(td, "nocache"), log_path=log, crawler={}, term=[], offline=True,
                       now_iso="2026-12-21T00:00:00+00:00")
        n1 = len(read_log(log))
        build(bars, bars[-1]["d"], cache_dir=os.path.join(td, "nocache"), log_path=log, crawler={}, term=[], offline=True)
        check("log: append-only, a rerun adds nothing (ids unique)", n1 == len(read_log(log)) and n1 == len({r["id"] for r in read_log(log)}) and n1 > 0, n1)
        check("log: past calls on a first run are marked backfill", all(r["backfill"] for r in read_log(log)[:-3]))
    keys = {"v", "id", "asof", "signals", "grades", "lessons"}
    check("feed: the exact keys the Portfolio card reads", keys <= set(out) and out["v"] == 1 and out["id"] == "spider_signals", list(out))
    sk = {"id", "spider", "asset", "kind", "direction", "horizon_days", "strength", "why", "source", "date"}
    check("feed: every signal has the 10 keys; every grade n / hits / hit_rate / weight",
          all(sk <= set(s) for s in out["signals"]) and all({"n", "hits", "hit_rate", "weight"} <= set(g) for g in out["grades"].values()),
          out["signals"][:1])
    check("feed: runner graded with real n, lessons in words, nothing banned",
          out["grades"]["runner"]["n"] > 20 and out["lessons"] and not BANNED.search(json.dumps(out)), out["grades"]["runner"])
    few, _ = summarize([], {}, bars), None
    check("lessons: under 5 graded calls says so", lessons([], {}, {}, "2026-12-21") == ["Not enough graded calls yet: the spiders are still "
                                                                                       "gathering their first results."])
    fx = _load(FIXTURE)
    check("fixture: tools/hubs/fixtures/spider_signals.sample.json has the same keys", isinstance(fx, dict) and keys <= set(fx), FIXTURE)
    print(f"spider_calls selftest: {sum(res)}/{len(res)} passed")
    return 0 if all(res) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="the spiders' learning loop -> nq/hubs/spider_signals.json")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="no network (single-stock calls stay ungraded)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--fixture", action="store_true", help="also write the fixture copy (tools/hubs/fixtures/spider_signals.sample.json)")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    bars = read_bars()
    if len(bars) < 80:
        print("spider_calls: too few NQ bars, nothing written", file=sys.stderr)
        return 1
    from zoneinfo import ZoneInfo
    now = dt.datetime.now(ZoneInfo("America/New_York"))
    out, full = build(bars, now.date().isoformat(), offline=a.offline, now_iso=now.isoformat(timespec="seconds"))
    _write(a.out, out)
    _write(GRADES, full)
    if a.fixture:
        _write(FIXTURE, dict(out, signals=out["signals"][:6]), compact=False)
    g = out["grades"]
    print(f"spider_calls: {out['counts']['logged']} calls logged (+{out['counts']['added']}), {out['counts']['graded']} graded, "
          f"{len(out['signals'])} open; " + ", ".join(f"{k} {v['hits']}/{v['n']}" for k, v in g.items() if v["n"]) + (f"; {out['note']}" if out["note"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
