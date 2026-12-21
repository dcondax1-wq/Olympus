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
Writes one JSON {"id": "crawler", "asof", "docs": [...], "memory": [...], "learned": {...}, "sources": {...}, "spiders": [...] (each
spider's next run), "blocked": [...] (sources it could not reach, in plain words)}. Each doc is a list of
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
import email.utils
import hashlib
import html
import io
import json
import os
import re
import statistics
import sys
import tempfile
import time
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "crawler.json")
DATA = os.path.join(ROOT, "data")
if ROOT not in sys.path:                         # tools.hubs.spiders_more when run as a script
    sys.path.insert(0, ROOT)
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


# ---------------------------------------------------------------- Scout spiders (day-1219-scoutdata): hunter, diver, sentinel, courier
class Polite:
    """The fetcher the real run uses: one request at a time, a gap between two requests to the same host, a timeout, and a small
    disk cache (so a rerun or a wake never asks twice inside the ttl). A failure raises; the caller keeps its old document."""

    def __init__(self, gap: float = 0.35, ttl: int = 6 * 3600, cache_dir: str = "", fresh: bool = False, get=None, sleep=time.sleep):
        self.gap, self.ttl, self.fresh, self.sleep = gap, ttl, fresh, sleep
        self.get = get or fetch
        self.dir = cache_dir or os.path.join(tempfile.gettempdir(), "scout_cache")
        self.last: dict = {}

    def __call__(self, url: str, timeout: int = 30) -> bytes:
        key = os.path.join(self.dir, hashlib.sha1(url.encode("utf-8")).hexdigest() + ".bin")
        try:
            if not self.fresh and time.time() - os.path.getmtime(key) < self.ttl:
                with open(key, "rb") as fh:
                    return fh.read()
        except OSError:
            pass
        host = re.sub(r"^https?://([^/]+).*$", r"\1", url)
        wait = self.gap - (time.monotonic() - self.last.get(host, -1e9))
        if wait > 0:
            self.sleep(wait)
        try:
            data = self.get(url, min(int(timeout), 30))
        finally:
            self.last[host] = time.monotonic()
        try:
            os.makedirs(self.dir, exist_ok=True)
            with open(key, "wb") as fh:
                fh.write(data)
        except OSError:
            pass
        return data


def _month(ym: str) -> str:
    y, m = ym.split("-")
    return f"{dt.date(int(y), int(m), 1):%b %Y}"


# ---- hunter: BLS jobs + CPI (free public API v1, no key)
BLS_SERIES = {"cpi": "CUUR0000SA0", "core": "CUUR0000SA0L1E", "pay": "CES0000000001", "unemp": "LNS14000000"}
BLS_URL = "https://api.bls.gov/publicAPI/v1/timeseries/data/{sid}"


def bls_rows(js: dict) -> dict:
    """One BLS series answer -> {(year, month): value} of the monthly points."""
    if js.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError("BLS: " + str((js.get("message") or [js.get("status")])[0])[:100])
    rows = {}
    for x in js["Results"]["series"][0]["data"]:
        p = str(x.get("period", ""))
        if not re.fullmatch(r"M(0[1-9]|1[0-2])", p):
            continue
        try:
            rows[(int(x["year"]), int(p[1:]))] = float(x["value"])
        except (KeyError, TypeError, ValueError):
            continue
    if not rows:
        raise ValueError("BLS: no monthly values")
    return rows


def _prev_ym(ym: tuple) -> tuple:
    return (ym[0], ym[1] - 1) if ym[1] > 1 else (ym[0] - 1, 12)


def _yoy(rows: dict, ym: tuple):
    a, b = rows.get(ym), rows.get((ym[0] - 1, ym[1]))
    return round((a / b - 1) * 100, 1) if a and b else None


def hunter_facts(rows: dict, today: str, old: dict | None = None) -> dict:
    """rows = {"cpi": {...}, "core": ..., "pay": ..., "unemp": ...} (bls_rows each) -> the latest figures and the month before."""
    out = {}
    for k in ("cpi", "core"):
        r = rows[k]
        ym = max(r)
        a, b = _yoy(r, ym), _yoy(r, _prev_ym(ym))
        p = _prev_ym(ym)
        for _ in range(3):                      # night-1221: a month BLS never published (Oct 2025, the shutdown) -> the one before it
            if b is not None:
                break
            p = _prev_ym(p)
            b = _yoy(r, p)
        if a is None or b is None:
            raise ValueError(f"BLS: not enough {k} history")
        out[k] = {"ym": f"{ym[0]}-{ym[1]:02d}", "yoy": a, "prior": b}
    r = rows["pay"]
    ym = max(r)
    p1, p2 = _prev_ym(ym), _prev_ym(_prev_ym(ym))
    if p1 not in r or p2 not in r:
        raise ValueError("BLS: not enough payroll history")
    out["pay"] = {"ym": f"{ym[0]}-{ym[1]:02d}", "chg": int(round(r[ym] - r[p1])), "prior": int(round(r[p1] - r[p2]))}
    r = rows["unemp"]
    ym = max(r)
    if _prev_ym(ym) not in r:
        raise ValueError("BLS: not enough unemployment history")
    out["unemp"] = {"ym": f"{ym[0]}-{ym[1]:02d}", "v": round(r[ym], 1), "prior": round(r[_prev_ym(ym)], 1)}
    for k, v in out.items():                    # when each figure was first seen here (the catches age from it)
        o = (old or {}).get(k) or {}
        v["seen"] = o.get("seen") if o.get("ym") == v["ym"] and o.get("seen") else today
    return out


def hunter_doc(f: dict, today: str) -> dict:
    cpi, core, pay, un = f["cpi"], f["core"], f["pay"], f["unemp"]
    rows = [["Consumer prices (CPI), % y/y", _month(cpi["ym"]), f"{cpi['yoy']:.1f}%", f"{cpi['prior']:.1f}%"],
            ["Core CPI, % y/y", _month(core["ym"]), f"{core['yoy']:.1f}%", f"{core['prior']:.1f}%"],
            ["Payrolls change, thousands", _month(pay["ym"]), f"{pay['chg']:+,}", f"{pay['prior']:+,}"],
            ["Unemployment rate", _month(un["ym"]), f"{un['v']:.1f}%", f"{un['prior']:.1f}%"]]
    blocks = [{"t": "h", "x": "Jobs and consumer prices, latest releases"},
              {"t": "u", "x": "(Bureau of Labor Statistics public data; CPI is the year-on-year change of the all-items index)"},
              {"t": "tab", "c": ["Measure", "Month", "Latest", "Month before"], "r": rows},
              {"t": "p", "x": f"The latest consumer price report shows prices up {cpi['yoy']:.1f}% on the year ({core['yoy']:.1f}% without food and "
                              f"energy). The jobs report shows payrolls {'up' if pay['chg'] >= 0 else 'down'} {abs(pay['chg']):,} thousand and "
                              f"unemployment at {un['v']:.1f}%."}]
    blocks += [
        obs("bls-cpi-yoy", f"Consumer prices (CPI) rose {cpi['yoy']:.1f}% over the year to {_month(cpi['ym'])}, against {cpi['prior']:.1f}% "
                           f"a month earlier.", f"CPI {cpi['yoy']:.1f}% y/y", f"{cpi['yoy']:.1f}%", f"{cpi['yoy']:.1f}"),
        obs("bls-core-yoy", f"Core CPI (food and energy left out) ran {core['yoy']:.1f}% y/y in {_month(core['ym'])}, against "
                            f"{core['prior']:.1f}% a month earlier.", f"core {core['yoy']:.1f}% y/y", f"{core['yoy']:.1f}%", f"{core['yoy']:.1f}"),
        obs("bls-payrolls", f"Payrolls {'rose' if pay['chg'] >= 0 else 'fell'} by {abs(pay['chg']):,} thousand jobs in {_month(pay['ym'])}, "
                            f"against {pay['prior']:+,} thousand the month before.", f"payrolls {pay['chg']:+,}k", f"{pay['chg']:+,}", str(pay["chg"])),
        obs("bls-unemp", f"The unemployment rate was {un['v']:.1f}% in {_month(un['ym'])}, against {un['prior']:.1f}% the month before.",
            f"unemployment {un['v']:.1f}%", f"{un['v']:.1f}%", f"{un['v']:.1f}")]
    return {"id": "bls", "kind": "money", "short": "BLS", "spider": "hunter", "title": "U.S. BUREAU OF LABOR STATISTICS",
            "sub": f"Employment Situation and Consumer Price Index \u00b7 data to {_month(max(cpi['ym'], pay['ym']))} \u00b7 public data API",
            "date": today, "src": "api.bls.gov", "fetched": today, "blocks": _keep(blocks)}


BLS_POST = "https://api.bls.gov/publicAPI/v1/timeseries/data/"
BLS_CACHE = os.path.join(ROOT, "research", "spiders", "cache", "bls.json")


def bls_post(url: str, body: dict, timeout: int = 10) -> bytes:
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                 headers={"User-Agent": UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def bls_batch_rows(js: dict) -> dict:
    """one batched BLS v1 answer (all 4 series) -> {"cpi": {(y, m): v}, ...}"""
    if js.get("status") != "REQUEST_SUCCEEDED":
        raise ValueError("BLS: " + str((js.get("message") or [js.get("status")])[0])[:100])
    by_id = {s.get("seriesID"): s for s in (js.get("Results") or {}).get("series") or []}
    out = {}
    for k, sid in BLS_SERIES.items():
        if sid not in by_id:
            raise ValueError(f"BLS: {k} missing from the answer")
        out[k] = bls_rows({"status": "REQUEST_SUCCEEDED", "Results": {"series": [by_id[sid]]}})
    return out


def _rows_to_json(rows: dict) -> dict:
    return {k: {f"{y}-{m:02d}": v for (y, m), v in r.items()} for k, r in rows.items()}


def _rows_from_json(j: dict) -> dict:
    return {k: {(int(ym[:4]), int(ym[5:7])): float(v) for ym, v in r.items()} for k, r in (j or {}).items()}


def run_hunter(fetcher, today: str, old_facts: dict | None, post=None, cache_path: str = "") -> tuple:
    """BLS hunter (night-1221: the shared cloud address kept hitting BLS's daily request limit with 4 requests a run, and a wake asked
    again): ONE batched request (4 series, 6 years) at most once a day, cached in research/spiders/cache/bls.json; a day the limit
    is hit is not asked again; the doc says the date the figures were read ("as of"). The cache also feeds the learning loop."""
    cache_path = cache_path or BLS_CACHE
    try:
        with open(cache_path, encoding="utf-8") as fh:
            c = json.load(fh)
    except (OSError, ValueError):
        c = {}
    err = ""
    if c.get("fetched") != today and c.get("tried") != today:
        y = int(today[:4])
        try:
            js = json.loads((post or bls_post)(BLS_POST, {"seriesid": list(BLS_SERIES.values()), "startyear": str(y - 6),
                                                          "endyear": str(y)}).decode("utf-8"))
            rows = bls_batch_rows(js)
            c = {"fetched": today, "rows": _rows_to_json(rows)}
        except Exception as e:  # noqa: BLE001 - the last good figures stay; not asked again today
            err = f"{e}"[:120]
            c = dict(c, tried=today, error=err)
        try:
            os.makedirs(os.path.dirname(cache_path), exist_ok=True)
            with open(cache_path, "w", encoding="utf-8") as fh:
                json.dump(c, fh, separators=(",", ":"), sort_keys=True)
        except OSError:
            pass
    if not c.get("rows"):
        raise ValueError(err or "BLS: nothing cached yet")
    f = hunter_facts(_rows_from_json(c["rows"]), today, old_facts)
    f["asof"] = c.get("fetched", today)
    doc = hunter_doc(f, today)
    doc["asof"] = f["asof"]
    doc["sub"] += f" \u00b7 as of {short_date(f['asof'])}"
    if err:                                       # the page still shows the last good figures, with the date they were read
        raise KeptOld(doc, f, err)
    return doc, f


class KeptOld(Exception):
    """a source that failed today but has a cached copy: the doc (with its "as of" date) is still drawn"""

    def __init__(self, doc, facts, why):
        super().__init__(why)
        self.doc, self.facts = doc, facts


# ---- diver: earnings releases (SEC EDGAR 8-K item 2.02, EX-99.1 when it can be read)
def earnings_filing(sub: dict) -> dict | None:
    """The newest 8-K whose items include 2.02 (results of operations) in a data.sec.gov submissions answer."""
    r = (sub.get("filings") or {}).get("recent") or {}
    best = None
    for i, form in enumerate(r.get("form") or []):
        try:
            items = [x.strip() for x in str(r["items"][i]).split(",")]
            if form == "8-K" and "2.02" in items and (best is None or r["filingDate"][i] > best["filed"]):
                best = {"filed": r["filingDate"][i], "accn": r["accessionNumber"][i], "doc": (r.get("primaryDocument") or [""] * (i + 1))[i]}
        except (KeyError, IndexError, TypeError):
            continue
    return best


def html_text(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw))).strip()


_GROW = re.compile(r"\b(up|down|increased?|decreased?|declined?|grew|growth of|rose|fell|decline of)\b[^.%]{0,45}?(\d+(?:\.\d+)?)\s?%", re.I)
_MONEY = re.compile(r"\$\s?([\d,]+(?:\.\d+)?)\s*(billion|million)", re.I)


def parse_release(text: str) -> dict:
    """Headline revenue (in bn) and its growth on the year from an earnings release; {} when no revenue sentence is found."""
    for s in re.split(r"(?<=[a-z0-9\)])\.\s+(?=[A-Z])", text[:400000]):
        if not re.search(r"\brevenues?\b", s, re.I) or len(s) > 600:
            continue
        m = _MONEY.search(s)
        if not m:
            continue
        v = float(m.group(1).replace(",", "")) * (1 if m.group(2).lower() == "billion" else 0.001)
        g, first = None, None
        for gm in _GROW.finditer(s):
            pct = float(gm.group(2)) * (-1 if gm.group(1).lower() in ("down", "decreased", "decrease", "declined", "decline", "fell", "decline of") else 1)
            if first is None:
                first = pct
            if re.search(r"year", s[gm.end():gm.end() + 45], re.I):
                g = pct
                break
        return {"rev_bn": round(v, 3), "growth": g if g is not None else first}
    return {}


def release_text(fetcher, cik: int, accn: str) -> str:
    base = f"https://www.sec.gov/Archives/edgar/data/{cik}/{accn.replace('-', '')}/"
    idx = json.loads(fetcher(base + "index.json").decode("utf-8"))
    names = [x.get("name", "") for x in (idx.get("directory") or {}).get("item", [])]
    pick = [n for n in names if re.search(r"ex-?99[-_.]?1", n, re.I) and n.lower().endswith((".htm", ".html"))]
    if not pick:
        raise ValueError("no EX-99.1 in the filing")
    return html_text(fetcher(base + pick[0]).decode("utf-8", "replace"))


def earnings_doc(rows: dict, today: str) -> dict:
    """rows = {tick: {"filed", "accn", "rev_bn", "growth"}} -> one document, newest release first."""
    order = sorted(rows.items(), key=lambda kv: kv[1]["filed"], reverse=True)
    tab, blocks = [], [{"t": "h", "x": "Earnings releases of the NQ heavyweights (8-K, item 2.02)"},
                       {"t": "u", "x": "(Revenue and growth are read from the release's own headline sentence when it can be parsed; bn = billions of US dollars)"}]
    obss = []
    for tick, r in order:
        nm = NAMES.get(tick, tick)
        rev = f"{r['rev_bn']:,.1f} bn" if r.get("rev_bn") is not None else "\u2014"
        gr = ("flat" if abs(r["growth"]) < 0.5 else f"{r['growth']:+.0f}%") if r.get("growth") is not None else "\u2014"
        tab.append([nm, short_date(r["filed"]), rev, gr])
        if r.get("rev_bn") is not None and r.get("growth") is not None:
            way = "flat" if gr == "flat" else ("up " if r["growth"] > 0 else "down ") + str(int(round(abs(r["growth"])))) + "%"
            obss.append(obs(f"earn-{tick.lower()}", f"{nm} reported revenue of {rev}, {way} on the year ({short_date(r['filed'])}).",
                            f"{nm} rev {gr}", rev, f"{r['filed']}:{r['growth']:.0f}"))
        else:
            obss.append(obs(f"earn-{tick.lower()}", f"{nm} filed its earnings release on {short_date(r['filed'])}.", f"{nm} filed", short_date(r["filed"]),
                            r["filed"]))
    blocks += [{"t": "tab", "c": ["Company", "Filed", "Revenue", "Growth y/y"], "r": tab}] + obss
    top = order[0] if order else None
    if top:
        blocks.insert(2, {"t": "p", "x": f"The newest release is {NAMES.get(top[0], top[0])}'s, filed {long_date(top[1]['filed'])}."})
    return {"id": "earnings-8k", "kind": "business", "short": "EARNINGS", "spider": "diver", "title": "SECURITIES AND EXCHANGE COMMISSION \u00b7 FORM 8-K",
            "sub": "Current reports with Item 2.02, Results of Operations and Financial Condition \u00b7 EDGAR", "date": order[0][1]["filed"] if order else today,
            "src": "sec.gov EDGAR", "fetched": today, "blocks": _keep(blocks)}


def run_diver(fetcher, today: str, old_rows: dict | None, pause=time.sleep) -> tuple:
    rows = {k: dict(v) for k, v in (old_rows or {}).items()}
    ok = 0
    for tick, cik in COS:
        try:
            sub = json.loads(fetcher(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").decode("utf-8"))
            fl = earnings_filing(sub)
            if not fl:
                raise ValueError("no 8-K with item 2.02")
            old = rows.get(tick) or {}
            row = {"filed": fl["filed"], "accn": fl["accn"], "rev_bn": None, "growth": None}
            if old.get("accn") == fl["accn"]:
                row.update(rev_bn=old.get("rev_bn"), growth=old.get("growth"))
            if row["rev_bn"] is None:
                try:
                    row.update({k: v for k, v in parse_release(release_text(fetcher, cik, fl["accn"])).items()})
                except Exception:  # noqa: BLE001 - the release unreadable: the filing facts alone
                    pass
            rows[tick] = row
            ok += 1
        except Exception:  # noqa: BLE001 - this company keeps its old row
            pass
        pause(0.1)
    if not ok:
        raise ValueError("no company answered")
    return earnings_doc(rows, today), rows


# ---- sentinel: Fed speeches + FOMC minutes (federalreserve.gov RSS)
def speech_items(feed: str, n: int = 3) -> list:
    out = []
    for it in re.findall(r"<item>(.*?)</item>", feed, re.S):
        def g(tag):
            m = re.search(rf"<{tag}>(.*?)</{tag}>", it, re.S)
            return html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", m.group(1))).strip() if m else ""
        title, link, pub = g("title"), g("link"), g("pubDate")
        try:
            day = email.utils.parsedate_to_datetime(pub).astimezone(ET).date().isoformat()
        except (TypeError, ValueError):
            continue
        who, _, what = title.partition(",")
        desc = re.sub(r"^(Speech|Testimony|Remarks)\s+", "", re.sub(r"\s+", " ", g("description")))
        out.append({"who": who.strip() if what else "", "title": (what or title).strip(), "venue": desc, "date": day, "url": link})
    return sorted(out, key=lambda x: x["date"], reverse=True)[:n]


def minutes_items(feed: str) -> list:
    out = []
    for it in re.findall(r"<item>(.*?)</item>", feed, re.S):
        t = re.search(r"<title>(.*?)</title>", it, re.S)
        ln = re.search(r"<link>(.*?)</link>", it, re.S)
        pub = re.search(r"<pubDate>(.*?)</pubDate>", it, re.S)
        if not t or not ln or not pub:
            continue
        title = html.unescape(re.sub(r"<!\[CDATA\[|\]\]>", "", t.group(1))).strip()
        if not title.startswith("Minutes of the Federal Open Market Committee"):
            continue
        url = re.sub(r"<!\[CDATA\[|\]\]>", "", ln.group(1)).strip()
        try:
            day = email.utils.parsedate_to_datetime(re.sub(r"<!\[CDATA\[|\]\]>", "", pub.group(1)).strip()).astimezone(ET).date().isoformat()
        except (TypeError, ValueError):
            continue
        out.append({"date": day, "url": url, "title": title, "meeting": title.split(",", 1)[-1].strip()})
    return sorted(out, key=lambda x: x["date"], reverse=True)


_PHRASE_LEAD = re.compile(r"^(Participants|Many participants|Most participants|Some participants|Several participants|A few participants|"
                          r"Almost all participants|All participants|A majority of participants|Members)\b")
_PHRASE_TOPIC = re.compile(r"inflation|labor market|unemployment|tariff|policy rate|federal funds rate|balance sheet|growth", re.I)


def minutes_phrases(paras: list, n: int = 3) -> list:
    """A few sentences of the minutes that say what participants thought (short ones, never cut)."""
    out = []
    for s in _sentences(paras):
        if _PHRASE_LEAD.match(s) and _PHRASE_TOPIC.search(s) and 40 <= len(s) <= 210 and not BANNED.search(s) and s not in out:
            out.append(s)
        if len(out) >= n:
            break
    return out


def sentinel_doc(speeches: list, minutes: dict | None, phrases: list, today: str) -> dict:
    blocks = [{"t": "h", "x": "Federal Reserve speakers and the latest FOMC minutes"},
              {"t": "u", "x": "(federalreserve.gov RSS feeds: speeches, and press releases on monetary policy)"}]
    if speeches:
        blocks.append({"t": "tab", "c": ["Date", "Speaker", "Title"], "r": [[short_date(s["date"]), s["who"] or "\u2014", s["title"]] for s in speeches]})
    for s in speeches:
        who = s["who"] or "A Fed official"
        blocks.append(obs(f"fed-speech-{s['date']}-{re.sub(r'[^a-z]', '', who.lower())[:14]}",
                          f"{who} spoke on {short_date(s['date'])}: {s['title']}.", f"{who} speech", short_date(s["date"]), s["url"] or s["title"]))
    if minutes:
        blocks.append({"t": "h", "x": f"Minutes of the FOMC meeting, {minutes['meeting']}"})
        blocks.append({"t": "p", "x": f"The minutes were released on {long_date(minutes['date'])}."})
        for i, ph in enumerate(phrases):
            blocks.append({"t": "p", "x": ph})
        blocks.append(obs("fed-minutes", f"FOMC minutes of the {minutes['meeting']} meeting came out {short_date(minutes['date'])}.", "FOMC minutes",
                          short_date(minutes["date"]), minutes["date"]))
        for i, ph in enumerate(phrases[:2]):
            blocks.append(obs(f"fed-minutes-p{i + 1}", f"In the minutes: \u201c{ph}\u201d", "minutes wording", ph.split()[0], ph[:60]))
    return {"id": "fed-speak", "kind": "money", "short": "FED SPEAK", "spider": "sentinel", "title": "BOARD OF GOVERNORS OF THE FEDERAL RESERVE SYSTEM",
            "sub": "Speeches and FOMC minutes \u00b7 federalreserve.gov", "date": speeches[0]["date"] if speeches else today,
            "src": "federalreserve.gov", "fetched": today, "blocks": _keep(blocks)}


def run_sentinel(fetcher, today: str, pr_feed: str | None = None) -> dict:
    sp = speech_items(fetcher("https://www.federalreserve.gov/feeds/speeches.xml").decode("utf-8", "replace"))
    if not sp:
        raise ValueError("no speeches in the feed")
    feed = pr_feed if pr_feed is not None else fetcher("https://www.federalreserve.gov/feeds/press_monetary.xml").decode("utf-8", "replace")
    mins = (minutes_items(feed) or [None])[0]
    phrases = []
    if mins:
        try:
            phrases = minutes_phrases(fomc_paras(fetcher(mins["url"]).decode("utf-8", "replace")))
        except Exception:  # noqa: BLE001 - the minutes text unreadable: the date alone
            phrases = []
    return sentinel_doc(sp, mins, phrases, today)


# ---- courier: Treasury auctions (fiscaldata.treasury.gov, free API)
AUCTIONS = [("2-Year", "Note"), ("10-Year", "Note"), ("30-Year", "Bond")]
FD = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/"


def auction_url(term: str, typ: str, n: int = 4) -> str:
    # night-1221: original_security_term, so the monthly reopenings (a "9-Year 10-Month" 10-year) count: by security_term the 10- and
    # 30-year showed only the quarterly new issues and looked months stale
    return (FD + f"auctions_query?filter=original_security_term:eq:{term},security_type:eq:{typ},inflation_index_security:eq:No"
            f"&sort=-auction_date&page%5Bsize%5D={n}&fields=auction_date,security_term,high_yield,bid_to_cover_ratio,offering_amt")


def parse_auctions(js: dict) -> list:
    """Finished auctions only (a yield and a bid-to-cover), newest first."""
    out = []
    for r in js.get("data") or []:
        try:
            out.append({"d": r["auction_date"], "hy": float(r["high_yield"]), "btc": float(r["bid_to_cover_ratio"])})
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out, key=lambda x: x["d"], reverse=True)


def courier_doc(auc: dict, today: str) -> dict:
    tab, obss = [], []
    for term, rows in auc.items():
        if not rows:
            continue
        a = rows[0]
        p = rows[1] if len(rows) > 1 else None
        chg = round((a["hy"] - p["hy"]) * 100) if p else None
        tab.append([term.replace("-Year", "-year"), short_date(a["d"]), f"{a['hy']:.3f}%", f"{a['btc']:.2f}",
                    (f"{chg:+d} bp" if chg is not None else "\u2014")])
        tm = term.replace("-Year", "-year")
        obss.append(obs(f"auction-{term.split('-')[0]}y", f"The {tm} auction on {short_date(a['d'])} cleared at {a['hy']:.3f}% with a bid-to-cover of {a['btc']:.2f}"
                        + (f", {abs(chg)} basis points {'above' if chg > 0 else 'below' if chg < 0 else 'level with'} the one before." if chg else
                           (", level with the one before." if chg == 0 else ".")), f"{tm} {a['hy']:.2f}%", f"{a['hy']:.3f}%", f"{a['d']}:{a['hy']:.3f}"))
    if not tab:
        raise ValueError("no finished auctions")
    blocks = [{"t": "h", "x": "Treasury auctions, latest 2-, 10- and 30-year"},
              {"t": "u", "x": "(TreasuryDirect results via fiscaldata.treasury.gov; high yield in percent, change against the auction before)"},
              {"t": "tab", "c": ["Security", "Auction", "High yield", "Bid-to-cover", "Change"], "r": tab}] + obss
    newest = max((r[0]["d"] for r in auc.values() if r), default=today)
    return {"id": "auctions", "kind": "money", "short": "AUCTIONS", "spider": "courier", "title": "BUREAU OF THE FISCAL SERVICE \u00b7 U.S. TREASURY",
            "sub": "Securities auction results \u00b7 notes and bonds", "date": newest, "src": "fiscaldata.treasury.gov", "fetched": today,
            "blocks": _keep(blocks)}


def run_courier(fetcher, today: str) -> tuple:
    auc = {}
    for term, typ in AUCTIONS:
        auc[term] = parse_auctions(json.loads(fetcher(auction_url(term, typ)).decode("utf-8")))
    return courier_doc(auc, today), {k: v[:3] for k, v in auc.items()}


def upcoming_auctions(js: dict, start: dt.date, end: dt.date) -> list:
    """Notes and bonds (2 to 30 year) with an auction date in [start, end] -> [(date, term, type)]."""
    out = set()
    for r in js.get("data") or []:
        try:
            d = _d(r["auction_date"])
            term, typ = r["security_term"], r["security_type"]
        except (KeyError, TypeError, ValueError):
            continue
        if start <= d <= end and typ in ("Note", "Bond") and term in ("2-Year", "5-Year", "7-Year", "10-Year", "20-Year", "30-Year"):
            out.add((d.isoformat(), term, typ))
    return sorted(out)


# ---------------------------------------------------------------- schedule: what lands in the next 14 days (ET)
def read_events(path: str = "") -> list:
    path = path or os.path.join(DATA, "news", "events.csv")
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            return [r for r in csv.DictReader(fh) if r.get("date") and r.get("time_et")]
    except OSError:
        return []


def event_kind(name: str, impact: str = "high"):
    """-> (label, spider, kind) of a calendar line, or None when it is not one Scout follows."""
    n = name.lower()
    if "fomc minutes" in n:
        return ("FOMC minutes", "sentinel", "FOMC-min")
    if "fomc press" in n:
        return ("Fed chair press conference", "sentinel", "FOMC")
    if "fomc" in n:
        return ("FOMC rate decision", "sentinel", "FOMC")
    if re.search(r"\bcpi\b", n):
        return ("CPI inflation report", "hunter", "CPI")
    if "non-farm" in n or "nonfarm" in n:
        return ("Jobs report (payrolls)", "hunter", "NFP")
    if re.search(r"\bppi\b", n):
        return ("PPI producer prices", "hunter", "PPI")
    if impact == "high":
        return (name.strip(), "hunter", None)
    return None


def _et(day: str, hhmm: str) -> dt.datetime:
    h, m = (hhmm.split(":") + ["0"])[:2]
    return dt.datetime(int(day[:4]), int(day[5:7]), int(day[8:10]), int(h), int(m), tzinfo=ET)


def schedule_items(start: dt.datetime, end: dt.datetime, events: list, news: list | None = None, earnings: list | None = None,
                   auctions: list | None = None) -> list:
    """Release times in [start, end]: [{t: ISO (ET), what, spider}] sorted. events = events.csv rows, news = news_week events,
    earnings = [(tick, 'YYYY-MM-DD')] expected, auctions = [(date, term, type)]."""
    out, seen = [], set()

    def add(t, what, spider, kind=None):
        if start <= t <= end and (t, what) not in seen:
            seen.add((t, what))
            out.append({"t": t.isoformat(timespec="seconds"), "what": what, "spider": spider, **({"kind": kind} if kind else {})})
    for r in events:
        k = event_kind(r.get("event", ""), (r.get("impact") or "").lower())
        if k:
            try:
                add(_et(r["date"], r["time_et"]), k[0], k[1], k[2])
            except (ValueError, KeyError):
                pass
    for r in news or []:
        k = event_kind(r.get("title", ""), (r.get("impact") or "").lower())
        if k and (r.get("impact") or "").lower() in ("high", "medium"):
            try:
                t = _et(r["date"], r.get("time") or "08:30")
                if not any(abs((dt.datetime.fromisoformat(x["t"]) - t).total_seconds()) < 60 and x["spider"] == k[1] for x in out):
                    add(t, k[0], k[1], k[2])
            except (ValueError, KeyError):
                pass
    for tick, day in earnings or []:
        try:
            add(_et(day, "16:20"), f"{tick} earnings (expected)", "diver")
        except ValueError:
            pass
    for day, term, typ in auctions or []:
        try:
            add(_et(day, "13:00"), f"{term.replace('-Year', '-year')} {typ.lower()} auction", "courier")
        except ValueError:
            pass
    return sorted(out, key=lambda x: (x["t"], x["what"]))


def read_news_events(path: str = "") -> list:
    path = path or os.path.join(ROOT, "tools", "web_public", "nq", "news_week.json")
    try:
        with open(path, encoding="utf-8") as fh:
            return list(json.load(fh).get("events") or [])
    except (OSError, ValueError, AttributeError):
        return []


def read_expected_earnings(path: str = "") -> list:
    path = path or os.path.join(os.path.dirname(OUT), "earnings.json")
    try:
        with open(path, encoding="utf-8") as fh:
            return [(c["tick"], c["next"]) for c in json.load(fh).get("cos", []) if c.get("tick") and c.get("next")]
    except (OSError, ValueError, KeyError, AttributeError):
        return []


def build_schedule(now: dt.datetime, days: int = 14, events: list | None = None, news: list | None = None, earnings: list | None = None,
                   auctions: list | None = None) -> list:
    events = read_events() if events is None else events
    news = read_news_events() if news is None else news
    earnings = read_expected_earnings() if earnings is None else earnings
    return schedule_items(now, now + dt.timedelta(days=days), events, news, earnings, auctions)


# ---------------------------------------------------------------- catches: the big ones, by rule, never a guess
CATCH_DAYS = 10


def make_catches(docs: dict, facts: dict, today: dt.date) -> list:
    out = {}

    def add(doc, key, text, t, why):
        text = re.sub(r"\s+", " ", text).strip()
        try:
            if (today - _d(t)).days > CATCH_DAYS or BANNED.search(text) or BANNED.search(why):
                return
        except ValueError:
            return
        out.setdefault(key, {"doc": doc, "k": key, "text": text, "t": t, "why": why})
    f = docs.get("fomc")
    if f:
        ids = [b.get("id", "") for b in f["blocks"] if b.get("t") == "o"]
        n_new, n_gone = sum("-new" in i for i in ids), sum("-gone" in i for i in ids)
        if n_new or n_gone:
            parts = ([f"{n_new} new line{'s' if n_new != 1 else ''}"] if n_new else []) + ([f"{n_gone} dropped"] if n_gone else [])
            add("fomc", f"fomc-{f['date']}", f"Fed statement wording changed: {', '.join(parts)} ({short_date(f['date'])}).", f["date"],
                "The Fed signals a turn in the words before it does in the rate.")
    h = facts.get("hunter") or {}
    for k, nm in (("cpi", "CPI"),):
        v = h.get(k)
        if v and abs(round(v["yoy"] - v["prior"], 1)) >= 0.2 - 1e-9:
            d = round(v["yoy"] - v["prior"], 1)
            add("bls", f"cpi-{v['ym']}", f"{nm} inflation {v['yoy']:.1f}% y/y, {'up' if d > 0 else 'down'} {abs(d):.1f} pt from {v['prior']:.1f}%.",
                v.get("seen") or today.isoformat(), "A 0.2 point swing in inflation is big enough to reprice rate cuts.")
    p = h.get("pay")
    if p and abs(p["chg"] - p["prior"]) >= 100:
        dd = p["chg"] - p["prior"]
        add("bls", f"pay-{p['ym']}", f"Payrolls {p['chg']:+,}k in {_month(p['ym'])}, {abs(dd):,}k {'above' if dd > 0 else 'below'} the month before ({p['prior']:+,}k).",
            p.get("seen") or today.isoformat(), "A 100 thousand swing in jobs changes what traders expect from the Fed.")
    for tick, r in sorted((facts.get("earn") or {}).items()):
        if r.get("growth") is not None and r["growth"] >= 30:
            add("earnings-8k", f"rev-{tick}", f"{NAMES.get(tick, tick)} revenue grew {r['growth']:.0f}% on the year ({short_date(r['filed'])}).", r["filed"],
                "Fast growth at an NQ heavyweight can move the whole index.")
    for did, d in docs.items():
        if not did.startswith("sec-"):
            continue
        tick = did[4:].upper()
        for b in d["blocks"]:
            m = re.match(r"\+(\d+)% y/y$", b.get("l", "")) if b.get("t") == "o" and b.get("id", "").endswith("-rev") else None
            if m and int(m.group(1)) >= 30:
                add(did, f"rev-{tick}", f"{NAMES.get(tick, tick)} revenue grew {m.group(1)}% on the year in its latest filing.",
                    d.get("filed") or d.get("date") or today.isoformat(), "Fast growth at an NQ heavyweight can move the whole index.")
    # an auction tail needs the when-issued yield, which the free Treasury data does not carry: no tail is claimed
    return sorted(out.values(), key=lambda c: (c["t"], c["k"]), reverse=True)


def ping_catches(texts: list, env=None, poster=None) -> int:
    """Phone ping for new big catches: only to the private topic in LE_NTFY_TOPIC (a name or a URL), never the public one; the topic is
    never printed or returned. -> pings sent."""
    env = os.environ if env is None else env
    v = str(env.get("LE_NTFY_TOPIC") or "").strip().rstrip("/")
    if not v or not texts:
        return 0
    url = v if v.startswith("http") else "https://ntfy.sh/" + v
    sent = 0
    for t in texts[:3]:
        try:
            if poster:
                poster(url, t)
            else:
                req = urllib.request.Request(url, data=t.encode("utf-8"), method="POST",
                                             headers={"User-Agent": UA, "Title": "Scout caught one", "Priority": "default"})
                urllib.request.urlopen(req, timeout=15).read()
            sent += 1
        except Exception:  # noqa: BLE001
            pass
    return sent


# ---------------------------------------------------------------- bell: the 8:00 AM ET "Before the bell" card
BELL_MIN_DAYS = 8
BELL_PRIORITY = ["FOMC", "CPI", "NFP", "PPI", "FOMC-min"]


def read_bars15(path: str = "", since: int = 0) -> list:
    """NQ 15-minute futures bars (data/NQ_15m.csv, never CFD) -> [(open_epoch, o, h, l, c)] from `since` on."""
    path = path or os.path.join(DATA, "NQ_15m.csv")
    out = []
    try:
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    t = int(float(r["time"]))
                    if t >= since:
                        out.append((t, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
                except (KeyError, TypeError, ValueError):
                    continue
    except OSError:
        pass
    return out


def overnight_move(bars: list, day: dt.date) -> dict:
    """NQ from the previous session's 16:00 ET close to 08:00 ET of `day` (the latest day that has its 07:45 bar, up to `day`)."""
    idx = {t: (o, h, l, c) for t, o, h, l, c in bars}

    def at(d: dt.date, hh: int, mm: int):
        return idx.get(int(dt.datetime(d.year, d.month, d.day, hh, mm, tzinfo=ET).timestamp()))
    d = day
    for _ in range(6):
        if d.weekday() < 5 and at(d, 7, 45):
            break
        d -= dt.timedelta(days=1)
    else:
        return {}
    ref = d - dt.timedelta(days=1)
    for _ in range(6):
        if ref.weekday() < 5 and at(ref, 15, 45):
            break
        ref -= dt.timedelta(days=1)
    else:
        return {}
    a, b = at(ref, 15, 45)[3], at(d, 7, 45)[3]
    t0 = int(dt.datetime(ref.year, ref.month, ref.day, 15, 45, tzinfo=ET).timestamp())
    t1 = int(dt.datetime(d.year, d.month, d.day, 7, 45, tzinfo=ET).timestamp())
    win = [x for x in bars if t0 < x[0] <= t1]
    return {"date": d.isoformat(), "from_close": ref.isoformat(), "from": a, "to": b, "pts": round(b - a, 2), "pct": round((b / a - 1) * 100, 2),
            "hi": max(x[2] for x in win), "lo": min(x[3] for x in win), "fresh": d == day}


def like_days(kind: str, events: list, daily: list, day: dt.date) -> dict:
    """On past days with this release, NQ's daily range against its own prior-20-day average: median ratio and n."""
    pos = {b["d"]: i for i, b in enumerate(daily)}
    ratios, dates = [], []
    for r in events:
        k = event_kind(r.get("event", ""), (r.get("impact") or "").lower())
        if not k or k[2] != kind or r["date"] >= day.isoformat() or r["date"] not in pos or r["date"] in dates:
            continue
        i = pos[r["date"]]
        if i < 20:
            continue
        norm = statistics.fmean(b["h"] - b["l"] for b in daily[i - 20:i])
        if norm > 0:
            ratios.append((daily[i]["h"] - daily[i]["l"]) / norm)
            dates.append(r["date"])
    ok = len(ratios) >= BELL_MIN_DAYS
    return {"kind": kind, "n": len(ratios), "x": round(statistics.median(ratios), 2) if ok else None, "enough": ok,
            "since": min(dates, default="")}


KIND_NAME = {"FOMC": "FOMC decision", "CPI": "CPI", "NFP": "jobs report", "PPI": "PPI", "FOMC-min": "FOMC minutes"}


def bell_day_for(now: dt.datetime) -> dt.date:
    d = now.date()
    if now.hour >= 17 or d.weekday() >= 5:
        d += dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += dt.timedelta(days=1)
    return d


def bell_doc(now: dt.datetime, bars15: list | None = None, daily: list | None = None, events: list | None = None, news: list | None = None,
             earnings: list | None = None, auctions: list | None = None) -> dict:
    day = bell_day_for(now)
    events = read_events() if events is None else events
    since = int(dt.datetime(day.year, day.month, day.day, tzinfo=ET).timestamp()) - 14 * 86400
    bars15 = read_bars15(since=since) if bars15 is None else bars15
    daily = read_nq() if daily is None else daily
    start = dt.datetime(day.year, day.month, day.day, 0, 0, tzinfo=ET)
    items = schedule_items(start, start + dt.timedelta(hours=23, minutes=59), events, read_news_events() if news is None else news,
                           read_expected_earnings() if earnings is None else earnings, auctions)
    ov = overnight_move(bars15, day)
    lines = []
    if ov:
        d0 = _d(ov["date"])
        when = "to 08:00 ET" if ov["fresh"] else f"into {ov['date'][5:]} 08:00 ET (the latest bars on file; today's are not in yet)"
        lines.append(f"NQ overnight: {ov['pts']:+,.0f} points ({ov['pct']:+.2f}%), {ov['from']:,.2f} to {ov['to']:,.2f}, {when}.")
    else:
        lines.append("NQ overnight move: no bars yet.")
    rel = [{"t": i["t"], "time": dt.datetime.fromisoformat(i["t"]).strftime("%-I:%M %p ET"), "what": i["what"], "spider": i["spider"]} for i in items]
    lines.append("Today: " + "; ".join(f"{r['time']} {r['what']}" for r in rel) + "." if rel else "No big releases today.")
    kinds = sorted({i["kind"] for i in items if i.get("kind")}, key=lambda k: BELL_PRIORITY.index(k) if k in BELL_PRIORITY else 99)
    ld = [like_days(k, events, daily, day) for k in kinds]
    for x in ld:
        nm = KIND_NAME.get(x["kind"], x["kind"])
        lines.append(f"On {nm} days NQ's range ran about {x['x']:.1f}x normal (n={x['n']} days since {x['since'][:7]})." if x["enough"] else
                     f"Not enough {nm} days yet (n={x['n']}, need {BELL_MIN_DAYS}) to say how NQ ran on days like this.")
    lines = [s for s in lines if not BANNED.search(s)]
    return {"id": "bell", "asof": now.isoformat(timespec="seconds"), "for": day.isoformat(), "title": "Before the bell",
            "ready_at": "08:00 ET", "overnight": ov, "releases": rel, "like_days": ld, "lines": lines,
            "src": "NQ futures 15m bars + the release calendar (no CFD, no account data)"}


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
SPIDER_SOURCES = {"hunter", "diver", "sentinel", "courier"}
NEW_SPIDERS = ("tracker", "mole", "spinner", "watcher")          # night-1221 (tools/hubs/spiders_more.py)


def _batch_from_gets(fetcher):
    """a test's GET-only fake fetcher as the batched BLS post: one GET per series, answered as one batch"""
    def post(url, body, timeout=10):
        series = []
        for sid in body.get("seriesid") or []:
            js = json.loads(fetcher(BLS_URL.format(sid=sid)).decode("utf-8"))
            if js.get("status") != "REQUEST_SUCCEEDED":
                return json.dumps(js).encode("utf-8")
            s0 = js["Results"]["series"][0]
            series.append(dict(s0, seriesID=sid))
        return json.dumps({"status": "REQUEST_SUCCEEDED", "Results": {"series": series}}).encode("utf-8")
    return post


def build(old: dict | None, offline: bool = False, all_cos: bool = False, now: dt.datetime | None = None,
          fetcher=fetch, bars: list | None = None, vxn: dict | None = None, only: set | None = None,
          events: list | None = None, news: list | None = None, earnings: list | None = None, out_path: str = OUT,
          cache_dir: str | None = None, backfill: bool = False) -> dict:
    """only = the sources to refresh now ({"nq","fomc","ust","sec","hunter","diver","sentinel","courier","tracker","mole","spinner",
    "watcher"}); None = all (the nightly). cache_dir = where the spiders' histories are kept (research/spiders/cache when the real
    fetcher runs; a throwaway folder for a test's fake fetcher, so a test never writes the repo's caches)."""
    now = now or dt.datetime.now(ET)
    today = now.date().isoformat()
    old = old or {}
    old_docs = {d["id"]: d for d in old.get("docs", []) if isinstance(d, dict) and d.get("id")}
    docs, sources = {}, {}
    facts = dict(old.get("facts") or {})
    want = (lambda k: only is None or k in only)
    bars = bars if bars is not None else read_nq()
    vxn = vxn if vxn is not None else read_close(os.path.join(DATA, "VXN_1d.csv"))
    if want("nq"):
        try:
            docs["nq-week"] = nq_doc(bars, vxn)
            sources["nq"] = "ok"
        except Exception as e:  # noqa: BLE001 - one source failing never stops the rest
            sources["nq"] = f"kept old ({e})"[:160]
    auctions_up = None
    real = fetcher is fetch or isinstance(fetcher, Polite)
    if cache_dir is None:
        cache_dir = os.path.join(ROOT, "research", "spiders", "cache") if real else tempfile.mkdtemp(prefix="scout_cache_")
    hunter_post = getattr(fetcher, "post", None) or (bls_post if real else _batch_from_gets(fetcher))
    if not offline:
        if want("fomc"):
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
        if want("ust"):
            try:
                y = now.year
                base = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                        "{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
                texts = [fetcher(base.format(y=yy)).decode("utf-8", "replace") for yy in (y - 1, y)]
                docs["ust"] = ust_doc(read_ust(texts), bars)
                sources["ust"] = "ok"
            except Exception as e:  # noqa: BLE001
                sources["ust"] = f"kept old ({e})"[:160]
        if want("sec"):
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
        if want("hunter"):
            try:
                docs["bls"], facts["hunter"] = run_hunter(fetcher, today, facts.get("hunter"), post=hunter_post,
                                                          cache_path=os.path.join(cache_dir, "bls.json"))
                sources["hunter"] = "ok"
            except KeptOld as e:                       # BLS limit hit: the cached figures, dated "as of"
                docs["bls"], facts["hunter"] = e.doc, e.facts
                sources["hunter"] = f"kept old ({e})"[:160]
            except Exception as e:  # noqa: BLE001 - a failed source keeps its old doc
                sources["hunter"] = f"kept old ({e})"[:160]
        if want("diver"):
            try:
                docs["earnings-8k"], facts["earn"] = run_diver(fetcher, today, facts.get("earn"), pause=lambda s: time.sleep(s))
                sources["diver"] = "ok"
            except Exception as e:  # noqa: BLE001
                sources["diver"] = f"kept old ({e})"[:160]
        if want("sentinel"):
            try:
                docs["fed-speak"] = run_sentinel(fetcher, today)
                sources["sentinel"] = "ok"
            except Exception as e:  # noqa: BLE001
                sources["sentinel"] = f"kept old ({e})"[:160]
        if want("courier"):
            try:
                docs["auctions"], facts["auctions"] = run_courier(fetcher, today)
                sources["courier"] = "ok"
            except Exception as e:  # noqa: BLE001
                sources["courier"] = f"kept old ({e})"[:160]
            try:
                auctions_up = upcoming_auctions(json.loads(fetcher(FD + f"upcoming_auctions?filter=auction_date:gte:{today}&sort=auction_date"
                                                                   "&page%5Bsize%5D=60&fields=auction_date,security_term,security_type").decode("utf-8")),
                                                now.date(), now.date() + dt.timedelta(days=14))
            except Exception:  # noqa: BLE001 - the old auction dates stay in the schedule
                auctions_up = None
    # night-1221: the four new spiders (tools/hubs/spiders_more.py): CFTC positioning, insider buys, the risk gauge, put/call
    new = {k for k in NEW_SPIDERS if want(k)}
    histories = {}
    if new:
        try:
            from tools.hubs import spiders_more as SM
            nd, ns = SM.refresh_all(fetcher if real else (lambda u, t=10: fetcher(u)), today, [b["d"] for b in bars], cache_dir=cache_dir,
                                    backfill=backfill, offline=offline, only=new | ({"weaver", "courier"} if only is None else set()))
            docs.update(nd)
            sources.update({k: v for k, v in ns.items() if k in NEW_SPIDERS})
            histories = {k: v for k, v in ns.items() if k not in NEW_SPIDERS}
        except Exception as e:  # noqa: BLE001 - the new spiders never stop the crawler
            for k in new:
                sources[k] = f"kept old ({e})"[:160]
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
    if auctions_up is None:                      # keep the auctions the last good run knew about
        auctions_up = [(i["t"][:10], re.sub(r" (note|bond) auction$", "", i["what"]).replace("-year", "-Year"),
                        "Bond" if i["what"].endswith("bond auction") else "Note")
                       for i in old.get("schedule", []) if i.get("spider") == "courier" and i["t"][:10] >= today]
    schedule = build_schedule(now, 14, events, news, earnings, auctions_up)
    catches = make_catches({d["id"]: d for d in out_docs}, facts, now.date())
    all_sources = {**{k: v for k, v in (old.get("sources") or {}).items() if only is not None}, **sources}
    spiders, blocked = spider_runs(now, all_sources, out_docs, schedule, old)
    return {"id": "crawler", "asof": now.isoformat(timespec="seconds"), "docs": out_docs, "memory": memory, **extra,
            "sources": all_sources, "schedule": schedule, "catches": catches, "facts": facts,
            "spiders": spiders, "blocked": blocked, "brain": brain_hint(out_path), "histories": histories}


# ---------------------------------------------------------------- the spider schedule + blocked sources (day-1220-scout)
# The page shows when each spider runs next and, in plain words, which site the crawler could not reach last night.
NIGHT_DAYS, NIGHT_AT = (0, 1, 2, 3, 4), (20, 47)        # the runner's nightly-learning job: weeknights 20:47 ET (research/runner/JOBS.md)
NIGHT_EVERY = "weeknights 8:47 PM ET"
SPIDER_OF = {"nq": "runner", "fomc": "jumper", "ust": "weaver", "hunter": "hunter", "diver": "diver", "sentinel": "sentinel", "courier": "courier",
             "tracker": "tracker", "mole": "mole", "spinner": "spinner", "watcher": "watcher"}
SPIDER_INFO = {   # id -> (name, what it reads in plain words)
    "scout": ("Scout", "company filings (SEC)"), "jumper": ("Jumper", "the Fed statement"), "weaver": ("Weaver", "Treasury yields"),
    "runner": ("Runner", "the NQ futures week"), "hunter": ("Hunter", "jobs and inflation (Bureau of Labor Statistics)"),
    "diver": ("Diver", "earnings releases (SEC 8-K)"), "sentinel": ("Sentinel", "Fed speeches and minutes"),
    "courier": ("Courier", "Treasury auctions"),
    "tracker": ("Tracker", "futures positioning (CFTC)"), "mole": ("Mole", "insider buying (SEC Form 4)"),
    "spinner": ("Spinner", "the risk-on / risk-off gauge"), "watcher": ("Watcher", "put/call ratios (CBOE)"),
}


def next_night(now: dt.datetime) -> dt.datetime:
    """the next nightly run (weeknights 20:47 ET) strictly after now"""
    now = now.astimezone(ET)
    d = now.date()
    for i in range(8):
        day = d + dt.timedelta(days=i)
        t = dt.datetime(day.year, day.month, day.day, NIGHT_AT[0], NIGHT_AT[1], tzinfo=ET)
        if day.weekday() in NIGHT_DAYS and t > now:
            return t
    return now + dt.timedelta(days=1)


def plain_why(err: str) -> str:
    """a fetch error in words a non-trader understands (never a URL)"""
    e = str(err or "").lower()
    if "threshold" in e or "limit" in e or "429" in e or "too many" in e:
        return "the site's free daily limit was used up"
    if "403" in e or "forbidden" in e or "refused" in e or "denied" in e:
        return "the site refused the visit"
    if "404" in e or "not found" in e:
        return "the page was not there"
    if "timed out" in e or "timeout" in e:
        return "the site did not answer in time"
    if "name or service" in e or "getaddrinfo" in e or "unreachable" in e or "connection" in e:
        return "no connection to the site"
    if "no fomc" in e or "no " in e[:3]:
        return "nothing new was posted"
    return "the page could not be read"


def spider_runs(now: dt.datetime, sources: dict, docs: list, schedule: list, old: dict | None = None) -> tuple[list, list]:
    """(spiders, blocked): each spider's next run + what it looks at next, and the sources it could not reach (kept their last copy)."""
    old = old or {}
    nxt = next_night(now).isoformat(timespec="minutes")
    today = now.astimezone(ET).date().isoformat()
    fetched = {d.get("id"): d.get("fetched", "") for d in docs if isinstance(d, dict)}
    turn = sorted(COS, key=lambda c: fetched.get(f"sec-{c[0].lower()}", ""))[:PER_NIGHT]
    state = {}
    for k, v in (sources or {}).items():
        sp = "scout" if k.startswith("sec-") else SPIDER_OF.get(k)
        if not sp:
            continue
        bad = str(v).startswith("kept old")
        if bad or sp not in state:
            state[sp] = (k, str(v)) if bad else state.get(sp, (k, "ok"))
    soon = {}
    for it in schedule or []:
        sp = it.get("spider")
        if sp and sp not in soon and it.get("t", "") >= now.isoformat(timespec="seconds")[:16]:
            soon[sp] = {"what": it.get("what", ""), "t": it.get("t", "")}
    spiders = []
    for sp, (name, reads) in SPIDER_INFO.items():
        row = {"id": sp, "name": name, "reads": reads, "next": nxt, "every": NIGHT_EVERY,
               "last": "blocked" if sp in state and state[sp][1].startswith("kept old") else "ok"}
        if sp == "scout":
            row["next_what"] = ", ".join(t for t, _ in turn)
        elif sp in soon:
            row["next_what"] = soon[sp]["what"]
            row["release"] = soon[sp]["t"]
        spiders.append(row)
    was = {b.get("id"): b for b in (old.get("blocked") or []) if isinstance(b, dict)}
    blocked = []
    for sp, (k, v) in state.items():
        if not v.startswith("kept old"):
            continue
        name, reads = SPIDER_INFO[sp]
        what = reads if not k.startswith("sec-") else f"{NAMES.get(k[4:].upper(), k[4:].upper())} filings (SEC)"
        since = (was.get(sp) or {}).get("since") or today
        blocked.append({"id": sp, "name": name, "what": what, "why": plain_why(v), "since": since})
    return spiders, blocked


def brain_hint(out_path: str = OUT) -> dict | None:
    """the Olympus-wide brain summary (nq/hubs/brain_summary.json, written by the brain builder) next to crawler.json: the page fetches it
    only when this says it is there (a missing file would be a 404 on the public page); None when it is missing or not readable"""
    j = _load(os.path.join(os.path.dirname(os.path.abspath(out_path)), "brain_summary.json"))
    if not isinstance(j, dict) or j.get("v") != 1:
        return None
    try:
        total = max(0, int(j.get("total") or 0))
    except (TypeError, ValueError):
        total = 0
    return {"file": "brain_summary.json", "asof": str(j.get("asof", ""))[:25], "total": total}


def due_sources(now: dt.datetime, events: list | None = None, news: list | None = None, earnings: list | None = None) -> set:
    """What the wake refreshes now: a spider whose release landed in the last 3 hours, plus the after-the-close slot (16:10-17:40 ET)
    for earnings, auctions and speeches, plus the BLS slot (08:20-09:40 ET) on weekdays."""
    if now.weekday() >= 5:
        return set()
    items = schedule_items(now - dt.timedelta(hours=3, minutes=15), now, read_events() if events is None else events,
                           read_news_events() if news is None else news, [])
    due = {i["spider"] for i in items}
    m = now.hour * 60 + now.minute
    if 8 * 60 + 20 <= m <= 9 * 60 + 40:
        due.add("hunter")
    if 16 * 60 + 10 <= m <= 17 * 60 + 40:
        due |= {"diver", "courier", "sentinel"}
    if "sentinel" in due:
        due.add("fomc")
    return due


def _write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def _load(path: str):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Scout, the crawler -> nq/hubs/crawler.json (and nq/hubs/bell.json)")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="no network: rebuild the NQ doc, keep every fetched doc")
    ap.add_argument("--all", action="store_true", help="fetch every company tonight (first run)")
    ap.add_argument("--wake", action="store_true", help="refresh only the sources due now (per the release schedule) and exit fast")
    ap.add_argument("--only", default="", help="comma list of sources to refresh (nq,fomc,ust,sec,hunter,diver,sentinel,courier,"
                                               "tracker,mole,spinner,watcher)")
    ap.add_argument("--backfill", action="store_true", help="first run of the new spiders: 320 put/call days, 24 months of Form 4 buys")
    ap.add_argument("--bell-only", action="store_true", help="write only the Before-the-bell card (--out = its file)")
    ap.add_argument("--annotate", action="store_true", help="no fetch: add the spider schedule + blocked sources to the file as it is")
    ap.add_argument("--ping", action="store_true", help="phone-ping new big catches to the private topic in LE_NTFY_TOPIC (never printed)")
    a = ap.parse_args(argv)
    if a.bell_only:
        crawler = _load(os.path.join(os.path.dirname(os.path.abspath(a.out)), "crawler.json")) or {}
        up = [(i["t"][:10], re.sub(r" (note|bond) auction$", "", i["what"]).replace("-year", "-Year"), "Bond" if i["what"].endswith("bond auction") else "Note")
              for i in crawler.get("schedule", []) if i.get("spider") == "courier"]
        card = bell_doc(dt.datetime.now(ET), auctions=up)
        _write_json(a.out, card)
        print("bell: " + " | ".join(card["lines"]))
        return 0
    old = _load(a.out) if os.path.exists(a.out) else None
    old = old if isinstance(old, dict) else None
    now = dt.datetime.now(ET)
    if a.annotate:
        if not old:
            print("crawler: nothing to annotate", file=sys.stderr)
            return 1
        at = dt.datetime.fromisoformat(old["asof"]) if old.get("asof") else now
        old["spiders"], old["blocked"] = spider_runs(at, old.get("sources") or {}, old.get("docs") or [], old.get("schedule") or [], old)
        old["brain"] = brain_hint(a.out)
        _write_json(a.out, old)
        print(f"crawler: annotated {len(old['spiders'])} spiders, {len(old['blocked'])} blocked")
        return 0
    only = {x.strip() for x in a.only.split(",") if x.strip()} or None
    if a.wake:
        due = due_sources(now)
        if not due and not only:
            print(f"crawler wake: nothing due at {now:%a %H:%M} ET")
            return 0
        only = (only or set()) | due
        only &= {"nq", "fomc", "ust", "sec", "hunter", "diver", "sentinel", "courier", "tracker", "mole", "spinner", "watcher"}
    fetcher = Polite(fresh=a.wake or bool(only))
    res = build(old, offline=a.offline, all_cos=a.all, now=now, fetcher=fetcher, only=only, out_path=a.out, backfill=a.backfill)
    if not res["docs"]:
        print("crawler: no document built, nothing written", file=sys.stderr)
        return 1
    _write_json(a.out, res)
    if True:  # the bell is cheap (local files only), so every run refreshes it
        try:
            _write_json(os.path.join(os.path.dirname(os.path.abspath(a.out)), "bell.json"),
                        bell_doc(now, auctions=[(i["t"][:10], re.sub(r" (note|bond) auction$", "", i["what"]).replace("-year", "-Year"),
                                                 "Bond" if i["what"].endswith("bond auction") else "Note")
                                                for i in res["schedule"] if i.get("spider") == "courier"]))
        except Exception as e:  # noqa: BLE001 - the bell never stops the crawler
            print(f"bell: kept old ({e})", file=sys.stderr)
    n_obs = sum(1 for d in res["docs"] for b in d["blocks"] if b.get("t") == "o")
    print(f"crawler: {len(res['docs'])} docs, {n_obs} observations, memory {len(res['memory'])} "
          f"({res['learned']['updated']} updated today); {len(res['schedule'])} releases ahead, {len(res['catches'])} catches; sources {res['sources']}")
    if a.ping:
        before = {c.get("k") for c in (old or {}).get("catches", [])}
        new = [c["text"] for c in res["catches"] if c.get("k") not in before]
        n = ping_catches(new)
        print(f"crawler: {len(new)} new big catch(es), {n} phone ping(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
