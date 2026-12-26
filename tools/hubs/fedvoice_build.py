"""Data hub `fedvoice` (wave 12-26, lane d-news): the Fed's own words, statement by statement, and how the tone moved.

  statements  every FOMC statement since 2019 (federalreserve.gov press release pages; the days come from the Fed's own calendar file).
              Each word is kept in order, so the page can draw one ring per statement and one bump per word.
  tone        an open word count, no black box: a direction word ("rose", "slowed", "elevated") counts when it stands in the same clause as
              something the Fed steers (inflation, jobs, growth, the rate). Hot = a reason for higher rates, cool = a reason for lower
              rates; rising unemployment is cool. A short list of whole phrases ("ongoing increases", "accommodative") counts as well.
              tone = 100 x (hot - cool) / (hot + cool + 2), so -100 .. +100 and few words never give an extreme.
  diff        word by word against the statement before it: added places + removed text.
  speeches    speeches of the Board since 2024 (federalreserve.gov/json/ne-speeches.json): the same count on the full text, only when at
              least 12 words count (a talk about bank rules has no rate tone). Only the counts are stored, never the text.
  tests       does the tone say anything? (a) against the rate move of the next 4 meetings, (b) against the 2-year yield on the day
              (FRED DGS2), (c) against NQ futures 14:00 -> 14:30 and -> 16:00 ET (data/NQ_5m.csv), always with n and the base rate.

    python -X utf8 tools/hubs/fedvoice_build.py [--offline] [--out PATH]      # nightly; only new pages are fetched
Free official sources, generic User-Agent, a pause between requests; a failed fetch keeps the last good part. Nothing here reads an account
file or imports the bot. Checked by tests/test_w26_d-news.py.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import difflib
import hashlib
import html
import json
import os
import re
import statistics
import sys
import time
import urllib.request

try:
    from tools.hubs import earnings_build as E
    from tools.hubs import rates_build as R
except ImportError:
    import earnings_build as E  # type: ignore
    import rates_build as R  # type: ignore

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "tools", "web_public", "nq", "hubs", "fedvoice.json")
ET, UTC = E.ET, E.UTC
FED = "https://www.federalreserve.gov"
CAL = FED + "/json/calendar.json"
MEET = FED + "/monetarypolicy/fomccalendars.htm"      # the calendar file has no 2023 and 2024: this page has every meeting since 2021
SPEECH = FED + "/json/ne-speeches.json"
FEED = FED + "/feeds/press_monetary.xml"
DGS2 = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS2&cosd=2019-01-01"
FIRST, SPEECH_FIRST = "2019-01-01", "2024-01-01"
EXTRA = ["2020-03-03", "2020-03-15"]                  # the two emergency cuts, not on the calendar's meeting list
MIN_SPEECH_HITS = 12

# ---------------------------------------------------------------- the word list (open, small, checked by the test)
TOPIC = [(r"uncertainty|uncertainties", 0),                     # "uncertainty is elevated" says nothing about rates
         (r"unemployment|joblessness|layoffs|slack", -1),
         (r"inflation|prices?|pricing|expectations|employment|jobs?|payrolls|hiring|labor|wages?|activity|growth|output|spending|"
          r"investment|demand|economy|consumption|gdp|range|rates?|housing|sector", 1)]
UP = (r"rise|rises|rose|risen|rising|increase[sd]?|increasing|increases|higher|elevated|strong|stronger|strengthen(?:ed|ing|s)?|solid|robust|brisk|"
      r"accelerat(?:e|ed|ing)|expand(?:ed|ing)|upward|upside|raise[sd]?|raising|firmed|firming|tight|tighter|tightening|persistent|hot|"
      r"heated|buoyant|resilient|resilience")
DOWN = (r"decline[sd]?|declining|fell|fall|falls|fallen|falling|lower|lowered|lowering|decreas(?:e|es|ed|ing)|weak|weaker|weakness|weakened|weakening|"
        r"soft|softer|softened|softening|slow|slower|slowed|slowing|slowdown|moderate|moderated|moderating|moderation|eased|easing|subdued|low|"
        r"contracted|contracting|downward|downside|cut|cuts|cutting|diminished|cooled|cooler|cooling|muted|sluggish|hardship")
PHRASE = [(r"ongoing increases|additional policy firming|further (?:policy )?tightening|restrictive|highly attentive to (?:the )?inflation(?:ary)? risks|"
           r"strongly committed to returning inflation|picked up|will continue reducing its holdings|continue to reduce its holdings|"
           r"upside risks to inflation|not (?:yet )?(?:be )?appropriate to reduce", 1),
          (r"accommodative|accommodation|patient|support the (?:flow of credit|economy)|supporting the flow|downside risks to employment|inflation has made "
           r"(?:further |modest further )?progress|weigh(?:s|ed|ing)? on|substantial further progress|increase its holdings|considerable risks|"
           r"below (?:this|its|the committee's) (?:longer-run |symmetric )?(?:goal|objective|2 percent)|running (?:persistently )?below", -1)]
_T = [(re.compile(r"^(?:%s)$" % p, re.I), s) for p, s in TOPIC]
_UP, _DN = re.compile(r"^(?:%s)$" % UP, re.I), re.compile(r"^(?:%s)$" % DOWN, re.I)
_PH = [(re.compile(r"\b(?:%s)\b" % p, re.I), s) for p, s in PHRASE]
_NOT = re.compile(r"^(?:not|no|never|neither|without|less)$", re.I)
REACH = 9                                             # a direction word and its topic: at most this many words apart


def bare(w: str) -> str:
    return re.sub(r"^[^\w$]+|[^\w%]+$", "", w.replace("\u2011", "-").replace("\u2019", "'")).lower()


def marks(words: list) -> dict:
    """{word index: +1 hot / -1 cool} for one sentence given as a list of words"""
    out, low = {}, [bare(w) for w in words]
    pos, text = [], ""
    for w in low:                                      # whole phrases first: they own their words, their longest one carries the mark
        pos.append(len(text)); text += w + " "
    owned = set()
    for rx, s in _PH:
        for m in rx.finditer(text):
            i0, i1 = bisect.bisect_right(pos, m.start()) - 1, bisect.bisect_right(pos, m.end() - 1) - 1
            if any(i in owned for i in range(i0, i1 + 1)):
                continue
            owned.update(range(i0, i1 + 1)); out[max(range(i0, i1 + 1), key=lambda i: (len(low[i]) if not any(rx2.match(low[i]) for rx2, _ in _T) else 0, i))] = s
    clause, c = [], 0
    for w in words:
        clause.append(c)
        if re.search(r"[,;:\u2014]$", w):
            c += 1
    for i, w in enumerate(low):
        if i in owned:
            continue
        d = 1 if _UP.match(w) else -1 if _DN.match(w) else 0
        if not d:
            continue
        best = None
        for j in range(max(0, i - REACH), min(len(low), i + REACH + 1)):
            if j == i or clause[j] != clause[i]:
                continue
            for rx, s in _T:
                if rx.match(low[j]):
                    s = -1 if low[j] == "rate" and j and low[j - 1] == "unemployment" else s
                    k = abs(i - j) + (0.5 if j > i else 0)                # a tie goes to the subject in front
                    if best is None or k < best[0]:
                        best = (k, s)
                    break
        if best is None or not best[1]:
            continue
        if any(_NOT.match(low[j]) for j in range(max(0, i - 3), i)):
            d = -d
        out[i] = d * best[1]
    return out


def tone(hot: int, cool: int) -> int:
    return round(100 * (hot - cool) / (hot + cool + 2))


def sentences(paras: list) -> list:
    out = []
    for p in paras:
        out += [s.strip() for s in re.split(r"(?<=[a-z0-9%)\]][.;:])\s+(?=[A-Z])", p) if s.strip()]
    return out


def count(paras: list) -> dict:
    """tone of a list of paragraphs -> {words, hot, cool, marks: [[i, +-1]], ends: [index after each sentence]}"""
    words, mk, ends = [], [], []
    for s in sentences(paras):
        ws = s.split()
        mk += [[len(words) + i, v] for i, v in sorted(marks(ws).items())]
        words += ws; ends.append(len(words))
    return {"words": words, "marks": mk, "ends": ends, "hot": sum(v > 0 for _, v in mk), "cool": sum(v < 0 for _, v in mk)}


# ---------------------------------------------------------------- pages
def fetch(url: str, timeout: int = 40, ua: str = "") -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": ua or E.UA})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def cached(url: str, cache: str = "", ua: str = "") -> str:
    p = os.path.join(cache, hashlib.sha1(url.encode()).hexdigest()[:16]) if cache else ""
    if p and os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            return fh.read()
    b = fetch(url, ua=ua).decode("utf-8-sig", "replace")
    time.sleep(0.3)
    if p:
        os.makedirs(cache, exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(b)
    return b


def paras(page: str) -> list:
    """the text paragraphs; the page leaves its 'For release at' paragraph open, so a <p> never runs over the next <p>"""
    i = page.find('id="article"')
    out = []
    for raw in re.findall(r"<p(?:\s[^>]*)?>((?:(?!<p[\s>]).)*?)</p>", page[i:] if i >= 0 else page, re.S):
        x = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", raw))).strip()
        if re.match(r"(For media inquiries|Implementation Note|Return to text|\d+\. )", x):
            if x.startswith(("For media", "Implementation")):
                break
            continue
        if x and not re.match(r"(Voting |For release|Share$|Last Update|Voted |[A-Z][a-z]+ \d+, \d{4}$)", x):
            out.append(x)
    return out


def vote(page: str) -> list | None:
    """[for, against] from the statement's own voting paragraph"""
    m = re.search(r"by an? (\d+)\s*[-\u2010-\u2014]\s*(\d+) vote", html.unescape(page))        # the short 2026 form says it in its first line
    if m:
        return [int(m.group(1)), int(m.group(2))]
    m = re.search(r"<p(?:\s[^>]*)?>\s*(?:<[^>]+>\s*)*Voting for (.*?)</p>", page, re.S)
    if not m:
        return None
    x = html.unescape(re.sub(r"<[^>]+>", "", m.group(1)))
    a, _, b = x.partition("Voting against")
    n = lambda s: len(re.findall(r";", s.split(" were ", 1)[-1])) + 1  # noqa: E731
    if not b:
        return [n(a), 0]
    names = re.findall(r"(?:[A-Z][a-z]+ )(?:[A-Z]\. )?[A-Z][a-z]+", re.split(r",? who ", b)[0])
    more = len(re.findall(r"; and [A-Z][a-z]+ |, and [A-Z][a-z]+ [A-Z]\. ", b))
    return [n(a), max(1, len(set(names)), 1 + more if more else 1)]


def frac(s: str) -> float:
    s = s.replace("\u2011", "-").replace("\u2013", "-").strip()
    m = re.match(r"^(\d+)?-?(?:(\d)/(\d))?$", s)
    return (float(m.group(1) or 0) + (float(m.group(2)) / float(m.group(3)) if m.group(2) else 0)) if m else 0.0


def rate(ps: list) -> list | None:
    t = " ".join(ps).replace("\u2011", "-")
    m = re.search(r"target range for the federal funds rate[^.]{0,90}?(?:to|at) ([\d\-/]+) to ([\d\-/]+) percent", t)
    return [frac(m.group(1)), frac(m.group(2))] if m else None


def meeting_days(cal: list, today: dt.date) -> list:
    out = set(EXTRA)
    for e in cal:
        if (e.get("title") or "").strip().lower() == "fomc meeting" and e.get("month"):
            for x in str(e.get("days") or "").split(","):
                if x.strip().isdigit():
                    out.add(f"{e['month']}-{int(x):02d}")
    return sorted(d for d in out if d >= FIRST)


def role(s: str) -> str:
    s = re.sub(r"^(Vice Chair for Supervision|Vice Chair(?:man)?|Chair(?:man|woman)?|Governor)\s+", "", s).strip()
    return s


# ---------------------------------------------------------------- NQ around 2 PM
def bars5() -> dict:
    b = E.read_1h(os.path.join(E.DATA, "NQ_5m.csv"))
    b["ix"] = {t: i for i, t in enumerate(b["t"])}
    return b


def move(b: dict, d: dt.date, h0: tuple, h1: tuple):
    """NQ % from h0 to h1 ET (bar opens), on the price of that day (rolls taken out)"""
    a = b["ix"].get(int(dt.datetime(d.year, d.month, d.day, *h0, tzinfo=ET).timestamp()))
    z = b["ix"].get(int(dt.datetime(d.year, d.month, d.day, *h1, tzinfo=ET).timestamp()))
    if a is None or z is None:
        return None
    return round((b["o"][z] - b["o"][a]) / (b["o"][a] - b["adj"][a]) * 100, 3)


def rank_corr(x: list, y: list) -> float | None:
    if len(x) < 8:
        return None

    def rk(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    try:
        return round(statistics.correlation(rk(x), rk(y)), 2)
    except statistics.StatisticsError:
        return None


# ---------------------------------------------------------------- build
def pack(rows: list) -> dict:
    """word lists -> one shared vocabulary + index lists (a statement barely changes: this is a third of the size)"""
    voc, ix = [], {}
    for r in rows:
        r["w"] = []
        for w in r.pop("words"):
            if w not in ix:
                ix[w] = len(voc); voc.append(w)
            r["w"].append(ix[w])
    return {"vocab": voc, "rows": rows}


def unpack(st: dict) -> list:
    voc = st.get("vocab") or []
    out = []
    for r in st.get("rows") or []:
        r = dict(r); r["words"] = [voc[i] for i in r.pop("w")]; out.append(r)
    return out


def diff(prev: list, new: list) -> tuple:
    add, rm = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, prev, new, autojunk=False).get_opcodes():
        if op in ("replace", "delete"):
            rm.append([j1, " ".join(prev[i1:i2])])
        if op in ("replace", "insert"):
            add.append([j1, j2])
    return add, rm


def statement(day: str, page: str) -> dict | None:
    ps = paras(page)
    ps = [re.sub(r"^The Federal Open Market Committee approved the following statement[^:]*:\s*", "", p) for p in ps]
    c = count([p for p in ps if p])
    if len(c["words"]) < 60 or not rate(ps):                               # notes about minutes or discount rates share the address
        return None
    return {"d": day, "words": c["words"], "ends": c["ends"], "marks": c["marks"], "hot": c["hot"], "cool": c["cool"],
            "tone": tone(c["hot"], c["cool"]), "rate": rate(ps), "vote": vote(page)}


def build(old: dict | None, offline: bool = False, now: dt.datetime | None = None, cache: str = "", get=None) -> dict:
    now = now or dt.datetime.now(ET)
    today, old, src = now.date(), old or {}, {}
    get = get or (lambda u, ua="": cached(u, cache, ua))
    have = {r["d"]: r for r in unpack(old.get("st") or {})}
    speeches = {r["l"]: r for r in old.get("speeches") or []}
    skipped, days, y2 = set(old.get("skipped") or []), old.get("days") or [], dict(old.get("y2") or [])
    if not offline:
        try:
            cal = json.loads(get(CAL))["events"]
            pg = get(MEET)
            days = sorted(set(meeting_days(cal, today)) | {f"{m[:4]}-{m[4:6]}-{m[6:]}" for m in re.findall(r"monetary(\d{8})a1?\.htm", pg)}
                          | {d for d in R.fomc_calendar(pg) if d >= today.isoformat()})
            src["calendar"] = "ok"
        except Exception as e:  # noqa: BLE001 - one source failing never stops the rest
            src["calendar"] = f"kept old ({e})"[:140]
        try:
            for m in re.findall(r"monetary(\d{8})a\.htm", get(FEED)):        # the press feed knows a new statement first
                days = sorted(set(days) | {f"{m[:4]}-{m[4:6]}-{m[6:]}"}) if m[:4] >= "2019" else days
        except Exception as e:  # noqa: BLE001
            src["feed"] = f"kept old ({e})"[:140]
        bad = 0
        for d in days:
            if d in have or d > today.isoformat():
                continue
            try:
                pg = get(f"{FED}/newsevents/pressreleases/monetary{d.replace('-', '')}a.htm")
                if "target range" not in pg:                                 # a rule notice of the same day is not a statement
                    continue
                r = statement(d, pg)
                if r:
                    have[d] = r
            except Exception:  # noqa: BLE001
                bad += 1
        src["statements"] = "ok" if not bad else f"{bad} page(s) not read"
        try:
            n_bad = 0
            for x in json.loads(get(SPEECH)):
                if "d" not in x or not x.get("l"):
                    continue
                d = dt.datetime.strptime(x["d"].split(" ")[0], "%m/%d/%Y").date().isoformat()
                if d < SPEECH_FIRST or x["l"] in speeches or x["l"] in skipped:
                    continue
                try:
                    c = count(paras(get(FED + x["l"])))
                except Exception:  # noqa: BLE001
                    n_bad += 1; continue
                if c["hot"] + c["cool"] < MIN_SPEECH_HITS or len(c["words"]) < 300:
                    skipped.add(x["l"]); continue
                speeches[x["l"]] = {"d": d, "who": role(x.get("s") or ""), "t": html.unescape(x.get("t") or "")[:110], "l": x["l"],
                                    "hot": c["hot"], "cool": c["cool"], "n": len(c["words"]), "tone": tone(c["hot"], c["cool"])}
            src["speeches"] = "ok" if not n_bad else f"{n_bad} not read"
        except Exception as e:  # noqa: BLE001
            src["speeches"] = f"kept old ({e})"[:140]
        try:
            for ln in get(DGS2, "python-urllib").splitlines()[1:]:
                a, _, v = ln.partition(",")
                if v and v != ".":
                    y2[a] = float(v)
            src["y2"] = "ok"
        except Exception as e:  # noqa: BLE001
            src["y2"] = f"kept old ({e})"[:140]
    else:
        src = {"all": "offline (kept)"}
    rows = [have[d] for d in sorted(have)]
    b = bars5()
    yd = sorted(y2)
    for i, r in enumerate(rows):
        for k in ("add", "rm", "dt", "act", "nq30", "nq2h", "y2d"):
            r.pop(k, None)
        d = dt.date.fromisoformat(r["d"])
        if i:
            r["add"], r["rm"] = diff(rows[i - 1]["words"], r["words"])
            r["dt"] = r["tone"] - rows[i - 1]["tone"]
            if r["rate"] and rows[i - 1]["rate"]:
                r["act"] = round((r["rate"][1] - rows[i - 1]["rate"][1]) * 100)
        r["nq30"], r["nq2h"] = move(b, d, (14, 0), (14, 30)), move(b, d, (14, 0), (16, 0))
        k = bisect.bisect_left(yd, r["d"])
        if 0 < k < len(yd) and yd[k] == r["d"]:
            r["y2d"] = round((y2[yd[k]] - y2[yd[k - 1]]) * 100)
    sp = sorted(speeches.values(), key=lambda r: (r["d"], r["l"]))
    out = {"id": "fedvoice", "asof": now.isoformat(timespec="seconds"),
           "source": "federalreserve.gov (FOMC statements, speeches, calendar) + FRED DGS2 (2-year yield) + NQ futures 5-minute bars",
           "method": "Direction words near inflation, jobs, growth or the rate, counted in the open. Hot = a reason for higher rates, cool = for "
                     "lower. 100 x (hot - cool) / (hot + cool + 2).",
           "days": [d for d in days if d in have or d >= today.isoformat()], "next": next((d for d in days if d >= today.isoformat() and d not in have), None),
           "tests": tests(rows, b, today), "members": members(sp, today), "speeches": sp, "skipped": sorted(skipped),
           "y2": [[d, y2[d]] for d in yd if any(abs((dt.date.fromisoformat(d) - dt.date.fromisoformat(r["d"])).days) <= 5 for r in rows)], "sources": src}
    if rows:
        out["data_day"] = max(rows[-1]["d"], sp[-1]["d"] if sp else "")
        out["headline"] = headline(rows)
        out["common"] = usual_words(rows)
    out["st"] = pack(rows)
    return out


def headline(rows: list) -> str:
    r = rows[-1]
    t = [x["tone"] for x in rows]
    lower = sum(v < r["tone"] for v in t[:-1])
    side = "hot" if r["tone"] >= 15 else "cool" if r["tone"] <= -15 else "balanced"
    dv = r.get("dt") or 0
    how = "about the same as" if abs(dv) < 8 else ("cooler than" if dv < 0 else "hotter than")
    d = dt.date.fromisoformat(r["d"])
    return (f"The Fed's last statement ({d.strftime('%b')} {d.day}) reads {side}, {how} the one before; hotter than {lower} of the "
            f"{len(t) - 1} statements since 2019.")


def usual_words(rows: list) -> int:
    """how many of the last statement's words were already in the one before (%)"""
    if len(rows) < 2:
        return 0
    n = len(rows[-1]["words"])
    return round(100 * (n - sum(z - a for a, z in rows[-1].get("add") or [])) / n)


def members(sp: list, today: dt.date) -> list:
    cut = (today - dt.timedelta(days=365)).isoformat()
    by = {}
    for r in sp:
        if r["d"] >= cut:
            by.setdefault(r["who"], []).append(r)
    out = []
    for who, rs in by.items():
        h, c = sum(r["hot"] for r in rs), sum(r["cool"] for r in rs)
        out.append({"who": who, "n": len(rs), "tone": tone(h, c), "last": rs[-1]["d"]})
    return sorted(out, key=lambda r: (r["n"] < 3, -r["tone"]))        # one or two speeches say little: they go last


def tests(rows: list, b: dict, today: dt.date) -> dict:
    out = {}
    x, y = [], []                                                           # (a) tone now against the rate change over the next 4 meetings
    for i in range(len(rows) - 4):
        if rows[i]["rate"] and rows[i + 4]["rate"]:
            x.append(rows[i]["tone"]); y.append(rows[i + 4]["rate"][1] - rows[i]["rate"][1])
    out["next4"] = {"n": len(x), "corr": rank_corr(x, y)}
    if x:
        med = statistics.median(x)
        hi, lo = [v for t, v in zip(x, y) if t > med], [v for t, v in zip(x, y) if t <= med]
        out["next4"].update(up_after_hot=sum(v > 0 for v in hi), n_hot=len(hi), up_after_cool=sum(v > 0 for v in lo), n_cool=len(lo))
    z = [(r["dt"], r["y2d"]) for r in rows if r.get("dt") is not None and r.get("y2d") is not None]
    out["y2"] = {"n": len(z), "corr": rank_corr([a for a, _ in z], [c for _, c in z])}
    for k in ("nq30", "nq2h"):
        hot = [r[k] for r in rows if (r.get("dt") or 0) >= 8 and r.get(k) is not None]
        cool = [r[k] for r in rows if (r.get("dt") or 0) <= -8 and r.get(k) is not None]
        al = [r[k] for r in rows if r.get(k) is not None]
        out[k] = {"n": len(al), "up": sum(v > 0 for v in al), "abs": round(statistics.median(abs(v) for v in al), 2) if al else None,
                  "hot": {"n": len(hot), "up": sum(v > 0 for v in hot), "avg": round(statistics.fmean(hot), 2) if hot else None},
                  "cool": {"n": len(cool), "up": sum(v > 0 for v in cool), "avg": round(statistics.fmean(cool), 2) if cool else None}}
    # the plain base rate: the same two hours on every other weekday since the bars start
    fed = {r["d"] for r in rows}
    base = {"nq30": [], "nq2h": []}
    if b["t"]:
        d = dt.datetime.fromtimestamp(b["t"][0], UTC).date()
        while d < today:
            if d.weekday() < 5 and d.isoformat() not in fed:
                for k, z1 in (("nq30", (14, 30)), ("nq2h", (16, 0))):
                    v = move(b, d, (14, 0), z1)
                    if v is not None:
                        base[k].append(v)
            d += dt.timedelta(days=1)
    for k, v in base.items():
        if v:
            out[k]["base"] = {"n": len(v), "up": sum(a > 0 for a in v), "abs": round(statistics.median(abs(a) for a in v), 2)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true"); ap.add_argument("--out", default=OUT); ap.add_argument("--cache", default="")
    a = ap.parse_args(argv)
    old = None
    for p in (a.out, OUT):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                old = json.load(fh)
            break
    out = build(old, offline=a.offline, cache=a.cache)
    if not out["st"]["rows"]:
        print("fedvoice: no statement read, the file on disk stays"); return 1
    tmp = a.out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, a.out)
    print(f"fedvoice: {len(out['st']['rows'])} statements, {len(out['speeches'])} speeches, {os.path.getsize(a.out) // 1024} KB, {out['sources']}")
    print(out["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
