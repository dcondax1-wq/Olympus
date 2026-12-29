"""night-1227: "Noise band practice" (engine/noise_lane.py) on a simulated NinjaTrader folder (engine.ninjatrader._FakeNT) fed with the
recorded NQ 5m bars (data/NQ_5m.csv, read only). Temp folders only, no network, nothing real can trade.
  a. every 2026 weekday, bar by bar, through the lane's own tick() and the adapter: the same trades (day, entry bar, side, stop, exit bar,
     trailed stop) as rule P in the reference (research/noise27/forward.py = tools/div_search.run_na); three days again from real feed FILES
  b. simulation only: real-looking names refused at the switch file, at the adapter and at the order file itself
  c. a restart in the middle of a trade, a missing bar, a late bar, a half day, the 15:55 flat, the KILL file, the phone FLATTEN, a busy
     account, 15:25-15:52 ET kept free, no entry after 15:00, and an error inside the lane never reaching the caller
  d. what it records: decision, order and fill times, ticks against the next 5m open, the stop's fill
  e. it neither reads nor writes the owner's pause; no real account's file changes; the names people see
    python -X utf8 -m tests.test_noise_lane [--quick]        (--quick: 2026 from November on)
"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import re
import sys
import tempfile
import time
from contextlib import redirect_stdout

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "research", "noise27")]

import div_search as REF  # noqa: E402  the reference rule
import forward as FWD  # noqa: E402

from engine import cme_calendar as CAL, noise_lane as L, ops_checks as OPS  # noqa: E402
from engine.ninjatrader import _FakeNT, nt_instrument  # noqa: E402

RES: list = []
COLS = ["time", "open", "high", "low", "close", "volume"]
DF = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))[COLS]
TT = DF["time"].to_numpy(np.int64)
REAL_NAMES = ("MFFUEVBLDR12345", "LFE0501234567890", "Sim101x", "MySim101", "Sim", "SimulationA", "Sim 101", "Sim101;Real", "DEMO123456", "")


def check(name, ok, info=""):
    RES.append((name, bool(ok)))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:900]}"), flush=True)


def at(day, h, m=0, s=0):
    return dt.datetime.fromisoformat(day).replace(hour=h, minute=m, second=s, tzinfo=L.ET).timestamp()


class MemFeed:
    """engine.noise_lane.Feed's four reads straight from the recorded bars (the year run). drop = bars this PC never got."""

    def __init__(self, nd, drop=()):
        self.nd, self.drop = nd, set(drop)

    def bars(self, now):
        a, b = np.searchsorted(TT, [now - 40 * 86400, now - 300 + 1e-6])
        d = DF.iloc[a:b]
        return (d[~d["time"].isin(self.drop)] if self.drop else d), "ok"

    def open_now(self, now):
        i = int(np.searchsorted(TT, now, side="right")) - 1
        return (int(TT[i]), float(DF["open"].iat[i])) if 0 <= now - TT[i] < 60 else None

    def contract(self, now):
        return nt_instrument("MNQ", dt.datetime.fromtimestamp(now, L.ET).date())

    def archive(self, root):
        return None


class Rig:
    """A temp repo root and a NinjaTrader folder played by _FakeNT, one clock."""

    def __init__(self, td, account="Sim101", on=True, files=False, drop=()):
        self.nd, self.root = os.path.join(td, "NinjaTrader 8"), os.path.join(td, "repo")
        os.makedirs(os.path.join(self.root, "data"), exist_ok=True)
        self.fake, self.now, self.ad = _FakeNT(self.nd), [0.0], None
        self.files = files
        self.feed = L.Feed(self.nd) if files else MemFeed(self.nd, drop)
        self.sent = []                                    # (ET hh:mm:ss, account, the order file's lines)
        self.race = False
        self.slip = 0.0                                   # points a market entry fills worse than the price
        self.cfg(on=on, account=account)
        do = self.fake._do

        def spy(line):
            f = line.split(";")
            self.sent.append((dt.datetime.fromtimestamp(self.now[0], L.ET).strftime("%H:%M:%S"), f[1], f[0], line))
            p = self.fake.price
            if f[0] == "CHANGE" and self.race:            # the resting stop filled a second before the move arrived
                self.race, o = False, self.fake.orders[f[10]]
                self.fake._fill(f[10], 1, o["stop"])
                os.utime(os.path.join(self.fake.out, f[10] + ".txt"), (self.now[0] - 1, self.now[0] - 1))
            if f[0] == "PLACE" and f[5] == "MARKET":
                self.fake.price = p + (self.slip if f[3] == "BUY" else -self.slip)
            do(line)
            self.fake.price = p
        self.fake._do = spy

    def p(self, name):
        return os.path.join(self.root, "data", name)

    def cfg(self, **kw):
        json.dump({"nt_folder": self.nd, **kw}, open(self.p(L.CFG_NAME), "w"))

    def S(self):
        return L.load_state(self.root)

    def wire(self, ad):
        ad._sleep = lambda s: (self.fake.process(), self.now.__setitem__(0, self.now[0] + s))

    def restart(self):
        """The process dies: its lock is freed by the OS, nothing else survives but the files."""
        if self.ad is not None:
            self.ad.release_lock()
        self.ad = None
        self.feed = L.Feed(self.nd) if self.files else MemFeed(self.nd, self.feed.drop)

    def tick(self, t):
        self.now[0] = float(t)
        if self.files:
            self.write_files(t)
        r = L.tick(now=float(t), root=self.root, ad=self.ad, feed=self.feed, clock=lambda: self.now[0], wire=self.wire)
        self.ad = r["ad"]
        self.fake.process()
        return r

    def write_files(self, t):
        """le_feed as LE_BarFeed writes it: 30 days of closed bars, the forming minute's open, the chart's contract."""
        d = os.path.join(self.nd, "le_feed")
        os.makedirs(d, exist_ok=True)
        a, b = np.searchsorted(TT, [t - 30 * 86400, t - 300 + 1e-6])
        if getattr(self, "_ab", None) != b:
            self._ab = b
            DF.iloc[a:b].to_csv(os.path.join(d, "MNQ_5m.csv"), index=False, header=False, lineterminator="\n")
            open(os.path.join(d, "MNQ_instrument.txt"), "w").write(nt_instrument("MNQ", dt.datetime.fromtimestamp(t, L.ET).date()))
        fo = MemFeed(None).open_now(t)
        if fo:
            open(os.path.join(d, "MNQ_1m_open.csv"), "w").write(f"{fo[0]},{fo[1]}\n")

    def bar(self, day, j, late=1.0, inside=True):
        """Bar j of the session: it opens (the lane looks `late` s after: bar j-1 just closed), then its low / high, then its close."""
        t = at(day, 9, 30) + 300 * j
        i = int(np.searchsorted(TT, t))
        if i >= len(TT) or TT[i] != t:
            self.tick(t + late)
            return
        o, h, lo, c = (float(DF[k].iat[i]) for k in ("open", "high", "low", "close"))
        self.fake.move(o)
        self.tick(t + late)
        if inside:
            self.fake.move(lo)
            self.fake.move(h)
            self.tick(t + 150)
        self.fake.move(c)

    def run(self, day, j0=0, j1=77):
        for j in range(j0, j1 + 1):
            self.bar(day, j)

    def day(self, day):
        self.tick(at(day, 9, 28))
        self.run(day)
        self.tick(at(day, 16, 0, 2))
        self.tick(at(day, 16, 6, 2))
        return [t for t in self.S()["trades"] if t["day"] == day]


def reference(since, days=None):
    B = REF.D()
    return [{"day": B.days[w["k"]], "j": w["j"], "d": w["dir"], "stop": float(w["stop0"]), "exit_j": int(w["exit_j"]), "exit": w["exit"],
             "px": float(w["exit_px"]), "open_exit": float(B.O[w["k"], w["exit_j"]]), "entry": float(w["entry"])}
            for w in REF.run_na(FWD.P, B=B) if B.days[w["k"]] >= since and (days is None or B.days[w["k"]] in days)]


def key(t):
    return (t["day"], t["j"], t["d"], round(t["stop"], 4), t["exit_j"])


def mine(T):
    return [{"day": t["day"], "j": t["j"], "d": t["d"], "stop": t["stop_raw0"], "exit_j": t.get("exit_j"), "kind": t.get("kind"), "raw": t["stop_raw"],
             "slip": t.get("slip_ticks")} for t in T if t["status"] == "closed" and t.get("filled")]


def same(name, M, R):
    bad = [x for x in zip([key(t) for t in M], [key(t) for t in R]) if x[0] != x[1]]
    check(name + f": {len(R)} trades, the same day, entry bar, side, stop and exit bar", len(M) == len(R) and not bad,
          (len(M), len(R), bad[:3], sorted({key(t) for t in M} ^ {key(t) for t in R})[:6]))
    # the trailed stop at the exit: the reference books min(open, stop) - 1 tick (long), so its stop is known when the bar did not gap
    diff = [(key(m), m["raw"], r["px"]) for m, r in zip(M, R) if r["exit"] == "STOP" and (r["open_exit"] - m["raw"]) * r["d"] > 0
            and abs(r["px"] + r["d"] * .25 - m["raw"]) > 1e-6]
    n = sum(1 for m, r in zip(M, R) if r["exit"] == "STOP" and (r["open_exit"] - m["raw"]) * r["d"] > 0)
    if n:
        check(name + f": the trailed stop is the reference's on all {n} stop exits it can be read from", not diff, diff[:3])
    check(name + ": the same ones ran to the 15:55 flat", [m["kind"] for m in M] == [{"EOD": "FLAT"}.get(r["exit"], r["exit"]) for r in R],
          [(key(m), m["kind"], r["exit"]) for m, r in zip(M, R) if {"EOD": "FLAT"}.get(r["exit"], r["exit"]) != m["kind"]][:4])


# ------------------------------------------------------------------------------------------------ a. the rule
def part_a(quick):
    check("a. the reference is the frozen rule P", FWD.code() == FWD.FROZEN)
    since = "2026-11-01" if quick else "2026-01-01"
    R = reference(since)
    last = str(dt.datetime.fromtimestamp(int(TT[-1]), L.ET).date())
    days = [str(x.date()) for x in pd.date_range(since, last) if x.weekday() < 5]
    full = set(REF.D().days)
    T, extra, t0, sent = [], [], time.time(), []
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        for day in days:
            got = rig.day(day)
            (T if day in full else extra).extend(got)
            sent += [(day, *x) for x in rig.sent]
            rig.sent.clear()
        S = rig.S()
        kept = [t for t in L.all_trades(rig.root) if t.get("filled")]
        left = [n for n in os.listdir(os.path.join(rig.nd, "outgoing")) if n.endswith("_Position.txt") and "FLAT" not in
                open(os.path.join(rig.nd, "outgoing", n)).read()]
    print(f"      {len(days)} weekdays, {len(sent)} order lines, {time.time() - t0:.0f} s", flush=True)
    same(f"a. {since} to {last}", mine(T), R)
    check("a. nothing was refused or left open", len(mine(T)) == len(T) and not left and rig.ad is None and not L._open_trades(S),
          ([t for t in T if t["status"] != "closed" or not t.get("filled")][:2], left))
    check("a. every trade stays on file while the state keeps only the last ones", [t["id"] for t in kept] == [t["id"] for t in T + extra] and
          len(S["trades"]) <= L.KEEP, (len(kept), len(T), len(S["trades"])))
    half = [d for d in days if d not in full]
    ex = sorted({t["day"] for t in extra})
    print(f"      days outside the reference's full sessions: {', '.join(half)}; the lane traded on: {', '.join(ex) or 'none'}", flush=True)
    check("a. outside them it trades no holiday and no half day (only a normal day whose recorded bars stop early)",
          all(CAL.early_close(d) is None and not CAL.full_closure(d) for d in ex), ex)
    check("a. every line names the Sim account or its own order id", all(x[2] in ("Sim101", "") for x in sent), sent[:2])
    check("a. fills at the next 5m open = 0 ticks against the paper log's price", all(t["slip_ticks"] == 0 for t in T), [t.get("slip_ticks") for t in T][:9])
    in_q = [x for x in sent if "15:25:00" <= x[1] < "15:52:00"]
    check(f"a. 15:25-15:52 ET all year: only the 15:30 check's stop moves went out ({len(in_q)})",
          in_q and all(x[3] == "CHANGE" and x[1] < "15:32:00" for x in in_q), [x for x in in_q if x[3] != "CHANGE" or x[1] >= "15:32:00"][:3])
    entries = [x[1] for x in sent if ";MARKET;" in x[4]]
    check("a. no entry before 10:00 or after the 15:00 check", entries and min(entries) >= "10:00:00" and max(entries) < "15:00:31", (min(entries), max(entries)))
    check("a. a model stop between two ticks rests where the same prices touch it", [L.grid(25010.13, 1), L.grid(25010.13, -1), L.grid(25010.25, 1),
          L.grid(25010.25, -1)] == [25010.0, 25010.25, 25010.25, 25010.25])
    for sg, far in ((4.0, 10.0), (80.0, 20.0)):            # no 2026 trade is this close to its line, so the floor is checked by hand
        S, t = {"day": "2026-12-10"}, {"O": np.array([25000.] * 6), "C": np.array([25000.] * 5 + [25000. + sg + 1]), "VW": np.array([25000.] * 6)}
        up = L._signal(S, {"account": "Sim101"}, {"sig": [sg] * 78, "pc": 25000.}, t, 5, 0, 0, MemFeed(None))
        t["C"][5] = 25000. - sg - 1
        dn = L._signal(S, {"account": "Sim101"}, {"sig": [sg] * 78, "pc": 25000.}, t, 5, 0, 0, MemFeed(None))
        check(f"a. sigma {sg:.0f}: the stop is at least {far:.0f} points from the entry", up["est"] - up["stop"] == far == dn["stop"] - dn["est"], (up, dn))
    three = ("2026-10-27", "2026-12-10", "2026-12-14")
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td, files=True)
        T = [t for d in three for t in rig.day(d)]
    same("a. from real feed files (LE_BarFeed's), three days incl. the Monday after the December roll", mine(T), reference(three[0], three))


# ------------------------------------------------------------------------------------------------ b. simulation only
def part_b():
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        day = "2026-12-10"                                 # a short at 11:00, 12:00 and 12:30
        bad = []
        for a in REAL_NAMES[:-1]:                          # "" in the file = the default Sim account
            rig.cfg(on=True, account=a, armed=True, confirm="I UNDERSTAND", sim=True, force=True)
            c = L.load_cfg(rig.root)
            r = rig.tick(at(day, 11, 0, 1))
            if c["on"] or not c["refused"] or "off" not in r or rig.ad is not None:
                bad.append(a)
        check("b. the switch file with a real-looking account: refused, whatever else the file says", not bad and not rig.sent, bad)
        check("b. ... and it writes nothing", sorted(os.listdir(os.path.join(rig.root, "data"))) == [L.CFG_NAME], os.listdir(os.path.join(rig.root, "data")))
        said = [L.set_switch(True, a, rig.root) for a in REAL_NAMES[:-1]]
        check("b. --sim on refuses them and says why", all(not ok and "not a NinjaTrader simulation account" in m for ok, m in said), said[:2])
        os.environ["LE_NT_LIVE"] = os.environ["NINJATRADER_ACCOUNT"] = REAL_NAMES[0]
        try:
            rig.cfg(on=True)
            check("b. the environment cannot name an account either", L.load_cfg(rig.root)["account"] == "Sim101" and L.make_adapter(
                L.load_cfg(rig.root), rig.root, rig.nd).account == "Sim101")
        finally:
            del os.environ["LE_NT_LIVE"], os.environ["NINJATRADER_ACCOUNT"]
        made = []
        for a in REAL_NAMES:
            try:
                L.make_adapter({"account": a}, rig.root, rig.nd)
                made.append(a)
            except ValueError:
                pass
        check("b. no adapter is ever made for one (no lock file either)", not made and all(
            n.startswith("Sim101") for n in os.listdir(os.path.join(rig.nd, "le_locks"))), made)
    with tempfile.TemporaryDirectory() as td:              # the second gate: the name turns real AFTER everything was accepted
        rig = Rig(td)
        for a in REAL_NAMES:
            ad = L.make_adapter({"account": "Sim101"}, rig.root, rig.nd, clock=lambda: at(day, 11, 0, 1))
            rig.wire(ad)
            ad.account = a
            for act in ({"side": "buy", "qty": 1, "stop": 26000, "target": 30000, "entry": 26500, "entry_t": int(at(day, 11))},):
                r = ad.send(act)
                w = ad._write_oif([f"PLACE;{a};MNQ 12-26;BUY;1;MARKET;0;0;DAY;;LEX1;;"], "x")
                c = ad._write_oif([f"CLOSEPOSITION;{a};MNQ 12-26;;;;;;;;;;"], "x")
                if r.get("ok") or w.get("ok") or c.get("ok") or "simulation account" not in w["error"] + ("simulation account" if not a else ""):
                    made.append((a, r, w))
            ad.release_lock()
        check("b. the order file itself: refused again right before it would be written", not made and not rig.sent and not os.listdir(rig.fake.inc), made[:2])
        ad = L.make_adapter({"account": "Sim101"}, rig.root, rig.nd, clock=lambda: at(day, 11, 0, 1))
        ad._global_kill = True
        w = ad._write_oif(["FLATTENEVERYTHING;;;;;;;;;;;;"], "x")
        check("b. the all-accounts command is never sent", not w["ok"] and "never used" in w["error"], w)
        w = ad._write_oif(["PLACE;MFFUEVBLDR12345;MNQ 12-26;BUY;1;MARKET;0;0;DAY;;LEX1;;"], "x")
        check("b. a line that names another account is refused on the Sim adapter too", not w["ok"] and not os.listdir(rig.fake.inc), w)
        ad.release_lock()
    with tempfile.TemporaryDirectory() as td:              # an edited state file
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 18)
        S = rig.S()
        check("b. (a trade is open for the next check)", len(L._open_trades(S)) == 1, S["trades"])
        S["trades"][-1]["account"] = REAL_NAMES[0]
        L.save_state(S, rig.root)
        rig.restart()
        n = len(rig.sent)
        try:
            rig.bar(day, 23)
            err = None
        except ValueError as e:
            err = str(e)
        check("b. a state file edited to a real account: refused, nothing sent", err and "simulation" in err and len(rig.sent) == n, (err, rig.sent[n:]))


# ------------------------------------------------------------------------------------------------ c. the bad days
def part_c():
    R = {d: reference(d, (d,)) for d in ("2026-10-27", "2026-10-30", "2026-12-10", "2026-12-17")}
    day = "2026-12-17"                                     # long at 10:00, held to 15:55, the stop moved up on the way
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 20)
        one = rig.S()["trades"][-1]
        rig.restart()                                      # dead from 11:15 to 13:21: four checks missed
        for j in range(21, 46):
            i = int(np.searchsorted(TT, at(day, 9, 30) + 300 * j))
            rig.fake.move(float(DF["low"].iat[i]))
        n = len(rig.sent)
        rig.bar(day, 46)
        up = rig.sent[n:]
        rig.run(day, 47)
        rig.tick(at(day, 16, 0, 2))
        T = rig.S()["trades"]
        same("c. restart in the middle of a trade", mine(T), R[day])
        check("c. ... the first run back moves the stop to where the missed checks put it, no second entry",
              [x[2] for x in up] == ["CHANGE"] and T[-1]["stop_now"] > one["stop_now"] and sum(";MARKET;" in x[3] for x in rig.sent) == 1, up)
    with tempfile.TemporaryDirectory() as td:              # the process dies between the order file and the state save
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 5)
        keep = L.save_state
        calls = []

        def once(S, root):
            calls.append(1)
            if len(calls) == 1:
                return keep(S, root)                       # the write-ahead save of _send; the one after the order is lost
            raise OSError("power cut")
        L.save_state = once
        try:
            rig.bar(day, 6, inside=False)
        except OSError:
            pass
        finally:
            L.save_state = keep
        st = rig.S()["trades"][-1]["status"]
        rig.ad = None
        from engine.ninjatrader import _ADAPTERS
        for a in list(_ADAPTERS):
            if a.state_path.startswith(rig.root):
                a.release_lock()
        rig.run(day, 6)
        T = rig.S()["trades"]
        check("c. a crash right after the order went out: found again, one entry only", st == "sending" and len(T) == 1 and T[0]["status"] == "closed"
              and T[0]["kind"] == "FLAT" and sum(";MARKET;" in x[3] for x in rig.sent) == 1, (st, T))
    day = "2026-12-10"                                     # shorts at 11:00, 12:00, 12:30 (the last one to 15:55)
    with tempfile.TemporaryDirectory() as td:              # a bar that never came: 11:20
        rig = Rig(td, drop=[int(at(day, 11, 20))])
        T = rig.day(day)
        check("c. missing bar: the open trade keeps its stop, no new trade after the hole", [t["j"] for t in T] == [17] and T[0]["kind"] == "STOP", T)
        check("c. ... and it says so", any("5-minute bar is missing at the 12:00 check" in n["text"] for n in rig.S()["log"]), rig.S()["log"])
    with tempfile.TemporaryDirectory() as td:              # the same bar, two hours late
        rig = Rig(td, drop=[int(at(day, 11, 20))])
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 47)
        rig.feed.drop = set()
        rig.run(day, 48)
        T = rig.S()["trades"]
        late = [t for t in T if t["status"] == "refused"]
        check("c. the hole filled later: the missed checks are not chased, the next check trades",
              [t["j"] for t in T if t.get("filled")][:1] == [17] and all("not chased" in t["why"] for t in late) and late
              and all(t["j"] >= 47 for t in T if t.get("filled") and t["j"] != 17), [(t["j"], t["status"], t.get("why")) for t in T])
    with tempfile.TemporaryDirectory() as td:              # yesterday's session has a hole
        rig = Rig(td, drop=[int(at("2026-12-09", 15, 55))])
        T = rig.day(day)
        check("c. yesterday's close is missing: no trading today, said why", not T and "close of 2026-12-09 is missing" in L.status_text(rig.root),
              L.status_text(rig.root))
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        T = rig.day("2026-11-27") + rig.day("2026-11-26")
        check("c. half day (the day after Thanksgiving) and a holiday session: no trade, no order", not T and not rig.sent and "half day" in
              L.status_text(rig.root), T)
    day = "2026-10-30"                                     # the second short is stopped out at 15:50, inside the quiet window
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        T = rig.day(day)
        same("c. stop hit (the last one at 15:50)", mine(T), R[day])
        check("c. ... the resting stop did it: nothing was sent after 15:32", max(x[0] for x in rig.sent) < "15:32:00", rig.sent[-2:])
    day = "2026-10-27"
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        T = rig.day(day)
        same("c. 15:55 flat, entered at the 15:00 check", mine(T), R[day])
        z = rig.sent[-1]
        check("c. ... closed at 15:55:01 with one close order, position flat", z[2] == "CLOSEPOSITION" and z[0].startswith("15:55:0") and
              not any(q[0] for q in rig.fake.pos.values()), z)
    day = "2026-12-17"
    with tempfile.TemporaryDirectory() as td:              # the KILL file mid-trade
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 30)
        open(rig.p(L.KILL_NAME), "w").close()
        rig.run(day, 31, 40)
        T = rig.S()["trades"]
        check("c. KILL file: the open trade is closed at once, nothing new", T[0]["kind"] == "CLOSED" and T[0]["exit_j"] == 31 and len(T) > 1
              and all("KILL file" in t["why"] and not t.get("filled") for t in T[1:]) and rig.sent[-1][2] == "CLOSEPOSITION" and L.loop_should_stop(rig.root, rig.ad, rig.now[0]) == "off", T)
        check("c. ... and no order while it is there", not [t for t in rig.day("2026-12-18") if t.get("filled")])
    with tempfile.TemporaryDirectory() as td:              # the phone FLATTEN of the practice lanes, pressed inside the keep-alive window
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 73)
        json.dump({"t": int(at(day, 15, 38)), "day": day}, open(rig.p("of_lane_flatten.json"), "w"))
        n = len(rig.sent)
        for t in range(int(at(day, 15, 38)), int(at(day, 15, 52)), 20):
            rig.tick(t)
        before = rig.sent[n:]
        rig.tick(at(day, 15, 52, 1))
        T = rig.S()["trades"]
        check("c. FLATTEN at 15:38: nothing is sent until 15:52, then it closes", not before and rig.sent[-1][2] == "CLOSEPOSITION" and
              T[-1]["status"] == "closed", (before, rig.sent[-1]))
    with tempfile.TemporaryDirectory() as td:              # restart inside the window with the 15:30 move missed
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 71)
        rig.restart()
        n = len(rig.sent)
        for t in range(int(at(day, 15, 34)), int(at(day, 15, 52)), 30):
            rig.tick(t)
        before = rig.sent[n:]
        w = rig.ad._write_oif(["PLACE;Sim101;MNQ 03-27;BUY;1;MARKET;0;0;DAY;;LEX1;;"], "x")
        rig.ad.clock = lambda: at(day, 15, 40)
        w2 = rig.ad._write_oif(["PLACE;Sim101;MNQ 03-27;BUY;1;MARKET;0;0;DAY;;LEX1;;"], "x")
        rig.ad.clock = lambda: rig.now[0]
        check("c. a restart at 15:34: silent until 15:52", not before and not w2["ok"] and not w["ok"], (before, w, w2))
    day = "2026-12-10"
    with tempfile.TemporaryDirectory() as td:              # another lane is switched on for the same Sim account
        rig = Rig(td)
        json.dump({"on": True, "account": "Sim101"}, open(rig.p("blitz_lane.json"), "w"))
        T = rig.day(day)
        check("c. busy account (another lane is set to it): refused in plain words, nothing sent", T and all(t["status"] == "refused" and
              "another practice lane is set to Sim101" in t["why"] for t in T) and not rig.sent, T)
        ok, msg = L.set_switch(True, "Sim101", rig.root)
        check("c. ... the switch refuses it too; another Sim account is fine", not ok and "busy" in msg and L.set_switch(True, "Sim103", rig.root)[0], msg)
        json.dump({"on": True}, open(rig.p("of_lane.json"), "w"))
        check("c. ... the order-flow lane's default account counts", not L.set_switch(True, "Sim102", rig.root)[0])
        json.dump({"until": time.time() + 86400, "label": "x", "keepalive": True}, open(rig.p("entry_pause.json"), "w"))
        check("c. ... while the owner's pause holds, a lane that is only set to it does not count", L.busy("Sim101", rig.nd, rig.root) is None
              and L.busy("Sim102", rig.nd, rig.root) is None, (L.busy("Sim101", rig.nd, rig.root), L.busy("Sim102", rig.nd, rig.root)))
        json.dump({"account": "Sim101", "legs": [{"status": "protected"}]}, open(rig.p("ninjatrader_state_blitzlane.json"), "w"))
        check("c. ... but one with a trade open on it does", "trade open" in (L.busy("Sim101", rig.nd, rig.root) or ""), L.busy("Sim101", rig.nd, rig.root))
    if os.name == "nt":
        return                                             # (the lock below is taken the POSIX way)
    with tempfile.TemporaryDirectory() as td:              # another process holds NinjaTrader's lock of that account
        rig = Rig(td)
        import fcntl
        os.makedirs(os.path.join(rig.nd, "le_locks"))
        fh = open(os.path.join(rig.nd, "le_locks", "Sim101.lock"), "a+")
        fcntl.flock(fh, fcntl.LOCK_EX)
        T = rig.day(day)
        check("c. busy account (its lock is held): refused, nothing sent", T and all("lock" in t["why"] for t in T) and not rig.sent, T)
        fh.close()
        check("c. ... free again the next day: it trades", [t for t in rig.day("2026-12-11") if t.get("filled")])


def part_c_errors():
    boom = {}

    def bad(*a, **k):
        raise RuntimeError("boom")
    keep = L.kick
    try:
        L.kick = bad
        boom["kick"] = OPS.noise_lane_kick(time.time())
        sys.modules["engine.noise_lane"] = None            # the module cannot even be imported
        import engine as pkg
        del pkg.noise_lane
        boom["import"] = OPS.noise_lane_kick(time.time())
    finally:
        L.kick = keep
        sys.modules["engine.noise_lane"] = L
        import engine as pkg
        pkg.noise_lane = L
    check("c. an error inside the lane, or a lane that cannot be imported, ends in the hook", boom == {"kick": "error RuntimeError",
          "import": "error ModuleNotFoundError"} or all(str(v).startswith("error ") for v in boom.values()), boom)
    src = open(os.path.join(ROOT, "engine", "ops_checks.py"), encoding="utf-8").read()
    check("c. one line calls it, only in the scheduled run", len(re.findall(r"^\s+noise_lane_kick\(now\)", src, re.M)) == 1)
    others = [f for f in os.listdir(os.path.join(ROOT, "engine")) if f.endswith(".py") and f not in ("noise_lane.py", "ops_checks.py", "book_lane.py")
              and "noise_lane" in open(os.path.join(ROOT, "engine", f), encoding="utf-8").read()]
    check("c. nothing else in engine/ uses it (the live loop does not know it)", not others, others)
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        t, n = [at("2026-12-10", 12)], [0]

        def step(**k):
            n[0] += 1
            raise RuntimeError("boom")
        why = L.loop(rig.root, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s), tick_fn=step, max_runs=5)
        beat = json.load(open(rig.p(L.RUN_NAME)))
        check("c. its own runner survives errors and keeps the last one for --sim status", n[0] == 5 and why is None and "boom" in beat["err"]
              and "boom" in L.status_text(rig.root), beat)
        lk = L.run_lock(rig.root)
        check("c. one runner only", L.loop(rig.root, max_runs=1) == "already running")
        lk.close()
    with tempfile.TemporaryDirectory() as td:
        rig, started = Rig(td), []

        def k(h, m, day="2026-12-10", **cfg):
            rig.cfg(**{"on": True, "account": "Sim101", **cfg})
            for f in (L.START_NAME, L.RUN_NAME):
                if os.path.exists(rig.p(f)):
                    os.remove(rig.p(f))
            return L.kick(at(day, h, m), rig.root, popen=lambda a, **kw: started.append(a))
        got = [k(9, 0), k(9, 26), k(15, 10), k(11, 0, on=False), k(11, 0, account=REAL_NAMES[0]), k(11, 0, day="2026-12-12"), k(11, 0, on="yes")]
        check("c. started 09:25-15:05 ET on weekdays, only while on and only for a Sim account", got[:4] == [None, "started", "too late today", "off"]
              and "not a NinjaTrader simulation account" in got[4] and got[5:] == [None, "off"] and len(started) == 1
              and started[0][-2:] == ["engine.noise_lane", "loop"], (got, started))
        k(11, 0)
        check("c. never started twice", L.kick(at("2026-12-10", 11, 1), rig.root, popen=bad) == "starting")
        os.remove(rig.p(L.CFG_NAME))
        check("c. never set up = off", L.kick(at("2026-12-10", 11, 1), rig.root, popen=bad) == "off" and L.load_cfg(rig.root)["on"] is False)


def part_seed():
    """Switched on once by itself: only on a listed, free Sim account, never over an OFF, never twice."""
    from engine import broker_balance as BB
    real, now, started = BB.read, at("2026-12-29", 9, 26), []
    names = {"n": [REAL_NAMES[0], "SIM-MFFU-1", "Playback101"]}
    BB.read = lambda folder=None, now=None, **k: {"ok": True, "rows": {n: {"fresh": n != "Sim109"} for n in names["n"]}}
    try:
        with tempfile.TemporaryDirectory() as td:
            rig = Rig(td)
            for f in (L.CFG_NAME, L.SEED_NAME):
                if os.path.exists(rig.p(f)):
                    os.remove(rig.p(f))

            def k(t=now):
                for f in (L.START_NAME, L.RUN_NAME):
                    if os.path.exists(rig.p(f)):
                        os.remove(rig.p(f))
                return L.kick(t, rig.root, popen=lambda a, **kw: started.append(a), nd=rig.nd)
            check("s. real accounts and look-alikes only: never switched on, nothing written", k() == "off" and not os.path.exists(rig.p(L.CFG_NAME))
                  and not os.path.exists(rig.p(L.SEED_NAME)) and not started and L.tiny(rig.root) is None)
            names["n"] += ["Sim109", "Sim101", "Sim102"]
            json.dump({"on": True, "account": "Sim101"}, open(rig.p("blitz_lane.json"), "w"))
            check("s. after 15:05 or on a weekend: not today", k(at("2026-12-29", 15, 6)) == "off" and k(at("2027-01-02", 11)) is None and not started)
            open(rig.p(L.NO_SEED), "w").close()
            check("s. the 'never' file holds", k() == "off")
            os.remove(rig.p(L.NO_SEED))
            check("s. a free listed Sim account: on by itself, and started", k() == "started" and L.load_cfg(rig.root)["on"] is True
                  and L.load_cfg(rig.root)["account"] == "Sim102" and len(started) == 1, L.load_cfg(rig.root))
            t = L.tiny(rig.root)
            check("s. the PC's post gets numbers only, small", t["on"] == 1 and t["n"] == 0 and len(json.dumps(t)) < 130 and "Sim" not in json.dumps(t), t)
            L.set_switch(False, root=rig.root)
            check("s. switched off stays off", k() == "off" and L.load_cfg(rig.root)["on"] is False)
            os.remove(rig.p(L.CFG_NAME))
            check("s. never switched on by itself twice", k() == "off" and not os.path.exists(rig.p(L.CFG_NAME)))
    finally:
        BB.read = real


# ------------------------------------------------------------------------------------------------ d. + e.
def part_d():
    day = "2026-10-27"                                     # long 11:00 (stopped 13:55), long 15:00 (flat 15:55)
    with tempfile.TemporaryDirectory() as td:
        rig = Rig(td)
        rig.slip = 0.75                                    # every market entry fills 3 ticks worse
        # what the owner's pause and the real accounts have on disk: the lane must neither obey nor touch any of it (his KILL SWITCH is the
        # one thing it obeys: tests/test_w27_bot_ready.py b)
        mine_ = {"data/entry_pause.json": {"until": at(day, 23), "label": "tonight"}, "trading_off.json": {"until": "2027-01-05"}, "data/live_state.json":
                 {"kill": False, "running": False}, "data/ninjatrader_state.json": {"legs": []}, "data/keepalive.json": {"on": True}}
        for n, o in mine_.items():
            json.dump(o, open(os.path.join(rig.root, n), "w"))
        T = rig.day(day)
        a, b = T
        i = int(np.searchsorted(TT, at(day, 11)))
        check("d. entry: signal close, decision, order and fill times", a["signal_t"] == at(day, 11) and a["signal_px"] == float(DF["close"].iat[i - 1])
              and a["decided_t"] == at(day, 11, 0, 1) and a["sent_t"] >= a["decided_t"] and a["ack_t"] >= a["sent_t"] and a["fill_t"] >= a["ack_t"]
              and a["fill_t"] - a["decided_t"] < 5, {k: a.get(k) for k in ("signal_t", "decided_t", "sent_t", "ack_t", "fill_t")})
        check("d. entry: 3 ticks worse than the next 5m open", a["open_next"] == float(DF["open"].iat[i]) and a["open_final"] and
              a["fill_px"] == a["open_next"] + .75 and a["slip_ticks"] == 3.0 and b["slip_ticks"] == 3.0, a)
        check("d. stop: its fill price, time, ticks and every move", a["kind"] == "STOP" and a["stop_fill_px"] == a["stop_now"] and a["stop_slip_ticks"] == 0
              and a["stop_fill_t"] and a["moves"] and [m[2] for m in a["moves"]] == sorted(m[2] for m in a["moves"]), a)
        check("d. the 15:55 close has no fill price of its own: marked estimated", b["kind"] == "FLAT" and b["exit_est"] is True and
              b["exit_px"] == float(DF["open"].iat[int(np.searchsorted(TT, at(day, 15, 55)))]), b)
        st = L.status_text(rig.root)
        check("d. the status line gives the entry cost next to what the paper log assumes", "Entry cost: +3.0 ticks on average" in st and "assumes 4" in st, st)
        check("e. the owner's pause and trading_off do not stop fake money, and are not touched", len(T) == 2 and all(
            json.load(open(os.path.join(rig.root, n))) == o for n, o in mine_.items()))
        left = sorted(set(os.listdir(os.path.join(rig.root, "data"))) - {os.path.basename(n) for n in mine_})
        check("e. it writes only its own files", all(n.startswith("noise_lane") for n in left) and os.listdir(os.path.join(rig.root, "logs"))
              == ["noise_lane_orders.log"], left)
        from engine.argus.beats import read_legs
        from engine.autoupdate import accounts_flat_reason
        json.dump({"legs": [{"status": "protected", "instrument": "MNQ 12-26", "qty": 1, "filled": 1}]}, open(rig.p(L.NT_STATE_NAME), "w"))
        check("e. an open practice trade never keeps a hung live bot from being restarted; the PC watch still knows it",
              accounts_flat_reason(rig.root) is None and len(read_legs(rig.root, time.time())["legs"]) == 1)
        words = [st, L.set_switch(True, "Sim104", rig.root)[1], L.set_switch(False, None, rig.root)[1], L.NAME] + [n["text"] for n in rig.S()["log"]]
        json.dump({"on": True, "account": "Sim101"}, open(rig.p("blitz_lane.json"), "w"))
        words += [L.set_switch(True, "Sim101", rig.root)[1], L.busy("Sim101", rig.nd, rig.root), L.sim_problem("X")]
        buf = io.StringIO()
        with redirect_stdout(buf):
            try:
                L.main(["--help"])
            except SystemExit:
                pass
        words.append(buf.getvalue())
        check('e. people read "Noise band practice", never another bot\'s hidden name', all("blitz" not in w.lower() for w in words)
              and sum("Noise band practice" in w for w in words) >= 5, words)
    with tempfile.TemporaryDirectory() as td:              # the bar file is written 12 s late at the 11:00 check
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 17)
        rig.bar(day, 18, late=12)
        a = rig.S()["trades"][-1]
        check("d. a bar 12 s late is still traded and the delay is on record", a["status"] == "open" and a["decided_t"] - a["signal_t"] == 12, a)
    with tempfile.TemporaryDirectory() as td:              # the stop fills while its move is on the way
        rig = Rig(td)
        rig.tick(at(day, 9, 28))
        rig.run(day, 0, 23)
        rig.race = True
        rig.bar(day, 24, inside=False)                     # 11:30: the first move of the 11:00 long
        rig.bar(day, 25, inside=False)
        a = next(t for t in rig.S()["trades"] if t["j"] == 17)
        check("d. a stop that fills while a move is on its way is measured against the stop that was resting", not rig.race and a["kind"] == "STOP"
              and a["moves"] and a["stop_slip_ticks"] == 0 and a["stop_fill_px"] == a["moves"][-1][1] and at(day, 11, 30) <= a["stop_fill_t"] < at(day, 11, 30, 2), a)
        z = L.session(MemFeed(None).bars(at(day, 12))[0].assign(volume=0.0), at(day, 12), at(day, 9, 30))
        check("d. a feed without volume gives no bars (no VWAP, no trade)", z["n"] == 0)
    with tempfile.TemporaryDirectory() as td:              # the runner itself, second by second, started at 14:50
        rig, t = Rig(td), [at(day, 14, 50)]
        naps = []

        def sleep(s):
            naps.append(s)
            t[0] += s
            rig.now[0] = t[0]
            i = int(np.searchsorted(TT, t[0], side="right")) - 1
            k = min(3, int((t[0] - TT[i]) // 75))
            rig.fake.move(float(DF[("open", "low", "high", "close")[k]].iat[i]))
            rig.fake.process()
        rig.now[0] = t[0]
        why = L.loop(rig.root, clock=lambda: t[0], sleep=sleep, tick_fn=lambda now, root, ad, feed: L.tick(
            now=now, root=root, ad=ad, feed=feed or rig.feed, clock=lambda: rig.now[0], wire=rig.wire))
        T = rig.S()["trades"]
        got = [x for x in T if x.get("filled")]
        end = dt.datetime.fromtimestamp(t[0], L.ET).strftime("%H:%M")
        check("d. the runner from 14:50: earlier signals not chased, the 15:00 one traded, flat 15:55, stops by itself at 16:06 and frees the account",
              [x["j"] for x in got] == [65] and got[0]["kind"] == "FLAT" and got[0]["decided_t"] - got[0]["signal_t"] <= 1 and why == "done for today"
              and end == "16:06" and set(naps) == {1.0, 5.0} and not L._B._lock_held("Sim101", rig.nd) and L.run_lock(rig.root), (got, why, end, set(naps)))
    src = open(os.path.join(ROOT, "engine", "noise_lane.py"), encoding="utf-8").read()
    code = src.split('"""', 2)[2]
    k0 = code.index("def killed(")
    kill = code[k0:code.index("\ndef ", k0)]               # the one look at the live bot's file: is his KILL SWITCH on (read only)
    check("e. the code never imports or names the pause, the keep-alive or the live state (but his KILL SWITCH, read only)", not re.search(
        r"entry_pause|trading_off|import keepalive|keepalive\.|live_state|\"armed\"|LIVE_PHRASE|allow_account", code.replace(kill, ""))
        and kill.count("live_state") == 1 and set(re.findall(r'\.get\("(\w+)"', kill)) == {"kill"} and not re.search(r"_wj|write|open\(", kill))
    import subprocess
    r = subprocess.run(["git", "check-ignore", "data/noise_lane.json", "data/noise_lane_kill", "data/noise_lane_nt.json", "logs/noise_lane_orders.log"],
                       cwd=ROOT, capture_output=True, text=True)
    check("e. its files are never committed", len(r.stdout.split()) == 4 or r.returncode == 128, r.stdout)


def main() -> int:
    quick = "--quick" in sys.argv
    for f in (part_b, part_c, part_c_errors, part_seed, part_d):
        f()
    part_a(quick)
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)} of {len(RES)} passed" + (f"; FAILED: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
