"""day-fastpost 2026-11-30: the phone shows a trade change within ~1 minute (tools/pc_report.py "fast posts", --tick).
  a. fingerprint   moves on money only: a position opened / closed / qty changed (board card, glance bot, "at" row), today's
                   realized $ (whole dollars), armed / on, the bot stopped; never on a live $, a price, a text or a clock
  b. debounce      at most one event post per EVENT_GAP_S (60 s); a state pulse's post counts too
  c. daily cap     events + pulses share EVENT_DAY_MAX (pulse.json); the PC's day count stops tick posts at FAST_DAY_CAP - reserve;
                   the ext is dropped first when the room is short; the cadence still carries a held change
  d. RTH schedule  weekday 09:25-16:10 ET: the core every 10 min, the ext at most every 44 min; any other hour: the core every
                   15 min, the ext on news after 60 min, refreshed after 90 min; day_budget(): a weekday stays <= FAST_DAY_CAP
  e. fast_tick     end to end with a fake ntfy: a first cadence post, nothing new a minute later, the bot stops -> an event post
                   at once, a 2nd change 30 s later waits for the debounce, ntfy's own count near the reserve holds it;
                   a full run inside the cadence with the same state skips its core (no double posts with the tick)
  f. keeper        engine/report_keeper.Keeper.fast_tick runs `pc_report.py --tick --quiet`
    python -X utf8 -m tests.test_fastpost         # ~3 s, fakes only: no network, no bot, nothing armed or traded
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import report_keeper as RK  # noqa: E402
from engine import state_pulse as SP  # noqa: E402
from tools import pc_report as R  # noqa: E402

RESULTS = []
ET = ZoneInfo("America/New_York")


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:500]))


def et(y, mo, d, h, mi) -> int:
    return int(dt.datetime(y, mo, d, h, mi, tzinfo=ET).timestamp())


def base_out() -> dict:
    """A full(snap)-shaped dict: LIT long 3 open, ATLAS flat, two extra accounts, today's $ 0."""
    return {"kind": "le-live", "t": 1, "price": 27018.0, "day_pnl": 0, "model_state": "watching",
            "pc": {"running": True, "position": True, "t": 1, "age_s": 0,
                   "glance": {"bots": [{"id": "lit", "on": True, "armed": True, "pos": {"side": "LONG", "qty": 3}, "day": 0, "wait": "x", "px": 1.0},
                                       {"id": "atlas", "on": True, "armed": True, "day": 0},
                                       {"id": "rapid", "on": True, "armed": True, "day": 0, "room": 1024}]}},
            "reporter": {"t": 5, "server": True, "nt": True},
            "board": {"lit": {"badge": "LIVE", "today_pnl": 0.0, "trades_today": 1, "position": {"qty": 3, "entry_t": 100}, "room": 1308.94},
                      "atlas": {"badge": "LIVE", "today_pnl": 0.0, "trades_today": 0, "room": 1000.0}},
            "at": {"t": 9, "a": [{"id": "mffu50k_eval", "tr": [[100, None, 1, 3, 27000.0, 26990.0, 27050.0, None, 41.5, 0.4]]},
                                 {"id": "rapid", "tr": [[50, 60, 1, 1, 26287.25, 26210.75, 26440.25, "TARGET", 304.1, None]]}]}}


def fp_tests():
    o = base_out()
    f0 = R.fingerprint(o)
    same = []
    for fn in (lambda x: x.update(price=27100.0, t=2, model_state="other"),
               lambda x: x["reporter"].update(t=999),
               lambda x: x["at"]["a"][0]["tr"][0].__setitem__(8, 180.25),          # the open trade's live $
               lambda x: x["at"].update(t=99),
               lambda x: x["pc"]["glance"]["bots"][0].update(wait="new text", px=2.0),
               lambda x: x["board"]["lit"].update(room=1200.0),
               lambda x: x["board"]["lit"].update(today_pnl=0.3)):                  # under half a dollar
        y = copy.deepcopy(o)
        fn(y)
        same.append(R.fingerprint(y) == f0)
    check("a. fingerprint: the same on a price, texts, clocks, an open trade's live $, the room, cents", all(same), same)
    moves = {}
    for name, fn in {
        "LIT qty 3 -> 2": lambda x: (x["board"]["lit"]["position"].update(qty=2), x["pc"]["glance"]["bots"][0]["pos"].update(qty=2)),
        "LIT closed": lambda x: (x["board"]["lit"].pop("position"), x["pc"]["glance"]["bots"][0].pop("pos"),
                                 x["at"]["a"][0]["tr"][0].__setitem__(1, 200)),
        "ATLAS opened (glance only)": lambda x: x["pc"]["glance"]["bots"][1].update(pos={"side": "SHORT", "qty": 1}),
        "Rapid opened (at row only)": lambda x: x["at"]["a"][1]["tr"].append([300, None, -1, 1, 1, 2, 3, None, None, None]),
        "today's $ +$5": lambda x: x["board"]["lit"].update(today_pnl=5.0),
        "account day $ (glance)": lambda x: x["pc"]["glance"]["bots"][2].update(day=-112.8),
        "rapid disarmed": lambda x: x["pc"]["glance"]["bots"][2].update(armed=False),
        "bot stopped": lambda x: x["pc"].update(running=False),
        "server down": lambda x: x["reporter"].update(server=False),
        "day_pnl": lambda x: x.update(day_pnl=-50),
    }.items():
        y = copy.deepcopy(o)
        fn(y)
        moves[name] = R.fingerprint(y) != f0
    check("a. fingerprint: moves on every money change (open / close / qty, today's $, armed, bot stopped, server down)",
          all(moves.values()), moves)
    check("a. fingerprint: never raises on junk", isinstance(R.fingerprint({"pc": None, "board": [], "at": "x"}), str)
          and isinstance(R.fingerprint(None), str))


def plan_tests():
    t = et(2026, 12, 1, 10, 0)                      # Tuesday, RTH
    last = {"status_t": t - 120, "fp": "aaa", "ext_t": t - 120, "ext_h": "h1", "core_sig": "s"}
    p = R.fast_plan(last, "aaa", "h1", t, {}, 0)
    check("b. nothing changed, core 2 min old: no post", not p["post"] and p["why"] == "nothing new", p)
    p = R.fast_plan(last, "bbb", "h1", t, {}, 0)
    check("b. the money changed: an event post at once (core only: the ext's news is the same)", p["post"] and p["why"] == "event"
          and not p["ext"] and p["n"] == 1, p)
    p = R.fast_plan(last, "bbb", "h2", t, {}, 0)
    check("b. ... with the ext when its news changed too (core + 2 parts)", p["post"] and p["ext"] and p["n"] == 1 + R.EXT_PARTS, p)
    p = R.fast_plan({**last, "ev_t": t - 30}, "bbb", "h1", t, {}, 0)
    check("b. debounce: an event 30 s after the last one waits", not p["post"] and "debounce" in p["why"], p)
    p = R.fast_plan({**last, "ev_t": t - 61}, "bbb", "h1", t, {}, 0)
    check("b. debounce: 61 s after the last event it goes", p["post"] and p["why"] == "event", p)
    p = R.fast_plan(last, "bbb", "h1", t, {"post_t": t - 20}, 0)
    check("b. debounce: a state pulse 20 s ago counts as the last event", not p["post"] and "debounce" in p["why"], p)
    p = R.fast_plan({"status_t": t - 120, "ext_t": t - 120, "ext_h": "h1"}, "bbb", "h1", t, {}, 0)
    check("b. no fingerprint on record yet (the first tick after the update): not an event", not p["post"], p)
    day = SP._utc_day(t)
    full = {"days": {day: R.EVENT_DAY_MAX}}
    p = R.fast_plan(last, "bbb", "h2", t, full, 0)
    check(f"c. {R.EVENT_DAY_MAX} event / pulse messages today: the event is held (the cadence carries it)", not p["post"]
          and "event posts today" in p["why"], p)
    p = R.fast_plan({**last, "status_t": t - 600}, "bbb", "h1", t, full, 0)
    check("c. ... and the next cadence post carries it", p["post"] and p["why"] == "cadence", p)
    p = R.fast_plan(last, "bbb", "h2", t, {"days": {day: R.EVENT_DAY_MAX - 2}}, 0)
    check("c. 2 event messages left: the core goes, the 2-part ext waits", p["post"] and not p["ext"] and p["n"] == 1, p)
    cap = R.FAST_DAY_CAP - R.TRADE_ALERT_RESERVE
    p = R.fast_plan(last, "bbb", "h1", t, {}, cap)
    check(f"c. the PC counted {cap} posts today: no tick post (the 15-minute task keeps the core going)", not p["post"], p)
    p = R.fast_plan(last, "bbb", "h2", t, {}, cap - 1)
    check("c. one post of room left: the core goes without the ext", p["post"] and not p["ext"] and p["n"] == 1, p)
    p = R.fast_plan({**last, "status_t": t - 600}, "aaa", "h1", t, {}, cap)
    check("c. the cap holds the RTH cadence post too", not p["post"], p)
    check("c. the numbers: FAST_DAY_CAP 230, ntfy's own count keeps 32 (20 + the 12 trade-alert posts), events share the pulse count",
          R.FAST_DAY_CAP == 230 and R.FAST_RESERVE == 32 and R.EVENT_DAY_MAX == SP.DAY_MAX == 24 and R.EVENT_GAP_S == 60)


def schedule_tests():
    kinds = {"Mon 09:24": R.post_kind(et(2026, 11, 30, 9, 24)), "Mon 09:25": R.post_kind(et(2026, 11, 30, 9, 25)),
             "Mon 16:09": R.post_kind(et(2026, 11, 30, 16, 9)), "Mon 16:10": R.post_kind(et(2026, 11, 30, 16, 10)),
             "Tue 03:00": R.post_kind(et(2026, 12, 1, 3, 0)), "Sat 12:00": R.post_kind(et(2026, 12, 5, 12, 0)),
             "Jul Wed 10:00 (EDT)": R.post_kind(et(2026, 7, 15, 10, 0))}
    check("d. RTH = weekdays 09:25-16:10 ET (summer time too); weekends and nights are 'off'",
          kinds == {"Mon 09:24": "off", "Mon 09:25": "rth", "Mon 16:09": "rth", "Mon 16:10": "off", "Tue 03:00": "off",
                    "Sat 12:00": "off", "Jul Wed 10:00 (EDT)": "rth"}, kinds)
    t = et(2026, 12, 1, 11, 0)
    n = et(2026, 12, 1, 22, 0)
    cad = {"rth 9 min": R.core_fresh({"status_t": t - 540}, t), "rth 10 min": R.core_fresh({"status_t": t - 600}, t),
           "off 10 min": R.core_fresh({"status_t": n - 600}, n), "off 15 min": R.core_fresh({"status_t": n - 900}, n),
           "never": R.core_fresh({}, t)}
    check("d. the core: RTH every 10 min, other hours every 15 min (the phone calls 20 min stale)",
          cad == {"rth 9 min": True, "rth 10 min": False, "off 10 min": True, "off 15 min": False, "never": False}, cad)
    ex = {"rth news 30 min": R.ext_due({"ext_t": t - 1800, "ext_h": "a"}, "b", t),
          "rth news 44 min": R.ext_due({"ext_t": t - 2640, "ext_h": "a"}, "b", t),
          "rth same 44 min": R.ext_due({"ext_t": t - 2640, "ext_h": "a"}, "a", t),
          "off news 45 min": R.ext_due({"ext_t": n - 2700, "ext_h": "a"}, "b", n),
          "off news 60 min": R.ext_due({"ext_t": n - 3600, "ext_h": "a"}, "b", n),
          "off same 60 min": R.ext_due({"ext_t": n - 3600, "ext_h": "a"}, "a", n),
          "off same 90 min": R.ext_due({"ext_t": n - 5400, "ext_h": "a"}, "a", n)}
    check("d. the ext: RTH at most every 44 min; other hours news after 60 min, a refresh after 90 min (the phone keeps it 2 h)",
          ex == {"rth news 30 min": False, "rth news 44 min": True, "rth same 44 min": True, "off news 45 min": False,
                 "off news 60 min": True, "off same 60 min": False, "off same 90 min": True}, ex)
    wk, we = R.day_budget("2026-12-01"), R.day_budget("2026-12-05")
    check(f"d. a weekday's worst case: {wk['core']} core + {wk['ext']} ext + {wk['bars']} chart + {wk['events']} events/pulses + "
          f"{wk['datafeed']} answers = {wk['total']} <= {R.FAST_DAY_CAP}, + {R.TRADE_ALERT_RESERVE} for trade alerts <= {R.NTFY_DAY_CAP}",
          wk["holds"] and wk["core"] == 110 and wk["ext"] <= 61 and wk["total"] <= R.FAST_DAY_CAP, wk)
    # night-argus 2026-12-10 (lead): the ROTATING 3rd ext part (the blocks the 2 parts cut whole: pr / upd / sh / hd on Dec 9) rides
    # every ROT_EVERY-th ext post. The math: 26 ext runs a weekday -> 26 // 3 = 8 rotating posts (9 when the count carries over
    # midnight): ext 52 + 8 = 60; 110 + 60 + 24 + 24 + 8 = 226 (<= 227 worst case) <= FAST_DAY_CAP 230; + 12 for trade alerts = 238
    # (<= 239) <= ntfy's 250.
    rot_math = wk["ext_runs"] * R.EXT_PARTS + wk["ext_runs"] // R.ROT_EVERY
    check(f"d. the rotating 3rd part: {wk['ext_runs']} ext runs x {R.EXT_PARTS} + {wk['ext_runs']} // {R.ROT_EVERY} = {rot_math} ext posts; "
          f"total {wk['total']} (+1 worst case) <= {R.FAST_DAY_CAP}, + {R.TRADE_ALERT_RESERVE} = {wk['total'] + 1 + R.TRADE_ALERT_RESERVE} <= {R.NTFY_DAY_CAP}",
          R.ROT_EVERY == 3 and wk["ext_runs"] == 26 and wk["rot"] == 8 and wk["ext"] == rot_math == 60 and wk["total"] == 226
          and wk["total"] + 1 <= R.FAST_DAY_CAP and wk["total"] + 1 + R.TRADE_ALERT_RESERVE <= R.NTFY_DAY_CAP, wk)
    tq = et(2026, 12, 1, 22, 0)                     # Tuesday night: core + ext both due on the cadence
    lp = {"status_t": tq - 2000, "ext_t": tq - 6000, "ext_h": "a", "fp": "x"}
    p2 = R.fast_plan({**lp, "x3_n": 1}, "x", "b", tq, {}, 0, True, None, has_rot=True)
    p3 = R.fast_plan({**lp, "x3_n": 2}, "x", "b", tq, {}, 0, True, None, has_rot=True)
    p4 = R.fast_plan({**lp, "x3_n": 2}, "x", "b", tq, {}, R.FAST_DAY_CAP - R.TRADE_ALERT_RESERVE - 3, True, None, has_rot=True)
    check("d. the tick: the 3rd part rides the 3rd ext post (core + 2 + 1), not the 2nd; it waits first when the day's room is short",
          p2["ext"] and not p2["rot"] and p2["n"] == 3 and p3["rot"] and p3["n"] == 4 and p4["ext"] and not p4["rot"] and p4["n"] == 3,
          (p2, p3, p4))
    check(f"d. a weekend day: {we['total']} (no RTH)", we["holds"] and we["core"] == 96 and we["total"] < wk["total"], we)
    check("d. the state pulse's budget proof uses these numbers", SP.CORE_DAY >= wk["core"] and SP.EXT_DAY >= wk["ext"] and SP.budget()["holds"],
          (SP.CORE_DAY, SP.EXT_DAY, wk))


class FakeHTTP:
    def __init__(self, remaining=200):
        self.calls, self.remaining = [], remaining

    def __call__(self, method, url, body=None, headers=None, timeout=15):
        self.calls.append((method, url, body))
        if url.startswith("http://127.0.0.1"):
            return 200, '{"ok": true}'
        if url.endswith("/v1/account"):
            return 200, json.dumps({"stats": {"messages": 250 - self.remaining, "messages_remaining": self.remaining}, "limits": {"messages": 250}})
        return 200, "{}"

    def posts(self):
        return [c for c in self.calls if c[0] == "POST"]

    def kinds(self):
        out = []
        for c in self.posts():
            try:
                out.append(json.loads(c[2]).get("kind"))
            except Exception:  # noqa: BLE001
                out.append("?")
        return out


def tick_tests():
    tmp = tempfile.mkdtemp(prefix="fastpost_")
    env = {"OLYMPUS_HOME": os.path.join(tmp, "home"), "LE_PR_T_NT": "1", "LE_PR_T_MARKET": "1", "LE_STATUS_SIGN": "0"}
    old = {k: os.environ.get(k) for k in env}
    os.environ.update(env)
    try:
        root, work = os.path.join(tmp, "root"), os.path.join(tmp, "work")
        os.makedirs(os.path.join(root, "logs", "pc_hb"))
        now = et(2026, 12, 1, 10, 0)                # Tuesday 10:00 ET: RTH
        hb = {"t": now - 20, "running": True, "adapter": "ninjatrader", "every_s": 60,
              "health": {"account": {"name": "Sim101", "adapter": "ninjatrader", "armed": True, "enabled": True, "label": "SIM"}}}

        def beat(**kw):
            hb.update(kw)
            with open(os.path.join(root, "logs", "pc_hb", "heartbeat.json"), "w") as fh:
                json.dump(hb, fh)

        def tick(t, h):
            return R.fast_tick(work=work, http=h, root=root, now=t, feed_problem=lambda: None, say=lambda *_: None)

        beat()
        h1 = FakeHTTP()
        r1 = tick(now, h1)
        last = R.read_json(os.path.join(work, "last.json"), {})
        check("e. the first tick: a cadence post (core last), the fingerprint recorded", r1["posted"] >= 1 and r1["why"] == "cadence"
              and h1.kinds()[-1] == "le-live" and last.get("fp") and last.get("status_t") == now, (r1, h1.kinds(), last))
        h2 = FakeHTTP()
        r2 = tick(now + 60, h2)
        check("e. a minute later, nothing changed: no post", not h2.posts() and not r2["posted"], (r2, h2.kinds()))
        beat(t=now + 100, running=False)
        h3 = FakeHTTP()
        r3 = tick(now + 120, h3)
        check("e. the bot stopped: an EVENT post on the next tick (not 15 minutes later)", r3["why"] == "event" and h3.kinds()[-1] == "le-live"
              and json.loads(h3.posts()[-1][2])["pc"]["running"] is False, (r3, h3.kinds()))
        st = SP.read_state(work)
        bars = R.read_json(os.path.join(work, R.BARS_STATE), {})
        dz = R._utc_day(now)
        check("e. the event counts in the shared pulse count and in the PC's day", SP.day_count(st, now) == r3["posted"]
              and bars["days"][dz].get("event") == r3["posted"] and bars["days"][dz]["all"] == r1["posted"] + r3["posted"], (st, bars))
        beat(t=now + 130, running=True)
        h4 = FakeHTTP()
        r4 = tick(now + 150, h4)
        check("e. a 2nd change 30 s later waits for the debounce", not h4.posts() and "debounce" in str(r4.get("held")), r4)
        h5 = FakeHTTP(remaining=R.FAST_RESERVE)
        r5 = tick(now + 185, h5)
        check("e. ntfy's own count at the reserve: held (the full run and the trade alerts keep that room)",
              not h5.posts() and "posts left" in str(r5.get("held")), r5)
        h6 = FakeHTTP()
        r6 = tick(now + 190, h6)
        check("e. ... with room again: the change goes", r6["why"] == "event" and r6["posted"] >= 1, r6)
        h7 = FakeHTTP()
        rec = R.run_once(work=work, http=h7, root=root, now=now + 300, feed_problem=lambda: None, say=lambda *_: None, app_push=R._NO_BUS)
        check("e. the 15-minute run inside the cadence with the same state: no core, no ext (no double post with the tick)",
              "le-live" not in h7.kinds() and "le-live-ext" not in h7.kinds() and rec.get("core_skipped"), (h7.kinds(), rec.get("core_skipped")))
        last = R.read_json(os.path.join(work, "last.json"), {})
        check("e. the full run keeps the tick's record (fp, status_t, ev_t)", last.get("fp") and last.get("ev_t") == now + 190
              and last.get("status_t") == now + 190, last)
        h8 = FakeHTTP()
        r8 = tick(now + 190 + 600, h8)
        check("e. RTH: the next core 10 min after the last one (cadence)", r8["why"] == "cadence" and h8.kinds()[-1] == "le-live", (r8, h8.kinds()))
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(tmp, ignore_errors=True)


def keeper_tests():
    calls = []
    k = RK.Keeper(work=tempfile.mkdtemp(prefix="fk_"), run=lambda argv, timeout: (calls.append(argv), (0, ""))[1], is_windows=False,
                  log=lambda *_: None)
    rc = k.fast_tick()
    check("f. the keeper's fast tick runs pc_report.py --tick --quiet every TICK_S (60 s)", rc == 0 and calls and "--tick" in calls[0]
          and "--quiet" in calls[0] and calls[0][-3].endswith("pc_report.py") and RK.TICK_S == 60, calls)


def main() -> int:
    fp_tests()
    plan_tests()
    schedule_tests()
    tick_tests()
    keeper_tests()
    n, ok = len(RESULTS), sum(RESULTS)
    print(f"\nfast posts: {ok}/{n} {'ALL PASS' if ok == n else 'FAILED'}")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
