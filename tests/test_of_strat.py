"""day-ofstrat 2026-12-07: TRIDENT, the order-flow strategy (engine/of_strat.py, research/orderflow/strategy/SPEC.md). Synthetic
TICK days only (built here, replayed through engine/ofsum like the PC's recorder days); nothing written in the repo, no network.
  a. sweep of the overnight high + delta flip -> ONE short at the next 5m open, stop 1 tick beyond the sweep extreme, size follows
     the stop ($250), VIX-band target banked at 8R, $2.90 a micro
  b. no trade without the flip (the price-only twin APX still trades); no trade outside 09:35-14:55; stop / both-touched = stop;
     VIX band closer than 1.5R = no trade; no 18:00 open = no context
  c. AL needs trapped big lots; AB = A + the large-lot fade, one position at a time
  d. tick replay == the summary-folder run (same ofsum code)
  e. the pre-registered verdict: no Jan-Jun = weak; no pick = fail; few check trades = weak; pass; price alone as good = fail
  f. safety: of_strat / of_cands / of_candidates import nothing that can trade; not imported by the bot
    python -X utf8 -m tests.test_of_strat
"""
from __future__ import annotations

import ast
import datetime as dt
import math
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
RES: list = []

import pandas as pd  # noqa: E402

from engine import of_candidates as C  # noqa: E402
from engine import of_strat as T  # noqa: E402
from engine import ofsum  # noqa: E402

P_DAY, D_DAY = "2026-03-10", "2026-03-11"
VIX = (["2026-03-09", "2026-03-10"], [19.0, 20.0])


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:400]}"))


def bar_ticks(day: str, hm: int, o, h, l, c, ds: int = 0, extra=()):
    """4 ticks (open, high, low, close) of 2 lots: ds +1 = delta +4, -1 = delta -4, 0 = 0; extra = [(size, side)] at the close."""
    d = dt.date.fromisoformat(day)
    t0 = int(dt.datetime(d.year, d.month, d.day, hm // 100, hm % 100, tzinfo=ET).timestamp() * 10**9)
    sides = {1: (1, 1, -1, 1), -1: (-1, 1, -1, -1), 0: (1, -1, 1, -1)}[ds]
    rows = [(t0 + s * 10**9, p, 2, sd) for s, p, sd in zip((1, 60, 120, 180), (o, h, l, c), sides)]
    rows += [(t0 + 200 * 10**9 + k, c, sz, sd) for k, (sz, sd) in enumerate(extra)]
    return rows


def ticks_df(rows):
    t, p, sz, sd = zip(*rows)
    p = pd.Series(p, dtype=float)
    side = pd.Series(sd, dtype="int8")
    return pd.DataFrame({"t_ns": pd.Series(t, dtype="int64"), "root": "NQ", "price": p, "size": pd.Series(sz, dtype="int64"),
                         "bid": p.where(side > 0, p) - (side > 0) * 0.25, "ask": p + (side < 0) * 0.25, "side": side})


def hms(a: int, b: int):
    """Every 5m bar time from a to b (HHMM, inclusive)."""
    m = (a // 100) * 60 + a % 100
    out = []
    while m <= (b // 100) * 60 + b % 100:
        out.append((m // 60) * 100 + m % 60)
        m += 5
    return out


def prev_day():
    """2026-03-10: RTH 09:30 bar 19990-20010 (PDL / PDH), the rest 20000; evening 18:00 open 20000, ONH 20008, ONL 19995."""
    rows = []
    for hm in hms(930, 1555):
        rows += bar_ticks(P_DAY, hm, 20000, 20010, 19990, 20000) if hm == 930 else bar_ticks(P_DAY, hm, 20000, 20000, 20000, 20000)
    for hm in hms(1800, 2355):
        if hm == 1900:
            rows += bar_ticks(P_DAY, hm, 20000, 20008, 20000, 20000)
        elif hm == 2000:
            rows += bar_ticks(P_DAY, hm, 20000, 20000, 19995, 20000)
        else:
            rows += bar_ticks(P_DAY, hm, 20000, 20000, 20000, 20000)
    return ticks_df(rows)


def session_day(sweep_hm: int = 1000, flip_ds: int = -1, after: str = "target", big_m=(), b_bar=None):
    """2026-03-11: overnight flat 20000; the sweep bar (h 20013 > ONH 20008 / PDH 20010, buyers) then the flip bar (close 20004,
    delta flip_ds); entry bar open 20003.5; after: 'target' (falls to 19920 an hour later), 'stop' (rises to 20014), 'both' (one
    bar 19920..20014). big_m = extra (size, side) prints on the sweep bar. b_bar = (hm, b20 sign) -> a big-lot bar (250 lots)."""
    rows = []
    for hm in hms(0, 925):
        rows += bar_ticks(D_DAY, hm, 20000, 20000, 20000, 20000)
    flip, entry = hms(sweep_hm, 1555)[1], hms(sweep_hm, 1555)[2]
    hit = hms(sweep_hm, 1555)[4]
    px = 20000.0
    for hm in hms(930, 1555):
        ex = ()
        if b_bar and hm == b_bar[0]:
            o, h, l, c = px, px + 1, px - 6, px - 1 if b_bar[1] < 0 else px
            if b_bar[1] > 0:
                o, h, l, c = px, px + 6, px - 1, px + 1
            ex = ((250, b_bar[1]),)
            rows += bar_ticks(D_DAY, hm, o, h, l, c, 0, ex)
            px = c
            continue
        if hm < sweep_hm:
            rows += bar_ticks(D_DAY, hm, 20000, 20000, 20000, 20000)
        elif hm == sweep_hm:
            rows += bar_ticks(D_DAY, hm, 20000, 20013, 20000, 20011, 1, big_m)
        elif hm == flip:
            rows += bar_ticks(D_DAY, hm, 20011, 20012, 20003, 20004, flip_ds)
        elif hm == entry:
            rows += bar_ticks(D_DAY, hm, 20003.5, 20004, 19998, 20000)
            px = 20000.0
        elif hm < hit:
            rows += bar_ticks(D_DAY, hm, px, px, px, px)
        elif hm == hit:
            if after == "target":
                rows += bar_ticks(D_DAY, hm, 20000, 20000, 19920, 19930)
                px = 19930.0
            elif after == "stop":
                rows += bar_ticks(D_DAY, hm, 20000, 20014, 20000, 20010)
                px = 20010.0
            else:
                rows += bar_ticks(D_DAY, hm, 20000, 20014, 19920, 19950)
                px = 19950.0
        else:
            rows += bar_ticks(D_DAY, hm, px, px, px, px)
    return ticks_df(rows)


def run(variant="A", vix=VIX, **kw):
    return T.replay_ticks({P_DAY: prev_day(), D_DAY: session_day(**kw)}, vix, variant)


def main() -> int:
    # ---- a. the base case
    tr = run()
    t = tr[0] if len(tr) == 1 else {}
    risk = 20013.25 - 20003.5
    mv = 20.0 / 100.0 / math.sqrt(252.0) * 20000.0
    check("a. sweep + flip -> exactly ONE short on the session day", len(tr) == 1 and t.get("dir") == -1 and t.get("date") == D_DAY, tr)
    check("a. entry = the open of the bar after the flip (20003.50 = the first tick after the 10:05 bar closed)", t.get("entry") == 20003.5, t)
    check("a. stop 1 tick beyond the sweep extreme (20013 + 0.25)", t.get("stop") == 20013.25 and abs(t.get("risk_pts", 0) - risk) < 1e-9, t)
    check("a. size follows the stop: floor($250 / (9.75 pts x $2)) = 12 micros", t.get("micros") == 12, t)
    check(f"a. VIX band (18:00 open 20000 - {mv:.1f}) is past 8R -> banked at 8R = 19925.50, filled", t.get("banked") is True
          and t.get("tgt") == round(20003.5 - 8 * risk, 2) and t.get("exit") == "target", t)
    check("a. costs in: $2.90 a micro (8R x 9.75 pts x $2 - 2.90 = $153.10; x 12 = $1,837.20)", abs(t.get("usd1", 0) - (8 * risk * 2 - 2.90)) < 0.01
          and abs(t.get("usd", 0) - 12 * (8 * risk * 2 - 2.90)) < 0.05 and abs(t.get("R", 0) - (8 * risk * 2 - 2.90) / (risk * 2)) < 1e-3, t)

    # ---- b. no flip / windows / stop / both / target too close / no context
    check("b. NO trade without the delta flip (the flip bar closes inside but buyers won)", run(flip_ds=1) == [], run(flip_ds=1))
    apx = run("APX", flip_ds=1)
    check("b. ... while the price-only twin APX (no delta test) takes it", len(apx) == 1 and apx[0]["entry"] == 20003.5, apx)
    check("b. no trade outside the window: the flip bar at 15:05 (> 14:55)", run(sweep_hm=1500) == [], run(sweep_hm=1500))
    check("b. ... and the same pattern at 13:00 still trades (the window is the only change)", len(run(sweep_hm=1300)) == 1)
    st = run(after="stop")
    check("b. stop hit -> out at the stop: -(9.75 x $2) - $2.90 a micro", len(st) == 1 and st[0]["exit"] == "stop"
          and abs(st[0]["usd1"] - (-risk * 2 - 2.90)) < 0.01, st)
    bo = run(after="both")
    check("b. a bar touching both stop and target = the stop", len(bo) == 1 and bo[0]["exit"] == "stop", bo)
    lowvix = (["2026-03-10"], [0.5])
    check("b. VIX band closer than 1.5R -> no trade", run(vix=lowvix) == [], run(vix=lowvix))
    check("b. no VIX close before the day (no context) -> no trade", run(vix=(["2026-03-12"], [20.0])) == [])
    B = T.bars_from_ticks({P_DAY: prev_day(), D_DAY: session_day()})
    S = T.sessions(B, VIX)
    sD = [s for s in S if s["date"] == D_DAY][0]
    check("b. the session's 18:00 open = the 18:00 bar of the evening before (20000), levels ONH 20008 / ONL 19995 / PDH 20010 / PDL 19990",
          sD["open18"] == 20000.0 and sD["lv"] == {"onh": 20008.0, "onl": 19995.0, "pdh": 20010.0, "pdl": 19990.0}, (sD["open18"], sD["lv"]))
    sg = T.sig_a(sD)
    check("b. the sweep is read on ONH first (the frozen DF order), flip bar 10:05", sg and sg["level"] == "onh" and sD["hm"][sg["j"]] == 1005, sg)
    nob = T.bars_from_ticks({D_DAY: session_day()})                  # the evening before is missing: no 18:00 bar
    s2 = [s for s in T.sessions(nob, VIX) if s["date"] == D_DAY][0]
    check("b. no 18:00 bar (a tick hole) -> no context, no VIX-target trade", s2["band"] is None and T.day_trades(s2, "A") == [], s2.get("band"))
    a2 = T.day_trades(sD, "A2R")
    check("b. control A2R: same entry / stop, the lead's 2R target", len(a2) == 1 and a2[0]["tgt"] == round(20003.5 - 2 * risk, 2)
          and a2[0]["exit"] == "target", a2)
    check("b. the exit is the 15:50 bar's close (flat by 15:55) when nothing hits", T._last_bar(sD["hm"]) == list(sD["hm"]).index(1550))

    # ---- c. AL + AB
    check("c. AL: no big lots in the sweep bars -> no trade", run("AL") == [])
    al = run("AL", big_m=((30, 1),))
    check("c. AL: big BUY lots trapped in the high sweep -> the short", len(al) == 1 and al[0]["entry"] == 20003.5, al)
    check("c. AL: big SELL lots in the sweep bar (not trapped) -> no trade", run("AL", big_m=((30, -1),)) == [])
    ab = run("AB", b_bar=(1300, -1))
    check("c. AB: A at 10:10, then the large-lot fade (big sells at 13:00 -> long at 13:05) once A is closed", len(ab) == 2
          and [x["setup"] for x in ab] == ["A", "B"] and ab[1]["dir"] == 1, ab)
    ab2 = run("AB", b_bar=(1015, -1))               # A is open 10:10 .. its target bar 10:20
    check("c. AB: the big-lot signal while A's trade is still open is skipped (one position at a time)", len(ab2) == 1 and ab2[0]["setup"] == "A", ab2)
    check("c. A alone ignores the big-lot bar", len(run("A", b_bar=(1300, -1))) == 1)

    # ---- d. replay == summaries
    import io
    import gzip
    with tempfile.TemporaryDirectory() as td:
        for day, x in ((P_DAY, prev_day()), (D_DAY, session_day(b_bar=(1300, -1)))):
            r = ofsum.write_day(day, td, x=x)
            assert r.get("ok"), r
        vx = os.path.join(td, "vix.csv")
        with open(vx, "w") as fh:
            fh.write("date,open,high,low,close\n2026-03-09,1,1,1,19\n2026-03-10,1,1,1,20\n")
        Bd = C.load_bars(td)
        from_sum = [t for s in T.sessions(Bd, T.load_vix(vx)) for v in ("A", "AB") for t in T.day_trades(s, v)]
        from_tick = run("A", b_bar=(1300, -1)) + run("AB", b_bar=(1300, -1))
        check("d. tick replay == the PC's summary-folder run (same ofsum code), A and AB", from_sum == from_tick and len(from_sum) == 3,
              (from_sum, from_tick))
        ev = T.run(td, vx)
        check("d. run() on a folder: in the discovery-free March session -> the pick half, weak (no pick yet)", ev.get("windows", {}).get("pick") == 2
              and ev["verdict"] in ("weak", "fail"), {k: ev.get(k) for k in ("windows", "verdict", "why")})

    # ---- e. the verdict
    def tr_(d, R, setup="A"):
        u1 = R * 20 - 0.0
        return {"date": d, "setup": setup, "usd": u1 * 10, "usd1": u1, "R": R, "j": 1, "x": 2}

    def days(rng, f):
        out = {}
        d = dt.date.fromisoformat(rng[0])
        while d.isoformat() <= rng[1]:
            if d.weekday() < 5:
                out[d.isoformat()] = f(d.isoformat())
            d += dt.timedelta(days=1)
        return out

    def mk(pick_R, check_R, twin_R, every=2):
        def f(ds):
            k = dt.date.fromisoformat(ds).toordinal()
            on = k % every == 0
            w = (k // every) % 3 != 0                          # 2 of 3 trades win
            win_ = "pick" if ds <= "2026-06-30" else "check"
            r = (pick_R if win_ == "pick" else check_R)
            x = {"ctx": True}
            for v in T.ALL:
                rr = twin_R if v == "APX" else r
                x[v] = [tr_(ds, rr if w else -1.0)] if on else []
            return x
        return f
    only_disc = days(("2026-10-01", "2026-11-20"), mk(1.0, 1.0, 0.0))
    check("e. only discovery-window days -> weak (nothing to pick on)", T.evaluate(only_disc)["verdict"] == "weak")
    allbad = {**days(("2026-01-05", "2026-06-30"), mk(-0.5, 1.0, 0.0)), **days(("2026-07-01", "2026-09-25"), mk(-0.5, 1.0, 0.0))}
    e1 = T.evaluate(allbad)
    check("e. nothing good on Jan-Jun -> FAIL, no pick (Jul-Nov never rescues it)", e1["verdict"] == "fail" and e1["pick"] is None, e1.get("why"))
    few = {**days(("2026-01-05", "2026-06-30"), mk(1.0, 1.0, 0.0)), **days(("2026-07-01", "2026-07-10"), mk(1.0, 1.0, 0.0))}
    e2 = T.evaluate(few)
    check("e. a pick but < 10 clean check trades -> WEAK", e2["verdict"] == "weak" and e2["pick"] in T.VARIANTS, e2.get("why"))
    good = {**days(("2026-01-05", "2026-06-30"), mk(1.0, 1.0, 0.2)), **days(("2026-07-01", "2026-09-25"), mk(1.0, 1.0, 0.2)),
            **days(("2026-09-28", "2026-11-25"), mk(-1.0, -1.0, 0.2))}
    e3 = T.evaluate(good)
    check("e. good on both halves, beats price alone -> PASS (the losing discovery window never counts)", e3["verdict"] == "pass"
          and e3["variants"]["A"]["disc"]["net"] < 0, (e3.get("why"), e3["variants"]["A"]["clean"]))
    check("e. eval speed reported (Builder 50K, a fresh eval each check session)", isinstance(e3.get("eval"), dict) and e3["eval"].get("completed") is not None,
          e3.get("eval"))
    twin = {**days(("2026-01-05", "2026-06-30"), mk(1.0, 1.0, 1.0)), **days(("2026-07-01", "2026-09-25"), mk(1.0, 1.0, 1.0))}
    e4 = T.evaluate(twin)
    check("e. price alone as good as order flow -> FAIL ('no better than price alone')", e4["verdict"] == "fail" and "price alone" in e4["why"], e4.get("why"))
    badck = {**days(("2026-01-05", "2026-06-30"), mk(1.0, -0.6, 0.0)), **days(("2026-07-01", "2026-09-25"), mk(1.0, -0.6, 0.0))}
    check("e. good pick half, losing clean check -> FAIL", T.evaluate(badck)["verdict"] == "fail")
    ti = T.tiny(e3)
    check("e. tiny: [P, trades, PF, net, '++', pick]", ti[0] == "P" and ti[4] == "++" and ti[5] in T.VARIANTS, ti)

    # ---- f. safety
    bad = []
    for f in ("of_strat.py", "of_cands.py", "of_candidates.py"):
        src = open(os.path.join(ROOT, "engine", f), encoding="utf-8").read()
        tree = ast.parse(src)
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module} | \
               {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        bad += [f"{f}:{m}" for m in mods if any(x in m for x in ("ninjatrader", "live", "tradovate", "account", "arm", "order", "server"))]
    check("f. safety: engine/of_strat, of_cands, of_candidates import nothing that can trade", not bad, bad)
    users = []
    for f in ("server.py", os.path.join("engine", "live.py"), os.path.join("engine", "lit_live.py"), os.path.join("engine", "ninjatrader.py")):
        p = os.path.join(ROOT, f)
        if os.path.exists(p) and any(k in open(p, encoding="utf-8").read() for k in ("of_strat", "of_cands")):
            users.append(f)
    check("f. the bot (server / live / lit_live / ninjatrader) never imports them (OFF: not wired into any live loop)", not users, users)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
