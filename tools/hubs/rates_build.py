"""Data hub 10, Rates & Fed (day-1219-newhubs, owner 12-19: "Lock in with all of the data ports ... get more data hubs").

  curve   the US Treasury daily par yield curve (home.treasury.gov CSV, this year + last year; the URL pattern crawler_build.py uses):
          11 maturities (1 month -> 30 years) for the last ~260 sessions, for a 3D surface (days x maturity x yield); the 2s10s and
          3m10s spreads, inversion days, the 10-year's 1-week / 1-month move in basis points.
  fomc    every FOMC decision day 2021 -> next year from the Fed's meeting calendar page (federalreserve.gov/monetarypolicy/
          fomccalendars.htm; notation votes skipped), so the page can count down to the NEXT decision; the latest statement against the
          one before it as a redline (word by word: added / removed), from the Fed's press feed (the parser crawler_build.py uses).
  real    TIPS real yields (Treasury's daily real yield curve CSV, 5 -> 30 years; day-1220-hubs-rates): the 10-year after inflation and
          the inflation the market prices in (10-year breakeven = nominal - real).
  note    2s10s in plain words (inverted / steepening / flattening / steady over a month, bull or bear), "headline" (one sentence for
          the hub strip) and "story" ('the curve says ...'); fomc.next_at (2 PM ET of the next decision, for the live countdown).
  nq      NQ futures on each past decision day from the NQ 1-hour bars in data/ (futures only, never Yahoo / CFD): 14:00 ET (the
          statement) -> 16:00 ET, its range, and -> 16:00 ET the next trading day; points and %.

    python -X utf8 tools/hubs/rates_build.py                # fetch (~5 small requests) + rebuild -> nq/hubs/rates.json
    python -X utf8 tools/hubs/rates_build.py --offline      # no network: keep the curve / calendar / statements on file, redo NQ

Free public sources only, generic User-Agent, a few requests with a pause; a failed fetch keeps its last good part. Never reads an
account file; nothing here imports the bot; no $ figure in the output. Run nightly by tools/hubs/nightly.py (step "datahubs") and the
runner's nightly-learning job; checked by tests/test_rates_build.py.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import difflib
import io
import json
import os
import re
import statistics
import sys
import time

try:
    from tools.hubs import crawler_build as C
    from tools.hubs import earnings_build as E
except ImportError:  # run as a script from tools/hubs
    import crawler_build as C  # type: ignore
    import earnings_build as E  # type: ignore

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "rates.json")
ET = E.ET
UA = E.UA
fetch = E.fetch
MAT = ["1 Mo", "3 Mo", "6 Mo", "1 Yr", "2 Yr", "3 Yr", "5 Yr", "7 Yr", "10 Yr", "20 Yr", "30 Yr"]
MAT_Y = [1 / 12, 0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
KEEP_DAYS = 260
UST_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
           "{y}/all?type=daily_treasury_yield_curve&field_tdr_date_value={y}&page&_format=csv")
REAL_URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
            "{y}/all?type=daily_treasury_real_yield_curve&field_tdr_date_value={y}&page&_format=csv")
REAL_MAT = ["5 YR", "7 YR", "10 YR", "20 YR", "30 YR"]
REAL_Y = [5, 7, 10, 20, 30]
CAL_URL = "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"
FEED_URL = "https://www.federalreserve.gov/feeds/press_monetary.xml"
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August", "September",
                                      "October", "November", "December"], 1)}


# ---------------------------------------------------------------- the curve
def read_curve(texts: list) -> list:
    """Treasury CSV texts -> [[iso, y(1 Mo) ... y(30 Yr)]] oldest first; a blank cell is None (filled from its neighbours later)."""
    by = {}
    for txt in texts:
        for r in csv.DictReader(io.StringIO(txt)):
            try:
                m, d, y = r["Date"].split("/")
                iso = f"{y}-{int(m):02d}-{int(d):02d}"
            except (KeyError, ValueError):
                continue
            row = []
            for k in MAT:
                try:
                    row.append(round(float(r[k]), 3))
                except (KeyError, TypeError, ValueError):
                    row.append(None)
            if sum(v is not None for v in row) >= 8:
                by[iso] = row
    rows = [[k] + by[k] for k in sorted(by)]
    for j in range(1, len(MAT) + 1):                                     # a gap in one maturity: the nearest maturity's day value
        for r in rows:
            if r[j] is None:
                near = [r[k] for k in sorted(range(1, len(MAT) + 1), key=lambda k: abs(k - j)) if r[k] is not None]
                r[j] = near[0] if near else 0.0
    return rows


def curve_summary(rows: list) -> dict:
    i2, i10, i3m = 1 + MAT.index("2 Yr"), 1 + MAT.index("10 Yr"), 1 + MAT.index("3 Mo")
    last = rows[-1]
    s210 = [round((r[i10] - r[i2]) * 100) for r in rows]
    inv = sum(1 for x in s210 if x < 0)
    streak = 0
    for x in reversed(s210):
        if (x < 0) == (s210[-1] < 0):
            streak += 1
        else:
            break
    wk = rows[-6] if len(rows) > 6 else rows[0]
    mo = rows[-22] if len(rows) > 22 else rows[0]
    return {"d": last[0], "y2": last[i2], "y10": last[i10], "y3m": last[i3m], "y30": last[-1],
            "s210": s210[-1], "s3m10": round((last[i10] - last[i3m]) * 100), "inverted": s210[-1] < 0,
            "inv_days": inv, "streak": streak, "s210_min": min(s210), "s210_max": max(s210),
            "bp10_wk": round((last[i10] - wk[i10]) * 100), "bp10_mo": round((last[i10] - mo[i10]) * 100),
            "bp2_wk": round((last[i2] - wk[i2]) * 100)}


# ---------------------------------------------------------------- TIPS real yields (day-1220-hubs-rates)
def read_real(texts: list) -> list:
    """Treasury real yield curve CSV texts (TIPS, 5 / 7 / 10 / 20 / 30 years) -> [[iso, r5, r7, r10, r20, r30]] oldest first.
    A row needs the 10-year; another blank cell takes the nearest maturity."""
    by = {}
    for txt in texts:
        for r in csv.DictReader(io.StringIO(txt)):
            try:
                m, d, y = r["Date"].split("/")
                iso = f"{y}-{int(m):02d}-{int(d):02d}"
            except (KeyError, ValueError, AttributeError):
                continue
            row = []
            for k in REAL_MAT:
                try:
                    row.append(round(float(r[k]), 3))
                except (KeyError, TypeError, ValueError):
                    row.append(None)
            if row[2] is None:
                continue
            for j in range(len(row)):
                if row[j] is None:
                    row[j] = next(row[k] for k in sorted(range(len(row)), key=lambda k: abs(k - j)) if row[k] is not None)
            by[iso] = row
    return [[k] + by[k] for k in sorted(by)]


def real_summary(real: list, curve: list) -> dict | None:
    """today's 10-year real yield, the inflation the market prices in (10-year nominal - real = breakeven), their 1-month moves"""
    if not real or not curve:
        return None
    nom = {r[0]: r[1 + MAT.index("10 Yr")] for r in curve}
    both = [(r[0], r[3], nom[r[0]]) for r in real if r[0] in nom]
    if not both:
        return None
    d, r10, n10 = both[-1]
    mo = both[-22] if len(both) > 22 else both[0]
    return {"d": d, "r10": r10, "be10": round(n10 - r10, 3), "r10_mo": round((r10 - mo[1]) * 100),
            "be10_mo": round(((n10 - r10) - (mo[2] - mo[1])) * 100), "r5": real[-1][1], "r30": real[-1][5]}


# ---------------------------------------------------------------- the curve in plain words (day-1220-hubs-rates)
def curve_note(rows: list) -> dict:
    """2s10s in plain words: inverted / steepening / flattening / steady over the last month, and whether the short or the long end
    did it (bull = yields falling, bear = yields rising)."""
    i2, i10 = 1 + MAT.index("2 Yr"), 1 + MAT.index("10 Yr")
    last = rows[-1]
    mo = rows[-22] if len(rows) > 22 else rows[0]
    q = rows[-64] if len(rows) > 64 else rows[0]
    s_now = round((last[i10] - last[i2]) * 100)
    d1m = s_now - round((mo[i10] - mo[i2]) * 100)
    d3m = s_now - round((q[i10] - q[i2]) * 100)
    m2, m10 = round((last[i2] - mo[i2]) * 100), round((last[i10] - mo[i10]) * 100)
    if s_now < 0:
        state = "inverted"
    elif d1m >= 5:
        state = "steepening"
    elif d1m <= -5:
        state = "flattening"
    else:
        state = "steady"
    kind = ""
    if state in ("steepening", "flattening") or (state == "inverted" and abs(d1m) >= 5):
        steeper = d1m > 0
        # who moved more: the 2-year (short end, follows the Fed) or the 10-year (long end, growth + inflation + supply)
        if abs(m2) >= abs(m10):
            kind = ("bull" if m2 < 0 else "bear") + (" steepener" if steeper else " flattener")
        else:
            kind = ("bear" if m10 > 0 else "bull") + (" steepener" if steeper else " flattener")
    if state == "inverted":
        text = (f"Inverted: the 2-year pays {abs(s_now)} bp more than the 10-year. Markets expect rate cuts ahead; in the past an "
                "inverted curve came before slower growth.")
    elif state == "steepening":
        text = f"Steepening: the gap between the 10-year and the 2-year grew {d1m} bp in a month (now {s_now} bp)."
    elif state == "flattening":
        text = f"Flattening: the gap between the 10-year and the 2-year shrank {abs(d1m)} bp in a month (now {s_now} bp)."
    else:
        text = f"Steady: the 10-year pays {s_now} bp more than the 2-year, about the same as a month ago."
    why = {"bull steepener": "Short rates fell faster: markets lean toward Fed cuts.",
           "bear steepener": "Long rates rose faster: investors want more to lend for 10 years (growth, inflation or heavy borrowing).",
           "bull flattener": "Long rates fell faster: markets lean toward slower growth ahead.",
           "bear flattener": "Short rates rose faster: markets lean toward a tighter Fed."}.get(kind, "")
    return {"state": state, "kind": kind, "s210": s_now, "bp_1m": d1m, "bp_3m": d3m, "bp2_1m": m2, "bp10_1m": m10,
            "text": text, "why": why}


def _md(iso: str) -> str:
    try:
        d = dt.date.fromisoformat(iso[:10])
    except (TypeError, ValueError):
        return ""
    return d.strftime("%b ") + str(d.day)


def curve_story(summary: dict, note: dict, real: dict | None, nxt: str | None, nq: dict, today: dt.date) -> tuple:
    """-> (headline: one plain sentence for today, story: 2-3 short sentences 'the curve says ...'). Market data only."""
    shape = {"inverted": "inverted", "steepening": "upward and steepening", "flattening": "upward but flattening",
             "steady": "upward and steady"}[note["state"]]
    lean = {"bull steepener": "markets lean toward Fed cuts", "bear steepener": "investors want more to lend for 10 years",
            "bull flattener": "markets lean toward slower growth ahead", "bear flattener": "markets lean toward a tighter Fed"}.get(
        note.get("kind"), "markets expect rate cuts ahead" if note["state"] == "inverted" else "no big shift in what markets expect")
    head = f"The yield curve is {shape}: {lean}"
    if nxt:
        dd = (dt.date.fromisoformat(nxt) - today).days
        head += "; the Fed decides today at 2 PM ET." if dd == 0 else f"; next Fed decision {_md(nxt)}."
    else:
        head += "."
    say = {"inverted": f"short-term money pays more than 10-year money ({abs(note['s210'])} bp), the classic warning sign for growth.",
           "steepening": f"long-term rates are pulling away from short-term ones: the 10-year over the 2-year gap grew {note['bp_1m']} bp in a "
                         f"month, to {note['s210']} bp.",
           "flattening": f"the gap between the 10-year and the 2-year is closing: down {abs(note['bp_1m'])} bp in a month, to {note['s210']} bp.",
           "steady": f"little change: the 10-year pays {note['s210']} bp over the 2-year, about where it was a month ago."}[note["state"]]
    story = ["The curve says " + say]
    if note.get("why"):
        story.append(note["why"])
    if real:
        story.append(f"After inflation the 10-year pays {real['r10']:.2f}%; the market prices in about {real['be10']:.2f}% inflation a year "
                     f"for the next 10 years.")
    if nq.get("abs_mv") and (nq.get("base") or {}).get("abs_mv"):
        x = nq["abs_mv"] / nq["base"]["abs_mv"]
        story.append(f"On Fed days NQ futures moved about {nq['abs_mv']:.0f} points from 2 to 4 PM ET, {x:.1f}x a normal afternoon.")
    return head, " ".join(story[:4])


def fomc_at(iso: str) -> str:
    """the 2:00 PM ET statement time of a decision day, ISO with its ET offset (for the live countdown)"""
    d = dt.date.fromisoformat(iso)
    return dt.datetime(d.year, d.month, d.day, 14, 0, tzinfo=ET).isoformat()


# ---------------------------------------------------------------- the FOMC calendar
def fomc_calendar(page: str) -> list:
    """the Fed's meeting calendar page -> decision days (the last day of each meeting), oldest first; notation votes skipped"""
    out = set()
    parts = re.split(r"(\d{4}) FOMC Meetings", page)
    for k in range(1, len(parts) - 1, 2):
        year, seg = int(parts[k]), parts[k + 1]
        months = re.findall(r'fomc-meeting__month[^>]*>\s*<strong>(.*?)</strong>', seg, re.S)
        dates = re.findall(r'fomc-meeting__date[^>]*>(.*?)</div>', seg, re.S)
        for mo, da in zip(months, dates):
            da = re.sub(r"<[^>]+>", "", da).strip()
            if "notation" in da.lower():
                continue
            m = re.match(r"(\d{1,2})(?:\s*-\s*(\d{1,2}))?", da)
            if not m:
                continue
            day = int(m.group(2) or m.group(1))
            mname = mo.split("/")[-1].strip() if m.group(2) and int(m.group(2)) < int(m.group(1)) else mo.split("/")[0].strip()
            mm = MONTHS.get(mname) or MONTHS.get(next((x for x in MONTHS if x.startswith(mname[:3])), ""), 0)
            if not mm:
                continue
            try:
                out.add(dt.date(year, mm, day).isoformat())
            except ValueError:
                continue
    return sorted(out)


# ---------------------------------------------------------------- the statement redline
_WORD = re.compile(r"\S+")


def _words_diff(a: str, b: str) -> list:
    wa, wb = _WORD.findall(a), _WORD.findall(b)
    out = []

    def add(op, ws):
        if not ws:
            return
        if out and out[-1][0] == op:
            out[-1][1] += " " + " ".join(ws)
        else:
            out.append([op, " ".join(ws)])
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes():
        if tag == "equal":
            add("=", wa[i1:i2])
        else:
            add("-", wa[i1:i2])
            add("+", wb[j1:j2])
    return out


def redline(prev: list, new: list) -> dict:
    """two statements as sentence lists -> {"s": [{"k": same|chg|add|del, "w": [[op, words]...]}], counts}"""
    sm = difflib.SequenceMatcher(None, prev, new, autojunk=False)
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            out += [{"k": "same", "w": [["=", s]]} for s in new[j1:j2]]
            continue
        a, b = list(prev[i1:i2]), list(new[j1:j2])
        used = set()
        for sb in b:                                                      # each new sentence: its closest old one, if close enough
            best, bi = 0.0, -1
            for ia, sa in enumerate(a):
                if ia in used:
                    continue
                r = difflib.SequenceMatcher(None, sa.split(), sb.split(), autojunk=False).ratio()
                if r > best:
                    best, bi = r, ia
            if best >= 0.5:
                used.add(bi)
                out.append({"k": "chg", "w": _words_diff(a[bi], sb)})
            else:
                out.append({"k": "add", "w": [["+", sb]]})
        for ia, sa in enumerate(a):
            if ia not in used:
                out.append({"k": "del", "w": [["-", sa]]})
    n = {k: sum(1 for x in out if x["k"] == k) for k in ("same", "chg", "add", "del")}
    return {"s": out, "n": n}


def rate_range(paras: list) -> str:
    text = " ".join(paras)
    m = re.search(r"target range for the federal funds rate(?: by [\d/]+ percentage point)? (?:to|at) ([\d\-/]+) to ([\d\-/]+) percent", text)
    return f"{m.group(1)} to {m.group(2)}%" if m else ""


def rate_action(paras: list) -> str:
    act = re.search(r"decided to (raise|lower|maintain|reduce|increase)", " ".join(paras))
    return {"raise": "raised", "increase": "raised", "lower": "cut", "reduce": "cut", "maintain": "held"}.get(act.group(1) if act else "", "")


# ---------------------------------------------------------------- NQ on decision days
def fomc_moves(bars: dict, ix: dict, days: list, today: dt.date) -> list:
    out = []
    for iso in days:
        d = dt.date.fromisoformat(iso)
        if d >= today:
            continue
        i0, i2 = ix.get((d, 13)), ix.get((d, 15))
        if i0 is None or i2 is None or i2 <= i0:
            continue
        pre = bars["c"][i0]
        unadj = pre - bars["adj"][i0]
        if unadj <= 0:
            continue
        hi, lo = max(bars["h"][i0 + 1:i2 + 1]), min(bars["l"][i0 + 1:i2 + 1])
        mv = bars["c"][i2] - pre
        row = {"d": iso, "pre": round(unadj, 2), "mv": round(mv, 2), "pct": round(mv / unadj * 100, 3),
               "rng": round(max(hi, pre) - min(lo, pre), 2)}
        nd, i3 = E._next_close(ix, d)
        if i3 is not None:
            row["nx"] = round(bars["c"][i3] - pre, 2)
            row["nxpct"] = round((bars["c"][i3] - pre) / unadj * 100, 3)
        out.append(row)
    return out


def nq_base(bars: dict, ix: dict, skip: set, since: dt.date) -> dict:
    """the average 14:00 -> 16:00 ET NQ range and |move| on every other weekday since `since`"""
    rng, mv = [], []
    for (d, h), i0 in ix.items():
        if h != 13 or d < since or d in skip or d.weekday() >= 5:
            continue
        i2 = ix.get((d, 15))
        if i2 is None or i2 <= i0:
            continue
        pre = bars["c"][i0]
        hi, lo = max(bars["h"][i0 + 1:i2 + 1]), min(bars["l"][i0 + 1:i2 + 1])
        rng.append(max(hi, pre) - min(lo, pre)); mv.append(abs(bars["c"][i2] - pre))
    return {"n": len(rng), "rng": round(statistics.fmean(rng), 1) if rng else None, "abs_mv": round(statistics.fmean(mv), 1) if mv else None}


# ---------------------------------------------------------------- build
def build(old: dict | None, offline: bool = False, now: dt.datetime | None = None, fetcher=fetch, bars: dict | None = None) -> dict:
    now = now or dt.datetime.now(ET)
    today = now.date()
    old = old or {}
    sources = {}
    curve = old.get("curve") or []
    cal = (old.get("fomc") or {}).get("days") or []
    st = {k: (old.get("fomc") or {}).get(k) for k in ("latest", "prev", "red", "range", "action")}
    real = (old.get("real") or {}).get("rows") or []
    if not offline:
        try:
            texts = []
            for yy in (today.year - 1, today.year):
                texts.append(fetcher(UST_URL.format(y=yy)).decode("utf-8", "replace"))
                time.sleep(0.25)
            rows = read_curve(texts)
            if len(rows) < 30:
                raise ValueError(f"only {len(rows)} curve days")
            curve = rows[-KEEP_DAYS:]
            sources["curve"] = "ok"
        except Exception as e:  # noqa: BLE001 - one source failing never stops the rest
            sources["curve"] = f"kept old ({e})"[:160]
        try:
            texts = []
            for yy in (today.year - 1, today.year):
                texts.append(fetcher(REAL_URL.format(y=yy)).decode("utf-8", "replace"))
                time.sleep(0.25)
            rr = read_real(texts)
            if len(rr) < 30:
                raise ValueError(f"only {len(rr)} real-yield days")
            real = rr[-KEEP_DAYS:]
            sources["real"] = "ok"
        except Exception as e:  # noqa: BLE001
            sources["real"] = f"kept old ({e})"[:160]
        try:
            days = fomc_calendar(fetcher(CAL_URL).decode("utf-8", "replace"))
            if len(days) < 6:
                raise ValueError(f"only {len(days)} meeting days")
            cal = sorted(set(days) | set(cal))
            sources["calendar"] = "ok"
        except Exception as e:  # noqa: BLE001
            sources["calendar"] = f"kept old ({e})"[:160]
        try:
            items = C.fomc_items(fetcher(FEED_URL).decode("utf-8", "replace"))
            if len(items) < 2:
                raise ValueError("fewer than 2 statements in the feed")
            time.sleep(0.25)
            pa = C.fomc_paras(fetcher(items[0][1]).decode("utf-8", "replace"))
            time.sleep(0.25)
            pb = C.fomc_paras(fetcher(items[1][1]).decode("utf-8", "replace"))
            if len(pa) < 2 or len(pb) < 2:
                raise ValueError("statement text not found")
            st = {"latest": items[0][0], "prev": items[1][0], "red": redline(C._sentences(pb), C._sentences(pa)),
                  "range": rate_range(pa), "action": rate_action(pa)}
            cal = sorted(set(cal) | {items[0][0], items[1][0]})
            sources["statement"] = "ok"
        except Exception as e:  # noqa: BLE001
            sources["statement"] = f"kept old ({e})"[:160]
    else:
        sources = {"curve": "offline (kept)", "real": "offline (kept)", "calendar": "offline (kept)", "statement": "offline (kept)"}
    bars = bars if bars is not None else E.read_1h()
    ix = E.index_et(bars)
    moves = fomc_moves(bars, ix, cal, today)
    since = today - dt.timedelta(days=365 * 3)
    moves = [m for m in moves if m["d"] >= since.isoformat()]
    base = nq_base(bars, ix, {dt.date.fromisoformat(m["d"]) for m in moves}, since)
    nxt = next((d for d in cal if d >= today.isoformat()), None)
    out = {"id": "rates", "asof": now.isoformat(timespec="seconds"),
           "src": "home.treasury.gov par yield curve + federalreserve.gov (calendar, statements) + NQ futures 1h bars",
           "mats": MAT, "mat_y": MAT_Y, "curve": curve,
           "summary": curve_summary(curve) if curve else None,
           "fomc": {"days": cal, "next": nxt, **st}, "nq": {"moves": moves, "base": base,
                                                             "window": "14:00 ET statement -> 16:00 ET; nx = to 16:00 ET next day"},
           "sources": sources}
    if moves:
        out["nq"]["abs_mv"] = round(statistics.fmean(abs(m["mv"]) for m in moves), 1)
        out["nq"]["med_mv"] = round(statistics.median(abs(m["mv"]) for m in moves), 1)
        out["nq"]["rng"] = round(statistics.fmean(m["rng"] for m in moves), 1)
        out["nq"]["up"] = sum(1 for m in moves if m["mv"] > 0)
    # day-1220-hubs-rates: the live countdown's target, the next few decisions, TIPS real yields, the curve in plain words
    if nxt:
        out["fomc"]["next_at"] = fomc_at(nxt)
        out["fomc"]["upcoming"] = [d for d in cal if d >= today.isoformat()][:4]
    if real:
        out["real"] = {"mats": REAL_MAT, "mat_y": REAL_Y, "rows": real, "summary": real_summary(real, curve)}
    if curve:
        out["data_day"] = curve[-1][0]                       # the market day the curve is from (the hub strip's freshness dot)
        note = curve_note(curve)
        out["note"] = note
        out["headline"], out["story"] = curve_story(out["summary"], note, (out.get("real") or {}).get("summary"), nxt, out["nq"], today)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Rates & Fed -> nq/hubs/rates.json")
    ap.add_argument("--out", default=OUT)
    ap.add_argument("--offline", action="store_true", help="no network: keep the fetched parts on file, recompute the NQ moves")
    a = ap.parse_args(argv)
    old = None
    if os.path.exists(a.out):
        try:
            with open(a.out, encoding="utf-8") as fh:
                old = json.load(fh)
        except (OSError, ValueError):
            old = None
    res = build(old, offline=a.offline)
    if not res["curve"]:
        print("rates: no yield curve (fetch failed, nothing on file), nothing written", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.out)
    s, f = res["summary"], res["fomc"]
    print(f"rates: {len(res['curve'])} curve days to {s['d']}, 10y {s['y10']}% 2s10s {s['s210']} bp; FOMC next {f['next']}, "
          f"latest {f.get('latest')} vs {f.get('prev')}; NQ {len(res['nq']['moves'])} decision days; sources {res['sources']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
