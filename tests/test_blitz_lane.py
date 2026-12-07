"""day-blitz-sim 2026-12-01: BLITZ's Sim practice LANE (engine/blitz_lane.py) + the graduation tracker (engine/blitz_grad.py) on a
simulated NinjaTrader folder (engine.ninjatrader._FakeNT) fed with real 2026 NQ 1m bars (data/NQ_1m.csv, read only). Temp folders
only, no network, nothing real can trade (Sim101 in a temp folder; every non-Sim account is refused).
  a. a whole day (2026-11-17, 5 BLITZ trades) driven every 10 s: every model trade is routed to the Sim account with the model's side
     and stop, the trailed stop follows the model, every trade closes (stop at the broker, else closed when the model exits),
     slippage vs the model is scored, the tracker file is written; the same day's model = blitz.backtest trade for trade
  b. Sim only: the switch, a run, the adapter and the 09:25 kick refuse any non-Sim account
  c. guards: kill (no entry + the open trade closed), the owner's pause, the phone FLATTEN (closes + no entry today), day cap, day loss
     stop backstop, a stale signal, one position per account, the cross-account hedge, a busy Sim101 (the OF lane on it)
  d. restart mid-trade: a new adapter + lane process picks the open bracket up, never sends twice, books the exit
  e. the tracker: collecting / graduated (one Decide card "BLITZ graduated: put it on <account> at <size>?") / shelved; the gate =
     tools/blitz_ladder.GATE (pre-registered); the cloud adds the card once from the status post
  f. the status post: "bzl" block (small), the BLITZ pillar words, the ext news key; g. safety (no arming keys, gitignored files)
    python -X utf8 -m tests.test_blitz_lane
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
ET = ZoneInfo("America/New_York")
RES: list = []
DAY = "2026-11-17"


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:700]}"), flush=True)


def at(day, h, m=0, s=0):
    return int(dt.datetime.fromisoformat(day).replace(hour=h, minute=m, second=s, tzinfo=ET).timestamp())


_DF: dict = {}


def bars(day=DAY):
    """50 days of real NQ 1m bars up to the end of `day` (read only)."""
    if day not in _DF:
        import pandas as pd
        if "all" not in _DF:
            _DF["all"] = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))[["time", "open", "high", "low", "close"]]
        d = _DF["all"]
        t1 = at(day, 23)
        _DF[day] = d[(d.time >= t1 - 50 * 86400) & (d.time < t1)].reset_index(drop=True)
    return _DF[day]


class Rig:
    """A temp repo root + NinjaTrader folder with the fake NinjaTrader, a shared clock, the lane's adapter."""

    def __init__(self, td, cfg=None, day=DAY):
        from engine import blitz_lane as L
        from engine.ninjatrader import _FakeNT
        self.L = L
        self.nd, self.root = os.path.join(td, "NinjaTrader 8"), os.path.join(td, "repo")
        os.makedirs(os.path.join(self.root, "data"), exist_ok=True)
        self.df = bars(day)
        self.tt = self.df.time.to_numpy()
        self.fake = _FakeNT(self.nd, price=float(self.df.close.iloc[-1]))
        self.now = [0.0]
        json.dump({**L.DEFAULT_CFG, "on": True, "nt_folder": self.nd, **(cfg or {})}, open(os.path.join(self.root, "data", L.CFG_NAME), "w"))
        self.ad = None
        self.routed = []

    def new_adapter(self):
        if self.ad is not None:
            self.ad.release_lock()
        self.ad = self.L.make_adapter(self.L.load_cfg(self.root), self.root, self.nd, clock=lambda: self.now[0])
        self._wire(self.ad)
        return self.ad

    def _wire(self, ad):
        ad._sleep = lambda s: (self.fake.process(), self.now.__setitem__(0, self.now[0] + s))
        ad._alert_fn = lambda *a: None

    def price_at(self, t):
        """The fake market inside the 1m bar holding t: open, then the bar's first extreme, the other, the close (15 s each)."""
        import numpy as np
        i = int(np.searchsorted(self.tt, int(t), side="right")) - 1
        if i < 0:
            return None
        r = self.df.iloc[i]
        k = int(t - r.time) // 15
        first, second = (r.low, r.high) if r.close >= r.open else (r.high, r.low)
        return float((r.open, first, second, r.close)[min(3, k)])

    def step(self, t):
        import pandas as pd
        self.now[0] = float(t)
        p = self.price_at(t)
        if p is not None:
            self.fake.move(p)
        self.fake.process()
        sub = self.df[self.df.time + 60 <= t]              # the closed bars + the forming one so far (as le_feed writes it)
        fo = self.df[(self.df.time <= t) & (self.df.time + 60 > t)]
        if len(fo) and p is not None:
            o = float(fo.open.iloc[0])
            sub = pd.concat([sub, pd.DataFrame([{"time": int(fo.time.iloc[0]), "open": o, "high": max(o, p), "low": min(o, p), "close": p}])],
                            ignore_index=True)
        r = self.L.tick(now=t, root=self.root, nd=self.nd, ad=self.ad, clock=lambda: self.now[0], df1=sub, wire=self._wire)
        if "ad" in r:                                     # as the runner does: None = the lane gave the adapter (its lock) back
            self.ad = r["ad"]
        self.routed += r.get("routed") or []
        self.fake.process()
        return r

    def run(self, t0, t1, every=10, hook=None):
        for t in range(int(t0), int(t1), every):
            if hook:
                hook(self, t)
            self.step(t)

    def S(self):
        return json.load(open(os.path.join(self.root, "data", self.L.STATE_NAME)))


def part_a():
    from engine import blitz as B
    with tempfile.TemporaryDirectory() as td:
        R = Rig(td)
        R.run(at(DAY, 10, 40), at(DAY, 16, 2), every=10)
        S = R.S()
        model = [r for r in S["paper"]["ledger"] if r["day"] == DAY]
        bt = [r for r in B.backtest(R.df) if r["day"] == DAY]
        check("a1 the lane's model = blitz.backtest trade for trade (entry time, side, stop, exit)",
              [(r["entry_t"], r["dir"], round(r["stop"], 2), r["exit_kind"]) for r in model]
              == [(r["entry_t"], r["dir"], round(r["stop"], 2), r["exit_kind"]) for r in bt] and len(bt) == 5,
              ([(B.hm(r["entry_t"]), r["exit_kind"]) for r in model], [(B.hm(r["entry_t"]), r["exit_kind"]) for r in bt]))
        tr = [t for t in S["trades"] if t["day"] == DAY]
        check("a2 every model trade routed to Sim101 (same entry bar, side, stop), nothing else",
              sorted((t["entry_t"], t["d"], round(t["stop"], 2)) for t in tr if t.get("filled"))
              == sorted((r["entry_t"], r["dir"], round(r["stop"], 2)) for r in model) and all(t.get("account") == "Sim101" for t in tr),
              [(t["id"], t["status"], t.get("why")) for t in tr])
        check("a3 every Sim trade closed with a $ result after costs", all(t["status"] == "closed" and t.get("pnl") is not None for t in tr),
              [(t["id"], t["status"], t.get("pnl")) for t in tr])
        check("a4 slippage scored vs the model fill on every trade (entry fill = the bar open: 1 tick better than the model's +1 tick)",
              all(t.get("slip_in") == -1.0 for t in tr), [(t["id"], t.get("slip_in"), t.get("fill_px"), t.get("p_entry")) for t in tr])
        stop_tr = [t for t in tr if t.get("p_kind") == "stop"]
        check("a5 the model's stop-out = the broker stop fill (measured exit, slip_out scored)",
              stop_tr and all(t["why"] == "stop" and t.get("slip_out") is not None and not t.get("exit_est") for t in stop_tr),
              [(t["id"], t.get("why"), t.get("slip_out"), t.get("exit_px"), t.get("p_exit")) for t in stop_tr])
        time_tr = [t for t in tr if t.get("p_kind") == "time"]
        check("a6 a model time exit closes the Sim trade at market within seconds (CLOSEPOSITION, exit price est.)",
              time_tr and all(t.get("exit_est") and 0 <= t["exit_t"] - (t["entry_t"] + 60 * 31) <= 30 for t in time_tr),
              [(t["id"], B.hm(t["exit_t"]), t.get("why")) for t in time_tr])
        check("a7a NinjaTrader accepted every order line (documented grammar)", R.fake.errors == [], R.fake.errors[:3])
        g = json.load(open(os.path.join(R.root, "data", "blitz_grad.json")))
        check("a8 the graduation tracker counts the 5 Sim trades (collecting; the sound rule g3 looks first at 80)",
              g["state"] == "collecting" and g["stats"]["n"] == 5 and "5 trades, next look at 80" in g["line"], g.get("line"))
        oif = open(os.path.join(R.root, "logs", "ninjatrader_oif_blitzlane.log"), encoding="utf-8").read()
        check("a9 every order line names Sim101 only (own audit log; never a real account)",
              "Sim101" in oif and all(";Sim101;" in ln or ln.split("  ")[-1].split(";")[0] in ("CHANGE", "CANCEL")
                                      for ln in oif.splitlines() if ";" in ln), oif[-400:])
        tiny = R.L.lane_tiny(R.root, now=at(DAY, 16, 5))
        check("a10 status block 'bzl': today 5 closed, forward 5 / 80 (g3's first look), small", tiny and tiny["n"] == 5 and tiny["f"] == 5 and tiny["need"] == 80
              and len(json.dumps(tiny, separators=(",", ":"))) <= 400, tiny)
        if R.ad is not None:
            R.ad.release_lock()


def part_a2():
    """2026-11-20: winning trades that trail (after +1R the model's stop follows 1.5R behind the best price)."""
    from engine import blitz as B
    with tempfile.TemporaryDirectory() as td:
        d2 = "2026-11-20"
        R = Rig(td, day=d2)
        R.run(at(d2, 10, 50), at(d2, 15, 50), every=10)
        S = R.S()
        moved = [n for n in S["log"] if "stop trailed" in n["text"]]
        stops = {}
        for _, ls in R.fake.files:
            for ln in ls:
                f = ln.split(";")
                if f[0] == "CHANGE":
                    stops.setdefault(f[10], []).append(float(f[7]))
        tighter = all(all(b < a for a, b in zip(v, v[1:])) for v in stops.values())      # shorts that day: a stop only ever moves down
        tr = [t for t in S["trades"] if t["day"] == d2 and t.get("filled")]
        check("a7 the trailed stop followed the model at the broker, only ever tighter", len(moved) >= 3 and stops and tighter
              and all(t["d"] == -1 for t in tr) and R.fake.errors == [], (len(moved), stops))
        model = [r for r in S["paper"]["ledger"] if r["day"] == d2]
        check("a11 2026-11-20: 5 model trades, 5 Sim trades, Sim $ within $20 a trade of the model's $ at the same size",
              len(model) == 5 and len(tr) == 5 and all(abs(t["pnl"] - (float(t.get("p_exit") or 0) - float(t["p_entry"])) * t["d"] * t["filled"] * 2.0
                                                           + 1.9 * t["filled"]) <= 20 for t in tr),
              [(t["id"], t["pnl"], t.get("p_entry"), t.get("p_exit"), t["filled"]) for t in tr])
        if R.ad is not None:
            R.ad.release_lock()


def part_b():
    from engine import blitz_lane as L, ops_checks as OC
    from engine.ninjatrader import is_sim
    with tempfile.TemporaryDirectory() as td:
        root = os.path.join(td, "repo")
        os.makedirs(os.path.join(root, "data"))
        ok, msg = L.set_switch(True, "MFFU-Builder-50K", root=root)
        check("b1 the switch refuses a non-Sim account (stays OFF)", not ok and "NOT switched on" in msg and not L.load_cfg(root)["on"], msg)
        ok, msg = L.set_switch(True, "Sim101", root=root)
        check("b2 the switch accepts Sim101 (plain words, simulation money)", ok and "simulation" in msg and L.load_cfg(root)["on"], msg)
        json.dump({"on": True, "account": "APEX12345"}, open(os.path.join(root, "data", L.CFG_NAME), "w"))
        r = L.tick(now=at(DAY, 11), root=root, nd=os.path.join(td, "nt"))
        check("b3 a run with a non-Sim account in the file is refused before any adapter", r.get("refused") and r.get("ad") is None, r)
        check("b4 the kick refuses a non-Sim account", OC.blitz_lane_kick(at("2026-12-01", 10), real=False, root=root) == "refused: not a simulation account")
        json.dump({"on": True, "account": "Sim101"}, open(os.path.join(root, "data", L.CFG_NAME), "w"))
        k1 = OC.blitz_lane_kick(at("2026-12-01", 10), real=False, root=root)
        k2 = OC.blitz_lane_kick(at("2026-12-01", 10, 1), real=False, root=root)
        k3 = OC.blitz_lane_kick(at("2026-12-05", 10), real=False, root=root)
        k4 = OC.blitz_lane_kick(at("2026-12-01", 16, 3), real=False, root=root)
        check("b5 the kick: starts weekdays when ON, never twice, not at the weekend, no new start from 16:00",
              k1 == "started (test)" and k2 == "starting" and k3 is None and k4 in ("too late to start (from 16:00 ET)", "starting"), (k1, k2, k3, k4))
        json.dump({"on": False, "account": "Sim101"}, open(os.path.join(root, "data", L.CFG_NAME), "w"))
        r = L.tick(now=at(DAY, 11), root=root, nd=os.path.join(td, "nt"))
        check("b6 OFF and flat = nothing touched (no adapter, no state file)", r.get("off") and not os.path.exists(os.path.join(root, "data", L.STATE_NAME)), r)
        a = L.make_adapter({**L.DEFAULT_CFG, "account": "Sim101"}, root, os.path.join(td, "nt"))
        check("b7 the adapter config never carries arming keys / the live phrase", not a.cfg.get("armed") and not a.cfg.get("confirm") and a.sim, a.cfg)
        a.release_lock()
        b = L.make_adapter({**L.DEFAULT_CFG, "account": "LiveAcct1"}, root, os.path.join(td, "nt"))
        check("b8 even a hand-built adapter on a real account is disabled by the live gate", bool(b.disabled) and not is_sim("LiveAcct1"), b.disabled)
        b.release_lock()


def part_c():
    from engine import blitz_lane as L
    import pandas as pd
    df = bars()
    # find the first BLITZ signal of DAY (the 11:00 check or later)
    from engine import blitz as B
    sig = [r for r in B.backtest(df) if r["day"] == DAY][0]
    t_close = sig["entry_t"]                         # the signal bar's close = the entry bar's open
    with tempfile.TemporaryDirectory() as td:
        def fresh(cfg=None, files=None):
            d = os.path.join(td, f"r{len(os.listdir(td))}")
            os.makedirs(d)
            R = Rig(d, cfg)
            for n, v in (files or {}).items():
                with open(os.path.join(R.root, "data", n), "w") as fh:
                    fh.write(v if isinstance(v, str) else json.dumps(v))
            R.run(t_close - 600, t_close - 60, every=60)            # warm (cold start), no signal yet
            return R

        def entry_why(R, t=None):
            R.step(t or t_close + 3)
            tr = [x for x in R.S()["trades"] if x["day"] == DAY]
            return tr[-1] if tr else None

        R = fresh(files={"live_state.json": {"kill": True}})
        x = entry_why(R)
        check("c1 kill switch: no entry", x and x["status"] == "refused" and "kill" in x["why"] and not R.routed, x)
        R = fresh(files={"entry_pause.json": {"until": t_close + 3600, "label": "13:00"}})
        x = entry_why(R)
        check("c2 the owner's PAUSE: no entry", x and x["status"] == "refused" and "paused by you" in x["why"], x)
        R = fresh(files={"of_lane_flatten.json": {"t": t_close - 100, "day": DAY}})
        x = entry_why(R)
        check("c3 phone FLATTEN today: no new entry", x and x["status"] == "refused" and "FLATTEN" in x["why"], x)
        R = fresh()
        x = entry_why(R, t_close + 45)
        check("c4 a signal older than 30 s is not chased", x and x["status"] == "refused" and "not chased" in x["why"], x)
        R = fresh()
        S = R.S()
        S["trades"] += [{"id": f"B|{i}", "day": DAY, "d": 1, "status": "closed", "filled": 1, "pnl": -10.0, "entry_t": i} for i in range(6)]
        json.dump(S, open(os.path.join(R.root, "data", L.STATE_NAME), "w"))
        x = entry_why(R)
        check("c5 day cap (6 entries today, from the trade log)", x and "day cap" in x["why"], x)
        R = fresh()
        S = R.S()
        S["trades"] += [{"id": "B|1", "day": DAY, "d": 1, "status": "closed", "filled": 3, "pnl": -1510.0, "entry_t": 1}]
        json.dump(S, open(os.path.join(R.root, "data", L.STATE_NAME), "w"))
        x = entry_why(R)
        check("c6 runaway day loss backstop at -$1,500", x and "day loss stop" in x["why"], x)
        R = fresh(files={"of_lane.json": {"on": True, "account": "Sim101"}})
        x = entry_why(R)
        check("c7 Sim101 busy (the order-flow lane on it): the practice lane waits", x and "busy" in x["why"] and "order-flow lane" in x["why"], x)
        R = fresh()
        inst = "MNQ 12-26 Globex"
        R.fake._write(f"{inst}_Sim101_Position.txt", "LONG;1;25000")
        x = entry_why(R)
        check("c8 one position per account (Sim101 already holds MNQ)", x and "one position per account" in x["why"], x)
        R = fresh()
        R.fake._write(f"{inst}_MFFUEVAL99_Position.txt", ("SHORT;2;25000" if sig["dir"] == 1 else "LONG;2;25000"))
        x = entry_why(R)
        check("c9 hedge: another account holds the opposite side", x and "hedging" in x["why"], x)
        # kill while a trade is open -> closed at market; phone FLATTEN while open -> closed
        for name, hook in (("kill", lambda R: json.dump({"kill": True}, open(os.path.join(R.root, "data", "live_state.json"), "w"))),
                           ("flatten", lambda R: json.dump({"t": t_close + 100, "day": DAY}, open(os.path.join(R.root, "data", "of_lane_flatten.json"), "w")))):
            R = fresh()
            R.run(t_close + 3, t_close + 60, every=10)
            opened = [x for x in R.S()["trades"] if x["status"] == "open"]
            hook(R)
            R.run(t_close + 120, t_close + 180, every=10)
            tr = [x for x in R.S()["trades"] if x.get("filled")]
            check(f"c10 {name} while open: the Sim trade is closed at market", opened and tr and tr[0]["status"] == "closed"
                  and (name in tr[0].get("why", "").lower() or "flatten" in tr[0].get("why", "").lower() or "kill" in tr[0].get("why", "").lower()),
                  [(x["id"], x["status"], x.get("why")) for x in tr])
            if R.ad is not None:
                R.ad.release_lock()


def part_d():
    from engine import blitz as B
    sig = [r for r in B.backtest(bars()) if r["day"] == DAY][0]
    with tempfile.TemporaryDirectory() as td:
        R = Rig(td)
        R.run(sig["entry_t"] - 600, sig["entry_t"] + 120, every=10)
        n_entries = sum(1 for _, ls in R.fake.files for ln in ls if ln.startswith("PLACE") and ";MARKET;" in ln)
        R.ad.release_lock()
        R.ad = None                                          # a new lane process: a new adapter from the saved state
        R.run(sig["entry_t"] + 120, sig["exit_t"] + 120, every=10)
        n2 = sum(1 for _, ls in R.fake.files for ln in ls if ln.startswith("PLACE") and ";MARKET;" in ln)
        tr = [x for x in R.S()["trades"] if x["entry_t"] == sig["entry_t"]]
        check("d1 restart mid-trade: never sent twice, the exit is booked", n_entries == 1 and tr and tr[0]["status"] == "closed"
              and tr[0].get("pnl") is not None and n2 == 1, (n_entries, n2, tr))
        if R.ad is not None:
            R.ad.release_lock()


def part_e():
    from engine import blitz_grad as G
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import blitz_ladder as BLD
    check("e1 the gate = the pre-registered tools/blitz_ladder.GATE (n 40, PF 1.30, PF+1t 1.15, mean R, halves, DD) + slip 2 ticks",
          all(G.GATE[k] == BLD.GATE[k] for k in G.GATE) and G.SLIP_BUDGET == 2.0, (G.GATE, BLD.GATE))

    def mk(n, win, loss, every=3, slip=0.0, start="2026-12-01"):
        d0 = dt.date.fromisoformat(start)
        out = []
        for i in range(n):
            pnl = loss if i % every == 0 else win
            out.append({"id": f"B|{i}", "day": (d0 + dt.timedelta(days=i // 2)).isoformat(), "d": 1, "status": "closed", "filled": 2,
                        "pnl": pnl, "R": round(pnl / 150, 3), "entry_t": 1_800_000_000 + i * 3600, "slip_in": slip, "slip_out": slip / 2})
        return out
    g = G.evaluate(mk(20, 150, -140), {"grad_rule": "g1"}, None, 1_800_000_000)      # e2-e7: the old 40-trade rule g1
    check("e2 20 good trades: still collecting (needs 40)", g["state"] == "collecting" and "trades" in g["why"], g["why"])
    cfg = {"account": "Sim101", "grad_account": "the ATLAS funded 25K", "grad_size": "$150 risk a trade", "grad_rule": "g1"}
    g = G.evaluate(mk(42, 150, -140), cfg, None, 1_800_000_000)
    c = g.get("card") or {}
    check("e3 40+ trades, PF >= 1.30, slip within budget: GRADUATED + one Decide card with the owner's question",
          g["state"] == "graduated" and c.get("question") == "BLITZ graduated: put it on the ATLAS funded 25K at $150 risk a trade?"
          and c.get("options") == ["yes", "no", "later"] and "$" in c.get("impact", ""), (g["state"], g["why"], c.get("question")))
    g2 = G.evaluate(mk(44, -50, -140, every=2), cfg, g, 1_800_100_000)
    check("e4 a graduation is kept once reached (pre-registered, never re-scored away)", g2["state"] == "graduated" and g2.get("card"), g2["state"])
    g = G.evaluate(mk(42, 150, -140, slip=2.5), cfg, None)
    check("e5 slippage over budget (2.5 + 1.25 ticks a trade): not graduated", g["state"] != "graduated" and "slippage" in str(g["checks"]), g["why"])
    g = G.evaluate(mk(16, 60, -140, every=2), cfg, None)
    check("e6 PF < 0.90 after 15 trades: shelved, no card", g["state"] == "shelved" and not g.get("card"), (g["state"], g["why"]))
    g = G.evaluate(mk(12, 150, -140, slip=5.0), cfg, None)
    check("e7 slippage > 4 ticks after 10 trades: shelved", g["state"] == "shelved" and "slippage" in g["why"], g["why"])
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "decisions.json")
        json.dump({"v": 1, "kind": "olympus-decisions", "items": [{"id": "x", "status": "open"}]}, open(p, "w"))
        feed = {"bzl": {"on": True, "account": "Sim101", "g": "graduated", "f": 41, "n": 41, "pf": 1.6, "net": 2100, "dd": -600,
                        "slip": 1.2, "pm": 800, "ga": "the ATLAS funded 25K", "gs": "$150 risk a trade", "since": "2027-01-20"}}
        c = G.card_from_feed(feed)
        r1, r2 = G.add_card(c, p), G.add_card(c, p)
        items = json.load(open(p))["items"]
        check("e8 the cloud adds the card once from the status post", r1.get("added") and not r2.get("added")
              and [i["id"] for i in items] == ["x", G.DECIDE_ID] and items[1]["status"] == "open", (r1, r2, items[-1].get("question")))
        c2 = G.card_from_feed({"bzl": dict(feed["bzl"], n=2)})
        check("e10 the card counts forward trades (f), not today's closes (n)", "41" in json.dumps(c2) and "2 trades" not in json.dumps(c2),
              json.dumps(c2)[:200])
        check("e9 no card while not graduated", G.card_from_feed({"bzl": {"g": "collecting"}}) is None)


def part_f():
    from engine import blitz_grad as G, pc_checklist as PC
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import pc_report as PR
    bl = {"on": True, "account": "Sim101", "day": DAY, "n": 2, "usd": 120, "o": 0, "sk": 1, "f": 12, "need": 40, "pf": 1.4, "net": 300,
          "dd": -150, "slip": 0.8, "g": "collecting"}
    pl = PC.pillars(None, None, None, True, None, bl)
    bz = [p for p in pl if PC.is_lane(p)][0]
    check("f1 the BLITZ pillar shows the practice lane's progress", bz[1] == "paper" and "12 of 40 to graduate" in bz[2] and "Sim101" in bz[2], bz)
    check("f2 the ext post carries 'bzl'; only a new trade / the gate state is news", "bzl" in PR.EXT_ORDER
          and PR._news_of("bzl", {**bl, "pf": 1.5, "net": 330}) == PR._news_of("bzl", bl)
          and PR._news_of("bzl", {**bl, "n": 3}) != PR._news_of("bzl", bl))
    pl0 = PC.pillars(None, None, None, True, {"paper": True, "fresh": True, "today_n": 1}, None)
    check("f3 without the practice lane the paper lane words stay", [p for p in pl0 if PC.is_lane(p)][0][2] == "paper lane: 1 trades today")
    # f4 (research-blitzlab 2026-12-02): on a full status post (block sizes as the PC's real 2-part ext on 2026-12-02) "bzl" must
    # still ride an ext post; near the end of EXT_ORDER it was cut from every post after 08:26 ET, so the graduation card never reached the cloud
    sizes = {"rc": 308, "ck": 825, "rd": 23, "fl": 164, "brd": 705, "life": 391, "mf": 1102, "fq": 525, "tpa": 49, "k7": 757,
             "board_trades": 589, "at": 1093, "glance": 1300, "kalshi_rewards": 205, "kalshi_k1": 126, "kalshi_live": 900, "ap": 400,
             "ofp": 280, "abl": 300, "sh": 200, "bf": 1800, "glog": 900, "bx": 600}
    full = {"v": 1, "kind": "le-live", "t": 1796190990, "src": "pc_report"}
    full.update({k: {"s": "x" * max(1, n - 10)} for k, n in sizes.items()})
    grad = dict(bl, g="graduated", f=41, card=G.DECIDE_ID, pm=640, since=DAY, ga="the ATLAS funded 25K (next to ATLAS)",
                gs="$150 risk a trade (about 1-3 micros)")
    for nm, blk in (("collecting", bl), ("graduated", grad)):
        core, exts = PR.split(dict(full, bzl=blk))
        got = [e["x"]["bzl"] for e in exts if "bzl" in (e.get("x") or {})]
        check(f"f4 a full status post still carries 'bzl' ({nm}), so engine.blitz_grad decide can see a graduation",
              got and got[0].get("g") == blk["g"] and got[0].get("f") == blk["f"] and all(PR._size(e) <= PR.MAX_STATUS_BYTES for e in exts),
              [sorted(e.get("x") or {}) for e in exts])
    from engine import blitz_grad as G
    core, exts = PR.split(dict(full, bzl=grad))
    feed = {**core, **{k: v for e in exts for k, v in (e.get("x") or {}).items()}}
    check("f5 the cloud rebuilds the graduation card from that post (card_from_feed)", (G.card_from_feed(feed) or {}).get("id") == G.DECIDE_ID)


def part_h():
    from engine import tg_cmd as TG, blitz_lane as L
    c, say = TG.parse_text("/blitzlane on")
    c2, say2 = TG.parse_text("/blitzlane on MFFU-50K")
    check("h1 Telegram /blitzlane on|off|status parses; it takes no account name", c == {"cmd": "blitzlane", "arg": "on"} and c2 is None
          and "never used" in (say2 or ""), (c, c2, say2))
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        on = TG.blitzlane_reply("on", td, at("2026-12-01", 9))
        st = TG.blitzlane_reply("status", td, at("2026-12-01", 9))
        off = TG.blitzlane_reply("off", td, at("2026-12-01", 9))
        check("h2 /blitzlane on / status / off: plain words, Sim101, the graduation count, the switch file follows",
              "ON - Sim101" in on and "next look at 80" in on and "BLITZ practice: ON" in st and "OFF" in off and not L.load_cfg(td)["on"],
              (on, st, off))
        json.dump({"on": False, "account": "MFFU99"}, open(os.path.join(td, "data", L.CFG_NAME), "w"))
        bad = TG.blitzlane_reply("on", td)
        check("h3 /blitzlane on with a non-Sim account in the file is refused", bad.startswith("⛔") and not L.load_cfg(td)["on"], bad)


def part_g():
    src = open(os.path.join(ROOT, "engine", "blitz_lane.py"), encoding="utf-8").read()
    check("g1 the lane never writes arming keys / the live phrase / NINJATRADER_LIVE",
          '"armed"' not in src and '"confirm"' not in src and "NINJATRADER_LIVE" not in src and "I ACCEPT" not in src)
    names = ["data/blitz_lane.json", "data/blitz_lane_state.json", "data/blitz_lane_run.json", "data/blitz_lane_run.lock", "data/blitz_lane_kill",
             "data/blitz_lane_stop", "data/blitz_lane_start.json", "data/blitz_grad.json", "data/ninjatrader_state_blitzlane.json",
             "logs/ninjatrader_oif_blitzlane.log"]
    r = subprocess.run(["git", "check-ignore"] + names, cwd=ROOT, capture_output=True, text=True)
    check("g2 every lane file is gitignored (the PC's writers leave git status clean)", len(r.stdout.split()) == len(names), r.stdout)
    from engine import of_lane as OL
    check("g3 the OF lane's Sim101 fallback sees the BLITZ practice lane", "BLITZ practice lane" in open(OL.__file__, encoding="utf-8").read())


def part_r():
    """red team (day-blitz-sim-rt): the lane gives Sim101 back when flat, a busy lock never disables it for the day, a 2nd kill the
    same day still closes, the OF lane's fallback really sees the switch (behaviour, not a source grep)."""
    from engine import blitz as B
    from engine import blitz_lane as L
    sigs = [r for r in B.backtest(bars()) if r["day"] == DAY]
    s1, s2 = sigs[0], sigs[1]
    with tempfile.TemporaryDirectory() as td:
        R = Rig(td)
        R.run(s1["entry_t"] - 600, s1["entry_t"] + 30, every=10)
        held_open = R.ad is not None and bool(L._lock_held("Sim101", R.nd)) is False   # ours (same process): the probe opens a new fd
        R.run(s1["entry_t"] + 30, s1["exit_t"] + 120, every=10)
        tr = [x for x in R.S()["trades"] if x["entry_t"] == s1["entry_t"]]
        check("r1 flat after a trade: the lane gives the Sim101 lock back (ATLAS's Sim week / a Sim check are not locked out)",
              tr and tr[0]["status"] == "closed" and R.ad is None and L._lock_held("Sim101", R.nd) == [], (R.ad, tr and tr[0]["status"]))
        # someone else holds Sim101 at the next signal: refused, and the lane keeps no disabled adapter (the next signal re-checks)
        import fcntl
        lp = os.path.join(R.nd, "le_locks", "Sim101.lock")
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        other = open(lp, "a+")
        try:
            fcntl.flock(other.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            pass
        R.run(s2["entry_t"] - 120, s2["entry_t"] + 30, every=10)
        x = [t for t in R.S()["trades"] if t["entry_t"] == s2["entry_t"]]
        check("r2 Sim101 locked by another process: the signal waits (busy), no disabled adapter is kept for the rest of the day",
              x and x[0]["status"] == "refused" and ("busy" in x[0]["why"] or "another bot" in x[0]["why"]) and R.ad is None,
              (x, R.ad))
        fcntl.flock(other.fileno(), fcntl.LOCK_UN)
        other.close()
        if R.ad is not None:
            R.ad.release_lock()
    with tempfile.TemporaryDirectory() as td:
        R = Rig(td)
        R.run(s1["entry_t"] - 600, s1["entry_t"] + 30, every=10)
        S = R.S()
        S["killed_day"] = DAY                              # an earlier kill today (lifted since) must not disarm this one
        json.dump(S, open(os.path.join(R.root, "data", L.STATE_NAME), "w"))
        json.dump({"kill": True}, open(os.path.join(R.root, "data", "live_state.json"), "w"))
        R.run(s1["entry_t"] + 30, s1["entry_t"] + 90, every=10)
        tr = [x for x in R.S()["trades"] if x["entry_t"] == s1["entry_t"]]
        check("r3 a 2nd kill the same day still closes the open Sim trade", tr and tr[0]["status"] == "closed" and "kill" in str(tr[0].get("why")),
              tr)
        if R.ad is not None:
            R.ad.release_lock()
    from engine import of_lane as OL
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        json.dump({"on": True, "account": "Sim101"}, open(os.path.join(td, "data", L.CFG_NAME), "w"))
        old = OL.ROOT
        OL.ROOT = td
        try:
            h = OL.sim101_holders(os.path.join(td, "nt"))
            json.dump({"on": False, "account": "Sim101"}, open(os.path.join(td, "data", L.CFG_NAME), "w"))
            h0 = OL.sim101_holders(os.path.join(td, "nt"))
        finally:
            OL.ROOT = old
        check("r4 the OF lane's Sim101 fallback sees the BLITZ lane only while it is ON",
              any("BLITZ practice lane" in w for w in h) and not any("BLITZ practice lane" in w for w in h0), (h, h0))
    _ = held_open


def _realized_feed(R, cpc=0.0):
    """wave-blitz: the fake NinjaTrader books realized $ per account at every closing fill (MNQ $2 a point, minus `cpc` a contract
    round trip, like a Sim commission template) and the hook writes le_feed/accounts.csv once a minute, as LE_BarFeed does."""
    rz = {}
    orig = R.fake._fill

    def fill(oid, qty, px):
        o = R.fake.orders[oid]
        q, avg = R.fake.pos.get((o["account"], o["instrument"]), [0, 0.0])
        dq = qty if o["action"] == "BUY" else -qty
        if q and (q > 0) != (dq > 0):
            n = min(abs(q), abs(dq))
            rz[o["account"]] = rz.get(o["account"], 0.0) + (px - avg) * n * (1 if q > 0 else -1) * 2.0 - cpc * n
        orig(oid, qty, px)
    R.fake._fill = fill
    feed = os.path.join(R.nd, "le_feed")
    os.makedirs(feed, exist_ok=True)

    def hook(R_, t):
        if int(t) % 60 == 30:
            with open(os.path.join(feed, "accounts.csv"), "w", encoding="utf-8") as fh:
                fh.write("name,time,cash,realized,unrealized,netliq\n")
                fh.write(f"Sim101,{int(t)},{100000 + rz.get('Sim101', 0.0):.2f},{rz.get('Sim101', 0.0):.2f},0,\n")
    return rz, hook


def part_rz():
    """wave-blitz: a market close's exit = NinjaTrader's real fill (from its realized $), not the last bar's close."""
    from engine import blitz_grad as G
    for cpc in (0.0, 1.0):
        with tempfile.TemporaryDirectory() as td:
            R = Rig(td)
            closes = []
            orig_do = R.fake._do

            def do(line, _o=orig_do):
                if line.startswith("CLOSEPOSITION"):
                    closes.append(R.fake.price)
                _o(line)
            R.fake._do = do
            rz, hook = _realized_feed(R, cpc)
            R.run(at(DAY, 10, 40), at(DAY, 16, 9), every=10, hook=hook)
            S = R.S()
            tr = [t for t in S["trades"] if t["day"] == DAY and t.get("filled")]
            time_tr = [t for t in tr if t.get("p_kind") == "time"]
            stop_tr = [t for t in tr if t.get("p_kind") == "stop"]
            check(f"rz1 ({cpc:g}$ commission) every trade measured from NinjaTrader's realized $ before it",
                  tr and all(t.get("rz0") and t.get("rz1") for t in tr), [(t["id"], t.get("rz0"), t.get("rz1"), t.get("rz_skip")) for t in tr])
            check(f"rz2 ({cpc:g}$) the commission a contract learned from the measured (stop) exits", S.get("rz_cpc") == cpc
                  and stop_tr and all(t.get("rz_cpc") == cpc for t in stop_tr), (S.get("rz_cpc"), [t.get("rz_cpc") for t in stop_tr]))
            check(f"rz3 ({cpc:g}$) every time exit now carries the REAL close fill (exit_src broker), slip_out scored",
                  time_tr and all(t.get("exit_src") == "broker" and not t.get("exit_est") and t.get("slip_out") is not None
                                  and any(abs(t["exit_px"] - c) < 0.01 for c in closes) for t in time_tr),
                  [(t["id"], t.get("exit_src"), t.get("exit_px"), t.get("exit_est_px"), t.get("rz_skip")) for t in time_tr] + closes)
            book = round(sum(float(t["pnl"]) for t in tr), 2)
            nt = round(rz.get("Sim101", 0.0) + cpc * sum(int(t["filled"]) for t in tr) - G.TICK * 0 - 1.90 * sum(int(t["filled"]) for t in tr), 2)
            check(f"rz4 ({cpc:g}$) the lane's $ = NinjaTrader's own realized $ (same cost model) to the cent", abs(book - nt) < 0.02,
                  (book, nt))
            if R.ad is not None:
                R.ad.release_lock()
    with tempfile.TemporaryDirectory() as td:                       # no accounts.csv (the export not running): unchanged, estimated
        R = Rig(td)
        R.run(at(DAY, 13, 40), at(DAY, 15, 0), every=10)
        tr = [t for t in R.S()["trades"] if t["day"] == DAY and t.get("filled")]
        check("rz5 no accounts.csv: nothing breaks, exits stay as before (no rz0, no broker exits)",
              tr and not any(t.get("rz0") or t.get("exit_src") for t in tr), [(t["id"], t.get("rz0")) for t in tr])
        if R.ad is not None:
            R.ad.release_lock()


def part_n():
    """wave-blitz: the cloud's nightly job (tools/blitz_grad_nightly.py) + the graduation riding ck (bzl is cut from trimmed posts)."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import blitz_grad_nightly as N
    from engine import pc_checklist as PC, blitz_grad as G
    grad = {"on": True, "account": "Sim101", "n": 0, "f": 41, "need": 40, "pf": 1.42, "net": 1880, "dd": -640, "slip": 1.1,
            "g": "graduated", "pm": 610, "since": "2027-01-20", "ga": "the ATLAS funded 25K (next to ATLAS)", "gs": "$150 risk a trade"}
    z = PC.bzg(grad)
    check("n1 ck.bzg: the graduation numbers only once graduated, small", z and z["g"] == "graduated" and z["f"] == 41
          and len(json.dumps(z, separators=(",", ":"))) <= 260 and PC.bzg({**grad, "g": "collecting"}) is None and PC.bzg(None) is None, z)
    ck = PC.block({}, bl=grad)
    check("n2 the ck block carries bzg", (ck.get("bzg") or {}).get("f") == 41, ck.get("bzg"))
    with tempfile.TemporaryDirectory() as td:
        dp = os.path.join(td, "decisions.json")
        json.dump({"updated": "2026-12-01", "items": [{"id": "other", "status": "open"}]}, open(dp, "w"))
        r0 = N.run({"kind": "le-live", "ck": {"pl": [["BLITZ", "paper", "practice on Sim101: 0 trades today, 3 of 40 to graduate"]]}},
                   decisions=dp)
        check("n3 collecting: one plain line, no card", r0["ok"] and not r0["added"] and "3 of 40" in r0["line"]
              and len(json.load(open(dp))["items"]) == 1, r0)
        r1 = N.run({"kind": "le-live", "ck": {"bzg": z}}, decisions=dp)          # bzl cut, ck carries it
        items = json.load(open(dp))["items"]
        card = next((i for i in items if i["id"] == G.DECIDE_ID), None)
        check("n4 graduated (bzl cut, ck.bzg): ONE card added, asks only", r1["added"] and card and card["status"] == "open"
              and "41 real Sim fills" in card["why"] and "Sim101" in card["why"] and "$" in card["impact"], (r1, card))
        r2 = N.run({"kind": "le-live", "bzl": grad}, decisions=dp)
        check("n5 never added twice", r2["ok"] and not r2["added"] and len(json.load(open(dp))["items"]) == 2, r2)
        r3 = N.run(None, fetch=lambda: None, decisions=dp)
        check("n6 no PC status readable: says so, changes nothing", not r3["ok"] and "no PC status" in r3["line"], r3)
        r4 = N.run({"kind": "le-live", "bzl": grad}, dry=True, decisions=os.path.join(td, "x.json"))
        check("n7 --dry prints the card, writes nothing", r4.get("card") and not os.path.exists(os.path.join(td, "x.json")), r4.get("line"))
    rc = subprocess.run([sys.executable, "-X", "utf8", "-m", "engine.blitz_grad", "decide"], cwd=ROOT, capture_output=True, text=True)
    check("n8 engine.blitz_grad decide without --feed points at the nightly job (the old default file is not a status post)",
          rc.returncode == 2 and "blitz_grad_nightly" in rc.stdout, rc.stdout[-200:])


def part_rt():
    """wave-blitz-rt: the real-exit guards (contamination, overlap, never raises) and the public-text guard (ck / bzl / the card)."""
    from engine import blitz_lane as BL, blitz_grad as G, pc_checklist as PC
    T0 = 1_780_000_000

    def S_with(trs):
        return {"trades": trs, "log": []}

    def row(nd, t, rz):
        os.makedirs(os.path.join(nd, "le_feed"), exist_ok=True)
        with open(os.path.join(nd, "le_feed", "accounts.csv"), "w", encoding="utf-8") as fh:
            fh.write(f"name,time,cash,realized,unrealized,netliq\nSim101,{int(t)},100000,{rz:.2f},0,\n")

    def stop_tr(i, t, fill, ex, d=1, q=1):
        return {"id": f"s{i}", "account": "Sim101", "status": "closed", "filled": q, "d": d, "fill_px": fill, "exit_px": ex,
                "stop": ex, "exit_t": t, "decided_t": t - 600, "exit_est": False}

    with tempfile.TemporaryDirectory() as nd:
        # a measured stop exit: -10 pts long 1 micro = -$20 gross, NinjaTrader books -$21 (cpc $1) -> calibration 1.0
        a = {**stop_tr(1, T0, 20000.0, 19990.0), "rz0": [T0 - 900, 0.0]}
        # a time exit estimated at 20010, the broker says +8 pts real (realized -21 -> -5 = +16 net, +17 gross) -> 20008.5
        b = {"id": "t2", "account": "Sim101", "status": "closed", "filled": 1, "d": 1, "fill_px": 20000.0, "exit_px": 20010.0,
             "exit_est": True, "stop": 19990.0, "exit_t": T0 + 600, "decided_t": T0 + 100, "rz0": [T0 + 60, -21.0]}
        S = S_with([a, b])
        row(nd, T0 + 30, -21.0)
        BL._broker_exits(S, nd, T0 + 31)
        row(nd, T0 + 630, -5.0)
        BL._broker_exits(S, nd, T0 + 631)
        check("rt1 a measured stop teaches the commission ($1 a contract), the time exit becomes the broker's (20,008.50)",
              S.get("rz_cpc") == 1.0 and b.get("exit_src") == "broker" and b["exit_px"] == 20008.5 and b.get("exit_est_px") == 20010.0,
              (S.get("rz_cpc"), b))
        # another fill on Sim101 in the window (the realized $ jumps 50 pts): the broker exit is NOT used, the estimate stays
        c = {"id": "t3", "account": "Sim101", "status": "closed", "filled": 1, "d": 1, "fill_px": 20000.0, "exit_px": 20010.0,
             "exit_est": True, "stop": 19990.0, "exit_t": T0 + 1200, "decided_t": T0 + 700, "rz0": [T0 + 660, -5.0]}
        S["trades"].append(c)
        row(nd, T0 + 1230, -5.0 + 120.0)
        BL._broker_exits(S, nd, T0 + 1231)
        check("rt2 something else traded the account (exit 50+ pts from the estimate): not used, stays estimated, says why",
              c.get("exit_est") is True and c.get("exit_src") is None and "not used" in str(c.get("rz_skip")), c)
        # the next trade started before NinjaTrader's row: that row mixes two trades -> skipped
        d_ = {"id": "t4", "account": "Sim101", "status": "closed", "filled": 1, "d": -1, "fill_px": 20000.0, "exit_px": 19995.0,
              "exit_est": True, "stop": 20010.0, "exit_t": T0 + 1800, "decided_t": T0 + 1700, "rz0": [T0 + 1690, 115.0]}
        e = {"id": "t5", "account": "Sim101", "status": "open", "filled": 1, "d": 1, "decided_t": T0 + 1805}
        S["trades"] += [d_, e]
        row(nd, T0 + 1810, 125.0)
        BL._broker_exits(S, nd, T0 + 1811)
        check("rt3 the next trade began before the row: skipped (never a two-trade $ booked as one exit)",
              "next trade" in str(d_.get("rz_skip")) and d_.get("exit_est") is True, d_)
        # no row within 10 minutes: estimated for good
        f = {"id": "t6", "account": "Sim101", "status": "closed", "filled": 1, "d": 1, "fill_px": 1.0, "exit_px": 2.0, "exit_est": True,
             "stop": 0.0, "exit_t": T0 + 3000, "decided_t": T0 + 2900, "rz0": [T0 + 2890, 0.0]}
        S2 = S_with([f])
        BL._broker_exits(S2, nd, T0 + 3000 + BL.RZ_WAIT_S + 1)
        check("rt4 no fresh row within 10 min: stays estimated, marked", f.get("rz_skip") and f.get("exit_est") is True, f)
        # rz0 is NOT taken while the previous trade's close is not yet in NinjaTrader's row
        S3 = S_with([stop_tr(7, T0 + 5000, 1.0, 0.0)])
        row(nd, T0 + 4990, 0.0)
        check("rt5 no rz0 from a row older than the previous close (+3 s)", BL._rz_before(S3, "Sim101", nd, T0 + 5010) is None
              and BL._rz_before(S_with([]), "Sim101", nd, T0 + 5010) == [T0 + 4990, 0.0])
        bad = S_with([{"id": "x", "status": "closed", "filled": "two", "fill_px": "?", "exit_px": 1, "rz0": [1, 0], "rz1": [2, 0],
                       "d": 1}, None])
        try:
            BL._broker_exits(bad, nd, T0)
            ok = "rz_error" in bad
        except Exception:  # noqa: BLE001
            ok = False
        check("rt6 junk trade rows: _broker_exits never raises (rz_error kept)", ok, bad.get("rz_error"))
    # public-text guard: an account id typed as grad_account never reaches ck / the card
    leak = {"g": "graduated", "f": 41, "need": 40, "pf": 1.4, "net": 1800, "dd": -600, "slip": 1.0, "account": "MFFU1234567",
            "ga": "MFFUEV25K-1234567", "gs": "2 micros on acct 98765432", "pm": 600, "since": "2027-01-20"}
    z = PC.bzg(leak)
    card = G.card_from_feed({"ck": {"bzg": z}})
    blob = json.dumps([z, card])
    check("rt7 an account id / number in grad_account / grad_size / account never rides ck.bzg or the public card",
          "1234567" not in blob and "98765432" not in blob and z["ga"] == G.DEFAULT_GA and z["gs"] == G.DEFAULT_GS, blob[:300])
    ok_t = G.public_text("$200 risk a trade on the Builder 50K", "D")
    check("rt8 plain words pass through (defaults, $ sizes, 25K / 50K)", ok_t.startswith("$200") and G.public_text(G.DEFAULT_GS) == G.DEFAULT_GS
          and G.public_text(G.DEFAULT_GA) == G.DEFAULT_GA and G.public_text("x@y.com", "D") == "D", ok_t)
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "data"))
        json.dump({"on": True, "account": "Sim101", "grad_account": "the 25K 1234567890"}, open(os.path.join(td, "data", BL.CFG_NAME), "w"))
        json.dump({"trades": []}, open(os.path.join(td, "data", BL.STATE_NAME), "w"))
        g = G.evaluate([], {"grad_rule": "g1"}, {"state": "graduated", "since": "2027-01-20", "card": {"id": G.DECIDE_ID}})
        json.dump(g, open(os.path.join(td, "data", "blitz_grad.json"), "w"))
        lt = BL.lane_tiny(td) or {}
        check("rt9 lane_tiny (the public bzl block): grad_account with an id -> the plain default", lt.get("ga") == G.DEFAULT_GA
              and "1234567890" not in json.dumps(lt), lt)


def main():
    for f in (part_b, part_e, part_f, part_g, part_h, part_c, part_d, part_r, part_a, part_a2, part_n, part_rz, part_rt):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{f.__name__} ran", False, f"{e.__class__.__name__}: {e}")
    n = sum(RES)
    print(f"\n{n}/{len(RES)} passed")
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
