"""night-of 2026-12-07: POSEIDON drive-stack (engine/of_drivestack.py), its status-post line (tools/pc_report "ods"), the cloud's
transport diagnosis (tools/of_backfill.diagnose / lastcall_line) and the one-command full-year check (tools/of_oos_night).
Fake days only (synthetic 5m summaries in a temp folder); no network, nothing written in the repo, nothing that can trade.
  a. stacks: 3 diagonal 3:1 buy imbalances = a buy stack of 3; a balanced bar = none
  b. one session: drive, nstack, the 10:00 entry, stop 1 tick beyond the drive extreme, costs $2.90, target / stop / 15:55 exit
  c. a bar touching both stop and target counts as the stop; no gate when flow is against the drive
  d. the pre-registered verdict: weak < 30 out-of-sample trades, pass / fail, the discovery sample never counts
  e. pc_nightly: once a day, refuses trading hours, off switch, forward paper rows only from FORWARD_FROM, never twice, never raises
  f. pc_report: "ods" rides the CORE post and is the first thing _fit_core drops
  g. of_backfill: lastcall_line without the PC's 'nr' = estimated 00:00 UTC; diagnose names the owner's one line only when no of-store
  h. of_oos_night.drivestack writes drivestack.json from the same engine code; safety: no trading import
    python -X utf8 -m tests.test_of_drivestack
"""
from __future__ import annotations

import ast
import datetime as dt
import gzip
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
ET = ZoneInfo("America/New_York")
RES: list = []

from engine import of_drivestack as D  # noqa: E402


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(info)[:300]}"))


def write_day(base, day, path_fn, stack_dir=+1):
    """One ET trading day of 5m bars 09:00-16:00 + a footprint; path_fn(hm) -> (o, h, l, c). The 09:30-09:55 bars get a buy stack
    (stack_dir +1) or a sell stack (-1) of 3 levels."""
    d = dt.date.fromisoformat(day)
    rows, fp = [], []
    t = dt.datetime(d.year, d.month, d.day, 9, 0, tzinfo=ET)
    i = 0
    while t.hour < 16:
        hm = t.hour * 100 + t.minute
        o, h, l, c = path_fn(hm)
        rows.append(f"{int(t.timestamp())},{o},{h},{l},{c},100,50,50,0,10,0,0,0,0,0.5,0.2")
        nlev = int(round((h - l) / 0.25)) + 1
        for k in range(nlev):
            b = a = 10
            if 930 <= hm <= 955 and 1 <= k <= 3:
                if stack_dir > 0:
                    a, b = 40, 10                      # ask at k >= 3 x bid at k-1 (bid 10 everywhere)
                else:
                    a, b = 10, 40
            fp.append(f"{i},{k},{b},{a},0")
        i += 1
        t += dt.timedelta(minutes=5)
    od = os.path.join(base, day, "of")
    os.makedirs(od, exist_ok=True)
    with gzip.open(os.path.join(od, "NQ_bars5m.csv.gz"), "wt") as fh:
        fh.write("t,o,h,l,c,vol,buy,sell,unk,n,b10,b20,b50,bth,sac,sruns\n" + "\n".join(rows) + "\n")
    with gzip.open(os.path.join(od, "NQ_fp5m.csv.gz"), "wt") as fh:
        fh.write("bar,k,b,a,u\n" + "\n".join(fp) + "\n")
    with open(os.path.join(od, "NQ_meta.json"), "w") as fh:
        json.dump({"v": 1, "day": day}, fh)


def daily(path, first="2025-01-01", n=800, rng=100.0):
    d0 = dt.date.fromisoformat(first)
    with open(path, "w") as fh:
        fh.write("time,open,high,low,close,volume\n")
        for i in range(n):
            d = d0 + dt.timedelta(days=i)
            ts = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
            fh.write(f"{ts},20000,{20000 + rng / 2},{20000 - rng / 2},20000,1000\n")


def up_day(drive=40.0, after=+60.0, dip=None):
    """09:30 open 20000, drive up to 20000+drive by 09:55 close (drive low 19995), then a move of `after` by 15:55."""
    def f(hm):
        if hm < 930:
            return 19990, 19992, 19988, 19990
        if hm <= 955:
            k = (hm - 930) // 5
            o = 20000 + drive * k / 6
            c = 20000 + drive * (k + 1) / 6
            return o, max(o, c) + 1, (19995 if k == 0 else min(o, c) - 1), c
        if hm > 1555:
            return 20000, 20001, 19999, 20000
        k = ((hm // 100) * 60 + hm % 100 - 600) // 5   # 72 bars 10:00..15:55
        base = 20000 + drive
        o = base + after * k / 72
        c = base + after * (k + 1) / 72
        lo = min(o, c) - 1
        if dip is not None and k == dip[0]:
            lo = dip[1]
        return o, max(o, c) + 1, lo, c
    return f


def main() -> int:
    # ---- a. stacks
    import numpy as np
    k = np.arange(6)
    b = np.array([10, 10, 10, 10, 10, 10])
    a = np.array([10, 40, 40, 40, 10, 10])
    bs, ss = D.stacks(k, b, a)
    check("a. 3 diagonal 3:1 buy imbalances = buy stack 3, no sell stack", bs == 3 and ss == 0, (bs, ss))
    check("a. a balanced bar has no stack", D.stacks(k, b, b) == (0, 0))
    check("a. a sell stack (bid at p >= 3x ask at p+1)", D.stacks(k, np.array([10, 40, 40, 40, 10, 10]), b)[1] == 3)

    with tempfile.TemporaryDirectory() as td:
        days = os.path.join(td, "days")
        dcsv = os.path.join(td, "NQ_1d.csv")
        daily(dcsv)
        # ---- b. one gated up day that runs to the close (+60 after entry, no target hit at 2R)
        write_day(days, "2025-06-02", up_day(40.0, 60.0))
        r = D.run(days, dcsv)
        S = r.pop("_S")
        s = S[0]
        check("b. one full session, drive +40, nstack 6 with the drive, ATR 100", len(S) == 1 and abs(s["drive"] - 40) < 1e-9
              and s["nstack"] == 6 and abs(s["atr"] - 100) < 1e-6, {k: s[k] for k in ("drive", "nstack", "atr")})
        t = r["trades"][0] if r["trades"] else {}
        check("b. entry = 10:00 open, stop = 1 tick under the drive low (19994.75), risk 45.25 pts",
              t.get("entry") == 20040.0 and t.get("stop") == 19994.75 and abs(t.get("risk_pts", 0) - 45.25) < 1e-9, t)
        check("b. 2R target not reached -> out at the 15:55 close; $ = pts x 2 - $2.90", t.get("exit") == "close"
              and abs(t.get("usd") - (60.0 * 2 - 2.90)) < 0.01, t)
        check("b. the discovery sample flag / verdict weak with 1 trade", r["verdict"] == "weak" and r["all"]["n"] == 1, r["why"])
        # target at 1R
        tt = D.trade(s, 1.0)
        check("b. fixed 1R target hit: +1R minus costs", tt["exit"] == "target" and abs(tt["usd"] - (45.25 * 2 - 2.90)) < 0.01, tt)
        # ---- c. both in one bar -> the stop; flow against -> no gate
        s2 = dict(s)
        s2["h"] = list(s["h"])
        s2["l"] = list(s["l"])
        s2["h"][3] = 30000.0
        s2["l"][3] = 19000.0
        t2 = D.trade(s2, 1.0)
        check("c. a bar touching stop and target counts as the stop (-1R - costs)", t2["exit"] == "stop" and abs(t2["usd"] + 45.25 * 2 + 2.90) < 0.01, t2)
        s3 = dict(s, nstack=-2)
        check("c. flow against the drive = no gate; small drive (< 0.15 ATR) = no Drive-T", not D.gated(s3)
              and not D.is_drive(dict(s, drive=10.0)))

    # ---- d. verdict (sessions built directly)
    def sess(day, win=True):
        o = [100.0] * 72
        h = [101.0] * 72
        l_ = [99.0] * 72
        c = [100.0] * 72
        c[-1] = 115.0 if win else 95.0
        if not win:
            l_[5] = 80.0
        return dict(date=day, drive=20.0, dir=1, nstack=2, buy_st=2, sell_st=0, hi=101.0, lo=90.0, atr=100.0, o=o, h=h, l=l_, c=c)
    base = dt.date(2026, 1, 5)
    wins = [sess((base + dt.timedelta(days=i)).isoformat(), win=(i % 3 != 0)) for i in range(0, 240, 4)]
    against = [dict(sess((base + dt.timedelta(days=i)).isoformat(), win=False), nstack=-1) for i in range(1, 240, 8)]
    wins = sorted(wins + against, key=lambda x: x["date"])
    v = D.verdict(wins)
    check("d. 60 gated sessions, 2 of 3 win, flow-against days lose -> PASS (PF >= 1.3, net > 0, beats ungated, both halves >= 0)", v["verdict"] == "pass", v["why"])
    loses = [sess((base + dt.timedelta(days=i)).isoformat(), win=(i % 3 == 0)) for i in range(0, 240, 4)]
    check("d. 1 of 3 win -> FAIL", D.verdict(loses)["verdict"] == "fail", D.verdict(loses)["why"])
    check("d. the gate must beat ungated Drive-T (same trades both ways -> FAIL)", D.verdict([x for x in wins if x["nstack"] > 0])["verdict"] == "fail")
    few = [x for x in wins if x["nstack"] > 0][:20]
    check("d. < 30 out-of-sample trades -> weak", D.verdict(few)["verdict"] == "weak")
    ins = [sess((dt.date(2026, 9, 28) + dt.timedelta(days=i)).isoformat()) for i in range(0, 58)]
    check("d. sessions inside the discovery sample (09-27..11-26) never count", D.verdict(ins)["oos"]["n"] == 0)

    # ---- e. pc_nightly
    with tempfile.TemporaryDirectory() as td:
        days = os.path.join(td, "logs", "datapipe", "days")
        os.makedirs(os.path.join(td, "data"))
        daily(os.path.join(td, "data", "NQ_1d.csv"), first="2026-10-01", n=120)
        write_day(days, "2026-12-04", up_day())
        write_day(days, "2026-12-07", up_day())
        write_day(days, "2026-12-08", up_day(drive=40.0, after=-30.0))
        sat = dt.datetime(2026, 12, 12, 10, 0, tzinfo=ET).timestamp()
        wed = dt.datetime(2026, 12, 9, 11, 0, tzinfo=ET).timestamp()
        check("e. refuses 09:25-16:10 ET on a weekday", D.pc_nightly(td, now=wed).get("why") == "trading hours")
        os.environ["LE_OFDRIVESTACK"] = "0"
        check("e. LE_OFDRIVESTACK=0 = off", D.pc_nightly(td, now=sat).get("why") == "off")
        os.environ.pop("LE_OFDRIVESTACK")
        r1 = D.pc_nightly(td, now=sat)
        pp = os.path.join(td, "logs", "orderflow", "drivestack_paper.jsonl")
        rows = [json.loads(x) for x in open(pp)] if os.path.exists(pp) else []
        check("e. runs: 3 sessions, paper rows only for 12-07 + 12-08 (FORWARD_FROM), both papered", r1.get("ran") and r1.get("sessions") == 3
              and [x["date"] for x in rows] == ["2026-12-07", "2026-12-08"] and all(x["paper"] for x in rows), (r1, rows))
        r2 = D.pc_nightly(td, now=sat + 600)
        check("e. once a day (same summary days)", r2.get("why") == "already ran today", r2)
        write_day(days, "2026-12-09", up_day())
        r3 = D.pc_nightly(td, now=sat + 1200)
        rows = [json.loads(x) for x in open(pp)]
        check("e. a new summary day -> runs again, one new paper row, none twice", r3.get("ran") and len(rows) == 3
              and len({x["date"] for x in rows}) == 3, (r3, [x["date"] for x in rows]))
        ti = D.read_tiny(td)
        check("e. tiny: verdict letter, summary days, sessions, forward n, <= 160 bytes", ti and ti["v"] == "W" and ti["sd"] == 4 and ti["s"] == 4
              and ti["fn"] == 3 and len(json.dumps(ti, separators=(",", ":"))) <= 160, ti)
        check("e. never raises (a file where the days folder should be)", isinstance(D.pc_nightly(td, now=sat + 99999, days_dir=pp), dict))

    # ---- f. pc_report core
    import pc_report as PR
    ods = {"v": "W", "sd": 300, "s": 230, "n": 12, "pf": 1.4, "net": 900, "pm": 80, "dd": -700, "fn": 2, "fnet": 50, "l": "2026-12-04", "t": 1}
    core, ext = PR.split({"v": 1, "kind": "le-live", "t": 1796600000, "ods": ods, "pc": {"running": True}})
    check("f. 'ods' rides the CORE post (the ext is full on the real PC)", core.get("ods") == ods and not any("ods" in (e.get("x") or {}) for e in ext), core)
    fat = {"v": 1, "kind": "le-live", "t": 1, "ods": ods, "df": {"x": "y" * 50}, "pc": {"running": True}}
    fit = PR._fit_core(json.loads(json.dumps(fat)), PR._size(fat) - 20)
    check("f. _fit_core drops 'ods' first (df kept)", "ods" not in fit and "df" in fit, fit)

    # ---- g. of_backfill
    import of_backfill as OB
    ln = OB.lastcall_line(None, now=dt.datetime(2026, 12, 7, 15, 0, tzinfo=dt.timezone.utc).timestamp())
    check("g. no 'nr' -> estimated 00:00 UTC = 19:00 ET, harvest by 21:00 ET", "estimated" in ln and "19:00 ET" in ln and "harvest by 21:00" in ln, ln)
    no_store = OB.diagnose(ls_remote=lambda: (0, b"abc\trefs/heads/of-days\n", b""), poll=lambda: (True, []), feed={"ods": ods})
    check("g. no branch of-store -> blocker on the PC side + the owner's one line", no_store["owner"].startswith("python -X utf8 -m engine.ofgitpush --signin")
          and no_store["git"]["of_store"] is False and no_store["ods"] == ods, no_store)
    has = OB.diagnose(ls_remote=lambda: (0, b"a\trefs/heads/of-store\nb\trefs/heads/of-days\n", b""), poll=lambda: (True, []), feed={})
    check("g. branch of-store there -> no owner step, the pull command named", has["owner"] is None and "--pull" in has["blocker"], has)

    # ---- h. of_oos_night + safety
    import of_oos_night as ON
    with tempfile.TemporaryDirectory() as td:
        write_day(td, "2026-12-07", up_day())
        out = os.path.join(td, "ds.json")
        said = []
        ds = ON.drivestack(td, say=said.append, out=out)
        check("h. of_oos_night.drivestack -> drivestack.json + a verdict line", ds and ds["verdict"] == "weak" and os.path.exists(out)
              and "POSEIDON drive-stack" in said[-1], (ds, said))
        check("h. no days -> None, no file", ON.drivestack(os.path.join(td, "none"), say=said.append, out=out + "x") is None
              and not os.path.exists(out + "x"))
    src = open(os.path.join(ROOT, "engine", "of_drivestack.py"), encoding="utf-8").read()
    mods = {n.module for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom) and n.module} | \
           {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    bad = [m for m in mods if any(x in m for x in ("ninjatrader", "live", "tradovate", "account", "arm", "order"))]
    check("h. safety: engine/of_drivestack imports nothing that can trade", not bad, bad)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
