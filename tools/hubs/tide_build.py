"""Data hub "Tide" (wave 12-26, lane d-tide): the cash the Federal Reserve leaves in the system, week by week, against the Nasdaq.

  net      Fed total assets less the Treasury's cash at the Fed less the overnight reverse repo, every Wednesday since 2021, billions.
           Assets, Treasury cash and bank reserves: the Fed's weekly H.4.1 (federalreserve.gov data download, table 5, Wednesday levels).
           Reverse repo: the New York Fed's own daily operation results.
  now      a fresher estimate: the last published assets with the newest daily Treasury cash (Daily Treasury Statement, fiscaldata.treasury.gov)
           and the newest reverse repo. Marked "estimate" on the page: assets are only published once a week.
  study    does a rising or falling tide say anything about NQ next? Written down before looking: the change over 4 and over 13 weeks, against
           NQ 1, 4 and 13 weeks later = 6 looks. H.4.1 comes out Thursday 4:30 PM ET, so NQ is entered at Friday's close, never earlier.
           Every odds has its n and the plain base rate; luck (`apart`, the one to believe and the one on the page) = shuffling
           weeks that do not overlap. `slide_p` slides the whole overlapping series along; its slides are near copies of each other, so it
           flatters: 0.009 where separate quarters say about 1 in 3.
  same     the link in the SAME weeks (levels and 13-week changes): it describes, it does not forecast.
  cal      what month ends, quarter ends and mid-April do to the two drains, and the next such dates.
  px       NQ futures, data/NQ_1d.csv (starts Oct 2021): moves in points over the price that really traded (roll gaps taken off).

    python -X utf8 tools/hubs/tide_build.py             # 3 small requests -> nq/hubs/tide.json
    python -X utf8 tools/hubs/tide_build.py --offline   # no network: keep the figures on file, redo NQ

Free public sources, generic User-Agent, no account file, no order. Checked by tests/test_w26_d-tide.py.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HUBS = os.path.join(ROOT, "tools", "web_public", "nq", "hubs")
OUT = os.path.join(HUBS, "tide.json")
UA = "olympus-scout/1.0 (personal research reader, low volume)"
SINCE = "2021-01-01"
H41 = "https://www.federalreserve.gov/datadownload/Output.aspx?rel=H41&series=ccfdc0c8cb86be87af324da79a6f8826&lastobs=&from=%s&to=%s&filetype=csv&label=include&layout=seriescolumn"
IDS = {"RESPPMA_N.WW": "fed", "RESPPLLDT_N.WW": "tga", "RESPPLLDD_N.WW": "res"}
DTS = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance"
RRP = "https://markets.newyorkfed.org/api/rp/reverserepo/propositions/search.json"
BACKS, FWD = (4, 13), (1, 4, 13)


def fetch(url: str, timeout: int = 90) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
        return r.read()


# ------------------------------------------------------------------------------------------------ prices
def read_px(sym: str = "NQ") -> tuple:
    """(days, back-adjusted closes, the closes that really traded)"""
    try:
        rolls = [(int(x["switch_t"]), float(x["gap"])) for x in json.load(open(os.path.join(ROOT, "data", sym + "_rolls.json"), encoding="utf-8"))["rolls"]]
    except (OSError, ValueError, KeyError, TypeError):
        rolls = []
    d, c, raw = [], [], []
    with open(os.path.join(ROOT, "data", sym + "_1d.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            t = int(r["time"])
            d.append(dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()); c.append(float(r["close"])); raw.append(c[-1] - sum(g for s, g in rolls if t < s))
    return d, c, raw


def move(px: tuple, a: int, b: int) -> float:
    """% from day index a to b: the points a holder made over the price that really traded at a"""
    return 100 * (px[1][b] - px[1][a]) / px[2][a]


def plus(d: str, n: int) -> str:
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


# ------------------------------------------------------------------------------------------------ parsing
def parse_h41(raw: bytes) -> dict:
    """{Wednesday: {fed, tga, res}} in billions"""
    rows = list(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    ids = next(r for r in rows if r and r[0].startswith("Unique Identifier"))
    mult = next(r for r in rows if r and r[0].startswith("Multiplier"))
    col = {}
    for i, x in enumerate(ids):
        k = IDS.get(x.split("/")[-1])
        if k:
            col[k] = (i, float(mult[i]) / 1e9)
    if len(col) != 3:
        raise ValueError("the H.4.1 columns moved: found %s" % sorted(col))
    out = {}
    for r in rows:
        if len(r[0]) == 10 and r[0][4] == "-":
            try:
                out[r[0]] = {k: round(float(r[i]) * m, 1) for k, (i, m) in col.items()}
            except ValueError:
                continue
    return out


def parse_dts(js: dict) -> dict:
    """{day: Treasury cash at the close, billions}; the statement changed its wording three times"""
    out = {}
    for r in js.get("data") or []:
        k = r["account_type"]
        v = r["open_today_bal"] if k == "Treasury General Account (TGA) Closing Balance" else r["close_today_bal"] if k in ("Federal Reserve Account", "Treasury General Account (TGA)") else None
        try:
            out[r["record_date"]] = round(float(v) / 1000, 1)
        except (TypeError, ValueError):
            continue
    return out


def parse_rrp(js: dict) -> dict:
    out = {}
    for r in js["repo"]["operations"]:
        if r.get("operationType") == "Reverse Repo" and r.get("totalAmtAccepted") is not None:
            out[r["operationDate"]] = round(out.get(r["operationDate"], 0) + float(r["totalAmtAccepted"]) / 1e9, 2)
    return out


def last_on(series: dict, d: str, back: int = 5):
    for i in range(back):
        if plus(d, -i) in series:
            return series[plus(d, -i)]
    return None


def weeks(h41: dict, rrp: dict) -> list:
    """[[Wednesday, assets, Treasury cash, reverse repo, bank reserves, net]] billions"""
    out = []
    for d in sorted(h41):
        q, r = h41[d], last_on(rrp, d)
        if d >= SINCE and r is not None:
            out.append([d, q["fed"], q["tga"], r, q["res"], round(q["fed"] - q["tga"] - r, 1)])
    return out


# ------------------------------------------------------------------------------------------------ the study
def corr(a, b) -> float:
    return float(np.corrcoef(a, b)[0, 1])


def shift_p(sig: np.ndarray, y: np.ndarray, gap: int = 13) -> float:
    """how often the tide slid in time against NQ (wrapping round, every possible slide of 13+ weeks) shows a link at least this strong.
    Both keep their own slow swings, so overlapping weeks do not fake a result."""
    ok = ~np.isnan(sig) & ~np.isnan(y)
    s, y = sig[ok], y[ok]
    gap = min(gap, len(s) // 4)
    real, all_ = abs(corr(s, y)), [abs(corr(np.roll(s, k), y)) for k in range(gap, len(s) - gap)]
    return round(float((1 + sum(v >= real - 1e-12 for v in all_)) / (len(all_) + 1)), 3)


def apart(sig: np.ndarray, y: np.ndarray, step: int, n: int = 2000) -> dict:
    """The luck figure to believe. Only every `step`-th week is used, so no two results share a day; the signals are shuffled among those weeks,
    from each possible start, and the middle answer is kept. p = how often luck gives a gap in 'share of times up' (rising less falling) at
    least this wide; link_p = the same for the link with the size of the move."""
    ok = np.where(~np.isnan(sig) & ~np.isnan(y))[0]
    s, y, rng = sig[ok], y[ok], np.random.default_rng(1226)
    gap = lambda a, up: abs(up[a > 0].mean() - up[a <= 0].mean()) if 0 < np.sum(a > 0) < len(a) else 0.0  # noqa: E731
    hit, link, size = [], [], []
    for o in range(step):
        a, b = s[o::step], y[o::step]; up = (b > 0).astype(float); g, c = gap(a, up), abs(corr(a, b))
        sh = [rng.permutation(a) for _ in range(n)]
        hit.append(float(np.mean([gap(q, up) >= g - 1e-9 for q in sh]))); link.append(float(np.mean([abs(corr(q, b)) >= c - 1e-12 for q in sh]))); size.append(len(a))
    return {"n": int(np.median(size)), "p": round(float(np.median(hit)), 2), "link_p": round(float(np.median(link)), 2)}


def part(y: np.ndarray) -> dict:
    y = y[~np.isnan(y)]
    return {"n": int(len(y)), "up": round(100 * float(np.mean(y > 0))), "avg": round(float(np.mean(y)), 2)} if len(y) else {"n": 0, "up": None, "avg": None}


def change(net: np.ndarray, k: int) -> np.ndarray:
    out = np.full(len(net), np.nan); out[k:] = net[k:] - net[:-k]; return out


def forward(days: list, px: tuple, wk: int) -> np.ndarray:
    """NQ % from the first close two or more days after the Wednesday (Friday: the report is out Thursday 4:30 PM) to the close wk weeks on"""
    out = np.full(len(days), np.nan)
    for i, d in enumerate(days):
        a, b = bisect.bisect_left(px[0], plus(d, 2)), bisect.bisect_left(px[0], plus(d, 2 + 7 * wk))
        if a < len(px[0]) and b < len(px[0]) and px[0][0] <= plus(d, 2) and (dt.date.fromisoformat(px[0][a]) - dt.date.fromisoformat(d)).days <= 6:
            out[i] = move(px, a, b)
    return out


def study(rows: list, px: tuple) -> dict:
    days, net = [r[0] for r in rows], np.array([r[5] for r in rows])
    looks = []
    for bk in BACKS:
        s = change(net, bk)
        for fw in FWD:
            y = forward(days, px, fw); ok = ~np.isnan(s) & ~np.isnan(y)
            half = [corr(s[q], y[q]) for q in (ok & (np.array(days) < "2024-07-01"), ok & (np.array(days) >= "2024-07-01"))]
            looks.append({"back": bk, "fwd": fw, "rise": part(np.where(ok & (s > 0), y, np.nan)), "fall": part(np.where(ok & (s <= 0), y, np.nan)), "all": part(np.where(ok, y, np.nan)),
                          "link": round(corr(s[ok], y[ok]), 2), "halves": [round(h, 2) for h in half], "slide_p": shift_p(s, y), "apart": apart(s, y, fw)})
    # the same weeks
    at = [bisect.bisect_right(px[0], d) - 1 for d in days]
    nq = np.array([px[2][i] if i >= 0 else np.nan for i in at]); adj = np.array([px[1][i] if i >= 0 else np.nan for i in at])
    ok = ~np.isnan(nq)
    ch = np.full(len(days), np.nan)
    for i in range(13, len(days)):
        if ok[i - 13]:
            ch[i] = 100 * (adj[i] - adj[i - 13]) / nq[i - 13]
    s13 = change(net, 13); q = ~np.isnan(ch) & ~np.isnan(s13)
    yr = {}
    for y in sorted({d[:4] for d in days}):
        ix = [i for i, d in enumerate(days) if d[:4] == y and q[i]]
        if len(ix) >= 26:
            yr[y] = round(corr(s13[ix], ch[ix]), 2)
    same = {"level": round(corr(net[ok], nq[ok]), 2), "level_p": shift_p(np.where(ok, net, np.nan), nq), "chg13": round(corr(s13[q], ch[q]), 2), "chg13_p": shift_p(s13, ch), "n": int(q.sum()),
            "agree": round(100 * float(np.mean((s13[q] > 0) == (ch[q] > 0)))), "years": yr}
    return {"looks": looks, "same": same, "from": next(d for d, k in zip(days, ok) if k), "to": days[-1], "nq": [None if np.isnan(v) else round(float(v)) for v in nq]}


# ------------------------------------------------------------------------------------------------ the calendar of the drains
def ends(series: dict, months: tuple) -> list:
    """[(last business day of the month on file, its value, the value one business day later)]"""
    ds, out = sorted(series), []
    for i in range(1, len(ds) - 1):
        if ds[i][:7] != ds[i + 1][:7] and int(ds[i][5:7]) in months:
            out.append((ds[i], series[ds[i - 5]] if i >= 5 else series[ds[0]], series[ds[i]], series[ds[min(i + 3, len(ds) - 1)]]))
    return out


def calendar(tga: dict, rrp: dict, today: str) -> list:
    out = []
    q = [x for x in ends(rrp, (3, 6, 9, 12)) if x[0] >= plus(today, -730)]
    y, m = int(today[:4]), int(today[5:7])
    nxt = lambda ms: min(d for d in ((dt.date(y + (k > 12), (k - 1) % 12 + 1, 28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1) for k in range(m, m + 13) if (k - 1) % 12 + 1 in ms) if d.isoformat() >= today)  # noqa: E731
    e = nxt((3, 6, 9, 12))
    while e.weekday() > 4:
        e -= dt.timedelta(days=1)
    if q:
        up = [x[2] - x[1] for x in q]
        out.append({"k": "quarter", "d": e.isoformat(), "n": len(q), "up": sum(v > 0 for v in up), "med": round(float(np.median(up)), 1)})
    tax = []
    for yy in range(2021, y + 1):
        a, b = last_on(tga, "%d-04-10" % yy), last_on(tga, "%d-04-30" % yy)
        if a and b:
            tax.append(b - a)
    if tax:
        out.append({"k": "april", "d": "%d-04-15" % (y + (today > "%d-04-15" % y)), "n": len(tax), "up": sum(v > 0 for v in tax), "med": round(float(np.median(tax)), 1)})
    return out


def headline(rows: list, now: dict) -> str:
    c = rows[-1][5] - rows[-14][5]
    w = "about flat" if abs(c) < 25 else "%s %d billion" % ("up" if c > 0 else "down", round(abs(c)))
    return "The cash the Fed leaves in the system is %.2f trillion, %s in 13 weeks." % (rows[-1][5] / 1000, w)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(); ap.add_argument("--offline", action="store_true"); a = ap.parse_args(argv)
    old = json.load(open(OUT, encoding="utf-8")) if os.path.isfile(OUT) else {}
    stamp = dt.datetime.now(dt.timezone.utc); today = stamp.date().isoformat()
    rows, now, cal, built = old.get("weeks", []), old.get("now"), old.get("cal", []), old.get("built")
    if not a.offline:
        try:
            h41 = parse_h41(fetch(H41 % ("01/01/2021", "12/31/%d" % (stamp.year + 1)))); time.sleep(0.4)
            rrp = parse_rrp(json.loads(fetch(RRP + "?" + urllib.parse.urlencode({"startDate": SINCE, "endDate": today})))); time.sleep(0.4)
            tga = parse_dts(json.loads(fetch(DTS + "?" + urllib.parse.urlencode({"fields": "record_date,account_type,close_today_bal,open_today_bal", "filter": "record_date:gte:" + SINCE, "sort": "record_date", "page[size]": 10000}, safe=":,"))))
            new = weeks(h41, rrp)
            if len(new) < 200:
                raise ValueError("only %d weeks came back" % len(new))
            rows, built, L = new, stamp.strftime("%Y-%m-%dT%H:%M:%SZ"), new[-1]
            td, rd = max(tga), max(rrp)
            now = {"tga": tga[td], "tga_d": td, "rrp": rrp[rd], "rrp_d": rd, "net": round(L[1] - tga[td] - rrp[rd], 1)} if td > L[0] else None
            cal = calendar(tga, rrp, today)
        except Exception as e:  # noqa: BLE001  (the last good file stays)
            print("a source failed, the last good figures stay:", e)
    if len(rows) < 200:
        print("not enough weeks (%d)" % len(rows)); return 1
    st = study(rows, read_px())
    nq = st.pop("nq")
    out = {"id": "tide", "built": built, "asof": rows[-1][0], "src": "Federal Reserve H.4.1 (Wednesday levels), New York Fed reverse repo results, US Treasury Daily Treasury Statement; NQ futures daily bars",
           "cols": ["d", "fed", "tga", "rrp", "res", "net"], "headline": headline(rows, now), "now": now, "cal": cal, "study": st, "weeks": rows, "nq": nq}
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"), ensure_ascii=False)
    os.replace(tmp, OUT)
    print(out["headline"], "|", os.path.getsize(OUT), "bytes,", len(rows), "weeks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
