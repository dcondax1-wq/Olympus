"""Data hub "Insiders" (wave 12-26, lane d-short): when the people who run the biggest Nasdaq names report a trade in their own stock.

    python -X utf8 tools/hubs/insiders_build.py [--out PATH] [--offline] [--backfill]

Source: SEC EDGAR full-text search (efts.sec.gov), free, no key. Forms 4 (a trade by an insider) and 144 (a notice that an insider means to sell).
What it can read: who filed (kept as a short hash: the count matters, never the person's name), the day, and whether the filing's own words say sold / sale or
bought on the open market. The dollar size sits inside each filing on www.sec.gov, which turns automated readers away, so there is no dollar figure
here and none is guessed.
  sell   Form 4 whose text says "sold", "sale" or "sales", or that follows the same person's Form 144 by 0-5 days
  buy    Form 4 whose text says the shares were purchased (open market, or in multiple transactions); read for the whole Nasdaq-100: it is that rare
  other  every other Form 4: stock granted, held back for tax, gifts, and trades whose text does not say
The JSON is its own memory: a nightly run re-reads the last 45 days; --backfill starts 2021-01. --offline / no answer: the last good file stays.
"What NQ did next": data/NQ_1d.csv only, with counts, the base rate and a luck check (shortside_build.follow).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools.hubs.shortside_build import follow, nq_closes, ranks, write  # noqa: E402

OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "insiders.json")
UA = "Olympus-research/1.0"
EFTS = "https://efts.sec.gov/LATEST/search-index?"
START = dt.date(2021, 1, 1)
COS = [("NVDA", "Nvidia", 1045810), ("AAPL", "Apple", 320193), ("MSFT", "Microsoft", 789019), ("AMZN", "Amazon", 1018724),
       ("GOOGL", "Alphabet", 1652044), ("AVGO", "Broadcom", 1730168), ("META", "Meta", 1326801), ("TSLA", "Tesla", 1318605),
       ("NFLX", "Netflix", 1065280), ("PLTR", "Palantir", 1321655), ("COST", "Costco", 909832), ("AMD", "AMD", 2488),
       ("CSCO", "Cisco", 858877), ("MU", "Micron", 723125), ("INTC", "Intel", 50863)]
SELL_Q = '"sold" OR "sale" OR "sales"'
PLAN_Q = '"10b5-1"'
BUY_Q = " OR ".join('"%s"' % p for p in ("open market purchase", "open market purchases", "purchased in the open market", "purchased on the open market",
                                          "open-market purchase", "purchased in multiple transactions", "were purchased"))
KEEP_DAYS = 400          # filings kept one by one; older ones live on as monthly and daily counts


def get(url: str):
    for k in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                raise
        except (OSError, ValueError):
            pass
        time.sleep(1 + 2 * k)
    raise OSError("EDGAR search did not answer")


def search(fetch, form: str, ciks: list, a: dt.date, b: dt.date, q: str = "", pause: float = 0.15) -> dict:
    """{accession: hit _source} for one question, every page"""
    out, frm = {}, 0
    while frm < 2000:
        p = {"forms": form, "ciks": ",".join(f"{c:010d}" for c in ciks), "dateRange": "custom", "startdt": a.isoformat(), "enddt": b.isoformat(), "from": frm}
        if q:
            p["q"] = q
        js = fetch(EFTS + urllib.parse.urlencode(p))
        if not isinstance(js.get("hits"), dict):
            raise OSError("EDGAR search answered without results")
        hits = js["hits"].get("hits") or []
        for h in hits:
            s = h.get("_source") or {}
            if s.get("adsh") and s.get("form") in (form, form + "/A"):
                out[s["adsh"]] = s
        frm += 100
        time.sleep(pause)
        if not hits or frm >= int((js["hits"].get("total") or {}).get("value") or 0):
            break
    return out


def who(cik: str) -> str:
    return hashlib.sha1(str(int(cik)).encode()).hexdigest()[:6]


def rows_of(hits: dict, form: str, by: dict) -> dict:
    """{accession: [day, ticker, person hash]}. Form 4 lists the owners first and the company last, Form 144 the company first; a big company that is
    itself the OWNER of another stock is not an insider trade in its own shares and is left out."""
    out = {}
    for k, s in hits.items():
        c = [int(x) for x in s.get("ciks") or []]
        if len(c) < 2 or s.get("form", "").endswith("/A"):
            continue
        comp, person = (c[-1], c[0]) if form == "4" else (c[0], c[1])
        if comp in by:
            out[k] = [str(s["file_date"])[:10], by[comp], who(person)]
    return out


def months(a: dt.date, b: dt.date):
    while a <= b:
        n = dt.date(a.year + (a.month == 12), a.month % 12 + 1, 1)
        yield a, min(b, n - dt.timedelta(days=1))
        a = n


def refresh(store: dict, a: dt.date, b: dt.date, fetch=get, pause: float = 0.15) -> int:
    """re-reads a..b and replaces those days in the store; all or nothing for each month"""
    by = {c: t for t, _, c in COS}
    with open(os.path.join(ROOT, "tools", "hubs", "fixtures", "ndx_ciks.json"), encoding="utf-8") as fh:
        raw = json.load(fh)["ciks"]
    ndx = {}
    for t, c in raw.items():
        ndx.setdefault(int(c), t)
    ndx.update(by)
    got = 0
    for lo, hi in months(a, b):
        cs = list(by)
        f4 = rows_of(search(fetch, "4", cs, lo, hi, "", pause), "4", by)
        sold = search(fetch, "4", cs, lo, hi, SELL_Q, pause)
        plan = search(fetch, "4", cs, lo, hi, PLAN_Q, pause)
        f144 = rows_of(search(fetch, "144", cs, lo - dt.timedelta(days=6), hi, "", pause), "144", by)
        buys = rows_of(search(fetch, "4", list(ndx), lo, hi, BUY_Q, pause), "4", ndx)
        notice = {}
        for d, t, p in f144.values():
            notice.setdefault((t, p), []).append(dt.date.fromisoformat(d))
        new = []
        for k, (d, t, p) in f4.items():
            day = dt.date.fromisoformat(d)
            near = any(0 <= (day - n).days <= 5 for n in notice.get((t, p), []))
            kind = "b" if k in buys else "s" if k in sold or near else "o"
            new.append([d, t, kind, 1 if k in plan else 0, p, 1 if near else 0])
        new += [[d, t, "n", 0, p, 0] for d, t, p in f144.values() if d >= lo.isoformat()]
        s0, s1 = lo.isoformat(), hi.isoformat()
        store["f"] = [r for r in store["f"] if not s0 <= r[0] <= s1] + new
        store["b"] = [r for r in store["b"] if not s0 <= r[0] <= s1] + [[d, t, p] for d, t, p in buys.values()]
        got += len(new) + len(buys)
    store["f"].sort()
    store["b"].sort()
    return got


def fold(store: dict, asof: dt.date) -> None:
    """filings older than KEEP_DAYS become counts: per month + company + kind, and sells per day"""
    cut = (asof - dt.timedelta(days=KEEP_DAYS)).replace(day=1).isoformat()
    for r in store["f"]:
        if r[0] < cut:
            m = store["m"].setdefault(r[0][:7], {}).setdefault(r[1], {"s": 0, "b": 0, "o": 0, "n": 0})
            m[r[2]] += 1
            if r[2] == "s":
                store["ds"][r[0]] = store["ds"].get(r[0], 0) + 1
    store["f"] = [r for r in store["f"] if r[0] >= cut]


def build(store: dict, closes: dict, asof: dt.date, now: str) -> dict:
    fold(store, asof)
    ticks = [t for t, _, _ in COS]
    mon = {m: {t: dict(v) for t, v in x.items()} for m, x in store["m"].items()}
    ds = dict(store["ds"])
    for d, t, k, *_ in store["f"]:
        mon.setdefault(d[:7], {}).setdefault(t, {"s": 0, "b": 0, "o": 0, "n": 0})[k] += 1
        if k == "s":
            ds[d] = ds.get(d, 0) + 1
    ms = sorted(mon)
    zero = {"s": 0, "b": 0, "o": 0, "n": 0}
    table = {t: {k: [mon[m].get(t, zero)[k] for m in ms] for k in "sbon"} for t in ticks}
    y0 = (asof - dt.timedelta(days=365)).isoformat()
    yr = [r for r in store["f"] if r[0] > y0]
    year = {}
    for t in ticks:
        x = [r for r in yr if r[1] == t]
        year[t] = {"s": sum(r[2] == "s" for r in x), "b": sum(r[2] == "b" for r in x), "o": sum(r[2] == "o" for r in x), "n": sum(r[2] == "n" for r in x),
                   "plan": sum(r[2] == "s" and r[3] for r in x), "who": len({r[4] for r in x if r[2] == "s"}),
                   "last": max((r[0] for r in x if r[2] == "s"), default=None)}
    sells = [r for r in yr if r[2] == "s"]
    # sales in the 30 days to each NQ day, ranked against the year before it: what NQ did next
    nqd = [d for d in sorted(closes) if d >= "2021-02-01"]
    s30 = []
    for d in nqd:
        e = dt.date.fromisoformat(d)
        s30.append(sum(ds.get((e - dt.timedelta(days=i)).isoformat(), 0) for i in range(30)))
    rk = ranks(s30)
    buys = [r for r in store["b"] if r[0] > y0]
    # louder than usual: sales in the last 30 days against the company's own 30-day average over the kept year before them
    cut, first = (asof - dt.timedelta(days=30)).isoformat(), min((r[0] for r in store["f"]), default=asof.isoformat())
    spanm = max(1, ((asof - dt.timedelta(days=30)) - dt.date.fromisoformat(first)).days / 30)
    loud = []
    for t in ticks:
        x = [r[0] for r in store["f"] if r[1] == t and r[2] == "s"]
        loud.append([t, sum(d > cut for d in x), round(sum(d <= cut for d in x) / spanm, 1)])
    loud.sort(key=lambda r: r[2] - r[1])
    return {"id": "insiders", "built": now, "asof": asof.isoformat(), "source": "SEC EDGAR full-text search, Forms 4 and 144 (efts.sec.gov)",
            "cos": [[t, n, c] for t, n, c in COS], "months": ms, "table": table, "year": year,
            "total": {"s": len(sells), "b": sum(r[2] == "b" for r in yr), "o": sum(r[2] == "o" for r in yr), "n": sum(r[2] == "n" for r in yr),
                      "plan": sum(r[3] for r in sells), "notice": sum(r[5] for r in sells),
                      "ndx_buys": len(buys), "ndx_buy_cos": len({r[1] for r in buys})},
            "now30": {"s": s30[-1] if s30 else None, "rank": rk[-1] if rk else None, "to": nqd[-1] if nqd else None},
            "loud": loud, "buys": [[r[0], r[1]] for r in buys][-60:], "follow": follow(nqd, rk, closes, (5, 20, 60)),
            "f": store["f"], "mem": {"b": store["b"], "m": store["m"], "ds": store["ds"]}}


def load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as fh:
            j = json.load(fh)
        return {"f": j["f"], "b": j["mem"]["b"], "m": j["mem"]["m"], "ds": j["mem"]["ds"], "asof": j["asof"]}
    except (OSError, ValueError, KeyError):
        return {"f": [], "b": [], "m": {}, "ds": {}, "asof": None}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--backfill", action="store_true")
    a = ap.parse_args(argv)
    today = dt.datetime.now(dt.timezone.utc).date()
    store = load(a.out if os.path.exists(a.out) else OUT)
    asof, got = store.pop("asof"), 0
    if a.backfill:
        store = {"f": [], "b": [], "m": {}, "ds": {}}
    if not a.offline:
        try:
            work = json.loads(json.dumps(store))
            lo = START if a.backfill else min(today, dt.date.fromisoformat(asof or today.isoformat())) - dt.timedelta(days=45)
            got = refresh(work, lo, today)
            store, asof = work, today.isoformat()
        except OSError as e:
            print("insiders: EDGAR did not answer, the last good file stays:", str(e)[:120])
    if len(store["f"]) < 50 or not asof:
        print("insiders: not enough filings, nothing written")
        return 1
    doc = build(store, nq_closes(), dt.date.fromisoformat(asof), dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"))
    write(a.out, doc)
    print(f"insiders: {got} filings read, {len(doc['months'])} months to {asof}, {os.path.getsize(a.out) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
