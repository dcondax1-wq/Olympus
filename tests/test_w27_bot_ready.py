"""12-28 night: the bot safety pieces and the Noise band practice (fake money) on ONE simulated PC, which nothing had tested together.
The REAL LiveBot runs his five accounts through the keep-alive Monday (tools/rehearse_monday.py) while the practice lane trades a Sim
account in the same simulated NinjaTrader. Temp folders only, no network, nothing real can trade.
  a. a practice trade held over 15:33-15:48: the five keep-alives still go out, no practice order in between, "flat" is judged on the
     real accounts only (remote update / restart, the frozen-server restart, the files)
  b. the owner's KILL SWITCH stops the practice lane too (it used to buy again at the next half hour), until he starts the bot again
  c. a Sim account that is gone from NinjaTrader: no order file; a power cut with a practice trade open: closed the next morning
  d. random days (restarts, kills, FLATTEN, switch off / on, a real-looking account name in the file): never an order for a real
     account, never an entry while anything says stop
  e. a newer, shorter pause: when it ends the standing "trading off" word still holds, keep-alive allowed; the update waits and restarts
    python -X utf8 -m tests.test_w27_bot_ready          (~1.5 min)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]

from engine import autoupdate as AU, deadman as DM, entry_pause as EP, noise_lane as L  # noqa: E402
from engine.ninjatrader import is_sim, nt_instrument  # noqa: E402
from tests import test_noise_lane as N  # noqa: E402
from tools import rehearse_day as RD, rehearse_monday as M  # noqa: E402

SIM, RES = "Sim103", []
ALL5 = set(M.KEYS)


def check(name, ok, info=""):
    RES.append((name, bool(ok)))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:900]}"), flush=True)


class Feed:
    """engine.noise_lane.Feed's reads from the rehearsal's bars."""

    def __init__(self, rig):
        self.rig, self.nd = rig, rig.folder

    def bars(self, now):
        d = self.rig.read_hist("NQ", "5m")
        return d[d["time"] >= now - 40 * 86400], "ok"

    def open_now(self, now):
        m = int(now) // 60 * 60
        return (m, self.rig.o1[m]) if m in self.rig.o1 else None

    def contract(self, now):
        return nt_instrument("MNQ", dt.date.fromisoformat(M.DAY))

    def archive(self, root):
        return None


class Both(M.Day):
    """The rehearsal's day with the practice lane as a second program on the same NinjaTrader folder. hold = +1 / -1: it holds one Sim
    trade from 15:00 on (a far stop); else it takes a long at every half hour it is flat (its band is set far below the price)."""

    def __init__(self, name, hold=0, **kw):
        super().__init__(name, **kw)
        self.hold, self.ad, self.held, self.sent, self.looks, self.lane_errors, self.book = hold, None, False, [], [], [], None

    def files(self):
        super().files()
        rig = self.rig
        with open(os.path.join(rig.folder, "le_feed", "accounts.csv"), "a", encoding="utf-8") as fh:
            fh.write(f"{SIM},{int(rig.now)},100000,0,0,\n")
        if self.bot is None:
            json.dump({"on": True, "account": SIM, "nt_folder": rig.folder}, open(os.path.join(rig.data, L.CFG_NAME), "w"))
            L.save_state({"day": M.DAY, "done_j": -1, "late_j": -1, "trades": [], "log": [], "ctx": {
                "day": M.DAY, "ok": True, "sig": [1e5 if self.hold else -1e3] * L.NB, "pc": 25000.0, "gaps": []}}, rig.tmp)
            do = rig.fake._do
            rig.fake._do = lambda ln: (self.sent.append((RD.hm(rig.now), ln)), do(ln))[1]
            return
        try:
            r = L.tick(now=float(rig.now), root=rig.tmp, ad=self.ad, feed=Feed(rig), clock=rig.clock, wire=self.wire)
            self.ad = r["ad"]
            if self.hold and not self.held and rig.now >= M.at(15):
                self.held = True
                self.open_one()
        except Exception as e:  # noqa: BLE001
            self.lane_errors.append((RD.hm(rig.now), f"{e.__class__.__name__}: {e}"))
        self.book = L.load_state(rig.tmp)
        pos = RD.positions(rig)
        self.looks.append((RD.hm(rig.now), pos.get(SIM, 0), sum(a != SIM for a in pos), AU.bot_flat_reason(self.bot),
                           AU.accounts_flat_reason(rig.tmp), DM.nt_open(rig.folder, rig.now)))

    def wire(self, ad):
        ad._sleep = lambda s: (self.rig.fake.process(), setattr(self.rig, "now", self.rig.now + s))

    def open_one(self):
        rig, d, t, px = self.rig, self.hold, M.at(15, 0, 0), self.rig.fake.price
        self.ad = L.make_adapter(L.load_cfg(rig.tmp), rig.tmp, rig.folder, rig.clock)
        self.wire(self.ad)
        self.ad.tick()
        S, st = L.load_state(rig.tmp), px - 400 * d
        S["trades"].append({"id": f"N|{t}", "day": M.DAY, "d": d, "j": L.LAST_J, "signal_t": t, "signal_px": px, "entry_t": t, "est": px, "qty": 1,
                            "decided_t": float(rig.now), "open_next": px, "stop_raw0": st, "stop_raw": st, "stop": st, "stop_now": st,
                            "target": round(px * (1 + d * L.FAR) * 4) / 4, "sigma": 9.0, "account": SIM})
        L._send(S, self.ad, S["trades"][-1], rig.now, rig.tmp)
        L.save_state(S, rig.tmp)

    def practice(self):
        return [x for x in self.sent if SIM in x[1] or "noiselane" in x[1]]


def part_a():
    d = Both("a practice short held over the window", hold=-1, start=M.at(14, 50), until=M.at(15, 58))
    r = d.run()
    alive = {k for k, x in r["rows"].items() if x["filled"]}
    check("a. a practice SHORT open from 15:00: all five real accounts still get their 1-MNQ keep-alive", alive == ALL5, r["rows"])
    check("a. ... no strategy trade, no error on either side, nothing left open", not r["strategy_entries"] and not r["errors"] and
          not d.lane_errors and not r["open_end"] and not r["bad_lines"], (r["strategy_entries"], r["errors"], d.lane_errors, r["open_end"]))
    p = d.practice()
    check("a. ... no practice order between 15:25 and 15:52; one close at 15:55", not [x for x in p if "15:25" <= x[0] < "15:52"] and
          p[-1][0].startswith("15:55") and p[-1][1].startswith(f"CLOSEPOSITION;{SIM};"), p)
    only = [x for x in d.looks if x[1] and not x[2] and (x[0] < "15:33" or "15:42" <= x[0] < "15:55")]
    check(f"a. only the practice trade open = flat for the phone's update / restart, the files and the frozen-server restart ({len(only)} looks)",
          len(only) > 10 and all(x[3:] == (None, None, None) for x in only), [x for x in only if x[3:] != (None, None, None)][:3])
    both = [x for x in d.looks if x[1] and x[2]]
    check(f"a. a real keep-alive open next to it = NOT flat ({len(both)} looks)", both and all(x[3] and x[5] for x in both), both[:3])


def part_b():
    d = Both("kill at 14:05", start=M.at(13, 55), until=M.at(15, 6), faults=[M.F(M.at(14, 5), lambda x: x.bot.kill_switch())])
    r = d.run()
    p = d.practice()
    check("b. (the practice lane bought at 14:00)", any(x[0].startswith("14:00") and ";MARKET;" in x[1] for x in p), p)
    check("b. his KILL SWITCH at 14:05: the practice lane sends no entry at 14:30 or 15:00", not [x for x in p if x[0] >= "14:06" and
          x[1].startswith("PLACE")] and not r["open_end"] and not d.lane_errors, (p, r["open_end"], d.lane_errors))
    why = [t.get("why") for t in d.book["trades"] if t["j"] >= 59]
    check("b. ... and it says why", len(why) == 2 and all(w == "the KILL switch is on" for w in why), why)
    with tempfile.TemporaryDirectory() as td:
        rig = N.Rig(td)
        live = rig.p("live_state.json")

        def put(text, ns):
            open(live, "w").write(text)
            os.utime(live, ns=(ns, ns))
        got = [L.killed(rig.root)]
        for i, text in enumerate(('{"kill": true}', '{"kill": tr', '{"kill": false}', '{"kill": "true"}')):
            put(text, 10 ** 18 + i)
            got.append(L.killed(rig.root))
        check("b. on with the kill, kept while the file is half written, off again once he starts the bot (kill false)",
              got == [None, "KILL switch", "KILL switch", None, None], got)
        put('{"kill": true}', 10 ** 18 + 9)
        started = []
        k = L.kick(N.at("2026-12-10", 11), rig.root, popen=lambda *a, **kw: started.append(a))
        check("b. ... its runner is not started again while the kill is on", k == "kill" and not started and
              L.loop_should_stop(rig.root, None, N.at("2026-12-10", 11)) == "off" and "KILL switch is on" in L.status_text(rig.root), k)


def part_c():
    day = "2026-12-10"
    with tempfile.TemporaryDirectory() as td:
        rig = N.Rig(td, account="Sim109")
        d = os.path.join(rig.nd, "le_feed")
        os.makedirs(d, exist_ok=True)

        def tick(t, go=rig.tick):
            open(os.path.join(d, "accounts.csv"), "w").write(f"name,time,cash,realized,unrealized,netliq\nSim101,{int(t)},100000,0,0,\n")
            return go(t)
        rig.tick = tick
        T = rig.day(day)
        check("c. the Sim account was removed in NinjaTrader: no order file at all, said why", T and not rig.sent and
              all("does not list Sim109" in (t.get("why") or "") for t in T), (rig.sent[:2], T[:1]))
    day, back = "2026-12-18", "2026-12-21"                 # a long from 11:30 that would run to 15:55 (a Friday)
    with tempfile.TemporaryDirectory() as td:
        rig = N.Rig(td)
        rig.tick(N.at(day, 9, 28))
        rig.run(day, 0, 40)
        n = len(L._open_trades(rig.S()))
        rig.restart()                                      # the power goes; its DAY stop is gone by Monday, the position is not
        for k, o in rig.fake.orders.items():
            if o["state"] == "WORKING":
                o["state"] = "CANCELLED"
                rig.fake._state(k, o)
        rig.sent.clear()
        started = []
        k = L.kick(N.at(back, 9, 25), rig.root, popen=lambda *a, **kw: started.append(a))
        rig.tick(N.at(back, 9, 26))
        rig.tick(N.at(back, 9, 26, 5))
        check("c. a power cut on Friday with a practice trade open: started again Monday 9:25, closed with one order, nothing left",
              n == 1 and k == "started" and len(started) == 1 and [x[2] for x in rig.sent] == ["CLOSEPOSITION"] and
              not [q for q, _a in rig.fake.pos.values() if q] and not L._open_trades(rig.S()), (n, k, rig.sent, rig.fake.pos))


def part_d(days=16):
    full, bad, entries, hits = [x for x in N.REF.D().days if "2026-03-01" <= x <= "2026-12-20"], [], 0, 0
    for k in range(days):
        rnd = random.Random(2800 + k)
        day = rnd.choice(full)
        with tempfile.TemporaryDirectory() as td:
            rig = N.Rig(td, account=SIM)
            st = {"on": True, "kill": False, "flat": False, "acct": SIM}
            rig.tick(N.at(day, 9, 28))
            for j in range(L.NB):
                if rnd.random() < 0.05:
                    hits += 1
                    e = rnd.choice(("restart", "kill", "start", "flatten", "off", "on", "real", "sim"))
                    if e == "restart":
                        rig.restart()
                    elif e in ("kill", "start"):
                        st["kill"] = e == "kill"
                        json.dump({"kill": st["kill"]}, open(rig.p("live_state.json"), "w"))
                        os.utime(rig.p("live_state.json"), ns=(10 ** 18 + j, 10 ** 18 + j))
                        if st["kill"]:
                            rig.fake._do("FLATTENEVERYTHING;;;;;;;;;;;;")       # the bot's kill reaches every account in NinjaTrader
                    elif e == "flatten":
                        st["flat"] = True
                        json.dump({"t": int(rig.now[0]), "day": day}, open(rig.p("of_lane_flatten.json"), "w"))
                    else:
                        st["on"] = {"off": False, "on": True}.get(e, st["on"])
                        st["acct"] = {"real": rnd.choice(("MFFUEVBLDR12345", "SIM-MFFU-1", "LFE0501")), "sim": rnd.choice((SIM, "Sim104"))}.get(e, st["acct"])
                        rig.cfg(on=st["on"], account=st["acct"], armed=True)
                n = len(rig.sent)
                rig.bar(day, j)
                for hms, acct, cmd, ln in rig.sent[n:]:
                    ent = ";MARKET;" in ln
                    entries += ent
                    if (acct and not is_sim(acct)) or cmd not in ("PLACE", "CHANGE", "CANCEL", "CLOSEPOSITION") \
                            or (ent and (not st["on"] or st["kill"] or st["flat"] or not is_sim(st["acct"]))) \
                            or ("15:25:00" <= hms < "15:52:00" and not (cmd == "CHANGE" and hms < "15:32:00")):
                        bad.append((day, hms, ln, dict(st)))
                if sum(abs(q) for q, _a in rig.fake.pos.values()) > 1:
                    bad.append((day, j, "more than 1 MNQ", dict(rig.fake.pos)))
            rig.tick(N.at(day, 16, 0, 2))
            rig.tick(N.at(day, 16, 6, 2))
            if any(q for q, _a in rig.fake.pos.values()) or any(o["state"] == "WORKING" for o in rig.fake.orders.values()) or rig.fake.errors:
                bad.append((day, "left at the end", dict(rig.fake.pos), rig.fake.errors[:1]))
    check(f"d. {days} random days, {hits} restarts / kills / switches, {entries} entries: only Sim orders, none while anything says stop, 1 MNQ at "
          "most, flat at the end", entries >= 5 and hits >= 30 and not bad, (entries, hits, bad[:3]))


def part_e():
    real = EP._REAL

    def at(s):
        return dt.datetime.fromisoformat(s).replace(tzinfo=EP.ET).timestamp()
    word = json.load(open(EP.OFF_PATH, encoding="utf-8"))
    t0 = at(word["until"]) - 10 * 86400
    with tempfile.TemporaryDirectory() as td:
        p = EP._REAL = os.path.join(td, EP.NAME)
        try:
            EP.set_pause(dt.datetime.fromtimestamp(t0 + 8 * 86400, EP.ET).date().isoformat(), now=t0, path=p, keepalive=True)
            EP.set_pause(dt.datetime.fromtimestamp(t0 + 3 * 86400, EP.ET).date().isoformat(), now=t0 + 60, path=p)      # shorter, from the dashboard
            a, b = EP.active(t0 + 86400, p), EP.active(t0 + 4 * 86400, p)
        finally:
            EP._REAL = real
    check("e. a newer, shorter pause replaces the longer one; when it ends the standing word still blocks every strategy, keep-alive allowed",
          a and a["src"] == "pc" and b and b["src"] == "repo" and b["keepalive"] is True and b["until"] == int(at(word["until"])), (a, b))
    check("e. the updater restarts the bot for this change (not 'site only')", AU.needs_restart(["engine/noise_lane.py"])[0] and
          AU.needs_restart(["engine/ninjatrader.py"])[0] and not AU.needs_restart(["tests/test_noise_lane.py"])[0])
    touched = []

    class Sh:
        cwd = ROOT

        def git(self, *a, **k):
            touched.append(a)
            return 1, "no git here"

        def py(self, *a, **k):
            return 0, ""

        def log(self, *a):
            pass
    said = [AU.run_update(Sh(), mode=m, now=at(t), flat=f, state={"enabled": True}, env={})["reason"] for m, t, f in (
        ("manual", "2026-12-29T15:35", None), ("hourly", "2026-12-29T15:59", None), ("manual", "2026-12-29T16:05", "ATLAS has a position open"))]
    check("e. ... and waits: nothing touched before 16:00 ET or while a real account is open", not touched and "trading hours" in said[0] and
          "trading hours" in said[1] and "not flat" in said[2], (said, touched))


def main() -> int:
    for f in (part_e, part_c, part_d, part_b, part_a):
        f()
    bad = [n for n, ok in RES if not ok]
    print(f"\n{len(RES) - len(bad)} of {len(RES)} passed" + (f"; FAILED: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
