"""Scout, the crawler (owner 12-19, a TikTok "web crawler" he sent: a spider that crawls an NVDA 10-Q, boxes every figure and keeps
"32 figures / 7 observations"; "when I go into that section it's always continuing to learn and read and adapt, whether it's business,
trading or whatever money important lessons. Built exactly how the TikTok shows it").

    python -X utf8 tools/hubs/crawler_build.py                 # fetch + build -> tools/web_public/nq/hubs/crawler.json
    python -X utf8 tools/hubs/crawler_build.py --all           # every company tonight (first run), not 3 in turn
    python -X utf8 tools/hubs/crawler_build.py --offline       # no network: the NQ lessons again, every fetched doc kept
    python -X utf8 tools/hubs/crawler_build.py --out path.json

What it reads (free, public, no key, no account, no paid service):
  business  SEC EDGAR XBRL company facts (data.sec.gov) of the Nasdaq-100's biggest companies, 3 a night in turn: the latest 10-Q /
            10-K figures -> condensed statements + notes written from the filing's own numbers.
  money     the Federal Reserve's latest FOMC statement (federalreserve.gov press feed), compared sentence by sentence with the one
            before (what is new, what was dropped); the US Treasury daily par yield curve (home.treasury.gov CSV).
  trading   NQ futures daily bars (data/NQ_1d.csv: the PC / TradingView futures exports, never Yahoo / CFD) and VXN
            (data/VXN_1d.csv): the week in numbers + lessons measured on every session since 2021, re-measured every night.
Writes one JSON {"id": "crawler", "asof", "docs": [...], "memory": [...], "learned": {...}, "sources": {...}}. Each doc is a list of
blocks the page draws as a filing (h heading, u unit line, p paragraph, tab table, o observation). Observations go into "memory":
new ones are added, a lesson whose number moved is marked "was" (the page shows it adapting). A source that fails keeps its last
good doc from the old file. Never reads an account file; nothing here imports the bot. Run nightly by tools/hubs/nightly.py
(step "datahubs"); checked by tests/test_crawler_build.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import hashlib
import html
import io
import json
import os
import re
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "crawler.json")
DATA = os.path.join(ROOT, "data")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
ET = ZoneInfo("America/New_York")
COS = [("NVDA", 1045810), ("MSFT", 789019), ("AAPL", 320193), ("AMZN", 1018724),
       ("AVGO", 1730168), ("META", 1326801), ("GOOGL", 1652044), ("TSLA", 1318605)]
NAMES = {"NVDA": "NVIDIA", "MSFT": "Microsoft", "AAPL": "Apple", "AMZN": "Amazon", "AVGO": "Broadcom", "META": "Meta",
         "GOOGL": "Alphabet", "TSLA": "Tesla"}
PER_NIGHT = 3
MEMORY_CAP = 400
# what the site never shows outside a drawn document (tests/test_data_hubs.py): observations stay clear of it
BANNED = re.compile(r"\$\s?\d|\bbalance|\bprofit|\bpayout|\bdrawdown|\bto pass\b|\bfunded\b|\beval\b|\baccount|"
                    r"\b(LIT|ATLAS|Zlarior|BLITZ|Rapid|EMA)\b|\u2026")


def fetch(url: str, timeout: int = 45) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _d(s: str) -> dt.date:
    return dt.date.fromisoformat(s[:10])


def long_date(s: str) -> str:
    d = _d(s)
    return f"{d:%B} {d.day}, {d.year}"


def short_date(s: str) -> str:
    d = _d(s)
    return f"{d:%b} {d.day}, {d.year}"


def mil(v) -> str:
    if v is None:
        return "\u2014"
    m = int(round(v / 1e6))
    return f"({abs(m):,})" if m < 0 else f"{m:,}"


def bn(v) -> str:
    return f"{v / 1e9:,.1f} bn"


def growth(a, b):
    return (a / b - 1) * 100 if a is not None and b not in (None, 0) else None


def obs(oid: str, text: str, label: str, anchor: str = "", v: str = "") -> dict | None:
    """One observation block; None when its words are ones the site never shows (it is then simply not made)."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text or BANNED.search(text) or BANNED.search(label):
        return None
    return {"t": "o", "id": oid, "x": text, "l": label, "a": anchor, "v": v or label}


def _keep(blocks: list) -> list:
    return [b for b in blocks if b]


# ---------------------------------------------------------------- business: SEC company facts -> condensed statements
FORMS = {"10-Q", "10-K", "10-Q/A", "10-K/A"}
TAGS = {
    "rev": ["RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet",
            "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "cost": ["CostOfRevenue", "CostOfGoodsAndServicesSold"],
    "gp": ["GrossProfit"],
    "rd": ["ResearchAndDevelopmentExpense"],
    "sga": ["SellingGeneralAndAdministrativeExpense"],
    "op": ["OperatingIncomeLoss"],
    "ni": ["NetIncomeLoss"],
    "eps": ["EarningsPerShareDiluted"],
    "cash": ["CashAndCashEquivalentsAtCarryingValue"],
    "sec": ["MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent", "ShortTermInvestments"],
    "assets": ["Assets"],
    "liab": ["Liabilities"],
    "debt": ["LongTermDebtNoncurrent", "LongTermDebt"],
    "eq": ["StockholdersEquity"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities"],
    "buy": ["PaymentsForRepurchaseOfCommonStock"],
    "div": ["PaymentsOfDividends", "PaymentsOfDividendsCommonStock"],
}


def series(cf: dict, key: str) -> list:
    """The 10-Q / 10-K facts of the first-listed tag that reaches the latest period end."""
    g = (cf.get("facts") or {}).get("us-gaap") or {}
    unit = "USD/shares" if key == "eps" else "USD"
    best: list = []
    for name in TAGS[key]:
        rows = [x for x in ((g.get(name) or {}).get("units") or {}).get(unit, []) if x.get("form") in FORMS and x.get("end")]
        if rows and (not best or max(r["end"] for r in rows) > max(r["end"] for r in best)):
            best = rows
    return best


def dur(x: dict):
    return (_d(x["end"]) - _d(x["start"])).days if x.get("start") else None


def val(rows: list, end: str, lo: int = 0, hi: int = 0, instant: bool = False, longest: bool = False):
    if not end:
        return None
    if instant:
        c = [x for x in rows if x["end"] == end and not x.get("start")]
    else:
        c = [x for x in rows if x["end"] == end and x.get("start") and lo <= dur(x) <= hi]
    if not c:
        return None
    c.sort(key=lambda x: ((dur(x) or 0) if longest else 0, x.get("filed", ""), x.get("accn", "")))
    return c[-1]["val"]


def _near(ends: list, target: dt.date, tol: int = 16) -> str:
    best = min(ends, key=lambda e: abs((_d(e) - target).days), default="")
    return best if best and abs((_d(best) - target).days) <= tol else ""


def company_doc(tick: str, cf: dict, today: str) -> dict:
    name = NAMES.get(tick, tick)
    entity = str(cf.get("entityName") or name).upper()
    rev = series(cf, "rev")
    if not rev:
        raise ValueError(f"{tick}: no revenue facts")
    q_ends = sorted({x["end"] for x in rev if x.get("start") and 80 <= dur(x) <= 100})
    y_ends = sorted({x["end"] for x in rev if x.get("start") and 350 <= dur(x) <= 380})
    last = max(q_ends[-1] if q_ends else "", y_ends[-1] if y_ends else "")
    quarter = bool(q_ends) and q_ends[-1] == last
    lo, hi = (80, 100) if quarter else (350, 380)
    prev = _near(q_ends if quarter else y_ends, _d(last) - dt.timedelta(days=364))
    meta = sorted([x for x in rev if x["end"] == last and x.get("start") and lo <= dur(x) <= hi], key=lambda x: x.get("filed", ""))[-1]
    form = (meta.get("form") or "10-Q").replace("/A", "")
    S = {k: series(cf, k) for k in TAGS}

    def q(k, end):
        return val(S[k], end, lo, hi)

    r0, r1 = q("rev", last), q("rev", prev)
    c0, c1 = q("cost", last), q("cost", prev)
    g0, g1 = q("gp", last), q("gp", prev)
    if g0 is None and r0 is not None and c0 is not None:
        g0 = r0 - c0
    if g1 is None and r1 is not None and c1 is not None:
        g1 = r1 - c1
    rd0, rd1, sg0, sg1 = q("rd", last), q("rd", prev), q("sga", last), q("sga", prev)
    op0, op1, ni0, ni1 = q("op", last), q("op", prev), q("ni", last), q("ni", prev)
    e0, e1 = q("eps", last), q("eps", prev)
    prior_fy = max([e for e in y_ends if e < last], default="") if quarter else prev
    inst = {k: (val(S[k], last, instant=True), val(S[k], prior_fy, instant=True)) for k in ("cash", "sec", "assets", "liab", "debt", "eq")}
    ytd = {k: val(S[k], last, 0, 372, longest=True) for k in ("ocf", "buy", "div", "ni")}
    span = "Three months ended" if quarter else "Year ended"
    blocks: list = [
        {"t": "h", "x": ("Condensed Consolidated Statements of Income (Unaudited)" if quarter else "Consolidated Statements of Income")},
        {"t": "u", "x": "(In millions, except per share data)"},
        {"t": "tab", "c": [span, short_date(last), short_date(prev) if prev else "Year ago"], "r": [r for r in [
            ["Revenue", mil(r0), mil(r1)],
            ["Cost of revenue", mil(c0), mil(c1)] if c0 is not None else None,
            ["Gross profit", mil(g0), mil(g1)] if g0 is not None else None,
            ["Research and development", mil(rd0), mil(rd1)] if rd0 is not None else None,
            ["Sales, general and administrative", mil(sg0), mil(sg1)] if sg0 is not None else None,
            ["Operating income", mil(op0), mil(op1)] if op0 is not None else None,
            ["Net income", mil(ni0), mil(ni1)] if ni0 is not None else None,
            ["Net income per share, diluted", f"{e0:.2f}" if e0 is not None else "\u2014", f"{e1:.2f}" if e1 is not None else "\u2014"]
            if e0 is not None else None,
        ] if r]},
    ]
    gr = growth(r0, r1)
    tag = f"{tick.lower()}-{last}"
    if gr is not None:
        moved = "flat on the year" if abs(gr) < 0.5 else f"{'up' if gr >= 0 else 'down'} {abs(gr):.0f}% on the year"
        blocks.append(obs(f"{tag}-rev", f"{name} revenue {bn(r0)}, {moved}.", "flat y/y" if abs(gr) < 0.5 else f"{gr:+.0f}% y/y", mil(r0)))
    gm0 = g0 / r0 * 100 if g0 is not None and r0 else None
    gm1 = g1 / r1 * 100 if g1 is not None and r1 else None
    if gm0 is not None and gm1 is not None:
        d = gm0 - gm1
        blocks.append(obs(f"{tag}-gm", f"Gross margin {gm0:.1f}%, {'up' if d >= 0 else 'down'} {abs(d):.1f} points on the year.",
                          f"{gm0:.1f}% margin", mil(g0)))
    if op0 is not None and r0:
        om0, om1 = op0 / r0 * 100, (op1 / r1 * 100 if op1 is not None and r1 else None)
        blocks.append(obs(f"{tag}-om", f"Operating margin {om0:.0f}%" + (f", against {om1:.0f}% a year ago." if om1 is not None else "."),
                          f"{om0:.0f}% operating", mil(op0)))
    rows_bs = [["Cash and cash equivalents", *map(mil, inst["cash"])] if inst["cash"][0] is not None else None,
               ["Marketable securities", *map(mil, inst["sec"])] if inst["sec"][0] is not None else None,
               ["Total assets", *map(mil, inst["assets"])] if inst["assets"][0] is not None else None,
               ["Total liabilities", *map(mil, inst["liab"])] if inst["liab"][0] is not None else None,
               ["Long-term debt", *map(mil, inst["debt"])] if inst["debt"][0] is not None else None,
               ["Shareholders' equity", *map(mil, inst["eq"])] if inst["eq"][0] is not None else None]
    rows_bs = [r for r in rows_bs if r]
    if rows_bs:
        blocks += [{"t": "h", "x": "Condensed Consolidated Balance Sheets" + (" (Unaudited)" if quarter else "")},
                   {"t": "u", "x": "(In millions)"},
                   {"t": "tab", "c": ["", short_date(last), short_date(prior_fy) if prior_fy else ""], "r": rows_bs}]
    # securities the company used to report but not for this period (a new tag): no net-cash claim from half the picture
    sec_gap = bool(S["sec"]) and inst["sec"][0] is None and max(x["end"] for x in S["sec"]) >= str(_d(last) - dt.timedelta(days=730))
    liquid = (inst["cash"][0] or 0) + (inst["sec"][0] or 0)
    if inst["cash"][0] is not None and inst["debt"][0] is not None and not sec_gap:
        net = liquid - inst["debt"][0]
        held = "cash and securities" if inst["sec"][0] is not None else "cash"
        blocks.append(obs(f"{tag}-net", (f"Net cash {bn(net)}: {held} above long-term debt." if net >= 0 else
                                         f"Net debt {bn(-net)}: long-term debt above {held}."),
                          f"{bn(abs(net))} net {'cash' if net >= 0 else 'debt'}", mil(inst["cash"][0])))
    cf_rows = [["Cash from operating activities", mil(ytd["ocf"])] if ytd["ocf"] is not None else None,
               ["Repurchases of common stock", mil(-abs(ytd["buy"]))] if ytd["buy"] else None,
               ["Dividends paid", mil(-abs(ytd["div"]))] if ytd["div"] else None]
    cf_rows = [r for r in cf_rows if r]
    if cf_rows:
        blocks += [{"t": "h", "x": "Condensed Consolidated Statements of Cash Flows" + (", fiscal year to date" if quarter else "")},
                   {"t": "u", "x": "(In millions)"},
                   {"t": "tab", "c": ["", short_date(last)], "r": cf_rows}]
    if ytd["buy"] and ytd["ni"] and ytd["ni"] > 0:
        x = abs(ytd["buy"]) / ytd["ni"]
        when = "so far this fiscal year" if quarter else "in the fiscal year"
        blocks.append(obs(f"{tag}-buy", f"Buybacks {bn(abs(ytd['buy']))} {when}: {x:.1f}x its net income.",
                          f"{x:.1f}x buybacks", mil(-abs(ytd["buy"]))))
    paras = []
    if r0 is not None:
        s = f"Revenue for the {span.lower()} {long_date(last)} was ${mil(r0)} million"
        if gr is None:
            s += "."
        elif abs(gr) < 0.5:
            s += f", about flat against ${mil(r1)} million a year earlier."
        else:
            s += f", {'up' if gr >= 0 else 'down'} {abs(gr):.0f}% from ${mil(r1)} million a year earlier."
        if gm0 is not None:
            s += f" Gross margin was {gm0:.1f}%" + (f", against {gm1:.1f}%." if gm1 is not None else ".")
        if op0 is not None:
            s += f" Operating income was ${mil(op0)} million, or {op0 / r0 * 100:.0f}% of revenue."
        if ni0 is not None:
            s += f" Net income was ${mil(ni0)} million" + (f" (${e0:.2f} per diluted share)." if e0 is not None else ".")
        paras.append(s)
    if inst["cash"][0] is not None:
        s = (f"Cash and cash equivalents were ${mil(inst['cash'][0])} million at {long_date(last)}." if sec_gap or inst["sec"][0] is None
             else f"Cash, cash equivalents and marketable securities were ${mil(liquid)} million at {long_date(last)}.")
        if inst["debt"][0] is not None:
            s += f" Long-term debt was ${mil(inst['debt'][0])} million."
        paras.append(s)
    if ytd["ocf"] is not None:
        s = f"{'So far this fiscal year' if quarter else 'For the year'}, operating activities provided ${mil(ytd['ocf'])} million of cash."
        if ytd["buy"]:
            s += f" The company spent ${mil(abs(ytd['buy']))} million on share repurchases"
            s += f" and ${mil(abs(ytd['div']))} million on dividends." if ytd["div"] else "."
        paras.append(s)
    if e0 is not None and e1:
        eg = growth(e0, e1)
        if eg is not None and e1 > 0:
            paras.append(f"Diluted earnings per share were ${e0:.2f}, against ${e1:.2f} a year earlier.")
            paras.append(obs(f"{tag}-eps", f"Earnings per share {e0:.2f}, {'up' if eg >= 0 else 'down'} {abs(eg):.0f}% on the year.",
                             f"EPS {eg:+.0f}%", f"{e0:.2f}"))
    if paras:
        blocks.append({"t": "h", "x": "Notes to the figures (written by the scout from the filing's own numbers)"})
        for p in paras:
            blocks.append({"t": "p", "x": p} if isinstance(p, str) else p)
    ftxt = "quarterly period" if quarter else "fiscal year"
    return {"id": f"sec-{tick.lower()}", "kind": "business", "short": f"{tick} {form}", "title": entity,
            "sub": f"Form {form} \u00b7 for the {ftxt} ended {long_date(last)} \u00b7 filed {short_date(meta.get('filed') or last)}",
            "date": last, "filed": meta.get("filed", ""), "src": "SEC EDGAR (XBRL company facts)", "fetched": today,
            "blocks": _keep(blocks)}


# ---------------------------------------------------------------- trading: NQ futures bars -> the week + lessons
def read_nq(path: str = "", rolls_path: str = "") -> list:
    path = path or os.path.join(DATA, "NQ_1d.csv")
    rolls_path = rolls_path or os.path.join(DATA, "NQ_rolls.json")
    gaps = []
    if os.path.exists(rolls_path):
        with open(rolls_path, encoding="utf-8") as fh:
            gaps = [(int(x["switch_t"]), float(x.get("gap") or 0)) for x in json.load(fh).get("rolls", []) if x.get("switch_t")]
    by = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                t = int(float(r["time"]))
                o, h, l, c = (float(r[k]) for k in ("open", "high", "low", "close"))
            except (KeyError, TypeError, ValueError):
                continue
            d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
            if d.weekday() >= 5 or h < l or c <= 0:
                continue
            adj = sum(g for st, g in gaps if t < st)
            by[d] = {"d": d.isoformat(), "o": o, "h": h, "l": l, "c": c, "uc": c - adj}
    return [by[k] for k in sorted(by)]


def read_close(path: str) -> dict:
    out = {}
    if not os.path.exists(path):
        return out
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            try:
                out[r["date"][:10]] = float(r["close"])
            except (KeyError, TypeError, ValueError):
                pass
    return out


def _r5(x: float) -> int:
    return int(round(x / 5.0) * 5)


def nq_doc(bars: list, vxn: dict) -> dict:
    if len(bars) < 80:
        raise ValueError("too few NQ bars")
    n = len(bars)
    rng = [(b["h"] - b["l"]) / b["uc"] * 100 for b in bars]
    chg = [None] + [(bars[i]["c"] - bars[i - 1]["c"]) / bars[i - 1]["uc"] * 100 for i in range(1, n)]
    last = bars[-1]
    px = last["uc"]
    y0 = bars[0]["d"][:4]
    wk = bars[-5:]
    wk_chg = (wk[-1]["c"] - bars[-6]["c"]) / bars[-6]["uc"] * 100
    wk_rng = sum(b["h"] - b["l"] for b in wk) / len(wk)
    r60 = sum(b["h"] - b["l"] for b in bars[-65:-5]) / 60
    blocks: list = [{"t": "h", "x": "Daily bars, last ten sessions (unaudited)"},
                    {"t": "u", "x": "(In index points; continuous contract, back-adjusted)"},
                    {"t": "tab", "c": ["Session", "High", "Low", "Close", "Range", "Chg %"],
                     "r": [[short_date(b["d"])[:-6], f"{b['h']:,.2f}", f"{b['l']:,.2f}", f"{b['c']:,.2f}", f"{b['h'] - b['l']:,.2f}",
                            f"{chg[n - 10 + i]:+.2f}%"] for i, b in enumerate(bars[-10:])]}]
    blocks.append({"t": "p", "x": f"NQ futures closed the week ended {long_date(last['d'])} at {last['c']:,.2f}, "
                                  f"{'up' if wk_chg >= 0 else 'down'} {abs(wk_chg):.1f}% on the week. The day range averaged "
                                  f"{wk_rng:,.0f} points, against {r60:,.0f} over the 60 sessions before."})
    ratio = wk_rng / r60 if r60 else 1
    blocks.append(obs(f"nq-week-{last['d']}", f"This week NQ went {'up' if wk_chg >= 0 else 'down'} {abs(wk_chg):.1f}%, and its days ran "
                      f"{ratio:.1f}x as wide as the 60-day normal ({wk_rng:,.0f} points a day).", f"{ratio:.1f}x range",
                      f"{wk[-1]['h'] - wk[-1]['l']:,.2f}"))
    # volatility: day range by the VXN close the day before
    days = sorted(vxn)
    vx_last = vxn[days[-1]] if days else None
    blocks += [{"t": "h", "x": "Volatility"}, {"t": "u", "x": "(VXN, the Nasdaq-100 volatility index, daily close)"}]
    if days:
        tail = days[-6:]
        blocks.append({"t": "tab", "c": ["Session", "VXN close", "Chg"],
                       "r": [[short_date(d)[:-6], f"{vxn[d]:.2f}", f"{vxn[d] - vxn[tail[i - 1]]:+.2f}" if i else ""]
                             for i, d in enumerate(tail)][1:]})
    buckets = {"calm": [], "mid": [], "wild": []}
    for i in range(1, n):
        v = vxn.get(bars[i - 1]["d"])
        if v is None:
            continue
        buckets["calm" if v < 18 else "mid" if v < 25 else "wild"].append(rng[i])
    avg = {k: (sum(v) / len(v) if v else None) for k, v in buckets.items()}
    if vx_last is not None and all(avg.values()):
        now = "calm" if vx_last < 18 else "mid" if vx_last < 25 else "wild"
        pts = _r5(avg[now] / 100 * px)
        blocks.append({"t": "p", "x": f"VXN closed at {vx_last:.2f}. Since {y0}, with VXN under 18 the next NQ day ranged "
                                      f"{avg['calm']:.2f}% on average; from 18 to 25, {avg['mid']:.2f}%; above 25, {avg['wild']:.2f}% "
                                      f"({sum(len(v) for v in buckets.values()):,} sessions)."})
        blocks.append(obs("nq-vxn-range", f"Volatility sets the day: with VXN at {vx_last:.1f} ({short_date(days[-1])[:-6]} close), NQ's next day has averaged about "
                          f"{pts:,} points of range at today's price (under 18: {_r5(avg['calm'] / 100 * px):,}; above 25: "
                          f"{_r5(avg['wild'] / 100 * px):,}).", f"~{pts:,} pts/day", f"{vx_last:.2f}", v=f"{pts}"))
    # what the history says
    blocks.append({"t": "h", "x": f"What the history says (every session since {short_date(bars[0]['d'])})"})

    def follow(cond):
        hits = [i for i in range(1, n - 1) if chg[i] is not None and cond(chg[i])]
        up = sum(1 for i in hits if chg[i + 1] is not None and chg[i + 1] > 0)
        return (up / len(hits) * 100 if hits else None), len(hits)

    p_dn, n_dn = follow(lambda c: c <= -2.0)
    p_up, n_up = follow(lambda c: c >= 2.0)
    if p_dn is not None and p_up is not None:
        blocks.append({"t": "p", "x": f"After a session down 2% or more ({n_dn} times), the next session closed higher {p_dn:.0f}% of the "
                                      f"time. After a session up 2% or more ({n_up} times), the next one closed higher {p_up:.0f}% of the time."})
        blocks.append(obs("nq-after-down2", f"After a 2% down day, NQ closed higher the next session {p_dn:.0f}% of the time "
                          f"({n_dn} cases since {y0}).", f"{p_dn:.0f}% bounce", f"{n_dn}", v=f"{p_dn:.0f}"))
        blocks.append(obs("nq-after-up2", f"After a 2% up day, NQ closed higher again {p_up:.0f}% of the time ({n_up} cases).",
                          f"{p_up:.0f}% follow", f"{n_up}", v=f"{p_up:.0f}"))
    wide, keep = 0, 0
    for i in range(21, n - 1):
        m20 = sum(rng[i - 20:i]) / 20
        if rng[i] >= 1.5 * m20:
            wide += 1
            keep += rng[i + 1] >= m20
    if wide:
        pk = keep / wide * 100
        blocks.append({"t": "p", "x": f"Wide days come in groups: after a day 1.5 times wider than its 20-day average ({wide} times), "
                                      f"the next day was still wider than normal {pk:.0f}% of the time."})
        blocks.append(obs("nq-cluster", f"Wide days cluster: after a 1.5x-wide day, the next day stayed wider than normal {pk:.0f}% "
                          f"of the time ({wide} cases).", f"{pk:.0f}% stay wide", f"{wide}", v=f"{pk:.0f}"))
    wd = {k: [] for k in range(5)}
    for i, b in enumerate(bars):
        wd[_d(b["d"]).weekday()].append(rng[i])
    mean = {k: sum(v) / len(v) for k, v in wd.items() if v}
    if len(mean) == 5:
        names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        hi_d, lo_d = max(mean, key=mean.get), min(mean, key=mean.get)
        blocks.append({"t": "p", "x": "Average day range by weekday, at today's price: " + "; ".join(
            f"{names[k]} {_r5(mean[k] / 100 * px):,} points" for k in range(5)) + "."})
        blocks.append(obs("nq-weekday", f"Widest weekday: {names[hi_d]}, about {_r5(mean[hi_d] / 100 * px):,} points at today's price; "
                          f"quietest: {names[lo_d]}, about {_r5(mean[lo_d] / 100 * px):,}.", f"{names[hi_d][:3]} widest",
                          f"{_r5(mean[hi_d] / 100 * px):,}", v=names[hi_d]))
    return {"id": "nq-week", "kind": "trading", "short": "NQ WEEK", "title": "NQ FUTURES \u00b7 NASDAQ-100 E-MINI",
            "sub": f"Weekly report \u00b7 week ended {long_date(last['d'])} \u00b7 from the futures bars (CME), never a CFD",
            "date": last["d"], "src": "NQ futures daily bars + VXN", "fetched": dt.date.today().isoformat(), "blocks": _keep(blocks)}


# ---------------------------------------------------------------- money: the Treasury yield curve
UST_COLS = ["3 Mo", "2 Yr", "5 Yr", "10 Yr", "30 Yr"]


def read_ust(texts: list) -> list:
    by = {}
    for txt in texts:
        for r in csv.DictReader(io.StringIO(txt)):
            try:
                m, d, y = r["Date"].split("/")
                iso = f"{y}-{int(m):02d}-{int(d):02d}"
                by[iso] = {k: float(r[k]) for k in UST_COLS}
            except (KeyError, ValueError):
                continue
    return [dict(d=k, **by[k]) for k in sorted(by)]


def ust_doc(rows: list, bars: list) -> dict:
    if len(rows) < 7:
        raise ValueError("too few Treasury rows")
    last, wk = rows[-1], rows[-6]
    y10, y2, y3m = last["10 Yr"], last["2 Yr"], last["3 Mo"]
    bp = int(round((y10 - wk["10 Yr"]) * 100))
    s210, s3m = y10 - y2, y10 - y3m
    yr = last["d"][:4]
    first = next((r for r in rows if r["d"][:4] == yr), rows[0])
    ytd = int(round((y10 - first["10 Yr"]) * 100))
    blocks: list = [{"t": "h", "x": "Daily Treasury par yield curve rates (unaudited)"}, {"t": "u", "x": "(In percent)"},
                    {"t": "tab", "c": ["Date"] + UST_COLS,
                     "r": [[short_date(r["d"])[:-6]] + [f"{r[k]:.2f}" for k in UST_COLS] for r in rows[-6:]]},
                    {"t": "p", "x": f"The 10-year yield closed at {y10:.2f}% on {long_date(last['d'])}, {'up' if bp >= 0 else 'down'} "
                                    f"{abs(bp)} basis points from a week earlier. The 2-year was {y2:.2f}% and the 3-month bill {y3m:.2f}%."},
                    obs(f"ust-10y-{last['d']}", f"10-year Treasury {y10:.2f}%, {'up' if bp >= 0 else 'down'} {abs(bp)} basis points "
                        f"on the week.", f"{bp:+d} bp", f"{y10:.2f}"),
                    {"t": "p", "x": f"The 10-year minus 2-year spread is {s210:+.2f} percentage points and the 10-year minus 3-month "
                                    f"spread {s3m:+.2f}: the curve {'slopes up (normal)' if s210 > 0 else 'is inverted'}."},
                    obs(f"ust-curve-{last['d']}", f"Yield curve {'normal' if s210 > 0 else 'inverted'}: 10-year minus 2-year is "
                        f"{s210:+.2f} points.", f"{s210:+.2f} curve", f"{y2:.2f}"),
                    {"t": "p", "x": f"Since the first trading day of {yr}, the 10-year has moved {ytd:+d} basis points."},
                    obs(f"ust-ytd-{yr}", f"The 10-year has moved {ytd:+d} basis points since January {yr}.", f"{ytd:+d} bp YTD",
                        f"{first['10 Yr']:.2f}", v=f"{ytd}")]
    # rates vs the Nasdaq-100 future, measured on the days both traded
    chg = {}
    for i in range(1, len(bars)):
        chg[bars[i]["d"]] = (bars[i]["c"] - bars[i - 1]["c"]) / bars[i - 1]["uc"] * 100
    dn, up = [], []
    for i in range(1, len(rows)):
        d10 = (rows[i]["10 Yr"] - rows[i - 1]["10 Yr"]) * 100
        c = chg.get(rows[i]["d"])
        if c is None:
            continue
        if d10 <= -5:
            dn.append(c)
        elif d10 >= 5:
            up.append(c)
    if len(dn) >= 8 and len(up) >= 8:
        a, b = sum(dn) / len(dn), sum(up) / len(up)
        blocks += [{"t": "h", "x": "Rates and the Nasdaq-100 future"},
                   {"t": "p", "x": f"On the {len(dn)} days the 10-year yield fell 5 basis points or more since {rows[0]['d'][:4]}, NQ "
                                   f"futures moved {a:+.2f}% on average; on the {len(up)} days it rose 5 basis points or more, {b:+.2f}%."},
                   obs("ust-nq-link", f"Rates and NQ: when the 10-year fell 5+ bp, NQ averaged {a:+.2f}% that day; when it rose 5+ bp, "
                       f"{b:+.2f}% ({len(dn) + len(up)} days).", "rates vs NQ", f"{a:+.2f}%", v=f"{a:+.2f}/{b:+.2f}")]
    return {"id": "ust", "kind": "money", "short": "UST YIELDS", "title": "U.S. DEPARTMENT OF THE TREASURY",
            "sub": f"Daily Treasury par yield curve rates \u00b7 through {long_date(last['d'])}", "date": last["d"],
            "src": "home.treasury.gov", "fetched": dt.date.today().isoformat(), "blocks": _keep(blocks)}


# ---------------------------------------------------------------- money: the FOMC statement, line by line against the last one
def fomc_items(feed: str) -> list:
    out = []
    for it in re.findall(r"<item>(.*?)</item>", feed, re.S):
        t = re.search(r"<title>(.*?)</title>", it, re.S)
        ln = re.search(r"<link>(.*?)</link>", it, re.S)
        if not t or not ln or "FOMC statement" not in t.group(1):
            continue
        url = re.sub(r"<!\[CDATA\[|\]\]>", "", ln.group(1)).strip()
        m = re.search(r"monetary(\d{8})a\.htm", url)
        if m and url.startswith("https://www.federalreserve.gov/"):
            d = m.group(1)
            out.append((f"{d[:4]}-{d[4:6]}-{d[6:]}", url))
    return sorted(out, reverse=True)


def fomc_paras(page: str) -> list:
    i = page.find('id="article"')
    body = page[i:] if i >= 0 else page
    out = []
    for raw in re.findall(r"<p>(.*?)</p>", body, re.S):
        x = html.unescape(re.sub(r"<[^>]+>", "", raw))
        x = re.sub(r"\s+", " ", x).strip()
        if not x:
            continue
        if x.startswith("For media inquiries") or "Implementation Note" in x:
            break
        out.append(x)
    return out


def _sentences(paras: list) -> list:
    out = []
    for p in paras:
        # split after a full stop, never after an initial or an abbreviation ("Lisa D. Cook", "U.S. economy")
        out += [s.strip() for s in re.split(r"(?<=[a-z0-9%)\]][.;:])\s+(?=[A-Z])", p) if len(s.strip()) > 20 and not s.strip().startswith("Voting")]
    return out


def word_diff(para: str, prev_paras: list) -> dict | None:
    """Word-level changes of one paragraph against its closest paragraph in the last statement (the Jumper marks them):
    {"a": [indices of this paragraph's words that are new], "r": [[index, "words removed before it"], ...]}. None = no change.
    A paragraph with no close match (ratio < 0.4) is all new."""
    words = para.split()
    if not prev_paras or not words:
        return None
    best, br = None, 0.0
    for q in prev_paras:
        r = difflib.SequenceMatcher(None, para, q).ratio()
        if r > br:
            best, br = q, r
    if best is None or br < 0.4:
        return {"a": list(range(len(words))), "r": []}
    old = best.split()
    add, rm = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, words, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):            # i = the last statement's words, j = this one's
            rm.append([j1, " ".join(old[i1:i2])[:160]])
        if op in ("replace", "insert"):
            add += list(range(j1, j2))
    return {"a": add, "r": rm} if add or rm else None


def fomc_doc(day: str, paras: list, prev_day: str = "", prev_paras: list | None = None) -> dict:
    if len(paras) < 2:
        raise ValueError("FOMC statement not found")
    text = " ".join(paras)
    blocks: list = [{"t": "h", "x": f"Federal Reserve issues FOMC statement, {long_date(day)}"}]
    m = re.search(r"target range for the federal funds rate(?: by ([\d/]+) percentage point)? (?:to|at) ([\d\-/]+) to ([\d\-/]+) percent", text)
    act = re.search(r"decided to (raise|lower|maintain|reduce|increase)", text)
    verb = {"raise": "raised", "increase": "raised", "lower": "cut", "reduce": "cut", "maintain": "held"}.get(act.group(1) if act else "", "set")
    vote = re.search(r"by an? (\d+)-(\d+) vote", text)
    n_for = int(vote.group(1)) if vote else None
    n_against = int(vote.group(2)) if vote else None
    if not vote:
        vf = re.search(r"Voting for the monetary policy action were:? ([^.]+)\.", text)
        va = re.search(r"Voting against (?:the|this) action (?:were|was):? ([^.]+?)(?:,? who|\.)", text)
        if vf:
            n_for = len(re.findall(r",| and ", vf.group(1))) + 1
            n_against = (len(re.findall(r",| and ", va.group(1))) + 1) if va else 0
    new, gone = [], []
    if prev_paras:
        a, b = _sentences(paras), _sentences(prev_paras)

        def best(s, pool):
            return max((difflib.SequenceMatcher(None, s, p).ratio() for p in pool), default=0)
        new = [s for s in a if best(s, b) < 0.72 and "statement for release" not in s]
        gone = [s for s in b if best(s, a) < 0.72 and "statement for release" not in s]
    anchor_done = set()
    for p in paras:
        wd = word_diff(p, prev_paras) if prev_paras else None
        blocks.append({"t": "p", "x": p, **({"dw": wd} if wd else {})})
        if m and "target range" in p and "range" not in anchor_done:
            anchor_done.add("range")
            by = f" by {m.group(1)} point" if m.group(1) else ""
            blocks.append(obs(f"fomc-{day}-range", f"The Fed {verb} rates{by}: the funds target is now {m.group(2)} to {m.group(3)} "
                              f"percent ({short_date(day)}).", f"{m.group(2)} to {m.group(3)}%", m.group(3)))
        if n_for is not None and ("vote" in p or "Voting for" in p) and "vote" not in anchor_done:
            anchor_done.add("vote")
            blocks.append(obs(f"fomc-{day}-vote", f"The vote was {n_for} to {n_against}" + (
                f": {n_against} member{'s' if n_against != 1 else ''} wanted a different move." if n_against else ", nobody against."),
                f"{n_for}-{n_against} vote", f"{n_for}-{n_against}" if vote else ""))
        for s in [s for s in new if s in p][:2]:
            if len([b for b in blocks if b and b.get("t") == "o" and "-new" in b.get("id", "")]) < 2:
                blocks.append(obs(f"fomc-{day}-new{hashlib.sha1(s.encode()).hexdigest()[:6]}", f"New this time: \u201c{s}\u201d",
                                  "new wording", s.split()[0]))
    if gone and prev_day:
        s = min(gone, key=len)
        blocks += [{"t": "h", "x": f"Dropped since the statement of {long_date(prev_day)}"}, {"t": "p", "x": s},
                   obs(f"fomc-{day}-gone", f"Dropped since {short_date(prev_day)}: \u201c{s}\u201d", "dropped", s.split()[0])]
    return {"id": "fomc", "kind": "money", "short": "FOMC", "title": "BOARD OF GOVERNORS OF THE FEDERAL RESERVE SYSTEM",
            "sub": f"Press release \u00b7 {long_date(day)} \u00b7 Federal Open Market Committee statement", "date": day,
            "src": "federalreserve.gov", "fetched": dt.date.today().isoformat(), "blocks": _keep(blocks)}


# ---------------------------------------------------------------- memory: what it has learned, kept across nights
def doc_hash(doc: dict) -> str:
    return hashlib.sha1(json.dumps(doc.get("blocks"), sort_keys=True).encode()).hexdigest()[:10]


def merge(old: dict | None, docs: list, today: str) -> tuple[list, dict]:
    old = old or {}
    mem = {m["id"]: m for m in old.get("memory", []) if isinstance(m, dict) and m.get("id")}
    for d in docs:
        for b in d["blocks"]:
            if b.get("t") != "o":
                continue
            m = mem.get(b["id"])
            if m is None:
                mem[b["id"]] = {"id": b["id"], "first": today, "d": today, "k": d["kind"], "src": d["short"], "t": b["x"], "v": b["v"]}
            elif m.get("v") != b["v"]:
                b["was"] = m.get("t", "")
                mem[b["id"]] = dict(m, d=today, was=m.get("t", ""), t=b["x"], v=b["v"], src=d["short"], k=d["kind"])
            else:
                if m.get("was") and m.get("d") == today:
                    b["was"] = m["was"]
                mem[b["id"]] = dict(m, t=b["x"], src=d["short"], k=d["kind"])
    items = sorted(mem.values(), key=lambda m: (m.get("d", ""), m.get("first", ""), m["id"]), reverse=True)[:MEMORY_CAP]
    seen = list(dict.fromkeys(list(old.get("seen", [])) + [f"{d['id']}:{d['hash']}" for d in docs]))[-2000:]
    nights = list(dict.fromkeys(list((old.get("learned") or {}).get("night_list", [])) + [today]))[-400:]
    learned = {"since": min([m.get("first", today) for m in items] + [today]), "obs": len(items), "docs": len(seen),
               "nights": len(nights), "night_list": nights, "updated": sum(1 for m in items if m.get("d") == today and m.get("was"))}
    return items, {"learned": learned, "seen": seen}


# ---------------------------------------------------------------- build
def build(old: dict | None, offline: bool = False, all_cos: bool = False, now: dt.datetime | None = None,
          fetcher=fetch, bars: list | None = None, vxn: dict | None = None) -> dict:
    now = now or dt.datetime.now(ET)
    today = now.date().isoformat()
    old = old or {}
    old_docs = {d["id"]: d for d in old.get("docs", []) if isinstance(d, dict) and d.get("id")}
    docs, sources = {}, {}
    bars = bars if bars is not None else read_nq()
    vxn = vxn if vxn is not None else read_close(os.path.join(DATA, "VXN_1d.csv"))
    try:
        docs["nq-week"] = nq_doc(bars, vxn)
        sources["nq"] = "ok"
    except Exception as e:  # noqa: BLE001 - one source failing never stops the rest
        sources["nq"] = f"kept old ({e})"[:160]
    if not offline:
        try:
            feed = fetcher("https://www.federalreserve.gov/feeds/press_monetary.xml").decode("utf-8", "replace")
            items = fomc_items(feed)
            if not items:
                raise ValueError("no FOMC statement in the feed")
            day, url = items[0]
            paras = fomc_paras(fetcher(url).decode("utf-8", "replace"))
            prev_day, prev = "", None
            if len(items) > 1:
                prev_day = items[1][0]
                prev = fomc_paras(fetcher(items[1][1]).decode("utf-8", "replace"))
            docs["fomc"] = fomc_doc(day, paras, prev_day, prev)
            sources["fomc"] = "ok"
        except Exception as e:  # noqa: BLE001
            sources["fomc"] = f"kept old ({e})"[:160]
        try:
            y = now.year
            base = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                    "{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
            texts = [fetcher(base.format(y=yy)).decode("utf-8", "replace") for yy in (y - 1, y)]
            docs["ust"] = ust_doc(read_ust(texts), bars)
            sources["ust"] = "ok"
        except Exception as e:  # noqa: BLE001
            sources["ust"] = f"kept old ({e})"[:160]
        order = sorted(COS, key=lambda c: (old_docs.get(f"sec-{c[0].lower()}") or {}).get("fetched", ""))
        pick = COS if all_cos else order[:PER_NIGHT]
        for tick, cik in pick:
            try:
                cf = json.loads(fetcher(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json").decode("utf-8"))
                docs[f"sec-{tick.lower()}"] = company_doc(tick, cf, today)
                sources[f"sec-{tick.lower()}"] = "ok"
            except Exception as e:  # noqa: BLE001
                sources[f"sec-{tick.lower()}"] = f"kept old ({e})"[:160]
            time.sleep(0.25)
    for k, d in old_docs.items():               # every source not rebuilt tonight keeps its last good doc
        docs.setdefault(k, d)
    out_docs = []
    for k in ["nq-week", "fomc", "ust"]:
        if k in docs:
            out_docs.append(docs.pop(k))
    out_docs += sorted(docs.values(), key=lambda d: (d.get("filed") or d.get("date") or ""), reverse=True)
    for d in out_docs:
        for b in d["blocks"]:
            b.pop("was", None)
        d["hash"] = doc_hash(d)
    memory, extra = merge(old, out_docs, today)
    return {"id": "crawler", "asof": now.isoformat(timespec="seconds"), "docs": out_docs, "memory": memory, **extra,
            "sources": sources}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Scout, the crawler -> nq/hubs/crawler.json")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="no network: rebuild the NQ doc, keep every fetched doc")
    ap.add_argument("--all", action="store_true", help="fetch every company tonight (first run)")
    a = ap.parse_args(argv)
    old = None
    if os.path.exists(a.out):
        try:
            with open(a.out, encoding="utf-8") as fh:
                old = json.load(fh)
        except (OSError, ValueError):
            old = None
    res = build(old, offline=a.offline, all_cos=a.all)
    if not res["docs"]:
        print("crawler: no document built, nothing written", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.out)
    n_obs = sum(1 for d in res["docs"] for b in d["blocks"] if b.get("t") == "o")
    print(f"crawler: {len(res['docs'])} docs, {n_obs} observations, memory {len(res['memory'])} "
          f"({res['learned']['updated']} updated today); sources {res['sources']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
