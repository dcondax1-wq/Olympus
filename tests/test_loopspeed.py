"""night-1215-loopspeed: ATLAS (account B) probes its 5m open within seconds even when the poll's read-only work is slow.

The PC bot held ATLAS's own 5m opens "too late" (12-10: 59 holds, 12-14: 11; 49-215 s after the open): slow read-only work
(ES learning bars, Bot Brain, alerts, charts) ran BEFORE account B in each poll and pushed the next +2 s / +32 s poll a
minute late. Now B runs right after LIT's routing (and the other accounts' orders), the read-only tail runs only while it
fits before the next scheduled poll, every probe sizes from the larger of the two stop distances (open vs price now) and
the time is checked again right before the order.

    python -X utf8 -m tests.test_loopspeed            # ~3-6 min, temp folders + fake NinjaTrader, nothing real

  1. timing replay (the real LiveBot + account B on fake NinjaTrader, polled by its OWN scheduler, _sleep_s): with three
     read-only steps that each take 25 s (75 s a poll, worse than the PC), B's 5m open is probed and routed <= 5 s after
     the open, every 5m open in the window gets its +2 s poll, the slow steps are deferred (health poll_steps "deferred")
     and still run (forced) at polls that end before the next 5m open
  2. the same replay with the budget off (every step every poll, the old schedule): 5m opens are first polled > 45 s
     late (the test can see the problem it fixes)
  3. size from the larger stop distance on every probe: same price = same size; price moved away from the stop = smaller
     size (never bigger); price past the stop / target = not chased
  4. the time again right before the order: a probe that became > MAX_AGE_S late while it ran sends nothing ("late")
  5. the le-live post carries the steps: accounts.poll_steps_block small (< 1.5 KB), live_publish keeps it
  6. the chronos waterfall (engine/poll_waterfall.py): one JSONL row per poll, the open's row with every timestamp, p50 / p95
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import account_b as AB  # noqa: E402
from engine import live  # noqa: E402
from engine import second  # noqa: E402

RES = []
SLOW_S = 25.0


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:700]}"), flush=True)


def pick(H):
    """A 2026 day with an ATLAS member trade between 10:00 and 14:30 ET and no LIT trade (B's own open, nothing else)."""
    from tests.test_second_account_b import KEYS, research_b
    days = sorted({d for k in KEYS for d in H.ref.sec[k]})
    for day in days:
        if not ("2026-02-01" <= day <= "2026-10-15") or H.ref.lit.get(day):
            continue
        for t in research_b(H, day):
            h = live._et(int(t["entry_t"]))
            if 10 <= h.hour < 14 or (h.hour == 14 and h.minute <= 30):
                return day, t
    return None, None


def simulate(H, b, fake, start, end):
    """The bot's own loop on the harness clock: poll, then sleep b._sleep_s() (aligned +2 s / +32 s)."""
    clock, polls, w = H.clock, [], float(start)
    while w < end:
        H.rp.now = int(w)
        clock.base, clock.t0, clock.running = float(w), clock.src(), True
        last = int(w) - int(w) % 60 - 60
        if last in H.c1:
            fake.move(H.c1[last])
        try:
            b.poll_once()
        except Exception as e:  # noqa: BLE001
            polls.append((w, w, {"error": f"{e.__class__.__name__}: {e}"}))
        t_end = clock()
        clock.base, clock.running = t_end, False
        polls.append((w, t_end, dict(b.health.get("poll_steps") or {})))
        w = t_end + b._sleep_s()
    return polls


def slow(b, H):
    def mk(fn):
        def w(*a, **k):
            H.clock.base += SLOW_S           # the PC's slow read-only work (disk, network, GIL)
            return fn(*a, **k)
        return w
    for n in ("_alerts_tick", "_brain_tick", "_tp_alert_tick"):
        setattr(b, n, mk(getattr(b, n)))


def replay(H, day, trade, budget):
    from tests.test_second_account_b import ab_block, bot_b
    tb = int(trade["entry_t"])
    ab = ab_block("builder25k", day)
    b, fake = bot_b(H, f"loop_{budget}_{day}", tb - 1500, ab)
    b.cfg["tail_budget"] = budget
    b.cfg["waterfall_path"] = os.path.join(H.tmp, f"wf_{budget}.jsonl")
    b.cfg.pop("poll_sec", None)
    slow(b, H)
    polls = simulate(H, b, fake, tb - 1500 + 2, tb + 600)
    return b, polls, tb


def part12(H):
    day, trade = pick(H)
    check("1. found a 2026 day with an ATLAS trade and no LIT trade", day is not None)
    if day is None:
        return
    print(f"   day {day}: {trade['key']} {'LONG' if int(trade['dir']) == 1 else 'SHORT'} at "
          f"{live._et(int(trade['entry_t'])):%H:%M} ET", flush=True)
    b, polls, tb = replay(H, day, trade, True)
    B = b.acct_b
    probes = {int(x["tb"]): x for x in b.health.get("atlas_opens") or []}
    pr = probes.get(tb) or {}
    sent = [r for r in B.ledger if r.get("side") in ("buy", "sell") and int(r.get("entry_t") or 0) == tb]
    check("1. budget on, 75 s of slow read-only work a poll: B probes the open <= 5 s after it (poll start <= 3 s)",
          pr and pr.get("age_s", 99) <= 3 and pr.get("probe_s", 99) <= 5, (pr, [(live._et(int(w)).strftime('%H:%M:%S'),
                                                                              round(e - w, 1)) for w, e, _ in polls[-12:]]))
    check("1. ... and its order goes out <= 5 s after the open (send_s), the research trade routed on Sim102",
          len(sent) == 1 and pr.get("send_s", 99) <= 5 and sent[0]["side"] == ("buy" if int(trade["dir"]) == 1 else "sell"),
          (pr, sent, [x["text"] for x in list(b.log)[:8]]))
    opens = [t for t in range(tb - 1200, tb + 600, 300)]
    first = {o: min((w - o for w, _e, _ in polls if w >= o), default=None) for o in opens}
    check("1. ... every 5m open in the window gets its +2 s poll (first poll <= 3 s after each open)",
          all(v is not None and v <= 3 for v in first.values()), {live._et(o).strftime('%H:%M'): v for o, v in first.items()})
    dfr = [p.get("deferred") or [] for _w, _e, p in polls]
    ran = sum(1 for _w, _e, p in polls if "brain" in (p.get("ms") or {}))
    check("1. ... the slow steps are deferred (poll_steps 'deferred') and still run (forced) at polls ending before the next open",
          any(dfr) and ran >= 2 and all(not ("brain" in (p.get("ms") or {}) and e > o + 2 and w < o)
                                         for w, e, p in polls for o in opens),
          (sum(1 for x in dfr if x), ran))
    ps = polls[-1][2]
    check("1. ... poll_steps has the step times (bars, lit_run, route, atlas, total)",
          all(k in (ps.get("ms") or {}) for k in ("bars", "lit_run", "route", "atlas")) and ps.get("total_ms") is not None, ps)

    from engine import poll_waterfall as PW
    rows = PW.load(b.cfg["waterfall_path"])
    ro = [r for r in rows if r.get("open") and r.get("tb") == tb]
    w = b.health.get("waterfall") or {}
    check("6. chronos waterfall: one JSONL row per poll; the open's row has read / LIT calc / routed / ATLAS probe-calc-sent",
          len(rows) == len(polls) and len(ro) == 1 and all(ro[0].get(k) is not None for k in ("read", "calc_start", "calc_end", "routed"))
          and all(k in ro[0].get("atlas_open", {}) for k in ("probe_s", "calc_start_s", "calc_end_s", "send_s", "sub_s"))
          and ro[0]["atlas_open"]["sub_s"] <= 5, (len(rows), len(polls), ro))
    check("6. ... p50 / p95 summary in health (le-live health.poll.waterfall)", w.get("n", 0) >= 5 and "lit_calc" in w
          and "atlas_sent" in w, w)
    b2, polls2, _ = replay(H, day, trade, False)
    first2 = {o: min((w - o for w, _e, _ in polls2 if w >= o), default=None) for o in opens}
    late = [v for v in first2.values() if v is None or v > 45]
    check("2. budget off (every slow step every poll, the old way): 5m opens first polled > 45 s late (the problem is real)",
          len(late) >= 1, {live._et(o).strftime('%H:%M'): v for o, v in first2.items()})
    pr2 = [x for x in b2.health.get("atlas_opens") or [] if x.get("age_s", 99) <= 3]
    check("2. ... yet a poll that starts on time and runs all 75 s of slow work probes B's open first (probe_s - age_s <= 2)",
          pr2 and all(x["probe_s"] - x["age_s"] <= 2 for x in pr2), b2.health.get("atlas_opens"))


class FakeBot:
    def __init__(self, now, price):
        self._now = now
        self.state = {"price": price}
        self.ledger, self._open_routed, self.accts, self.kill, self.state_path = [], None, None, False, None
        self.cfg = {"adapter": "paper", "sym": "NQ"}
        self.health, self.logs = {}, []

    def clock(self):
        return self._now

    def _log(self, kind, text, **kw):
        self.logs.append((kind, text))

    def _note_error(self, text):
        self.logs.append(("error", text))

    def _push_send(self, p):
        pass


class Paper:
    name = "paper"

    def __init__(self):
        self.sent = []

    def send(self, action):
        self.sent.append(dict(action))
        return {"ok": True}


def part345():
    import tempfile
    import shutil
    from tests import test_atlas_miss as AM
    tmp = tempfile.mkdtemp(prefix="loopspeed_")
    try:
        TB, SIG, KEY = AM.TB, AM.SIG, AM.KEY

        def go(price, adv=0.0, now=None):
            bot = FakeBot(now if now is not None else TB + 3, price)
            B = AB.AccountB(bot, AM.spec(), state_path=os.path.join(tmp, f"b{len(os.listdir(tmp))}.json"))
            B.adapter = Paper()
            real = second.run

            def run(*a, **k):
                bot._now += adv                      # the model run took `adv` seconds
                return {"strategies": {KEY: {"short": "S/R", "trades": [dict(SIG)]}}}
            second.run = run
            try:
                df5, df1 = AM.frames()
                B.entry(df5, df1, {"strategies": {KEY: {"short": "S/R", "route": True}}}, [KEY], "NQ", TB + 3)
            finally:
                second.run = real
            return B, [a for a in B.adapter.sent if a.get("side") in ("buy", "sell")]
        risk = SIG["entry"] - SIG["stop"]
        B0, s0 = go(SIG["entry"])
        r0, w0 = B0.size_risk(SIG, 1, risk, SIG["entry"])
        check("3. on time, price = the open: sized from the open's stop distance (unchanged), routed",
              r0 == risk and w0 is None and len(s0) == 1, (r0, w0, s0))
        q0 = s0[0]["qty"] if s0 else 0
        B1, _ = go(SIG["entry"] + 40)                 # LONG: price 40 pts further from the stop
        r1, w1 = B1.size_risk(SIG, 1, risk, SIG["entry"])
        sz = lambda r: B1.size({"risk_pts": r, "tgt_pts": SIG["target"] - SIG["entry"]}, B1.eval_state(TB), KEY)["qty"]
        check("3. price moved away from the stop: sized from the larger distance (never a bigger size)",
              r1 == risk + 40 and w1 is None and sz(r1) <= sz(risk), (r1, w1, sz(r1), sz(risk)))
        B2, s2 = go(SIG["stop"] - 1)
        check("3. price already past the stop: not chased (no order, reason kept)",
              not s2 and "past the stop" in ((B2.held.get(str(TB)) or {}).get("why") or ""), B2.held)
        B3, s3 = go(SIG["target"] + 1)
        check("3. price already past the target: not chased", not s3 and "past the target" in ((B3.held.get(str(TB)) or {}).get("why") or ""),
              B3.held)
        B4, s4 = go(SIG["entry"], adv=AB.MAX_AGE_S + 5)
        h4 = B4.held.get(str(TB)) or {}
        check(f"4. the probe started 3 s after the open but the order was ready {AB.MAX_AGE_S + 8} s after it: nothing sent",
              not s4 and B4.open_t is None and h4.get("why", "").startswith("late: the order was ready"), (s4, h4))
        check("4. ... on time: probe_s / send_s recorded", (B0.last_probe or {}).get("send_s") is not None and q0 >= 1, B0.last_probe)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part5():
    from engine import accounts, live_publish
    ps = {"t": 1, "total_ms": 812, "ms": {"prep": 3, "bars": 120, "bars_1m": 40, "lit_run": 300, "lit_misc": 20, "route": 5,
                                          "guards": 30, "life": 2, "save": 15, "c_route": 1, "rapid": 0, "second_route": 0,
                                          "atlas": 330, "fleet": 0, "keepalive": 0, "alerts": 9, "brain": 80, "tp_alert": 1,
                                          "second": 2, "charts": 1}, "deferred": ["es_learn"],
          "atlas_open": {"tb": 1795792200, "age_s": 2, "probe_s": 2.4, "send_s": 2.9}}
    opens = [{"tb": 1795792200 - 300 * i, "age_s": 2, "probe_s": 2.5, "send_s": 3.1} for i in range(12)]
    blk = accounts.poll_steps_block(ps, opens)
    n = len(json.dumps(blk, separators=(",", ":")))
    check("5. poll_steps_block: steps, deferred, ATLAS's last 12 opens, < 1.5 KB", blk and blk["ms"]["atlas"] == 330
          and blk["deferred"] == ["es_learn"] and len(blk["atlas_opens"]) == 12 and n < 1536, (n, blk))
    hb = {"running": True, "health": {"poll": {"poll_ms": 812, "stages": {"x": 1}, "steps": blk}}}
    out = live_publish.build(hb, now=1795792300, lm={})
    check("5. le-live post keeps health.poll.steps (the stage table stays out)",
          (out.get("pc") or {}).get("health", {}).get("poll", {}).get("steps") == blk
          and "stages" not in out["pc"]["health"]["poll"], (out.get("pc") or {}).get("health"))


def main():
    t0 = time.time()
    for fn in (part5, part345):
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{fn.__name__} raised {e.__class__.__name__}: {e}", False)
    if "--quick" not in sys.argv:
        from tests.test_second_account_b import install_factory
        from tests.test_second_route import Harness, Ref
        H = Harness(Ref())
        install_factory(H)
        try:
            part12(H)
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"part12 raised {e.__class__.__name__}: {e}", False)
        finally:
            H.close()
    print(f"{sum(RES)}/{len(RES)} passed ({time.time() - t0:.0f} s)")
    return 0 if RES and all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
