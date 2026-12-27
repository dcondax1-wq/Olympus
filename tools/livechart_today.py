"""The live chart's day file (renaissance/livechart/today.json): the numbers a running NQ day needs and no price feed carries. Made before every publish (tools/gh_publish.py) from data/NQ_5m.csv. No internet, about 20 seconds.

    python3 -X utf8 tools/livechart_today.py                               the last session in the file + the next one
    python3 -X utf8 tools/livechart_today.py --day 2026-12-23 --out x.json one session, from what was known before it opened
    --root DIR   the Olympus folder (a test hands in one whose bars are cut)     --now UNIX   "today" for the next session

Who reads what (renaissance/livechart/kit.js and desk.js, 2026-12-27):
  med      276 numbers: the usual candle (high to low) of each 5 minutes since 6 PM, median of the 60 sessions before    reader.js (H.days[day].med): "2.3 times the usual size", which candles count as big
  prev     the session before: New York high, low (9:30 to 4) and close, its name                                       model.js levels pdh / pdl / pdc, KIT.snap().change
  week     last week's high and low (ok = no day of it is missing)                                                                                     reader.js levels pwh / pwl (the desk does not draw them)
  vix      the VIX close before the session                                                                             desk_logic.js DESK_DATA.line: the goal line of the day
  record   ATLAS's three setups before this session, one micro, at real fills                                           desk_logic.js DESK_DATA.record. oldSum / newSum: live.js adds today's own trade by them
  way      {n, day, by}: how far NQ usually travels in a day, by quarter hour since 6 PM, median of 60 whole sessions   page.js hands it to the Clock tool (window.NQ_USUAL)
  plan     {ctx, typ}: what planner_core.js needs to follow ATLAS's rules on running bars (tools/mockups_build.py)      planner_core.js session(), as its live() does
  news     the day's planned news [New York wall second, title, impact]                                                 model.js
  vol      the usual volume of each 5 minutes, median of the 20 sessions before. NOTHING reads it today. It is in MICRO contracts (the file holds MNQ since Oct 16, data/SEAMS.md),
           the live link counts NQ contracts: never put the two side by side.
prev.ok = false: the file does not hold the whole session before (the PC was off). Then its high, low and close are not used and ATLAS has no plan that fits: live.js says so."""
import argparse, collections, csv, datetime as dt, json, math, os, statistics, sys, time, types
HERE = os.path.dirname(os.path.abspath(__file__)); SLOTS, TICK, PV = 276, .25, 2.0
MONTH = dict(zip("FGHJKMNQUVXZ", range(1, 13)))

def planner(root):
    """tools/mockups_build.py (beside this file), always on root's data"""
    at = os.path.join(root, "tools", "mockups_build.py"); src = os.path.join(HERE, "mockups_build.py")
    m = types.ModuleType("mockups_build"); m.__file__ = at; exec(compile(open(src, encoding="utf-8").read(), at, "exec"), m.__dict__); return m

def load(root):
    import pandas as pd
    d = pd.read_csv(os.path.join(root, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time"); w = pd.to_datetime(d.time, unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    d["w"] = w.astype("datetime64[s]").astype("int64"); d["sess"] = (d.w + 21600) // 86400; d["m"] = (d.w + 21600 - d.sess * 86400) // 300; return d[d.m < SLOTS]

num = lambda a: [None if x != x else (int(x) if x == int(x) else round(float(x), 3)) for x in a]
sid = lambda day: (dt.date.fromisoformat(day) - dt.date(1970, 1, 1)).days
iso = lambda s: (dt.date(1970, 1, 1) + dt.timedelta(days=int(s))).isoformat()
name = lambda day: dt.date.fromisoformat(day).strftime("%A")

def usual(five, s):
    """median range over the 60 sessions before (at least 30), median volume over the 20 before, per 5 minutes since 6 PM"""
    old = sorted(x for x in five.sess.unique() if x < s); a, b = five[five.sess.isin(old[-60:])], five[five.sess.isin(old[-20:])]
    r = (a.high - a.low).groupby(a.m).agg(["median", "size"]).reindex(range(SLOTS)); v = b.volume.groupby(b.m).agg(["median", "size"]).reindex(range(SLOTS))
    return num(r["median"].where(r["size"] >= 30)), num(v["median"].where(v["size"] >= 10))

def way(five, s):
    """how far NQ usually travels in a day (high minus low since 6 PM) after each quarter hour: median of the 60 whole sessions before. The Clock tool reads it; no price of a single day is in it"""
    r = []
    for x in sorted((x for x in five.sess.unique() if x < s), reverse=True):
        a = five[five.sess == x]
        if len(a) >= 260: a = a.set_index("m"); r.append((a.high.cummax() - a.low.cummin()).reindex(range(SLOTS)).ffill().iloc[2::3].tolist())
        if len(r) == 60: break
    if len(r) < 30: return None
    by = [statistics.median(v) for v in zip(*r)]; return dict(n=len(r), day=round(by[-1]), by=[round(v) for v in by])

def before(five, day, cal):
    """the session before and last week, and whether the file really holds that session to its close"""
    s, d = sid(day), dt.date.fromisoformat(day); old = sorted(x for x in five.sess.unique() if x < s); want = d - dt.timedelta(days=1)
    while want.weekday() >= 5 or cal.full_closure(want): want -= dt.timedelta(days=1)
    p = next((x for x in reversed(old) if ((five.sess == x) & (five.m >= 186) & (five.m < 264)).any()), None); g = five[(five.sess == p) & (five.m >= 186) & (five.m < 264)]
    end = cal.early_close(want); last = 186 + ((end or 960) - 570) // 5; got = len(g); ok = iso(p) == want.isoformat() and int(g.m.max()) >= last - 1 and got >= (last - 186) * .95
    why = None if ok else f"The recorded prices stop {name(iso(p))} at {dt.datetime.fromtimestamp(int(g.w.iloc[-1]) + 300, dt.timezone.utc).strftime('%I:%M %p').lstrip('0')}." if iso(p) != want.isoformat() or int(g.m.max()) < last - 1 else f"Some of {name(iso(p))}'s prices are missing."
    wk = lambda x: dt.date.fromisoformat(iso(x)).isocalendar()[:2]; W = sorted({wk(x) for x in old + [s]}); i = W.index(wk(s)); q = five[five.sess.isin([x for x in old if i and wk(x) == W[i - 1]])]
    def whole(k, q):
        for n in range(1, 6):
            x = dt.date.fromisocalendar(*k, n); e = cal.early_close(x)
            if not cal.full_closure(x) and (q.sess == sid(x.isoformat())).sum() < .95 * (SLOTS if not e else (e + 360) // 5): return False
        return True
    return dict(day=iso(p), name=name(iso(p)), high=float(g.high.max()), low=float(g.low.min()), close=float(g.close.iloc[-1]), ok=bool(ok), want=want.isoformat(), end=end or 960, why=why), (dict(high=float(q.high.max()), low=float(q.low.min()), ok=whole(W[i - 1], q)) if len(q) else None)

def record(rows, day):
    """each setup before this session at ATLAS's real fills (engine/costs.py: 12 ticks worse at the entry, 10 at a stop or market exit, 0 at the goal; the test carries 1 of each)"""
    real = lambda x: x[2] - (12 * TICK - TICK + (0 if x[3].startswith("TARGET") else 9 * TICK)) * PV; out = {}
    for k, R in rows.items():
        R = [x for x in R if x[0] < day]; u = [real(x) for x in R]; how = [x[3] for x in R]; g, s, e = how.count("TARGET"), how.count("STOP"), how.count("BE"); old = [real(x) for x in R if x[0] < "2026"]; new = [real(x) for x in R if x[0] >= "2026"]; mean = lambda a: round(statistics.mean(a), 2) if a else 0
        out[k] = dict(n=len(R), won=sum(v > 0 for v in u), avg=mean(u), goal=g, exit=s, even=e, other=len(R) - g - s - e, old=[len(old), mean(old)], new=[len(new), mean(new)], usual=round((statistics.median(x[1] for x in R[-40:]) + TICK) * PV + 1.9), oldSum=round(sum(old), 4), newSum=round(sum(new), 4))
    return out

def news(root, day):
    got = {}; rd = lambda *p: os.path.join(root, *p)
    if os.path.isfile(rd("data", "news", "events.csv")):
        for r in csv.reader(open(rd("data", "news", "events.csv"), encoding="utf-8")):
            if len(r) >= 4 and r[0] == day and r[3] in ("high", "medium"): got[(r[1], r[2])] = r[3]
    for f in (rd("data", "econ_calendar.json"), rd("tools", "web_public", "nq", "econ_calendar.json")):
        if os.path.isfile(f):
            for e in json.load(open(f, encoding="utf-8"))["events"]:
                if e["date"] == day and e.get("impact") in ("high", "medium"): got[(e["time"], e["title"])] = e["impact"]
    wall = lambda t: int(dt.datetime.fromisoformat(f"{day}T{t}:00+00:00").timestamp()); return sorted([wall(t), n.split(" (")[0], i] for (t, n), i in got.items())

def vix(root, day):
    rows = [(r["date"], float(r["close"])) for r in csv.DictReader(open(os.path.join(root, "data", "VIX_1d.csv"))) if r["date"] < day]; return dict(day=rows[-1][0], close=rows[-1][1]) if rows else None

def session(root, five, MB, H, day, cal):
    NY = MB.NY; t0 = int(dt.datetime.combine(dt.date.fromisoformat(day) - dt.timedelta(days=1), dt.time(18, 0), NY).timestamp()); d5 = five[five.time < t0]; med, vol = usual(d5, sid(day)); prev, week = before(d5, day, cal); R = {k: [x for x in v if x[0] < day] for k, v in H.items()}
    ctx = MB.context(d5[["time", "open", "high", "low", "close", "volume"]].reset_index(drop=True), day, t0); ctx["tail"] = MB.small_tail(ctx["tail"])
    return dict(day=day, name=name(day), t0=t0, asof=int(d5.time.max()) + 300, prev=prev, week=week, med=med, vol=vol, way=way(d5, sid(day)), vix=vix(root, day), news=news(root, day), record=record(R, day), plan=dict(day=day, asof=ctx["asof"], typ={k: MB.usual(v) for k, v in R.items()}, ctx=ctx))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default=os.path.dirname(HERE)); ap.add_argument("--day"); ap.add_argument("--now", type=float); ap.add_argument("--out", default=os.path.join(HERE, "web_public", "renaissance", "livechart", "today.json")); A = ap.parse_args()
    root = os.path.abspath(A.root); sys.path.insert(0, root); sys.dont_write_bytecode = True; t = time.time(); here = os.getcwd(); out = os.path.abspath(os.path.join(here, A.out)); os.chdir(root)
    MB = planner(root); from engine import cme_calendar as cal
    five = load(root); H = MB.history(); last = iso(five.sess.max()); nxt = MB.next_session(A.now or time.time())[0]; days = [A.day] if A.day else sorted({last, nxt})
    rolls = json.load(open("data/NQ_rolls.json"))["rolls"]; c = rolls[-1]["to"]; doc = dict(v=1, made=int(A.now or time.time()), asof=int(five.time.max()) + 300, contract=f"NQ {MONTH[c[2]]:02d}-{c[3:]}", source="data/NQ_5m.csv", sessions={d: session(root, five, MB, H, d, cal) for d in days})
    s = json.dumps(doc, separators=(",", ":"), ensure_ascii=False, allow_nan=False); open(out, "w", encoding="utf-8").write(s)
    print(f"{', '.join(days)}  {len(s) // 1024} KB  {time.time() - t:.0f} s  {doc['contract']}"); [print(" ", d, "session before:", x["prev"]["day"], "whole" if x["prev"]["ok"] else "NOT whole. " + x["prev"]["why"], "| plan as of", dt.datetime.fromtimestamp(x["plan"]["asof"], MB.NY).strftime("%a %b %d %H:%M")) for d, x in doc["sessions"].items()]
if __name__ == "__main__": main()
