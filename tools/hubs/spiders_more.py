"""More Scout spiders (night-1221-spiders, owner 12-21: "these spyders need to do more ... we need to learn").

    python -X utf8 tools/hubs/spiders_more.py --selftest          # offline, fixtures only, < 1 s
    python -X utf8 tools/hubs/spiders_more.py --refresh            # fetch every history once (polite, cached a day)
    python -X utf8 tools/hubs/spiders_more.py --refresh --backfill # first run: also the put/call history (~300 polite requests, once)

Four new spiders, free public files, no key, no account, no paid service (stdlib urllib through crawler_build.Polite: one request at a
time, a gap per host, 10 s timeout, User-Agent "Olympus-research/1.0", never an email):
  tracker  CFTC Commitments of Traders, Traders in Financial Futures, futures only: Nasdaq-100 E-mini (code 209742) leveraged funds and
           asset managers, long / short / net and the week's change (publicreporting.cftc.gov public data, one request a day).
  mole     SEC EDGAR full-text search (efts.sec.gov) of Form 4 filings whose text says the shares were bought on the open market
           ("open market purchase", "purchased in the open market" ...), kept only for Nasdaq-100 issuers; a CLUSTER = 2+ different
           insiders of one company in 30 days. The filings' own XML (www.sec.gov archives) refuses automated visits without an email
           in the User-Agent, so the transaction code and the size cannot be read: the cluster size is the number of insiders.
  spinner  a risk-on / risk-off gauge: FRED public CSV (fredgraph.csv, no key: high-yield spread, 10y-2y curve, financial
           conditions) when it answers; otherwise (and for the history) VIX against 3-month VIX from data/VIX_1d.csv +
           data/CBOE_vol_1d.csv (CBOE's free daily files) and the 10y-2y curve from the Treasury history.
  watcher  CBOE daily put/call ratios (cdn.cboe.com daily market statistics JSON, one small file per trading day, cached forever).
Plus the histories the learning loop grades older spiders with: Treasury daily curve (weaver), Treasury auction results (courier,
original term so the monthly reopenings count). BLS (hunter) is cached by crawler_build itself (one batched request a day).

Every history is cached in research/spiders/cache/<name>.json (public market data only); a source that fails keeps its cache and says
so. Each spider also builds a Scout page document (blocks the page draws as a filing). Nothing here reads an account file or imports
the bot; futures data only for NQ / ES (data/NQ_1d.csv), never Yahoo, never CFD.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import datetime as dt
import io
import json
import os
import re
import statistics
import sys
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
DATA = os.path.join(ROOT, "data")
CACHE = os.path.join(ROOT, "research", "spiders", "cache")
FIX = os.path.join(HERE, "fixtures")
UA = "Olympus-research/1.0"
TIMEOUT = 10


def fetch(url: str, timeout: int = TIMEOUT, data: bytes | None = None, ctype: str = "") -> bytes:
    h = {"User-Agent": UA}
    if ctype:
        h["Content-Type"] = ctype
    req = urllib.request.Request(url, data=data, headers=h)
    with urllib.request.urlopen(req, timeout=min(int(timeout), TIMEOUT)) as r:
        return r.read()


def polite(fresh: bool = False):
    """crawler_build's Polite fetcher (gap per host, disk cache) with this module's 10 s get."""
    from tools.hubs.crawler_build import Polite
    return Polite(gap=0.5, ttl=20 * 3600, fresh=fresh, get=lambda u, t=TIMEOUT: fetch(u, t))


def _load(path: str):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _save(path: str, obj) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
    os.replace(tmp, path)


def cache_path(name: str, cache_dir: str = "") -> str:
    return os.path.join(cache_dir or CACHE, f"{name}.json")


def load_cache(name: str, cache_dir: str = "") -> dict:
    j = _load(cache_path(name, cache_dir))
    return j if isinstance(j, dict) else {}


def fixture(name: str):
    return _load(os.path.join(FIX, name))


def _d(s: str) -> dt.date:
    return dt.date.fromisoformat(str(s)[:10])


def short_date(s: str) -> str:
    d = _d(s)
    return f"{d:%b} {d.day}, {d.year}"


def obs(oid, text, label, anchor="", v=""):
    from tools.hubs.crawler_build import obs as _obs
    return _obs(oid, text, label, anchor, v)


def _keep(blocks):
    return [b for b in blocks if b]


def _refresh(name: str, today: str, getter, cache_dir: str = "", force: bool = False) -> tuple:
    """(cache dict, status): getter() -> rows; asks at most once a day; a failure keeps the cache."""
    c = load_cache(name, cache_dir)
    if c.get("fetched") == today and not force and c.get("rows") is not None:
        return c, "ok (cached today)"
    try:
        rows = getter(c)
        c = {"fetched": today, "rows": rows, "src": c.get("src", "")}
        _save(cache_path(name, cache_dir), c)
        return c, "ok"
    except Exception as e:  # noqa: BLE001 - one source failing never stops the rest
        c = dict(c, tried=today)
        return c, f"kept old ({e.__class__.__name__}: {e})"[:160]


# ================================================================ tracker: CFTC Commitments of Traders (TFF, futures only)
COT_CODE = "209742"            # NASDAQ MINI - CHICAGO MERCANTILE EXCHANGE
COT_URL = "https://publicreporting.cftc.gov/resource/gpe5-46if.csv?"
COT_COLS = {"report_date_as_yyyy_mm_dd": "d", "open_interest_all": "oi", "lev_money_positions_long": "lev_l",
            "lev_money_positions_short": "lev_s", "asset_mgr_positions_long": "am_l", "asset_mgr_positions_short": "am_s",
            "dealer_positions_long_all": "dl_l", "dealer_positions_short_all": "dl_s"}


def cot_url(since: str = "2017-01-01") -> str:
    return COT_URL + urllib.parse.urlencode({
        "$where": f"cftc_contract_market_code='{COT_CODE}' AND report_date_as_yyyy_mm_dd >= '{since}T00:00:00'",
        "$order": "report_date_as_yyyy_mm_dd", "$limit": "2000", "$select": ",".join(COT_COLS)})


def parse_cot(text: str) -> list:
    """Socrata CSV -> [{"d","oi","lev_l","lev_s","am_l","am_s","dl_l","dl_s"}] oldest first, one row a report date."""
    by = {}
    for r in csv.DictReader(io.StringIO(text)):
        try:
            row = {short: (r[col][:10] if short == "d" else int(float(r[col]))) for col, short in COT_COLS.items() if col in r}
        except (KeyError, TypeError, ValueError):
            continue
        if row.get("d") and "lev_l" in row and "am_l" in row:
            by[row["d"]] = row
    if not by:
        raise ValueError("CFTC: no Nasdaq-100 rows")
    return [by[k] for k in sorted(by)]


def cot_release(report_day: str) -> str:
    """the public release of a Tuesday report: the Friday after (3:30 PM ET); a holiday-week report still lands within 4 days."""
    d = _d(report_day)
    return (d + dt.timedelta(days=(4 - d.weekday()) % 7)).isoformat()


def refresh_tracker(fetcher, today: str, cache_dir: str = "", force: bool = False) -> tuple:
    return _refresh("cot_nq", today, lambda c: parse_cot(fetcher(cot_url()).decode("utf-8", "replace")), cache_dir, force)


def cot_facts(rows: list) -> dict:
    if len(rows) < 2:
        raise ValueError("CFTC: fewer than 2 reports")
    a, b = rows[-1], rows[-2]
    ln, an = a["lev_l"] - a["lev_s"], a["am_l"] - a["am_s"]
    lp, ap = b["lev_l"] - b["lev_s"], b["am_l"] - b["am_s"]
    win = rows[-156:]
    levs = sorted(r["lev_l"] - r["lev_s"] for r in win)
    pct = round(100 * sum(1 for x in levs if x <= ln) / len(levs))
    return {"d": a["d"], "release": cot_release(a["d"]), "oi": a["oi"], "lev_net": ln, "lev_chg": ln - lp, "am_net": an,
            "am_chg": an - ap, "lev_pct3y": pct, "n": len(rows)}


def tracker_doc(rows: list, today: str) -> dict:
    f = cot_facts(rows)
    tab = []
    for r in rows[-4:][::-1]:
        tab.append([short_date(r["d"]), f"{r['oi']:,}", f"{r['lev_l'] - r['lev_s']:+,}", f"{r['am_l'] - r['am_s']:+,}"])
    lev_word = "net long" if f["lev_net"] > 0 else "net short"
    blocks = [{"t": "h", "x": "Commitments of Traders: Nasdaq-100 E-mini futures"},
              {"t": "u", "x": "(Traders in Financial Futures, futures only; contracts; net = long minus short; report as of Tuesday, out Friday)"},
              {"t": "tab", "c": ["Report", "Open interest", "Leveraged funds net", "Asset managers net"], "r": tab},
              {"t": "p", "x": f"As of {short_date(f['d'])}, leveraged funds (hedge funds) were {lev_word} {abs(f['lev_net']):,} contracts, "
                              f"{'adding' if f['lev_chg'] >= 0 else 'cutting'} {abs(f['lev_chg']):,} on the week; asset managers were net "
                              f"{'long' if f['am_net'] >= 0 else 'short'} {abs(f['am_net']):,} ({f['am_chg']:+,} on the week)."},
              obs("cot-lev-net", f"Hedge funds (leveraged funds) are {lev_word} {abs(f['lev_net']):,} Nasdaq-100 E-mini contracts "
                                 f"({f['lev_chg']:+,} on the week): more net long than {f['lev_pct3y']}% of the last 3 years.",
                  f"funds {f['lev_net']:+,}", f"{f['lev_net']:+,}", str(f["lev_net"])),
              obs("cot-am-net", f"Asset managers are net {'long' if f['am_net'] >= 0 else 'short'} {abs(f['am_net']):,} contracts, "
                                f"{f['am_chg']:+,} on the week.", f"managers {f['am_net']:+,}", f"{f['am_net']:+,}", str(f["am_net"]))]
    return {"id": "cot", "kind": "trading", "short": "COT", "spider": "tracker", "title": "COMMODITY FUTURES TRADING COMMISSION",
            "sub": f"Commitments of Traders \u00b7 Nasdaq-100 E-mini \u00b7 as of {short_date(f['d'])}", "date": f["d"],
            "src": "cftc.gov", "fetched": today, "asof": f["d"], "blocks": _keep(blocks)}


# ================================================================ mole: insider open-market buys (SEC full-text search, Form 4)
EFTS = "https://efts.sec.gov/LATEST/search-index?"
BUY_PHRASES = ['"open market purchase"', '"open market purchases"', '"purchased in the open market"', '"open-market purchase"']
# the Nasdaq-100 (about, hand-kept; the index sites block automated reads): tickers only
NDX = set("""AAPL ABNB ADBE ADI ADP ADSK AEP AMAT AMD AMGN AMZN ANSS APP ARM ASML AVGO AXON AZN BIIB BKNG BKR CCEP CDNS CDW CEG CHTR CMCSA
COST CPRT CRWD CSCO CSGP CSX CTAS CTSH DASH DDOG DXCM EA EXC FANG FAST FTNT GEHC GFS GILD GOOG GOOGL HON IDXX INTC INTU ISRG KDP KHC
KLAC LIN LRCX LULU MAR MCHP MDLZ MELI META MNST MRVL MSFT MSTR MU NFLX NVDA NXPI ODFL ON ORLY PANW PAYX PCAR PDD PEP PLTR PYPL QCOM
REGN ROP ROST SBUX SHOP SNPS TEAM TMUS TRI TSLA TTD TTWO TXN VRSK VRTX WBD WDAY XEL ZS""".split())
_TICK = re.compile(r"\(([A-Z][A-Z.\-]{0,6})\)\s+\(CIK")
_CIK = re.compile(r"\(CIK\s+0*(\d+)\)")
_NAME = re.compile(r"^(.*?)\s+(?:\([A-Z][A-Z.\-]{0,6}\)\s+)?\(CIK")


def ndx_ciks() -> dict:
    """{cik: ticker} of the Nasdaq-100 (tools/hubs/fixtures/ndx_ciks.json, looked up once in EDGAR's company search)"""
    j = fixture("ndx_ciks.json") or {}
    return {int(c): t for t, c in (j.get("ciks") or {}).items()}


def efts_url(phrase: str, start: str, end: str, frm: int = 0) -> str:
    return EFTS + urllib.parse.urlencode({"q": phrase, "forms": "4", "dateRange": "custom", "startdt": start, "enddt": end, "from": frm})


def parse_efts(js: dict, ciks: dict | None = None) -> list:
    """one EDGAR full-text answer -> [{"adsh","d","issuer","owners":[...]}]: the issuer is the Nasdaq-100 company by CIK, else the
    name carrying a ticker, else the last name (Form 4 lists the owners first)."""
    ciks = ndx_ciks() if ciks is None else ciks
    out = []
    for h in ((js.get("hits") or {}).get("hits") or []):
        s = h.get("_source") or {}
        names = [str(n) for n in (s.get("display_names") or [])]
        if not names or not s.get("adsh"):
            continue
        idx = next((i for i, n in enumerate(names) if (m := _CIK.search(n)) and int(m.group(1)) in ciks), None)
        if idx is not None:
            issuer = ciks[int(_CIK.search(names[idx]).group(1))]
        else:
            idx = next((i for i, n in enumerate(names) if _TICK.search(n)), len(names) - 1)
            m = _TICK.search(names[idx])
            issuer = m.group(1) if m else "CIK" + ((_CIK.search(names[idx]) or [None, "0"])[1])
        owners = []
        for i, n in enumerate(names):
            if i != idx:                                 # kept as a short hash: the count matters, never the person's name
                nm = _NAME.match(n)
                who = (nm.group(1) if nm else n).strip().upper()
                if who:
                    owners.append(hashlib.sha1(who.encode("utf-8")).hexdigest()[:10])
        out.append({"adsh": s["adsh"], "d": str(s.get("file_date", ""))[:10], "issuer": issuer, "owners": [o for o in owners if o]})
    return out


def refresh_mole(fetcher, today: str, cache_dir: str = "", force: bool = False, months: int = 2) -> tuple:
    """the last `months` months of Form 4 buy-phrase filings (all issuers; NDX picked later), merged into the cache by accession."""
    def get(c):
        rows = {r["adsh"]: r for r in (c.get("rows") or []) if isinstance(r, dict) and r.get("adsh")}
        end = _d(today)
        start = end - dt.timedelta(days=31 * months)
        ciks = ndx_ciks()
        for p in BUY_PHRASES:
            frm = 0
            while frm < 1000:                                   # 100 hits a page
                js = json.loads(fetcher(efts_url(p, start.isoformat(), end.isoformat(), frm)).decode("utf-8"))
                page = parse_efts(js, ciks)
                for r in page:
                    rows[r["adsh"]] = r
                total = int((((js.get("hits") or {}).get("total") or {}).get("value")) or 0)
                frm += 100
                if frm >= total or not (js.get("hits") or {}).get("hits"):
                    break
        keep = (end - dt.timedelta(days=800)).isoformat()
        return sorted((r for r in rows.values() if r["d"] >= keep), key=lambda r: (r["d"], r["adsh"]))
    return _refresh("insider_buys", today, get, cache_dir, force)


def insider_clusters(rows: list, asof: str, days: int = 30, ndx_only: bool = True) -> list:
    ndx = set(ndx_ciks().values()) | NDX
    """2+ different insiders filing open-market buys of one issuer in the `days` before asof (inclusive) -> clusters, biggest first."""
    lo = (_d(asof) - dt.timedelta(days=days)).isoformat()
    by: dict = {}
    for r in rows:
        if not (lo < r["d"] <= asof) or (ndx_only and r["issuer"] not in ndx):
            continue
        g = by.setdefault(r["issuer"], {"issuer": r["issuer"], "owners": set(), "filings": 0, "last": ""})
        g["owners"].update(r["owners"])
        g["filings"] += 1
        g["last"] = max(g["last"], r["d"])
    out = [dict(g, owners=sorted(g["owners"]), n=len(g["owners"])) for g in by.values() if len(g["owners"]) >= 2]
    return sorted(out, key=lambda g: (-g["n"], -g["filings"], g["issuer"]))


def mole_doc(rows: list, today: str) -> dict:
    cl = insider_clusters(rows, today)
    allb = insider_clusters(rows, today, ndx_only=False)
    tab = [[g["issuer"], str(g["n"]), str(g["filings"]), short_date(g["last"])] for g in cl[:8]]
    blocks = [{"t": "h", "x": "Insider open-market buying, Nasdaq-100 companies, last 30 days"},
              {"t": "u", "x": "(SEC Form 4 filings whose text says the shares were bought on the open market; cluster = 2 or more insiders)"}]
    if tab:
        blocks.append({"t": "tab", "c": ["Company", "Insiders", "Filings", "Latest"], "r": tab})
        g = cl[0]
        blocks.append(obs(f"insider-{g['issuer'].lower()}-{g['last'][:7]}",
                          f"{g['n']} different insiders of {g['issuer']} reported open-market buys in the last 30 days ({g['filings']} filings).",
                          f"{g['issuer']} {g['n']} insiders", g["issuer"], f"{g['n']}:{g['last']}"))
    else:
        blocks.append({"t": "p", "x": "No Nasdaq-100 company had two or more insiders buying on the open market in the last 30 days."})
    blocks.append({"t": "p", "x": f"Across every listed company, {len(allb)} had an insider-buying cluster in the window. Grants, option "
                                  "exercises and planned sales are left out: only filings that say open-market purchase count."})
    blocks.append(obs("insider-breadth", f"{len(cl)} Nasdaq-100 companies and {len(allb)} companies overall had 2+ insiders buying on the "
                                         "open market in the last 30 days.", f"{len(cl)} clusters", str(len(cl)), f"{len(cl)}/{len(allb)}"))
    return {"id": "insiders", "kind": "business", "short": "FORM 4", "spider": "mole", "title": "U.S. SECURITIES AND EXCHANGE COMMISSION",
            "sub": f"Form 4 insider purchases \u00b7 full-text search \u00b7 through {short_date(today)}", "date": today,
            "src": "efts.sec.gov", "fetched": today, "asof": max((r["d"] for r in rows), default=today), "blocks": _keep(blocks)}


# ================================================================ spinner: risk-on / risk-off gauge
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
FRED_IDS = ["BAMLH0A0HYM2", "T10Y2Y", "NFCI"]


def parse_fred(text: str) -> dict:
    """fredgraph.csv (one or more ids) -> {id: {date: value}}"""
    rd = csv.DictReader(io.StringIO(text))
    cols = [c for c in (rd.fieldnames or []) if c.upper() not in ("DATE", "OBSERVATION_DATE")]
    if not cols:
        raise ValueError("FRED: no series in the answer")
    dcol = (rd.fieldnames or ["DATE"])[0]
    out = {c: {} for c in cols}
    for r in rd:
        for c in cols:
            try:
                out[c][r[dcol][:10]] = float(r[c])
            except (KeyError, TypeError, ValueError):
                continue
    if not any(out.values()):
        raise ValueError("FRED: empty series")
    return out


def refresh_fred(fetcher, today: str, cache_dir: str = "", force: bool = False) -> tuple:
    return _refresh("fred", today, lambda c: parse_fred(fetcher(FRED + ",".join(FRED_IDS)).decode("utf-8", "replace")), cache_dir, force)


def read_vix_term(vix_path: str = "", vol_path: str = "") -> list:
    """[{"d","vix","vix3m"}] from data/VIX_1d.csv + data/CBOE_vol_1d.csv (CBOE's free daily files), days with both."""
    vix_path = vix_path or os.path.join(DATA, "VIX_1d.csv")
    vol_path = vol_path or os.path.join(DATA, "CBOE_vol_1d.csv")
    vix, v3 = {}, {}
    for path, key, out in ((vix_path, "close", vix), (vol_path, "vix3m", v3)):
        if not os.path.exists(path):
            continue
        with open(path, newline="", encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                try:
                    out[str(r.get("date") or r.get("time"))[:10]] = float(r[key])
                except (KeyError, TypeError, ValueError):
                    continue
    return [{"d": d, "vix": vix[d], "vix3m": v3[d]} for d in sorted(set(vix) & set(v3)) if v3[d] > 0]


def gauge(term: list, fred: dict | None = None, ust: list | None = None) -> dict:
    """the gauge today: 0 = full risk-off, 100 = full risk-on, from what is readable (FRED parts when they answered)."""
    if not term:
        raise ValueError("no VIX term data")
    parts = {}
    last = term[-1]
    ratio = last["vix"] / last["vix3m"]
    parts["vix_term"] = round(max(0.0, min(100.0, (1.05 - ratio) / 0.25 * 100)))         # 0.80 -> 100 (calm), 1.05 -> 0 (stress)
    fred = fred or {}
    hy = fred.get("BAMLH0A0HYM2") or {}
    if len(hy) > 25:
        ks = sorted(hy)
        chg = hy[ks[-1]] - hy[ks[-21]]
        parts["credit"] = round(max(0.0, min(100.0, 50 - chg * 100)))                     # +0.5 pt in a month -> 0
    nf = fred.get("NFCI") or {}
    if nf:
        v = nf[max(nf)]
        parts["conditions"] = round(max(0.0, min(100.0, 50 - v * 100)))
    curve = None
    t = fred.get("T10Y2Y") or {}
    if t:
        curve = t[max(t)]
    elif ust:
        curve = ust[-1]["y10"] - ust[-1]["y2"]
    score = round(sum(parts.values()) / len(parts))
    label = "risk-on" if score >= 60 else "risk-off" if score <= 40 else "mixed"
    return {"d": last["d"], "score": score, "label": label, "parts": parts, "vix": last["vix"], "vix3m": last["vix3m"],
            "ratio": round(ratio, 3), "curve": round(curve, 2) if curve is not None else None, "fred": bool(fred)}


def spinner_doc(g: dict, today: str) -> dict:
    names = {"vix_term": "VIX against 3-month VIX", "credit": "high-yield credit spread, month change", "conditions": "financial conditions index"}
    tab = [[names[k], str(v)] for k, v in g["parts"].items()]
    blocks = [{"t": "h", "x": "Risk gauge: risk-on or risk-off"},
              {"t": "u", "x": "(0 = full risk-off, 100 = full risk-on; each part scored 0-100, the gauge is their average)"},
              {"t": "tab", "c": ["Part", "Score"], "r": tab},
              {"t": "p", "x": f"VIX closed at {g['vix']:.2f} against {g['vix3m']:.2f} for 3-month VIX (ratio {g['ratio']:.2f}"
                              f"{': fear now above fear later, a stress sign' if g['ratio'] > 1 else ''})."
                              + (f" The 10-year minus 2-year Treasury spread is {g['curve']:+.2f} points." if g["curve"] is not None else "")
                              + ("" if g["fred"] else " The St. Louis Fed's free files did not answer, so credit and conditions are left out.")},
              obs("gauge-score", f"The risk gauge reads {g['score']} of 100: {g['label']} (VIX term ratio {g['ratio']:.2f}).",
                  f"gauge {g['score']}", str(g["score"]), f"{g['score']}")]
    return {"id": "gauge", "kind": "trading", "short": "RISK GAUGE", "spider": "spinner", "title": "RISK-ON / RISK-OFF GAUGE",
            "sub": f"VIX term structure{', credit and conditions (FRED)' if g['fred'] else ''} \u00b7 as of {short_date(g['d'])}",
            "date": g["d"], "src": "cboe.com" + (", fred.stlouisfed.org" if g["fred"] else ""), "fetched": today, "asof": g["d"],
            "blocks": _keep(blocks)}


# ================================================================ watcher: CBOE daily put/call ratios
CBOE_DAY = "https://cdn.cboe.com/data/us/options/market_statistics/daily/{d}_daily_options"
PC_KEYS = {"TOTAL PUT/CALL RATIO": "total", "INDEX PUT/CALL RATIO": "index", "EQUITY PUT/CALL RATIO": "equity",
           "EXCHANGE TRADED PRODUCTS PUT/CALL RATIO": "etp", "SPX + SPXW PUT/CALL RATIO": "spx"}


def parse_cboe_day(js: dict) -> dict:
    out = {}
    for r in js.get("ratios") or []:
        k = PC_KEYS.get(str(r.get("name", "")).strip().upper())
        if not k:
            continue
        try:
            out[k] = float(r["value"])
        except (KeyError, TypeError, ValueError):
            continue
    if "equity" not in out and "total" not in out:
        raise ValueError("CBOE: no put/call ratio in the day file")
    return out


def refresh_watcher(fetcher, today: str, days: list, cache_dir: str = "", max_new: int = 25) -> tuple:
    """fetch the day files of `days` (trading days, ISO) not cached yet, newest first, at most max_new; a missing day stays None."""
    c = load_cache("putcall", cache_dir)
    rows = dict(c.get("rows") or {})
    want = [d for d in sorted(days, reverse=True) if d not in rows and d <= today][:max_new]
    got, err = 0, ""
    for d in want:
        try:
            rows[d] = parse_cboe_day(json.loads(fetcher(CBOE_DAY.format(d=d)).decode("utf-8")))
            got += 1
        except Exception as e:  # noqa: BLE001
            msg = str(e)
            if "404" in msg:                            # a holiday: no file, never asked again
                rows[d] = None
            err = err or f"{e.__class__.__name__}: {msg}"[:120]
    c = {"fetched": today, "rows": rows}
    if got or not err:
        _save(cache_path("putcall", cache_dir), c)
    status = "ok" if not err else (f"ok ({got} new, some days missing)" if got else f"kept old ({err})")
    return c, status


def pc_series(rows: dict, key: str = "equity") -> list:
    return [(d, v[key]) for d, v in sorted(rows.items()) if isinstance(v, dict) and v.get(key) is not None]


def watcher_doc(rows: dict, today: str) -> dict:
    s = pc_series(rows)
    if len(s) < 6:
        raise ValueError("fewer than 6 put/call days")
    d, v = s[-1]
    avg5 = statistics.mean(x for _, x in s[-5:])
    win = [x for _, x in s[-120:]]
    pct = round(100 * sum(1 for x in win if x <= avg5) / len(win))
    tot = pc_series(rows, "total")
    tab = [[short_date(dd), f"{rows[dd].get('equity', 0):.2f}", f"{rows[dd].get('total', 0):.2f}", f"{rows[dd].get('index', 0):.2f}"]
           for dd, _ in s[-5:][::-1]]
    blocks = [{"t": "h", "x": "Put/call ratios, CBOE daily market statistics"},
              {"t": "u", "x": "(puts traded per call; above 1 = more puts; the equity ratio is the crowd's fear gauge)"},
              {"t": "tab", "c": ["Day", "Equity", "Total", "Index"], "r": tab},
              {"t": "p", "x": f"The equity put/call ratio closed at {v:.2f} on {short_date(d)}; its 5-day average {avg5:.2f} is higher than "
                              f"{pct}% of the last {len(win)} trading days."},
              obs("pc-equity", f"Equity put/call 5-day average {avg5:.2f}: higher than {pct}% of the last {len(win)} days "
                               f"({'fear high' if pct >= 80 else 'calm' if pct <= 20 else 'normal'}).", f"P/C {avg5:.2f}", f"{avg5:.2f}", f"{avg5:.2f}")]
    return {"id": "putcall", "kind": "trading", "short": "PUT/CALL", "spider": "watcher", "title": "CBOE GLOBAL MARKETS",
            "sub": f"Daily options market statistics \u00b7 {short_date(d)} \u00b7 {len(s)} days kept", "date": d, "src": "cboe.com",
            "fetched": today, "asof": d, "blocks": _keep(blocks), "n_total": len(tot)}


# ================================================================ histories for older spiders: Treasury curve (weaver), auctions (courier)
UST_BASE = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
            "{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")


def parse_ust_csv(text: str) -> dict:
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        try:
            m, d, y = r["Date"].split("/")
            out[f"{y}-{int(m):02d}-{int(d):02d}"] = {"y2": float(r["2 Yr"]), "y10": float(r["10 Yr"])}
        except (KeyError, ValueError):
            continue
    return out


def refresh_ust(fetcher, today: str, cache_dir: str = "", force: bool = False, first_year: int = 2021) -> tuple:
    def get(c):
        rows = {r["d"]: {"y2": r["y2"], "y10": r["y10"]} for r in (c.get("rows") or []) if isinstance(r, dict)}
        have = {d[:4] for d in rows}
        y = _d(today).year
        for yy in range(first_year, y + 1):
            if str(yy) in have and yy < y:          # a finished year is fetched once; the current year every day
                continue
            rows.update(parse_ust_csv(fetcher(UST_BASE.format(y=yy)).decode("utf-8", "replace")))
        if not rows:
            raise ValueError("no Treasury rows")
        return [dict(d=k, **rows[k]) for k in sorted(rows)]
    return _refresh("ust", today, get, cache_dir, force)


AUC_URL = ("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?"
           "filter=original_security_term:in:(10-Year,30-Year),inflation_index_security:eq:No,auction_date:gte:{since}"
           "&sort=-auction_date&page%5Bsize%5D=300&fields=auction_date,original_security_term,high_yield,bid_to_cover_ratio")


def parse_auction_hist(js: dict) -> list:
    out = []
    for r in js.get("data") or []:
        try:
            out.append({"d": r["auction_date"], "term": r["original_security_term"], "hy": float(r["high_yield"]),
                        "btc": float(r["bid_to_cover_ratio"])})
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(out, key=lambda x: (x["d"], x["term"]))


def refresh_auctions(fetcher, today: str, cache_dir: str = "", force: bool = False) -> tuple:
    return _refresh("auctions", today, lambda c: parse_auction_hist(json.loads(fetcher(AUC_URL.format(since="2019-01-01")).decode("utf-8"))),
                    cache_dir, force)


# ================================================================ one call for the crawler: refresh all, build the new docs
def refresh_all(fetcher, today: str, trading_days: list, cache_dir: str = "", backfill: bool = False, offline: bool = False,
                only: set | None = None, sample: bool = False) -> tuple:
    """-> (docs {id: doc}, sources {spider: status}). Offline: caches only (the bundled fixtures only when sample=True: selftest)."""
    docs, src = {}, {}
    want = (lambda k: only is None or k in only)

    def cached(name, fx):
        c = load_cache(name, cache_dir)
        if c.get("rows") or not sample:
            return c, "kept old (offline)"
        return {"rows": fixture(fx) or []}, "kept old (offline, sample)"
    if offline and not sample:                   # offline: only the spiders with a cache rebuild their doc; the rest keep the old one
        only = {k for k, n in (("tracker", "cot_nq"), ("mole", "insider_buys"), ("watcher", "putcall"), ("spinner", "fred"))
                if want(k) and load_cache(n, cache_dir).get("rows")}
        want = (lambda k: k in only)
    if want("tracker"):
        c, st = cached("cot_nq", "cot_nq.sample.json") if offline else refresh_tracker(fetcher, today, cache_dir)
        src["tracker"] = st
        try:
            docs["cot"] = tracker_doc(c.get("rows") or [], today)
        except Exception as e:  # noqa: BLE001
            src["tracker"] = f"kept old ({e})"[:160]
    if want("mole"):
        c, st = cached("insider_buys", "insider_buys.sample.json") if offline else refresh_mole(fetcher, today, cache_dir,
                                                                                               months=24 if backfill else 2)
        src["mole"] = st
        try:
            docs["insiders"] = mole_doc(c.get("rows") or [], today)
        except Exception as e:  # noqa: BLE001
            src["mole"] = f"kept old ({e})"[:160]
    if want("spinner"):
        fred, st = ({}, "kept old (offline)") if offline else refresh_fred(fetcher, today, cache_dir)
        fr = (fred or {}).get("rows") if isinstance(fred, dict) else None
        src["spinner"] = "ok" if st.startswith("ok") else "ok (FRED refused, VIX term only)"
        src["fred"] = st
        try:
            ust = load_cache("ust", cache_dir).get("rows") or []
            docs["gauge"] = spinner_doc(gauge(read_vix_term(), fr if isinstance(fr, dict) else None, ust), today)
        except Exception as e:  # noqa: BLE001
            src["spinner"] = f"kept old ({e})"[:160]
    if want("watcher"):
        if offline:
            c, st = cached("putcall", "putcall.sample.json")
        else:
            c, st = refresh_watcher(fetcher, today, trading_days[-320:] if backfill else trading_days[-15:], cache_dir,
                                    max_new=320 if backfill else 25)
        src["watcher"] = st
        try:
            docs["putcall"] = watcher_doc(c.get("rows") or {}, today)
        except Exception as e:  # noqa: BLE001
            src["watcher"] = f"kept old ({e})"[:160]
    if not offline:
        if want("weaver"):
            src["weaver-history"] = refresh_ust(fetcher, today, cache_dir)[1]
        if want("courier"):
            src["courier-history"] = refresh_auctions(fetcher, today, cache_dir)[1]
    return docs, src


# ================================================================ selftest (offline)
def selftest() -> int:
    res = []

    def check(name, ok, detail=""):
        res.append(bool(ok))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:300]}"))
    cot = parse_cot('"report_date_as_yyyy_mm_dd","open_interest_all","lev_money_positions_long","lev_money_positions_short",'
                    '"asset_mgr_positions_long","asset_mgr_positions_short"\n'
                    '"2026-12-08T00:00:00.000","293296","49340","50170","114430","32786"\n'
                    '"2026-12-16T00:00:00.000","327560","57598","51032","107690","35892"\n')
    f = cot_facts(cot)
    check("tracker: COT csv -> net + week change", f["lev_net"] == 6566 and f["lev_chg"] == 6566 + 830 and f["am_net"] == 71798, f)
    check("tracker: release is the Friday after the Tuesday report", cot_release("2026-12-08") == "2026-12-11", cot_release("2026-12-08"))
    js = {"hits": {"hits": [{"_source": {"adsh": "1", "file_date": "2026-12-10", "display_names": ["Doe Jane  (CIK 1)", "NVIDIA CORP  (NVDA)  (CIK 2)"]}},
                            {"_source": {"adsh": "2", "file_date": "2026-12-12", "display_names": ["Roe Rick  (CIK 3)", "NVIDIA CORP  (NVDA)  (CIK 2)"]}},
                            {"_source": {"adsh": "3", "file_date": "2026-12-12", "display_names": ["Poe Al  (CIK 4)", "TINY INC  (TNY)  (CIK 5)"]}}]}}
    rows = parse_efts(js)
    cl = insider_clusters(rows, "2026-12-20")
    check("mole: full-text hits -> a 2-insider NVDA cluster, non-NDX left out", len(cl) == 1 and cl[0]["issuer"] == "NVDA" and cl[0]["n"] == 2, cl)
    fr = parse_fred("DATE,BAMLH0A0HYM2,T10Y2Y\n2026-12-17,3.1,0.5\n2026-12-18,3.2,.\n")
    check("spinner: FRED csv parsed, '.' skipped", fr["BAMLH0A0HYM2"]["2026-12-18"] == 3.2 and "2026-12-18" not in fr["T10Y2Y"], fr)
    g = gauge([{"d": "2026-12-18", "vix": 14.0, "vix3m": 17.5}])
    check("spinner: calm term structure -> risk-on", g["label"] == "risk-on" and g["parts"]["vix_term"] == 100, g)
    g2 = gauge([{"d": "2026-12-18", "vix": 30.0, "vix3m": 27.0}])
    check("spinner: backwardation -> risk-off", g2["label"] == "risk-off", g2)
    pc = parse_cboe_day({"ratios": [{"name": "TOTAL PUT/CALL RATIO", "value": "0.74"}, {"name": "EQUITY PUT/CALL RATIO", "value": "0.52"}]})
    check("watcher: CBOE day json -> equity + total", pc == {"total": 0.74, "equity": 0.52}, pc)
    for name, fx in (("tracker", "cot_nq.sample.json"), ("mole", "insider_buys.sample.json"), ("watcher", "putcall.sample.json")):
        check(f"{name}: bundled fixture present", bool(fixture(fx)), fx)
    docs, src = refresh_all(None, "2026-12-21", [], cache_dir=os.path.join(FIX, "_none"), offline=True, sample=True)
    check("offline refresh_all builds the 4 docs from fixtures (no network)", {"cot", "insiders", "putcall"} <= set(docs), (list(docs), src))
    bad = [b.get("x") for d in docs.values() for b in d["blocks"] if b.get("t") == "o" and re.search(r"\$\s?\d|account|profit", b.get("x", ""), re.I)]
    check("no $ amount / account word in an observation", not bad, bad)
    print(f"spiders_more selftest: {sum(res)}/{len(res)} passed")
    return 0 if all(res) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="the new Scout spiders: tracker (CFTC), mole (Form 4 buys), spinner (risk gauge), watcher (put/call)")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--backfill", action="store_true", help="first run: 320 put/call days, 24 months of Form 4 buys")
    a = ap.parse_args(argv)
    if a.selftest or not a.refresh:
        return selftest()
    from tools.hubs.crawler_build import read_nq
    days = [b["d"] for b in read_nq()]
    today = dt.date.today().isoformat()
    docs, src = refresh_all(polite(), today, days, backfill=a.backfill)
    print(f"spiders_more: docs {sorted(docs)}; sources {src}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
