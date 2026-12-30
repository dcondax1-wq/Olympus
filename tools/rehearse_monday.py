"""REHEARSAL of the keep-alive day Mon 2026-12-28 (wave 12-26, lane q-monday). SIMULATION ONLY: a temp PC, a simulated
NinjaTrader (engine.ninjatrader._FakeNT) and made-up account names; no phone message, no order, no command leaves this machine.

What it does: the REAL LiveBot (engine/live.py) runs his five accounts through that Monday the way START_BOT.bat leaves them (the
same functions tools/rehearse_day.py uses: accounts added, armed by the typed phrase inside the simulation, the phrase's keep-alive
consent, the pause to Jan 5 with "keepalive": true), with the real last fills (tools/web_public/nq/week_review.json, clock[]).
Price: the recorded NQ bars of Mon 2026-12-21 (TradingView CME export in data/), moved 7 days: a stand-in, not a forecast.
The bot polls at :02 and :32 of every minute, as on the PC. Then every way the day can go wrong, one scenario each.

    python -X utf8 tools/rehearse_monday.py                       every scenario
    python -X utf8 tools/rehearse_monday.py --only normal,late_1540 [-v]
    python -X utf8 tools/rehearse_monday.py --patched             the same on a temporary copy with the proposed engine patch
    python -X utf8 tools/rehearse_monday.py --json research/wave1226/q-monday-runs.json
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

from tools import rehearse_day as RD  # noqa: E402

DAY, SRC_DAY = "2026-12-28", "2026-12-21"
SHIFT = 7 * 86400
NR25_2 = "MFFUEVRPDEOD25K-RH06"                 # made up: the second Rapid EOD 25K
KEYS = ["lit", "atlas", "rapid", "rapid2", "x:b25k_2"]
NAME = {"lit": "Builder 50K", "atlas": "ATLAS 25K funded", "rapid": "Rapid EOD 25K", "rapid2": "Rapid EOD 25K #2",
        "x:b25k_2": "Builder 25K #2"}
ACCT = {"lit": RD.N50, "atlas": RD.NBF, "rapid": RD.NR, "rapid2": NR25_2, "x:b25k_2": RD.N25}
LAST_FILL = {"lit": "2026-12-22", "atlas": "2026-12-21", "rapid": "2026-12-21", "rapid2": "2026-12-22", "x:b25k_2": "2026-12-22"}
HARD_MONDAY = ("atlas", "rapid")                # MFFU's literal last day is this Monday; the other three: Tue 12-29
CASH = {"lit": 51238.0, "atlas": 25429.0, "rapid": 25238.0, "rapid2": 24886.0, "x:b25k_2": 25155.0}   # PC's last report, 12-23 15:11 ET
LABEL = {"lit": "Zlarior 50K", "atlas": "ATLAS 25K", "rapid": "Rapid EOD 25K", "rapid2": "Rapid EOD 25K (#2)", "x:b25k_2": "Zlarior Builder 25K #2"}
_FRAMES = None


def at(hh, mm=0, ss=2, day=DAY) -> int:
    return RD.ts(day, hh, mm, ss)


def frames():
    global _FRAMES
    if _FRAMES is None:
        out = {}
        for sym, tf in (("NQ", "5m"), ("NQ", "1m"), ("ES", "5m"), ("NQ", "1h")):
            df = pd.read_csv(os.path.join(ROOT, "data", f"{sym}_{tf}.csv"))
            df = df[~((df["high"] == df["low"]) & (df["volume"] <= 0))]
            df = df[(df["time"] >= RD.ts(SRC_DAY, 18) - 45 * 86400) & (df["time"] < RD.ts(SRC_DAY, 17))].copy()
            df["time"] = df["time"].astype("int64") + SHIFT
            out[(sym, tf)] = df.reset_index(drop=True)
        _FRAMES = out
    return _FRAMES


def build_pc(rig, phrase=True, skip_arm=()):
    """The temp PC as START_BOT.bat + the phrase leave it -> (start body, the START window's keep-alive line)."""
    from engine import account_b as AB, account_cli, go, lit25, multi_account as MA, rapid
    from engine.tradovate import LIVE_PHRASE
    st = "2026-12-01"
    with RD.pc_paths(rig) as sm, contextlib.redirect_stdout(io.StringIO()):
        go.nt_balances = lambda: {n: 25000.0 for n in ACCT.values()} | {RD.N50: 51238.0, RD.NB_EVAL: 26946.10}
        go._save({"lit": RD.N50, "atlas": RD.NB_EVAL, "prepped": True, "setup_done": True})
        AB.set_account_b(RD.NB_EVAL, plan="builder25k", start="2026-10-27", path=sm)
        go._allow(RD.N50)
        go._allow(RD.NB_EVAL)
        with open(go.ANCHOR_PATH, "w", encoding="utf-8") as fh:
            json.dump({"main": {"as_of": "2026-12-23", "balance": 51238.0, "floor": 50079.10}}, fh)
        steps = [account_cli.add("builder25k", RD.N25, start=st), lit25.to_funded(RD.NBF, st),
                 account_cli.add("rapideod25", RD.NR, start=st), account_cli.add("rapideod25", NR25_2, start=st)]
        bad = [s for s in steps if not s.get("ok")]
        if bad:
            raise RuntimeError(f"rehearsal set-up refused: {bad}")
        cfg = go._read(go.CFG)
        line = ""
        if phrase:
            go.arm_b(cfg["atlas"])
            rapid.arm(LIVE_PHRASE)
            account_cli.arm(LIVE_PHRASE)
            line = go.keepalive_consent(LIVE_PHRASE)
        ka = go._read(go._ka_path()) or {}
        body = {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader", "armed": True, "present": True, "poll_sec": 60,
                "data_source": "ninjatrader", "nt_account": cfg["lit"], "confirm": LIVE_PHRASE}
        body = MA.merge_into_start(body, LIVE_PHRASE, path=go.ACCOUNTS_PATH)
        body.update(account_b=AB.raw_cfg(sm), rapid=rapid.read(), rapid2=rapid.read(rapid.slot_path("rapid2")), lit25=lit25.load(),
                    eval_start="2026-11-30", eval_anchor=json.load(open(go.ANCHOR_PATH, encoding="utf-8"))["main"], keepalive=ka)
    return body, line


class Day:
    """One simulated Monday."""

    def __init__(self, name, start=None, faults=(), pause="ka", phrase=True, last=None, ka_off=(), until=None, verbose=False):
        self.name, self.faults, self.v = name, list(faults), verbose
        self.t0, self.t1 = start or at(11), until or at(16, 12)
        self.pause, self.phrase, self.last, self.ka_off = pause, phrase, {**LAST_FILL, **(last or {})}, ka_off
        self.alerts, self.errors, self.done_f = [], [], set()
        self.bot, self.dead, self.freeze, self.reject, self.ntfy_down = None, False, None, set(), False
        self.ignore, self.unlisted, self.still = set(), set(), None

    def run(self) -> dict:
        from engine import entry_pause as EP, hand_hedge as HH, keepalive as K, price_limit as PL
        saved = {k: os.environ.get(k) for k in ("NINJATRADER_LIVE", "NINJATRADER_ACCOUNT", "NINJATRADER_FOLDER", "NINJATRADER_ALLOW",
                                                "LE_BOARD_DIR", "LE_INBOX_DIR", "LE_LIT_LEARNING")}
        tmp = tempfile.mkdtemp(prefix="le_monday_")
        rig = self.rig = RD.Rig(tmp, frames(), rapid=True, rapid2=True)
        os.environ.update(NINJATRADER_LIVE="1", NINJATRADER_FOLDER=rig.folder, LE_BOARD_DIR=os.path.join(tmp, "board"),
                          LE_INBOX_DIR=os.path.join(tmp, "inbox"), LE_LIT_LEARNING=os.path.join(tmp, "no_learning.json"))
        for k in ("NINJATRADER_ACCOUNT", "NINJATRADER_ALLOW"):
            os.environ.pop(k, None)
        PL.reset()
        rig.install()
        K._EXEC.clear(), K._TRIED.clear(), K._LAST.clear()
        HH._C.update(t=0.0, folder=None, rows=None, all=None)
        K.ALERT_HOOK = self._alert
        rh, do = rig.read_hist, rig.fake._do
        rig.read_hist = lambda sym, tf: self._hist(rh, sym, tf)
        rig.fake._do = lambda ln: self._order(do, ln)
        try:
            with contextlib.redirect_stdout(io.StringIO() if not self.v else sys.stdout):
                return self._run(EP, K)
        finally:
            getattr(self, "undo", lambda: None)()
            K.ALERT_HOOK = None
            rig.uninstall()
            for k, v in saved.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
            shutil.rmtree(tmp, ignore_errors=True)

    # ---- the knobs the scenarios turn
    def _alert(self, kind, p):
        if self.ntfy_down:
            raise OSError("ntfy unreachable (simulated)")
        self.alerts.append((RD.hm(self.rig.now), str(p.get("title")), str(p.get("body"))))

    def _hist(self, rh, sym, tf):
        df = rh(sym, tf)
        if self.still and tf == "1m" and len(df):
            df = df.copy()
            df.loc[df["time"] >= at(15, 30, 0), ["open", "high", "low", "close"]] = self.still
        return df if self.freeze is None or not len(df) else df[df["time"] < self.freeze]

    def _order(self, do, ln):
        """NinjaTrader refuses every new order of a `reject` account (disabled at MFFU, no permission ...)."""
        if ln.startswith("PLACE;") and ln.split(";")[1] in self.reject:
            f = ln.split(";")
            self.rig.fake.orders[f[10]] = {"account": f[1], "instrument": f[2], "action": f[3], "qty": int(f[4]), "type": f[5], "limit": 0.0,
                                           "stop": 0.0, "oco": f[9], "state": "REJECTED", "filled": 0, "avg": 0.0}
            self.rig.fake._state(f[10])
            return None
        if ln.startswith("PLACE;") and ln.split(";")[1] in self.ignore:
            return None
        return do(ln)

    def files(self):
        """What LE_BarFeed writes each minute: the newest 1m bars and the account list with each account's real balance."""
        rig, d = self.rig, os.path.join(self.rig.folder, "le_feed")
        os.makedirs(d, exist_ok=True)
        if self.freeze is None and rig.fake.running:
            m = int(rig.now) // 60 * 60
            with open(os.path.join(d, "MNQ_1m.csv"), "w", encoding="utf-8") as fh:
                fh.write("time,open,high,low,close,volume\n" + "".join(
                    ",".join(str(x) for x in (b, *rig.bars1[b], 100)) + "\n" for b in range(m - 600, m, 60) if b in rig.bars1))
            pos = {a: (q, avg) for (a, _i), (q, avg) in rig.fake.pos.items() if q}
            with open(os.path.join(d, "accounts.csv"), "w", encoding="utf-8") as fh:
                fh.write("name,time,cash,realized,unrealized,netliq\n")
                for k, a in ACCT.items():
                    if a in self.unlisted:
                        continue
                    q, avg = pos.get(a, (0, 0.0))
                    fh.write(f"{a},{int(rig.now)},{CASH[k]},0,{round((rig.fake.price - avg) * q * 2.0, 2) if q else 0},\n")

    def start(self):
        self.bot, r = RD.make_bot(self.rig, self.body, os.path.join(self.rig.data, "live_state.json"))
        self.dead = False
        if not r.get("ok"):
            raise RuntimeError(f"the simulated bot did not start: {r}")

    def _run(self, EP, K):
        rig = self.rig
        self.body, self.consent = build_pc(rig, self.phrase)
        ka = self.body["keepalive"]
        for k in self.ka_off:
            (ka.get("accounts") or {})[k] = False
        for f in self.faults:
            if getattr(f, "setup", None):
                f.setup(self)
        with open(os.path.join(rig.data, K.STATE_FILE), "w", encoding="utf-8") as fh:
            json.dump({"v": 1, "acc": {k: {"fills": [d]} for k, d in self.last.items()}, "sent": [], "notes": {}, "log": []}, fh)
        if self.pause == "cut":                      # a power cut left half a file: trading_off.json must hold (this rig = the real bot)
            pp, real = os.path.join(rig.data, EP.NAME), EP._REAL
            with open(pp, "w", encoding="utf-8") as fh:
                fh.write('{\n "until": 17990')
            EP._REAL = pp
            undo0 = getattr(self, "undo", lambda: None)
            self.undo = lambda: (setattr(EP, "_REAL", real), undo0())
        elif self.pause:
            EP.set_pause("2027-01-05", now=at(22, 58, day="2026-12-22") + 86400, path=os.path.join(rig.data, EP.NAME),
                         keepalive=self.pause == "ka")
        rig.now = self.t0 - 20
        rig.fake.price = rig.o1.get(self.t0 // 60 * 60, 25000.0)
        wr = rig.fake._write

        def write(name, text):                       # NinjaTrader's files carry the simulated time, as its account list does
            wr(name, text)
            os.utime(os.path.join(rig.fake.out, name), (rig.now, rig.now))
        rig.fake._write = write
        self.files()
        self.start()
        self.lanes0 = RD.lanes(self.bot)
        fine = (at(15, 25), at(15, 53))
        t, walked, most = self.t0, 0, 0
        while t <= self.t1:
            m = t // 60 * 60
            if m != walked:
                rig.walk(m - 60)
                walked = m
            rig.fake.price = rig.o1.get(m, rig.fake.price)
            rig.now = max(t, rig.now) if t - rig.now < 600 else t
            for i, f in enumerate(self.faults):
                if i not in self.done_f and t >= f.t:
                    self.done_f.add(i)
                    f(self)
            self.files()
            if not self.dead:
                try:
                    self.bot.poll_once()
                except Exception as e:  # noqa: BLE001
                    self.errors.append((RD.hm(t), f"{e.__class__.__name__}: {e}"))
            rig.fake.process()
            most = max(most, len(RD.positions(rig)))
            t += 30 if fine[0] <= t < fine[1] else 300 if t + 300 <= fine[0] else 30 if t < fine[0] else 60
        return self._result(K, most)

    def _result(self, K, most):
        rig = self.rig
        st = K.load_state(os.path.join(rig.data, K.STATE_FILE))["acc"]
        rows, ka_fills = {}, {}
        for tm, acct, action, qty, px, _pos in rig.fills:
            ka_fills.setdefault(acct, []).append((RD.hm(tm), action, qty, px))
        for k in KEYS:
            a, fs = st.get(k) or {}, ka_fills.get(ACCT[k]) or []
            rows[k] = {"filled": bool(fs) and a.get("phase") == "done", "in": fs[0][0] if fs else None,
                       "out": fs[-1][0] if len(fs) > 1 else None, "usd": a.get("usd"), "tries": a.get("tries"),
                       "phase": a.get("phase"), "fills": len(fs), "side": fs[0][1] if fs else None, "error": a.get("error"),
                       "told": any("place 1 mnq by hand" in b.lower() and (f"on {LABEL[k]} did" in t or t.startswith(f"{LABEL[k]}:")) for _h, t, b in self.alerts)}
        strat = [x for x in RD.entries_of(self.bot)]
        return {"name": self.name, "rows": rows, "strategy_entries": strat, "most_open": most, "hedges": rig.fill_hedges,
                "open_end": RD.positions(rig), "by_hand": sorted(k for k in KEYS if (st.get(k) or {}).get("fills") and max(st[k]["fills"]) == DAY and (st[k].get("phase") != "done")), "working_end": len(RD.working(rig)), "errors": self.errors[:3],
                "alerts": self.alerts, "consent": self.consent, "bad_lines": rig.fake.errors[:2],
                "log": [(RD.hm(x["t"]), x["type"], x["text"][:200]) for x in list(self.bot.log)[::-1] if "keep-alive" in x["text"].lower()]}


class F:
    """One thing that goes wrong at a time of the day."""

    def __init__(self, t, fn=None, setup=None):
        self.t, self.fn, self.setup = t, fn or (lambda d: None), setup

    def __call__(self, d):
        self.fn(d)


# ================================================================================================ what can go wrong
def reboot(d):
    """The PC is back: START_BOT / auto-resume builds a NEW LiveBot on the same files (nothing in memory survives)."""
    from engine import keepalive as K
    K._EXEC.clear(), K._TRIED.clear(), K._LAST.clear()
    d.start()


def die(d):
    d.dead = True


def hand(key, qty):
    """The owner opens (qty) / closes (0) a trade by hand in NinjaTrader; his fill lands in NinjaTrader's own Log."""
    def fn(d):
        fk, acct = d.rig.fake, ACCT[key]
        inst = d.lanes0["Zlarior 50K (main)"][1]._instruments()["micro"]
        fk.pos[(acct, inst)] = [qty, fk.price if qty else 0.0]
        fk._write_pos(acct, inst)
        e = dt.datetime.fromtimestamp(d.rig.now, RD.ET)
        os.makedirs(os.path.join(d.rig.folder, "log"), exist_ok=True)
        with open(os.path.join(d.rig.folder, "log", f"log.{e:%Y%m%d}.00000.txt"), "a", encoding="utf-8") as fh:
            fh.write(f"{e:%Y-%m-%d %H:%M:%S}:000|1|8|Execution='x{int(d.rig.now)}' Instrument='{inst}' Account='{acct}' Price={fk.price} "
                     f"Quantity=1 Market position=Long Time='{e.month}/{e.day}/{e.year} {e:%I:%M:%S %p}'\n")
    return fn


def conn(state):
    def fn(d):
        d.rig.fake._write("Tradovate.txt", state)
        d.freeze = d.rig.now if state != "CONNECTED" else None       # no connection = no bars either
        d.rig.fake.running = state == "CONNECTED"
    return fn


def setk(name, value):
    return lambda d: setattr(d, name, value)


def slow(d):
    d.rig.hold = {ACCT["atlas"]: at(15, 41)}          # NinjaTrader picks this account's order files up minutes late


def spike(pts):
    """NQ runs `pts` points in the first minute of every hold."""
    def setup(d):
        r = d.rig
        for m in range(at(15, 33, 0), at(15, 49, 0), 60):
            if m in r.bars1:
                o, h, l, c = r.bars1[m]
                r.bars1[m] = (o, max(h, o + max(0, pts)), min(l, o + min(0, pts)), c)
    return setup


def quiet(d):
    """NQ does not move: no stop or target is hit, so every keep-alive takes its full two minutes (the slowest case)."""
    d.still = d.rig.o1[at(15, 30, 0)]
    for m in range(at(15, 30, 0), at(16, 15, 0), 60):
        d.rig.bars1[m], d.rig.o1[m] = (d.still,) * 4, d.still


def unreadable(key):
    """One account's trade history cannot be read (a damaged row in its files): it must not take the other four down with it."""
    def setup(d):
        from engine import keepalive as K
        real = K.account_days
        if getattr(real, "_broken", None):
            real = real._real

        def broken(bot, g, C=None, now=None):
            if g["key"] == key:
                raise ValueError("a damaged row")
            return real(bot, g, C, now)
        broken._broken, broken._real = True, real
        K.account_days = broken
        d.undo = lambda: setattr(K, "account_days", real)
    return setup


def lone_flat(d):
    d.bot.flatten_now("REMOTE FLATTEN")


ALL5 = set(KEYS)
MON2 = set(HARD_MONDAY)
# name: (plain words, kwargs of Day, the accounts that must end the day kept alive, accounts he must be told about by phone)
SCEN = {
    "normal": ("Start at 11:00, nothing goes wrong", {}, ALL5, set()),
    "start_0800": ("Start at 8:00 in the morning", {"start": at(8)}, ALL5, set()),
    "late_1515": ("Start at 3:15 PM", {"start": at(15, 15)}, ALL5, set()),
    "late_1532": ("Bot up at 3:32 PM", {"start": at(15, 32)}, ALL5, set()),
    "quiet_1539": ("Bot up at 3:39 PM, market dead still (slowest case)", {"start": at(15, 39), "faults": [F(0, setup=quiet)]}, ALL5, set()),
    "quiet_1540": ("Bot up at 3:40 PM, market dead still (slowest case)", {"start": at(15, 40), "faults": [F(0, setup=quiet)]}, None, ALL5),
    "late_1540": ("Bot up at 3:40 PM", {"start": at(15, 40)}, None, ALL5),
    "late_1544": ("Bot up at 3:44 PM", {"start": at(15, 44)}, None, ALL5),
    "late_1546": ("Bot up at 3:46 PM", {"start": at(15, 46)}, MON2, ALL5),
    "late_1547": ("Bot up at 3:47 PM", {"start": at(15, 47)}, {"atlas"}, ALL5),
    "late_1550": ("Bot up at 3:50 PM, after the window", {"start": at(15, 50)}, set(), ALL5),
    "late_1600": ("Bot up at 4:00 PM, after the window", {"start": at(16, 0)}, set(), ALL5),
    "no_phrase": ("Bot on but the phrase was never typed (not armed)", {"start": at(15, 20), "phrase": False}, set(), ALL5),
    "pause_noflag": ("The pause has lost its keep-alive permission", {"start": at(15, 20), "pause": "plain"}, set(), ALL5),
    "no_pause": ("The pause file is gone", {"start": at(15, 20), "pause": None}, ALL5, set()),
    "pause_cut": ("A power cut left half a pause file", {"start": at(8), "pause": "cut"}, ALL5, set()),
    "no_pause_0800": ("Control: no pause at all, start at 8:00 (the strategies may trade)", {"start": at(8), "pause": None}, None, None),
    "switch_off": ("Keep-alive switch off on ATLAS", {"start": at(15, 20), "ka_off": ("atlas",)}, ALL5 - {"atlas"}, {"atlas"}),
    "traded_by_hand": ("He trades 1 MNQ by hand on ATLAS at 2:00 PM", {"start": at(13, 50), "faults": [F(at(14), hand("atlas", 1)), F(at(14, 5), hand("atlas", 0))]},
                       ALL5 - {"atlas"}, set()),
    "hand_short": ("He is still SHORT by hand on the 25K #2", {"start": at(15, 20), "faults": [F(at(15, 25), hand("x:b25k_2", -1))]},
                   ALL5 - {"x:b25k_2"}, set()),               # the keep-alives go SHORT with him: no hedge
    "hand_long": ("He is still LONG by hand on the 25K #2", {"start": at(15, 20), "faults": [F(at(15, 25), hand("x:b25k_2", 1))]},
                  ALL5 - {"x:b25k_2"}, set()),
    "hand_long_50k": ("He is still LONG by hand on the 50K (the bot's own account)", {"start": at(15, 20), "faults": [F(at(15, 25), hand("lit", 1))]},
                      ALL5 - {"lit"}, set()),
    "reject_one": ("NinjaTrader refuses orders on ATLAS", {"start": at(15, 20), "faults": [F(0, setk("reject", {ACCT["atlas"]}))]}, ALL5 - {"atlas"}, {"atlas"}),
    "ignored_one": ("Rapid EOD 25K is not connected: its orders vanish", {"start": at(15, 20), "faults": [F(0, setk("ignore", {ACCT["rapid"]}))]}, ALL5 - {"rapid"}, {"rapid"}),
    "unlisted_two": ("Both Rapids drop out of NinjaTrader at 3:00 PM", {"start": at(14, 50), "faults": [F(at(15), setk("unlisted", {ACCT["rapid"], ACCT["rapid2"]})), F(at(15), setk("ignore", {ACCT["rapid"], ACCT["rapid2"]}))]},
                     ALL5 - {"rapid", "rapid2"}, {"rapid", "rapid2"}),
    "slow_nt": ("NinjaTrader is minutes late on ATLAS's order", {"start": at(15, 20), "faults": [F(0, slow)]}, None, ALL5),
    "disc_early": ("Connection lost 3:30 to 3:40 PM", {"start": at(15, 20), "faults": [F(at(15, 30), conn("DISCONNECTED")), F(at(15, 40), conn("CONNECTED"))]}, None, ALL5),
    "disc_all": ("Connection lost from 3:30 PM on", {"start": at(15, 20), "faults": [F(at(15, 30), conn("DISCONNECTED"))]}, set(), ALL5),
    "disc_open": ("Connection lost with a keep-alive open (3:34 to 3:38)", {"start": at(15, 20), "faults": [F(at(15, 34), conn("DISCONNECTED")), F(at(15, 38), conn("CONNECTED"))]}, ALL5, set()),
    "feed_frozen": ("Prices freeze at 3:20 PM", {"start": at(15, 10), "faults": [F(at(15, 20), lambda d: setattr(d, "freeze", d.rig.now))]}, set(), ALL5),
    "reboot_open": ("PC restarts with a keep-alive open, back in 4 minutes", {"start": at(15, 20), "faults": [F(at(15, 34), die), F(at(15, 38), reboot)]}, ALL5, set()),
    "reboot_1543": ("PC restarts at 3:34, back at 3:43", {"start": at(15, 20), "faults": [F(at(15, 34), die), F(at(15, 43), reboot)]}, None, ALL5),
    "power_cut": ("Power cut at 3:35 PM, PC never comes back", {"start": at(15, 20), "faults": [F(at(15, 35), die)]}, None, None),
    "flatten_phone": ("Flatten sent from the phone at 2:00 PM", {"start": at(13, 50), "faults": [F(at(14), lone_flat)]}, set(), ALL5),
    "kill": ("Kill switch pressed at 2:00 PM", {"start": at(13, 50), "faults": [F(at(14), lambda d: d.bot.kill_switch())]}, set(), None),
    "phone_down": ("The phone alerts do not go out", {"start": at(15, 20), "faults": [F(0, setk("ntfy_down", True))]}, ALL5, None),
    "unreadable_one": ("The 50K's trade history cannot be read", {"start": at(15, 20), "faults": [F(0, setup=unreadable("lit"))]}, ALL5 - {"lit"}, {"lit"}),
    "spike_down": ("NQ drops 60 points in every minute of the window", {"start": at(15, 20), "faults": [F(0, setup=spike(-60))]}, ALL5, set()),
    "spike_up": ("NQ jumps 60 points in every minute of the window", {"start": at(15, 20), "faults": [F(0, setup=spike(60))]}, ALL5, set()),
}


def run_one(name) -> dict:
    words, kw, want, told = SCEN[name]
    t = time.time()
    r = Day(name, **kw).run()
    got = {k for k, x in r["rows"].items() if x["filled"]}
    r.update(words=words, secs=round(time.time() - t, 1), want=None if want is None else sorted(want), alive=sorted(got),
             untold=sorted(k for k in KEYS if k not in got and k not in r["by_hand"] and not r["rows"][k]["told"]))
    r["ok"] = (want is None or got == want) and (told is None or not (told & set(r["untold"])))
    return r


def show(r):
    n = sum(x["filled"] for x in r["rows"].values())
    print(f"\n[{'ok' if r.get('ok') else 'BAD'}] {r['name']} ({r.get('words')}): {n} of 5 kept alive, {len(r['strategy_entries'])} strategy trades, most open at once {r['most_open']}, "
          f"open at the end {r['open_end'] or 'none'}" + (f", errors {r['errors']}" if r["errors"] else ""))
    for k, x in r["rows"].items():
        print(f"""   {NAME[k]:<18} {'OK ' + str(x['in']) + '-' + str(x['out']) + f' ${x["usd"]}' if x['filled'] else 'NO  phase ' + str(x['phase']) + ' ' + str(x['error'] or '')[:70]}"""
              + ("" if x["filled"] else f"  told him: {'by hand' if k in r['by_hand'] else 'yes' if x['told'] else 'NO'}"))




PATCHES = [os.path.join(ROOT, "research", "wave26", "q-monday", f) for f in ("engine.patch",)]      # landed 12-26 (with a guard); --patched = history


@contextlib.contextmanager
def patched_copy(patches=()):
    """A throw-away copy of the code with `patches` applied (this checkout's engine/ is never touched)."""
    import subprocess
    tmp = tempfile.mkdtemp(prefix="le_monday_patched_")
    try:
        ig = shutil.ignore_patterns("web_public", "__pycache__")
        for d in ("engine", "tools", "data", "tests", "research/props", "research/lit"):
            shutil.copytree(os.path.join(ROOT, d), os.path.join(tmp, d), ignore=ig)
        for f in os.listdir(ROOT):
            if f.endswith((".json", ".py")) and os.path.isfile(os.path.join(ROOT, f)):
                shutil.copy2(os.path.join(ROOT, f), tmp)
        subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)          # so git apply works on the copy, not on a parent repo
        if patches:
            subprocess.run(["git", "apply", *patches], cwd=tmp, check=True)
        yield tmp
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Rehearse the keep-alive day Mon 2026-12-28 in simulation")
    ap.add_argument("--only", default="", help="comma list of scenarios")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--json", default="")
    ap.add_argument("-v", action="store_true", help="the keep-alive's log and phone alerts of each scenario")
    ap.add_argument("--patched", action="store_true", help="the same day on a temporary copy with research/wave26/q-monday/*.patch applied")
    ap.add_argument("--copy", action="store_true", help="control: the temporary copy WITHOUT the patches (must equal a plain run)")
    a = ap.parse_args(argv)
    if a.patched or a.copy:
        import subprocess
        args = ["--jobs", str(a.jobs)] + (["--only", a.only] if a.only else []) + (["-v"] if a.v else []) \
            + (["--json", os.path.abspath(a.json)] if a.json else [])
        with patched_copy(PATCHES if a.patched else ()) as c:
            return subprocess.run([sys.executable, "-X", "utf8", os.path.join(c, "tools", "rehearse_monday.py"), *args], cwd=c).returncode
    names = [x for x in a.only.split(",") if x] or list(SCEN)
    if a.jobs > 1 and len(names) > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(a.jobs) as pool:
            res = pool.map(run_one, names, chunksize=1)
    else:
        res = [run_one(n) for n in names]
    for r in res:
        show(r)
        if a.v:
            for x in r["log"] + r["alerts"]:
                print("     ", *[str(y)[:230] for y in x])
    bad = [r["name"] for r in res if not r["ok"]]
    print(f"\n{len(res) - len(bad)}/{len(res)} scenarios end as they should" + (f"; NOT: {', '.join(bad)}" if bad else ""))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"day": DAY, "bars": f"NQ of {SRC_DAY} moved 7 days (TradingView CME export)", "simulated": True,
                       "runs": [{k: v for k, v in r.items() if k not in ("log", "alerts", "consent")} | {"alerts": len(r["alerts"])} for r in res]},
                      fh, indent=1, default=str)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
