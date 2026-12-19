"""Data hub 09, Earnings radar (day-1219-newhubs, owner 12-19: "Lock in with all of the data ports ... get more data hubs").

The 8 NQ heavyweights (NVDA MSFT AAPL AMZN AVGO META GOOGL TSLA): their real earnings release times from SEC EDGAR (the submissions
API, data.sec.gov/submissions/CIK##########.json: 8-K filings whose items include 2.02 "Results of Operations", accepted after the
16:00 ET cash close, one per quarter) over the last ~3 years, and NQ futures' move after each one from the NQ 1-hour bars in data/
(data/NQ_1h.csv: the PC / TradingView futures exports, never Yahoo / CFD; back-adjusted, % taken on the unadjusted price via
data/NQ_rolls.json):

  pre     NQ at 16:00 ET on the release day (the close of the 15:00 bar)
  ah      the first hour after the release (16:00 -> 17:00 ET)
  gap     by 09:00 ET the next morning (the open of the 09:00 bar)
  move    to 16:00 ET the next trading day, points and %
  range   high - low from 16:00 ET to the next day's 16:00 ET

Per company: prints, average |move| in points and %, up count, biggest. "next" = the same quarter's print a year earlier + 52 weeks (companies keep their
weekday and season): EXPECTED, never confirmed (labelled so on the page). A baseline: the average |16:00 -> next 16:00| NQ move on
nights with no print, so the page can say how much bigger print nights are.

    python -X utf8 tools/hubs/earnings_build.py                # fetch (8-16 small requests) + rebuild -> nq/hubs/earnings.json
    python -X utf8 tools/hubs/earnings_build.py --offline      # no network: recompute the NQ moves for the release times on file

Free public source only, generic User-Agent, a few requests with a pause between them; a company whose fetch fails keeps its last good
release list. Never reads an account file; nothing here imports the bot. No $ figure in the output (NQ points and % only). Run nightly by
tools/hubs/nightly.py (step "datahubs") and the runner's nightly-learning job; checked by tests/test_earnings_build.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import statistics
import sys
import time
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "earnings.json")
DATA = os.path.join(ROOT, "data")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
ET = ZoneInfo("America/New_York")
UTC = dt.timezone.utc
# the CIKs crawler_build.py uses (SEC company ids)
COS = [("NVDA", 1045810), ("MSFT", 789019), ("AAPL", 320193), ("AMZN", 1018724),
       ("AVGO", 1730168), ("META", 1326801), ("GOOGL", 1652044), ("TSLA", 1318605)]
NAMES = {"NVDA": "NVIDIA", "MSFT": "Microsoft", "AAPL": "Apple", "AMZN": "Amazon", "AVGO": "Broadcom", "META": "Meta",
         "GOOGL": "Alphabet", "TSLA": "Tesla"}
YEARS = 3
MIN_GAP_DAYS = 45            # two 2.02 filings closer than this: the later one is the quarter's print (TSLA files deliveries as 2.02 too)


def fetch(url: str, timeout: int = 45) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


# ---------------------------------------------------------------- SEC: the release times
def _rows(block: dict) -> list:
    out = []
    forms = block.get("form") or []
    for i, f in enumerate(forms):
        try:
            items = (block.get("items") or [""] * len(forms))[i] or ""
            acc = (block.get("acceptanceDateTime") or [""] * len(forms))[i] or ""
            fd = (block.get("filingDate") or [""] * len(forms))[i] or ""
        except IndexError:
            continue
        if f == "8-K" and "2.02" in items.split(","):
            out.append((fd, acc))
    return out


def releases(sub_docs: list, today: dt.date, years: int = YEARS) -> list:
    """8-K item 2.02 filings accepted after the 16:00 ET close -> one ET datetime per quarter (ISO strings, oldest first)."""
    cut = today - dt.timedelta(days=int(365.25 * years) + 20)
    seen = {}
    for doc in sub_docs:
        block = doc.get("filings", {}).get("recent", doc) if isinstance(doc, dict) else {}
        for fd, acc in _rows(block):
            try:
                t = dt.datetime.fromisoformat(acc.replace("Z", "+00:00")).astimezone(ET)
            except ValueError:
                continue
            if t.date() < cut or t.date() > today:
                continue
            if t.hour < 16 or t.hour >= 20 or t.weekday() >= 5:          # after the close only: the scheduled print, not a pre-market note
                continue
            seen[t.date()] = t
    days = sorted(seen)
    keep = []
    for d in days:                                                        # one print a quarter: the later of two close ones
        if keep and (d - keep[-1]).days < MIN_GAP_DAYS:
            keep[-1] = d
        else:
            keep.append(d)
    return [seen[d].isoformat(timespec="minutes") for d in keep]


def next_expected(days: list, today: dt.date):
    """The same quarter's print a year (52 weeks) earlier + 52 weeks: the first such date after the last print (+45 days) and today.
    Companies keep their weekday and season, so this beats "last + 91 days". -> (iso, basis date) or (None, None). EXPECTED only."""
    ds = sorted(dt.date.fromisoformat(x[:10]) for x in days)
    if len(ds) < 4:
        return None, None
    floor = max(ds[-1] + dt.timedelta(days=MIN_GAP_DAYS), today)
    cands = []
    for p in ds:
        for k in (1, 2, 3):
            c = p + dt.timedelta(days=364 * k)
            if c >= floor:
                cands.append((c, p))
                break
    if not cands:
        return None, None
    first = min(c for c, _ in cands)
    best = max((x for x in cands if (x[0] - first).days <= 14), key=lambda x: x[1])     # that quarter's most recent print
    return (best[0].isoformat(), best[1].isoformat()) if best else (None, None)


# ---------------------------------------------------------------- NQ 1-hour bars
def read_1h(path: str = "", rolls_path: str = "") -> dict:
    """-> {"t": [epoch...], "o","h","l","c": [...], "adj": [sum of later roll gaps]} sorted by time (bar START times, UTC)."""
    path = path or os.path.join(DATA, "NQ_1h.csv")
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
            if h < l or c <= 0:
                continue
            by[t] = (o, h, l, c)
    ts = sorted(by)
    return {"t": ts, "o": [by[t][0] for t in ts], "h": [by[t][1] for t in ts], "l": [by[t][2] for t in ts],
            "c": [by[t][3] for t in ts], "adj": [sum(g for st, g in gaps if t < st) for t in ts]}


def index_et(bars: dict) -> dict:
    """(ET date, ET hour) -> bar index"""
    out = {}
    for i, t in enumerate(bars["t"]):
        e = dt.datetime.fromtimestamp(t, UTC).astimezone(ET)
        out[(e.date(), e.hour)] = i
    return out


def _next_close(ix: dict, d: dt.date, limit: int = 6):
    for k in range(1, limit + 1):
        n = d + dt.timedelta(days=k)
        if (n, 15) in ix:
            return n, ix[(n, 15)]
    return None, None


def reaction(bars: dict, ix: dict, d: dt.date):
    """NQ from 16:00 ET on day d to 16:00 ET the next trading day. None when a bar is missing."""
    i0 = ix.get((d, 15))
    if i0 is None:
        return None
    nd, i1 = _next_close(ix, d)
    if i1 is None or i1 <= i0:
        return None
    pre = bars["c"][i0]
    unadj = pre - bars["adj"][i0]
    if unadj <= 0:
        return None
    i_ah = ix.get((d, 16))
    i_gap = ix.get((nd, 9))
    hi = max(bars["h"][i0 + 1:i1 + 1]); lo = min(bars["l"][i0 + 1:i1 + 1])
    post = bars["c"][i1]
    mv = post - pre
    return {"d": d.isoformat(), "nd": nd.isoformat(), "pre": round(unadj, 2),
            "ah": round(bars["c"][i_ah] - pre, 2) if i_ah is not None and i_ah < i1 else None,
            "gap": round(bars["o"][i_gap] - pre, 2) if i_gap is not None and i_gap <= i1 else None,
            "mv": round(mv, 2), "pct": round(mv / unadj * 100, 3), "rng": round(max(hi, pre) - min(lo, pre), 2)}


def baseline(bars: dict, ix: dict, skip: set, since: dt.date) -> dict:
    """the average |16:00 -> next 16:00| NQ move on every other night since `since`"""
    pts, pcts = [], []
    for (d, h) in sorted(ix):
        if h != 15 or d < since or d in skip:
            continue
        r = reaction(bars, ix, d)
        if r:
            pts.append(abs(r["mv"])); pcts.append(abs(r["pct"]))
    if not pts:
        return {"n": 0, "abs_pts": None, "abs_pct": None}
    return {"n": len(pts), "abs_pts": round(statistics.fmean(pts), 1), "abs_pct": round(statistics.fmean(pcts), 3)}


# ---------------------------------------------------------------- build
def company(tick: str, rel: list, bars: dict, ix: dict, today: dt.date) -> dict:
    hist = []
    for iso in rel:
        t = dt.datetime.fromisoformat(iso)
        r = reaction(bars, ix, t.date())
        if r:
            r["at"] = t.strftime("%H:%M")
            hist.append(r)
    nxt, basis = next_expected(rel, today)
    out = {"tick": tick, "name": NAMES[tick], "prints": len(hist), "releases": rel, "hist": hist, "next": nxt, "next_basis": basis,
           "next_label": "expected"}
    if hist:
        out["abs_pts"] = round(statistics.fmean(abs(h["mv"]) for h in hist), 1)
        out["abs_pct"] = round(statistics.fmean(abs(h["pct"]) for h in hist), 3)
        out["avg_pct"] = round(statistics.fmean(h["pct"] for h in hist), 3)
        out["avg_rng"] = round(statistics.fmean(h["rng"] for h in hist), 1)
        out["up"] = sum(1 for h in hist if h["mv"] > 0)
        big = max(hist, key=lambda h: abs(h["mv"]))
        out["big"] = {"d": big["d"], "mv": big["mv"], "pct": big["pct"]}
    return out


def build(old: dict | None, offline: bool = False, now: dt.datetime | None = None, fetcher=fetch, bars: dict | None = None) -> dict:
    now = now or dt.datetime.now(ET)
    today = now.date()
    old = old or {}
    old_rel = {c.get("tick"): c.get("releases") or [] for c in old.get("cos", []) if isinstance(c, dict)}
    bars = bars if bars is not None else read_1h()
    ix = index_et(bars)
    sources, rel = {}, {}
    for tick, cik in COS:
        if offline:
            rel[tick] = old_rel.get(tick, []); sources[tick] = "offline (kept)"
            continue
        try:
            doc = json.loads(fetcher(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").decode("utf-8"))
            docs = [doc]
            recent = doc.get("filings", {}).get("recent", {})
            first = min(recent.get("filingDate") or [today.isoformat()])
            cut = (today - dt.timedelta(days=int(365.25 * YEARS) + 20)).isoformat()
            if first > cut:                                                # the recent block stops short of 3 years: one older page
                for f in doc.get("filings", {}).get("files", [])[:1]:
                    time.sleep(0.25)
                    docs.append(json.loads(fetcher("https://data.sec.gov/submissions/" + f["name"]).decode("utf-8")))
            got = releases(docs, today)
            if len(got) < 4:
                raise ValueError(f"only {len(got)} releases")
            rel[tick] = got; sources[tick] = "ok"
        except Exception as e:  # noqa: BLE001 - one company failing never stops the rest
            rel[tick] = old_rel.get(tick, []); sources[tick] = f"kept old ({e})"[:160]
        time.sleep(0.25)
    cos = [company(t, rel[t], bars, ix, today) for t, _ in COS if rel.get(t)]
    skip = set()
    for c in cos:
        for h in c["hist"]:
            skip.add(dt.date.fromisoformat(h["d"]))
    since = today - dt.timedelta(days=int(365.25 * YEARS))
    base = baseline(bars, ix, skip, since)
    allh = [h for c in cos for h in c["hist"]]
    up = [c for c in cos if c.get("next")]
    nxt = min(up, key=lambda c: c["next"]) if up else None
    last = max(allh, key=lambda h: h["d"]) if allh else None
    summary = {"prints": len(allh), "abs_pct": round(statistics.fmean(abs(h["pct"]) for h in allh), 3) if allh else None,
               "abs_pts": round(statistics.fmean(abs(h["mv"]) for h in allh), 1) if allh else None,
               "base": base, "next": {"tick": nxt["tick"], "d": nxt["next"], "label": "expected"} if nxt else None,
               "last": {"tick": next(c["tick"] for c in cos if last in c["hist"]), **last} if last else None}
    if summary["abs_pct"] and base.get("abs_pct"):
        summary["x_base"] = round(summary["abs_pct"] / base["abs_pct"], 2)
    bar_last = dt.datetime.fromtimestamp(bars["t"][-1], UTC).astimezone(ET).date().isoformat() if bars["t"] else None
    return {"id": "earnings", "asof": now.isoformat(timespec="seconds"), "src": "SEC EDGAR 8-K item 2.02 + NQ futures 1h bars",
            "window": "16:00 ET release day -> 16:00 ET next trading day", "bars_to": bar_last, "cos": cos, "summary": summary,
            "sources": sources}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Earnings radar -> nq/hubs/earnings.json")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="no network: keep the release times on file, recompute the NQ moves")
    a = ap.parse_args(argv)
    old = None
    if os.path.exists(a.out):
        try:
            with open(a.out, encoding="utf-8") as fh:
                old = json.load(fh)
        except (OSError, ValueError):
            old = None
    res = build(old, offline=a.offline)
    if not res["cos"]:
        print("earnings: no company built, nothing written", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.out)
    s = res["summary"]
    print(f"earnings: {len(res['cos'])} companies, {s['prints']} prints, avg |NQ move| {s['abs_pct']}% vs {s['base']['abs_pct']}% "
          f"other nights; next {s['next']}; sources {res['sources']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
