"""ONE daily phone brief (night-brief 2026-11-23): the 07:30 ET morning brief (tools/morning_brief.py, upgraded) and ONE evening
message (tools/pc_guard.day_summary + the payouts ready, the next money move and the day's low-priority lines). Fakes only.

  a. content: READY / NOT READY first, one line per account, Today (hours, news, the T1 ban, early close), the next money move,
     needs you + decide cards waiting; at most 8 lines even with many accounts; no long id; $ first
  b. the 7-day deadline shows at 3 days or fewer (not at 4), hidden when the running bot's keep-alive covers it
  c. yesterday's $ = the previous CME session (a Monday reads Friday)
  d. holidays: no brief on Christmas / a weekend; Thanksgiving (13:00 halt) still briefs with the early close
  e. size: the push fits ntfy (< 4,096 bytes) and a phone (<= 8 lines)
  f. evening: ONE message: the day summary carries the payouts ready, "Do not take payout #5", "Tomorrow: <next move>" and the
     digest's lines; the 16:20 digest then sends nothing on a trading day (on a Saturday it still does)
  g. de-dup: the brief once a day (guard:brief:<day>), the digest lines carried once
  v. night-briefv2: the PUSHED brief is 5 lines, money first (yesterday $ per account, room to max loss, keep-alive act days,
     news blackout, bot armed / READY); a-e test the detailed build_full
  t. night-brieftruth 2026-12-10: yesterday's $ = NinjaTrader's balance change per account (engine/nt_recon), a SYNTHETIC replay
     of 12-09 (-$1,094 over 5 accounts; the trade lists alone said -$672); red team: Monday, Christmas, a payout (not a loss),
     an eval reset, a new account, a stale store, NinjaTrader's 17:30 realized reset, the overnight $
  y. night-ydtruth 2026-12-10: yday_tiny = the same Yesterday total for the status post ("yd": day, trading date, $, n, source; the
     phone's Trading footer): the 12-09 replay -$1,094 "b"; the trade lists only "t"; a new account from its list "m"; a slot with no
     NinjaTrader day and no trade stays "b"; Monday -> Friday, Christmas -> 12-24, after the 18:00 roll the day that just closed, a
     payout day; <= 80 bytes, no label / Name / id
    python -X utf8 -m tests.test_daily_brief
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import time
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools import morning_brief as MB  # noqa: E402

ET = ZoneInfo("America/New_York")
RES: list = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  [{str(detail)[:500]}]" if detail and not ok else ""))


def ts(y, m, d, h, mi=0):
    return int(dt.datetime(y, m, d, h, mi, tzinfo=ET).timestamp())


def row(key, name, plan, bal, stage="eval", to_pass=None, room=1000.0, badge="LIVE", quiet=None, cover=False, funded=None):
    src = {"badge": badge, "room": room, "quiet_days": quiet, "keepalive": {"cover": cover}}
    if funded is not None:
        src["funded"] = funded
    return {"key": key, "name": name, "plan": plan, "balance": bal, "stage": stage, "to_pass": to_pass, "_src": src}


ROWS = [row("zlarior", "Zlarior", "MFFU Builder 50K", 49213.9, to_pass=3786.1, room=1045.7),
        row("fresh25", "Zlarior 25K #2", "MFFU Builder 25K", 25023.62, to_pass=1476.38, quiet=5),
        row("atlas", "ATLAS", "MFFU Builder 25K", 25401.38, stage="funded", funded={"to_ask": 1698.62, "ready": False}),
        row("rapid1", "Rapid EOD 25K", "MFFU Rapid EOD 25K", 25000.0, to_pass=1500.0, quiet=4)]


def build(now, rows=None, snap=None, **kw):
    keep = MB.rows, MB._trades
    MB.rows = lambda s, n, p=None, e=None: list(ROWS if rows is None else rows)
    if "trades" in kw:
        tr = kw.pop("trades")
        MB._trades = lambda s, n, rs, p, t0: (tr(t0, n), [], lambda k: k)
    try:
        s = {"t": now, "hb_age": 120, "cond": {}, "rd": {"s": "ok", "w": "02:00"}, "eh": {"z": ["G"], "a": ["G"]}}
        s.update(snap or {})
        return MB.build_full(s, now, plan_doc={"accounts": []}, events=[], root=os.path.join(ROOT, "no-news"),
                        fleet=kw.get("fleet", "decide the Rapid EOD 50K card first"), waiting=kw.get("waiting", 4))
    finally:
        MB.rows, MB._trades = keep


def part_a():
    tue = ts(2026, 11, 24, 7, 31)
    b = build(tue)
    L = b["lines"]
    check("a. line 1 = READY for 02:00", L[0].startswith("READY for 02:00"), L)
    check("a. one line per account, $ first after the name", L[1].startswith("Zlarior 50K armed · $49,214 · room $1,046 · $3,786 to pass")
          and L[3].startswith("ATLAS 25K armed · $25,401") and "$1,699 to payout" in L[3] and L[4].startswith("Rapid EOD 25K"), L)
    check("a. Today: the hours", any(x.startswith("Today: Zlarior till 15:30") for x in L), L)
    check("a. the next money move", "Next money move: decide the Rapid EOD 50K card first" in L, L)
    check("a. last: needs you + decide cards waiting", L[-1].endswith("Decide cards waiting: 4"), L[-1])
    check("a. <= 8 lines", len(L) <= 8, len(L))
    many = ROWS + [row(f"x{i}", f"Extra {i}", "MFFU Builder 25K", 25000.0, to_pass=1500.0) for i in range(5)]
    bm = build(tue, rows=many)
    check("a. 9 accounts: still <= 8 lines, the rest named in one line", len(bm["lines"]) <= 8
          and any("more accounts: TRADE_HOME -> 1" in x for x in bm["lines"]), bm["lines"])
    b2 = build(tue, rows=[row("odd", "EVBLDR987654321", "MFFU Builder 25K", 25000.0, to_pass=1500.0)])
    check("a. no long account id in the brief", "987654321" not in b2["body"], b2["body"])
    nr = build(tue, snap={"rd": {"s": "no", "w": "02:00", "b": "Zlarior 50K is not armed", "f": "START BOT and type the phrase"}})
    check("a. NOT READY: the blocker + its fix on line 1, NOT READY in the title", nr["lines"][0] ==
          "NOT READY for 02:00: Zlarior 50K is not armed. Fix: START BOT and type the phrase" and nr["title"].endswith("NOT READY"), nr["lines"][0])
    na = build(tue, rows=[row("z", "Zlarior", "MFFU Builder 50K", 49000.0, to_pass=4000.0, badge="PAPER")])
    check("a. an account not armed says so", "Zlarior 50K NOT armed (paper)" in na["lines"][1], na["lines"][1])
    pr = build(tue, rows=[row("atlas", "ATLAS", "MFFU Builder 25K", 27100.0, stage="funded", funded={"ready": True, "max_request": 1000.0})])
    check("a. a payout ready (night-payday): line 2 'REQUEST PAYOUT TODAY: ATLAS 25K $1,000 - MFFU dashboard > Payouts ...', the account "
          "line says payout READY, Needs you does not repeat it", pr["lines"][1].startswith("REQUEST PAYOUT TODAY: ATLAS 25K $1,000 - MFFU dashboard > Payouts")
          and "payout READY $1,000" in pr["lines"][2] and "request the ATLAS 25K payout" not in pr["lines"][-1], pr["lines"])


def part_b():
    L = build(ts(2026, 11, 24, 7, 31))["lines"]
    check("b. 5 quiet days (2 left): 'MFFU 7-day: trade within 2 day(s)'", "MFFU 7-day: trade within 2 day(s)" in L[2], L[2])
    check("b. 4 quiet days (3 left): shown", "MFFU 7-day: trade within 3 day(s)" in L[4], L[4])
    L2 = build(ts(2026, 11, 24, 7, 31), rows=[row("z", "Zlarior", "MFFU Builder 50K", 49000.0, quiet=3)])["lines"]
    check("b. 3 quiet days (4 left): not shown", "7-day" not in L2[1], L2[1])
    L3 = build(ts(2026, 11, 24, 7, 31), rows=[row("z", "Zlarior", "MFFU Builder 50K", 49000.0, quiet=6, cover=True)])["lines"]
    check("b. the running bot's keep-alive covers it: hidden", "7-day" not in L3[1], L3[1])
    L4 = build(ts(2026, 11, 24, 7, 31), rows=[row("z", "Zlarior", "MFFU Builder 50K", 49000.0, quiet=6)])["lines"]
    check("b. 6 quiet days: shown + 'by hand' under needs you", "trade within 1 day(s)" in L4[1] and "1 MNQ by hand" in L4[-1], L4)


def part_c():
    mon = ts(2026, 11, 30, 7, 31)
    t0, t1 = MB.prev_session(mon)
    e0, e1 = dt.datetime.fromtimestamp(t0, ET), dt.datetime.fromtimestamp(t1, ET)
    check("c. Monday's 'yesterday' = Friday's session (Thu 18:00 -> Fri 17:00)", (e0.strftime("%a %H:%M"), e1.strftime("%a %H:%M")) ==
          ("Thu 18:00", "Fri 17:00"), (e0, e1))
    b = build(mon, trades=lambda t0_, t1_: {"zlarior": (2, 412.5)} if t0_ == t0 else {})
    check("c. yesterday's $ on the account line (no NinjaTrader day: from the trade list, said so)",
          "yesterday +$412 (2 trades, trade list only)" in b["lines"][1] or "yesterday +$413 (2 trades, trade list only)" in b["lines"][1], b["lines"][1])


def part_d():
    check("d. Christmas: no brief", not MB.due(ts(2026, 12, 25, 7, 35)))
    check("d. Saturday: no brief", not MB.due(ts(2026, 11, 28, 7, 35)))
    check("d. Thanksgiving (13:00 halt): still a brief", MB.due(ts(2026, 11, 26, 7, 35)))
    tg = build(ts(2026, 11, 26, 7, 35))
    check("d. ... with the early close said", any("half day, closes 13:00 ET" in x for x in tg["lines"]), tg["lines"])


def part_e():
    b = build(ts(2026, 11, 24, 7, 31), rows=ROWS * 2)
    size = len((b["title"] + "\n" + b["body"]).encode("utf-8"))
    check("e. fits ntfy (< 4,096 bytes) and <= 8 lines", size < 4096 and len(b["body"].split("\n")) <= 8, size)
    old = build(ts(2026, 11, 24, 7, 31), snap={"hb_age": 3 * 3600 + 600})
    check("rt2. a 3 h old report: every account line says how old its numbers are (and the brief says NOT READY)",
          old["lines"][0].startswith("NOT READY") and all("as of 3 h 10 min ago" in x for x in old["lines"][1:5]), old["lines"])
    check("rt2. a fresh report: no age tail", not any("as of" in x for x in build(ts(2026, 11, 24, 7, 31))["lines"]))
    big = build(ts(2026, 11, 24, 7, 31), snap={"rd": {"s": "no", "b": "x" * 5000, "f": "y" * 5000}})
    check("rt2. a huge blocker text still fits (<= 8 lines, < 4,096 B)", len(big["body"].encode()) < 4096
          and len(big["body"].split("\n")) <= 8, len(big["body"]))


def part_f():
    from engine import alert_bus as AB
    from tools import pc_guard as G
    tmp = tempfile.mkdtemp()
    try:
        pa = os.path.join(tmp, "pa.json")
        json.dump({"last": {"t": int(time.time()), "views": [{"name": "ATLAS 25K", "ready": True, "amount": 1000.0},
                                      {"name": "Zlarior 25K #2", "ready": False, "guard": "stop"}]}}, open(pa, "w"))
        old = os.path.join(tmp, "pa_old.json")
        json.dump({"last": {"t": int(time.time()) - 3 * 86400, "views": [{"name": "ATLAS 25K", "ready": True, "amount": 1000.0}]}},
                  open(old, "w"))
        check("rt2. an autopilot run 3 days old: no 'REQUEST PAYOUT TODAY' in the evening (no stale payout shown as today's)",
              "REQUEST PAYOUT" not in G.evening_extra("2026-11-24", pa_path=old, digest_path=os.path.join(tmp, "d0.json"), fleet=""))
        dg = os.path.join(tmp, "digest.json")
        AB.digest_add("Update applied", "a1 -> b2", key="u:1", path=dg)
        keep_ca = AB.chat_allows
        AB.chat_allows = lambda cls, s=None: True              # telegram_kinds ["all"]: the old evening message, with "Also:"
        try:
            ex = G.evening_extra("2026-11-24", pa_path=pa, digest_path=dg, fleet="buy a Rapid EOD 50K ($165 with CLUB)")
        finally:
            AB.chat_allows = keep_ca
        check("f. the evening message adds: payout ready $, the #5 stop, Tomorrow: <next move>, Also: <digest line>",
              "REQUEST PAYOUT TODAY: ATLAS 25K $1,000" in ex and "Do not take payout #5 on Zlarior 25K #2" in ex
              and "Tomorrow: buy a Rapid EOD 50K ($165 with CLUB)" in ex and "Also: Update applied: a1 -> b2" in ex, ex)
        dgx = os.path.join(tmp, "digest_w8.json")
        AB.digest_add("Update applied", "a1 -> b2", key="u:1", path=dgx)
        exd = G.evening_extra("2026-11-24", pa_path=pa, digest_path=dgx, fleet="buy a Rapid EOD 50K ($165 with CLUB)")
        check("w8-tgquiet: by default (telegram_kinds entry, exit, result) the evening result has no 'Also:' extras, the money lines stay",
              "Also:" not in exd and "REQUEST PAYOUT TODAY: ATLAS 25K $1,000" in exd and "digest" not in exd.lower(), exd)
        tue_eve = ts(2026, 11, 24, 16, 25)
        r = AB.digest_flush(now=tue_eve, path=dg, cfg={"telegram": None, "discord": None, "ntfy": False, "webpush": False})
        check("f. a trading day: the 16:20 digest sends nothing (the day summary carried it): ONE evening message",
              r == "in the day summary" and not AB._state(dg).get("items"), (r, AB._state(dg)))
        ex2 = G.evening_extra("2026-11-25", pa_path=os.path.join(tmp, "none.json"), digest_path=dg, fleet="")
        check("g. the digest line is carried once (not again the next evening)", "Also:" not in ex2, ex2)
        AB.digest_add("Update skipped", "local changes", key="u:2", path=dg)
        sat = ts(2026, 11, 28, 16, 25)
        sent = []
        keep = AB.send_critical
        AB.send_critical = lambda ev, **k: (sent.append(ev), "sent")[1]
        try:
            r2 = AB.digest_flush(now=sat, path=dg)
        finally:
            AB.send_critical = keep
        check("f. Saturday (no day summary): the digest still sends its one silent post", r2 == "sent" and sent and sent[0].get("silent"), (r2, sent))
        AB.digest_add("Late line", "after the summary", key="u:3", path=dg)
        key = "guard:day:2026-11-24"
        check("g. after the day summary went out: no rebuild, a later line is not marked shown (it waits for tomorrow)",
              G.day_summary({"t": ts(2026, 11, 24, 16, 45)}, ts(2026, 11, 24, 16, 45), {key: 1}) == []
              and any(i.get("key") == "u:3" and not i.get("shown") for i in AB._state(dg).get("items") or []))
        src = open(os.path.join(ROOT, "tools", "pc_guard.py"), encoding="utf-8").read()
        check("f. the day summary's body carries evening_extra", "news + evening_extra(" in src)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def five(now, rows=None, snap=None, trades=None, lvb=None):
    keep = MB.rows, MB._trades, MB.build_full
    MB.rows = lambda s, n, p=None, e=None: list(ROWS if rows is None else rows)
    if trades is not None:
        MB._trades = lambda s, n, rs, p, t0: (trades(t0, n), [], lambda k: k)
    try:
        s = {"t": now, "hb_age": 120, "cond": {}, "rd": {"s": "ok", "w": "02:00"}, "eh": {"z": ["G"], "a": ["G"]}}
        s.update(snap or {})
        return MB.build(s, now, plan_doc={"accounts": []}, events=[], root=os.path.join(ROOT, "no-news"), lvb={} if lvb is None else lvb)
    finally:
        MB.rows, MB._trades, MB.build_full = keep


def part_v2():
    """night-briefv2: the pushed brief = the day in 5 lines, money first."""
    tue = ts(2026, 11, 24, 7, 31)
    t0, _ = MB.prev_session(tue)
    b = five(tue, trades=lambda a, n: {"zlarior": (1, 300.0), "atlas": (2, -120.4)} if a == t0 else {})
    L = b["lines"]
    check("v1. exactly 5 lines: Yesterday / Room / Keep-alive / News / Bot, money first", len(L) == 5
          and [x.split(":")[0].split(" (")[0] for x in L] == ["Yesterday", "Room to max loss", "Keep-alive today", "News", "Bot"], L)
    check("v2. yesterday's $ per account + the total (the previous CME session); the title carries the total; no NinjaTrader day "
          "at all: '(trade list only)' said once",
          L[0] == "Yesterday (trade list only): Zlarior 50K +$300 · Zlarior 25K #2 +$0 · ATLAS 25K -$120 · Rapid EOD 25K +$0 · total +$180"
          and b["title"].endswith("READY - +$180 yesterday"), (L[0], b["title"]))
    low = [row("z", "Zlarior", "MFFU Builder 50K", 49000.0, room=1045.7), row("a", "ATLAS", "MFFU Builder 25K", 25300.0, stage="funded", room=310.0)]
    L = five(tue, rows=low)["lines"]
    check("v3. room in $ per account, lowest first, under $500 marked LOW", L[1] == "Room to max loss: ATLAS 25K $310 LOW · Zlarior 50K $1,046", L[1])
    ka = [row("z", "Zlarior", "MFFU Builder 50K", 49000.0, quiet=6), row("r", "Rapid EOD", "MFFU Rapid EOD 25K", 25000.0, quiet=6),
          row("q", "Zlarior 25K #2", "MFFU Builder 25K", 25000.0, quiet=3)]
    ka[0]["_src"]["keepalive"]["on"] = True
    L = five(tue, rows=ka)["lines"]
    check("v4. keep-alive act day today: ON = its window, OFF = 1 MNQ by hand; an account 3 days quiet is not due",
          L[2] == "Keep-alive today: Zlarior 50K (keep-alive trades 15:33-15:48 ET) · Rapid EOD 25K (keep-alive OFF: 1 MNQ by hand before 16:05 ET)",
          L[2])
    check("v5. nobody due: 'no account is due'", five(tue, rows=low)["lines"][2] == "Keep-alive today: no account is due")
    check("v6. no news: 'News: no big release today'; Thanksgiving: the early close", five(tue)["lines"][3].startswith("News:")
          and "half day, closes 13:00 ET" in five(ts(2026, 11, 26, 7, 35))["lines"][3], five(ts(2026, 11, 26, 7, 35))["lines"][3])
    na = five(tue, rows=[row("z", "Zlarior", "MFFU Builder 50K", 49000.0), row("p", "Rapid EOD", "MFFU Rapid EOD 25K", 25000.0, badge="PAPER")],
              snap={"rd": {"s": "no", "w": "02:00", "b": "Rapid EOD 25K is not armed", "f": "START BOT and type the phrase"}})
    check("v7. bot line: NOT READY + its fix, armed / NOT armed per account; the title says NOT READY",
          na["lines"][4] == "Bot: NOT READY for 02:00: Rapid EOD 25K is not armed. Fix: START BOT and type the phrase · armed: Zlarior 50K"
          " · NOT armed: Rapid EOD 25K (paper)" and "NOT READY" in na["title"], na["lines"][4])
    big = five(tue, rows=ROWS * 3)
    check("v8. many accounts: still 5 lines, < 4,096 B, no long id", len(big["lines"]) == 5 and len((big["title"] + big["body"]).encode()) < 4096
          and "987654321" not in five(tue, rows=[row("o", "EVBLDR987654321", "MFFU Builder 25K", 25000.0)])["body"])
    old = five(tue, snap={"hb_age": 3 * 3600 + 600})
    check("v9. a 3 h old report: the $ lines say how old, the bot line says NOT READY", "numbers 3 h 10 min old" in old["lines"][0]
          and old["lines"][4].startswith("Bot: NOT READY"), old["lines"])
    from engine import live_vs_bt as LVB
    ok = {"bots": LVB.evaluate([{"bot": "Zlarior", "entry_t": 1, "diff_usd": -8.0, "entry_ticks": 1.0}], [])}
    b = five(tue, lvb=ok)
    check("v11. live vs backtest ok: appended to line 1 (' · live vs bt: LIT -$8 ok'), still 5 lines", len(b["lines"]) == 5
          and b["lines"][0].endswith(" · live vs bt: LIT -$8 ok"), b["lines"][0])
    bad = {"bots": LVB.evaluate([{"bot": "ATLAS", "entry_t": i, "diff_usd": -7.0, "entry_ticks": 3.5, "entry_usd": -7.0} for i in range(10)], [])}
    b = five(tue, lvb=bad)
    check("v12. a flag: line 1 says FLAG and a 6th line gives the plain reason", len(b["lines"]) == 6
          and "live vs bt: ATLAS -$70 FLAG" in b["lines"][0] and b["lines"][5].startswith("ATLAS live is $70 behind the backtest"), b["lines"])
    check("v13. no live trade yet: line 1 unchanged, 5 lines", "live vs bt" not in five(tue, lvb={"bots": LVB.evaluate([], [])})["lines"][0])
    check("v10. the brief that is pushed (pushes) is the 5-line one", "b = build(snap, now, plan_doc, events)" in
          open(os.path.join(ROOT, "tools", "morning_brief.py"), encoding="utf-8").read().split("def pushes", 1)[1])


# ------------------------------------------------------------------------------------------------ t. night-brieftruth 2026-12-10
# A SYNTHETIC replay of the 2026-12-09 session the way the PC report saw it (the shape of its real posts: NinjaTrader's cash + realized
# per account every run, its ~17:30 ET realized reset, the trade lists it posted). Made-up NinjaTrader Names (acct_x1..x5), made-up PC
# ids, balances made up around the real day $: 5 accounts lost -$1,093.54 by their balances (the real day: -$1,094, AEGIS -$1,093.60);
# the trade lists held only 4 trades of 2 accounts, so the brief that went out said -$672 with "25K #2 +$0" and "Rapid EOD 25K +$0".
NMS = {"x50": "acct_x1", "atlas": "acct_x2", "x25b": "acct_x3", "xr1": "acct_x4", "xr2": "acct_x5"}
OPEN = {"x50": 51899.58, "atlas": 869.68, "x25b": 25697.04, "xr1": 25386.06, "xr2": 25018.94}    # the 12-08 close (ATLAS funded: from $0)
DAY = {"x50": -361.64, "atlas": -231.76, "x25b": -242.84, "xr1": -130.10, "xr2": -127.20}        # 12-09 by NinjaTrader's balance
ACC = {"x50": ("Zlarior 50K", "MFFU Builder 50K"), "x25b": ("Zlarior Builder 25K #2", "MFFU Builder 25K"),
       "xr1": ("Rapid EOD 25K", "MFFU Rapid EOD 25K"), "xr2": ("Rapid EOD 25K #2", "MFFU Rapid EOD 25K")}
TPLAN = {"accounts": [{"key": "zlarior", "name": "Zlarior", "plan": "MFFU Builder 50K", "status": "live", "pc": ["x50", "lit"]},
                      {"key": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K (funded)", "status": "live", "pc": ["atlas"]},
                      {"key": "rapid1", "name": "Rapid EOD 25K", "plan": "MFFU Rapid EOD 25K", "status": "live", "pc": ["xr1"]},
                      {"key": "fresh25", "name": "Zlarior 25K #2", "plan": "MFFU Builder 25K", "status": "live", "pc": ["x25b"]}]}


def tlive(cash: dict, day: str = "2026-12-09", trades=None, extra=()) -> dict:
    """The PC's live.json (the bot's book) with the given NinjaTrader cash: the two board cards + the accounts block."""
    d0 = dt.date.fromisoformat(day)
    t = lambda h, m: ts(d0.year, d0.month, d0.day, h, m)  # noqa: E731
    tr = [{"acct": "lit", "src": "live", "entry_t": t(3, 5), "exit_t": t(3, 59), "usd": -240.79},
          {"acct": "lit", "src": "live", "entry_t": t(9, 30), "exit_t": t(9, 31), "usd": -155.40},
          {"acct": "atlas", "src": "live", "entry_t": t(3, 5), "exit_t": t(4, 0), "usd": -120.39},
          {"acct": "atlas", "src": "live", "entry_t": t(9, 30), "exit_t": t(9, 35), "usd": -155.40}] if trades is None else trades
    lit = {"id": "lit", "name": "Zlarior", "plan": "MFFU Builder 50K", "badge": "LIVE", "status": "open", "broker": NMS["x50"],
           "balance": cash["x50"], "floor": 50079.1, "room": round(cash["x50"] - 50079.1, 2), "to_target": round(53000 - cash["x50"], 2)}
    atl = {"id": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K funded", "badge": "LIVE", "status": "funded", "stage": "funded",
           "broker": NMS["atlas"], "balance": 25000.0 + cash["atlas"], "floor": 24882.96, "room": round(cash["atlas"] + 117.04, 2),
           "funded": {"to_ask": 715.0, "ready": False}}
    accts = [{"id": k, "name": n, "kind": "eval", "source": "pc", "plan": p, "broker_account": NMS[k], "trades": [],
              "eval": {"balance": cash[k], "start_balance": 50000.0 if "50K" in p else 25000.0, "room": 900.0, "to_target": 900.0},
              "pnl": {"today": 0.0}} for k, (n, p) in ACC.items()] + list(extra)
    return {"board": {"lit": lit, "atlas": atl, "trades": tr}, "accounts": accts}


def tnt(cash: dict, real: dict) -> dict:
    """NinjaTrader's rows (engine/nt_money.rows) as nt_recon reads them: fresh, cash (ATLAS funded from $0), realized today."""
    return {NMS[k]: {"fresh": True, "cash": cash[k], "realized": real.get(k, 0.0), "unrealized": 0.0} for k in cash}


def treplay(root: str, off_after=None, seed_prev: bool = False) -> dict:
    """engine/nt_recon.tick through the 12-09 runs (the real report's cadence around the close + the 18:00 roll); returns the last
    live.json. seed_prev: 12-08 ran too (its close is known, the cash-change path); off_after (h, m): the PC is off from then until
    the 07:30 brief (no 18:05 reconcile: the brief reads the pending snapshot)."""
    from engine import nt_recon as R
    snd = lambda a: True  # noqa: E731
    if seed_prev:
        R.tick(now=ts(2026, 12, 8, 16, 30), root=root, sender=snd, inputs=(tlive(OPEN, "2026-12-08", trades=[]), tnt(OPEN, {})))
        R.tick(now=ts(2026, 12, 8, 18, 5), root=root, sender=snd)
    close = {k: round(OPEN[k] + DAY[k], 2) for k in OPEN}
    L = tlive(close)
    for h, m in ((11, 30), (16, 20), (16, 35), (17, 5), (17, 22), (17, 33), (17, 48), (18, 5), (22, 0)):
        if off_after and (h, m) > off_after:
            break
        real = DAY if (h, m) < (17, 30) else {}          # NinjaTrader's realized today reads $0 after its ~17:30 reset
        R.tick(now=ts(2026, 12, 9, h, m), root=root, sender=snd, inputs=(L, tnt(close, real)))
    return L


def tsnap(L: dict, now: int, **kw) -> dict:
    s = {"t": now, "hb_t": now - 30, "hb_age": 30, "cond": {}, "rd": {"s": "ok", "w": "02:00"}, "eh": {"z": ["G"], "a": ["G"]}, "live": L}
    s.update(kw)
    return s


def part_t():
    """night-brieftruth: yesterday's $ = NinjaTrader's balance change per account (the 12-09 replay), trades only count."""
    from engine import nt_recon as R
    brief_t = ts(2026, 12, 10, 7, 30)
    want = "Yesterday: Zlarior 50K -$362 · Zlarior 25K #2 -$243 · ATLAS 25K -$232 · Rapid EOD 25K -$130 · Rapid EOD 25K #2 -$127 · total -$1,094"
    tmp = tempfile.mkdtemp(prefix="brieftruth_")
    try:
        old = MB.build(tsnap(tlive({k: OPEN[k] + DAY[k] for k in OPEN}), brief_t), brief_t, TPLAN, [], root=os.path.join(tmp, "none"), lvb={})
        check("t0. the bug, reproduced (no NinjaTrader day = the trade lists the PC posted): -$672 with '25K #2 +$0', now said "
              "'(trade list only)'", old["lines"][0] == "Yesterday (trade list only): Zlarior 50K -$396 · Zlarior 25K #2 +$0 · ATLAS 25K -$276"
              " · Rapid EOD 25K +$0 · Rapid EOD 25K #2 +$0 · total -$672", old["lines"][0])
        variants = {"t1. PC on all night, 12-08's close unknown (NinjaTrader's realized, kept through its 17:30 reset)": {},
                    "t2. 12-08's close known (the cash change close to close)": {"seed_prev": True},
                    "t3. PC off from 17:50 to 07:30 (no 18:05 reconcile: the brief reconciles the pending snapshot itself)": {"off_after": (17, 50)}}
        for name, kw in variants.items():
            root = os.path.join(tmp, name[:3])
            L = treplay(root, **kw)
            b = MB.build(tsnap(L, brief_t), brief_t, TPLAN, [], root=root, lvb={})
            tot = sum(v[1] for v in MB.day_pnl(tsnap(L, brief_t), brief_t, MB.rows(tsnap(L, brief_t), brief_t, TPLAN, []), TPLAN,
                                                *MB.prev_session(brief_t), root).values())
            check(name + ": Dec 9 = -$1,094 (+-$5), the 5 accounts split as their balances moved; the title says it",
                  b["lines"][0] == want and abs(tot - (-1093.54)) <= 5 and b["title"].endswith("READY - -$1,094 yesterday"), (b["lines"][0], tot))
        root = os.path.join(tmp, "t1.")
        L = tlive({k: round(OPEN[k] + DAY[k], 2) for k in OPEN})
        full = MB.build_full(tsnap(L, brief_t), brief_t, TPLAN, [], root=root, fleet="", waiting=0, lvb="")
        acc = " | ".join(full["lines"])
        check("t4. the detailed brief: NinjaTrader's $ per account line, the trade list only counts ('-$362 (2 trades)', '25K #2 ... "
              "yesterday -$243')", "Zlarior 50K armed · $51,538 · room $1,459 · yesterday -$362 (2 trades)" in acc
              and "yesterday -$243 · " in acc and "ATLAS 25K armed · $25,638 · room $755 · yesterday -$232 (2 trades)" in acc, full["lines"])
        check("t5. privacy: no NinjaTrader Name in the pushed brief or the Board text", not any("acct_x" in x for x in (b["body"], b["title"], full["body"])))
        # red team: a brand-new account the report has no NinjaTrader day for = the trade list, said; the total adds it
        L2 = tlive({k: round(OPEN[k] + DAY[k], 2) for k in OPEN}, extra=[
            {"id": "xr3", "name": "Rapid EOD 50K", "kind": "eval", "source": "pc", "plan": "MFFU Rapid EOD 50K", "broker_account": "acct_x6",
             "eval": {"balance": 49844.6, "room": 1800.0, "to_target": 3155.4}, "trades": [
                 {"src": "live", "entry_t": ts(2026, 12, 9, 9, 30), "exit_t": ts(2026, 12, 9, 9, 31), "usd": -155.4}]}])
        b2 = MB.build(tsnap(L2, brief_t), brief_t, TPLAN, [], root=root, lvb={})
        check("t6. a new account with no NinjaTrader day: its $ from the trade list, marked '(trade list)'; the total adds it",
              "Rapid EOD 50K -$155 (trade list)" in b2["lines"][0] and b2["lines"][0].endswith("total -$1,249")
              and b2["lines"][0].startswith("Yesterday: Zlarior 50K -$362"), b2["lines"][0])
        # red team: a stale store (the last NinjaTrader day is 12-09) never stands in for 12-10's session
        b3 = MB.build(tsnap(L, ts(2026, 12, 11, 7, 30)), ts(2026, 12, 11, 7, 30), TPLAN, [], root=root, lvb={})
        check("t7. 12-11's brief with no 12-10 NinjaTrader day: never 12-09's numbers again (the trade list, said)",
              b3["lines"][0].startswith("Yesterday (trade list only): ") and "-$362" not in b3["lines"][0], b3["lines"][0])
        # red team: only post-reset snapshots ($0 realized after 17:30) and no previous close = unknown, never a fake +$0
        root5 = os.path.join(tmp, "t5")
        close = {k: round(OPEN[k] + DAY[k], 2) for k in OPEN}
        R.tick(now=ts(2026, 12, 9, 17, 40), root=root5, sender=lambda a: True, inputs=(tlive(close), tnt(close, {})))
        b5 = MB.build(tsnap(tlive(close), brief_t), brief_t, TPLAN, [], root=root5, lvb={})
        check("t8. the PC came on at 17:40 (realized already reset to $0, 12-08's close unknown): the trade list, said (not NinjaTrader $0)",
              b5["lines"][0].startswith("Yesterday (trade list only): Zlarior 50K -$396"), b5["lines"][0])
        # the PC's history saved BEFORE this change: rows without the Name / realized: matched by nt_recon's own label
        root6 = os.path.join(tmp, "t6")
        os.makedirs(os.path.join(root6, "data"))
        rows_old = [{"label": lab, "nt_day": DAY[k], "src": "cash", "nt_bal": OPEN[k] + DAY[k]} for k, lab in
                    (("x50", "Zlarior 50K"), ("x25b", "Zlarior Builder 25K #2"), ("xr1", "Rapid EOD 25K"), ("xr2", "Rapid EOD 25K #2"),
                     ("atlas", "ATLAS funded 25K"))]
        with open(os.path.join(root6, "data", R.STATE_NAME), "w", encoding="utf-8") as fh:
            json.dump({"hist": [{"day": "2026-12-09", "rows": rows_old}]}, fh)
        b6 = MB.build(tsnap(L, brief_t), brief_t, TPLAN, [], root=root6, lvb={})
        check("t16. history rows saved before night-brieftruth (no Name): matched by nt_recon's label, the same -$1,094",
              b6["lines"][0] == want, b6["lines"][0])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_t2():
    """night-brieftruth red team: Monday, a CME holiday, a payout (not a loss), an eval reset, the overnight $ from NinjaTrader."""
    from engine import nt_recon as R
    snd = lambda a: True  # noqa: E731
    tmp = tempfile.mkdtemp(prefix="brieftruth2_")
    try:
        # Monday 12-14 reads Friday 12-11 (Thu 18:00 -> Fri 17:00): the weekend runs change nothing
        root = os.path.join(tmp, "mon")
        c0 = dict(OPEN)
        c1 = {**OPEN, "x50": OPEN["x50"] + 410.0, "xr1": OPEN["xr1"] - 75.0}
        R.tick(now=ts(2026, 12, 10, 16, 30), root=root, sender=snd, inputs=(tlive(c0, "2026-12-10", trades=[]), tnt(c0, {})))
        R.tick(now=ts(2026, 12, 10, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 11, 16, 30), root=root, sender=snd, inputs=(tlive(c1, "2026-12-11", trades=[]), tnt(c1, {"x50": 410.0, "xr1": -75.0})))
        for h in ((2026, 12, 11, 18, 5), (2026, 12, 12, 12, 0), (2026, 12, 13, 19, 0), (2026, 12, 14, 7, 0)):
            R.tick(now=ts(*h), root=root, sender=snd)
        mon = ts(2026, 12, 14, 7, 31)
        L1 = " · ".join(MB.build(tsnap(tlive(c1, "2026-12-11", trades=[]), mon), mon, TPLAN, [], root=root, lvb={})["lines"][:1])
        check("t9. Monday's brief = Friday's balances: Zlarior 50K +$410, Rapid EOD 25K -$75, total +$335 (no trade in the lists)",
              L1.startswith("Yesterday: Zlarior 50K +$410 · ") and "Rapid EOD 25K -$75" in L1 and L1.endswith("total +$335"), L1)
        # a CME holiday: Mon 12-28 reads Thu 12-24 (the 13:15 half day; Fri 12-25 closed)
        root = os.path.join(tmp, "xmas")
        c2 = {**OPEN, "x25b": OPEN["x25b"] + 120.0}
        R.tick(now=ts(2026, 12, 23, 16, 30), root=root, sender=snd, inputs=(tlive(c0, "2026-12-23", trades=[]), tnt(c0, {})))
        R.tick(now=ts(2026, 12, 23, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 24, 13, 40), root=root, sender=snd, inputs=(tlive(c2, "2026-12-24", trades=[]), tnt(c2, {"x25b": 120.0})))
        R.tick(now=ts(2026, 12, 24, 18, 5), root=root, sender=snd)
        hol = ts(2026, 12, 28, 7, 31)
        L1 = MB.build(tsnap(tlive(c2, "2026-12-24", trades=[]), hol), hol, TPLAN, [], root=root, lvb={})["lines"][0]
        check("t10. after Christmas: Monday 12-28's brief = Thu 12-24's half day (Zlarior 25K #2 +$120)",
              MB.prev_session(hol)[1] == ts(2026, 12, 24, 17, 0) and "Zlarior 25K #2 +$120" in L1 and L1.endswith("total +$120"), L1)
        # a payout is NOT a loss: ATLAS funded, $250 recorded on 12-08 (payout ledger), MFFU paid it on 12-09: cash -$250 - $50 traded
        root = os.path.join(tmp, "pay")
        os.makedirs(os.path.join(root, "data"))
        with open(os.path.join(root, "data", "payout_ledger.json"), "w", encoding="utf-8") as fh:
            json.dump({"rows": [{"key": "atlas", "day": "2026-12-08", "gross": 250.0, "to_you": 200.0, "kind": "builder"}]}, fh)
        p1 = {**OPEN, "atlas": OPEN["atlas"] - 300.0}
        p2 = {**p1, "atlas": p1["atlas"] + 80.0}
        R.tick(now=ts(2026, 12, 8, 16, 30), root=root, sender=snd, inputs=(tlive(OPEN, "2026-12-08", trades=[]), tnt(OPEN, {})))
        R.tick(now=ts(2026, 12, 8, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 9, 16, 30), root=root, sender=snd, inputs=(tlive(p1, trades=[]), tnt(p1, {"atlas": -50.0})))
        R.tick(now=ts(2026, 12, 9, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 10, 16, 30), root=root, sender=snd, inputs=(tlive(p2, "2026-12-10", trades=[]), tnt(p2, {"atlas": 80.0})))
        R.tick(now=ts(2026, 12, 10, 18, 5), root=root, sender=snd)
        b = MB.build(tsnap(tlive(p1, trades=[]), ts(2026, 12, 10, 7, 30)), ts(2026, 12, 10, 7, 30), TPLAN, [], root=root, lvb={})
        b2 = MB.build(tsnap(tlive(p2, "2026-12-10", trades=[]), ts(2026, 12, 11, 7, 30)), ts(2026, 12, 11, 7, 30), TPLAN, [], root=root, lvb={})
        check("t11. a recorded payout leaving a funded account's cash is not a loss: ATLAS 25K -$50 (payout $250 left out); the next day "
              "+$80 with no second add-back", "ATLAS 25K -$50 (payout $250 left out)" in b["lines"][0] and b["lines"][0].endswith("total -$50")
              and "ATLAS 25K +$80 · " in b2["lines"][0] and "left out" not in b2["lines"][0], (b["lines"][0], b2["lines"][0]))
        os.remove(os.path.join(root, "data", "payout_ledger.json"))
        b3 = MB.build(tsnap(tlive(p1, trades=[]), ts(2026, 12, 10, 7, 30)), ts(2026, 12, 10, 7, 30), TPLAN, [], root=root, lvb={})
        check("t12. no payout recorded: the balance drop is shown as it is (-$300), never guessed away", "ATLAS 25K -$300 · " in b3["lines"][0], b3["lines"][0])
        # an eval reset back to its start is not a $1,200 win
        root = os.path.join(tmp, "reset")
        r0 = {**OPEN, "xr2": 23800.0}
        r1 = {**OPEN, "xr2": 25000.0}
        R.tick(now=ts(2026, 12, 8, 16, 30), root=root, sender=snd, inputs=(tlive(r0, "2026-12-08", trades=[]), tnt(r0, {})))
        R.tick(now=ts(2026, 12, 8, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 9, 16, 30), root=root, sender=snd, inputs=(tlive(r1, trades=[]), tnt(r1, {})))
        b = MB.build(tsnap(tlive(r1, trades=[]), ts(2026, 12, 10, 7, 30)), ts(2026, 12, 10, 7, 30), TPLAN, [], root=root, lvb={})
        check("t13. an eval reset to $25,000 is not trading: 'Rapid EOD 25K #2 +$0 (reset left out)'", "Rapid EOD 25K #2 +$0 (reset left out)" in b["lines"][0], b["lines"][0])
        # the overnight $ (build_full's Today line) = NinjaTrader's realized today: an ATLAS 03:05 loss the trade list does not carry
        nt_dir = os.path.join(tmp, "nt")
        os.makedirs(os.path.join(nt_dir, "le_feed"))
        now = ts(2026, 12, 10, 7, 31)
        with open(os.path.join(nt_dir, "le_feed", "accounts.csv"), "w", encoding="utf-8") as fh:
            fh.write("name,time,cash,realized,unrealized,netliq\n")
            fh.write(f"acct_x2,{now - 30},{OPEN['atlas'] - 120.39:.2f},-120.39,0,\nacct_x3,{now - 30},{OPEN['x25b'] - 120.39:.2f},-120.39,0,\n")
            fh.write(f"acct_x1,{now - 30},{OPEN['x50']:.2f},0,0,\nSim101,{now - 30},100000,500,0,\n")
        tr = [{"acct": "atlas", "src": "live", "entry_t": ts(2026, 12, 10, 3, 5), "exit_t": ts(2026, 12, 10, 4, 0), "usd": -100.0}]
        f = MB.build_full(tsnap(tlive(OPEN, "2026-12-10", trades=tr), now, nt_folder=nt_dir), now, TPLAN, [], root=os.path.join(tmp, "none"),
                          fleet="", waiting=0, lvb="")
        today = next(x for x in f["lines"] if x.startswith("Today:"))
        check("t14. overnight $ = NinjaTrader's realized today: 'ATLAS 25K -$120 (1 trade), 25K #2 -$120' (the copy the list missed)",
              "overnight ATLAS 25K -$120 (1 trade), 25K #2 -$120" in today and "Sim" not in today, today)
        f0 = MB.build_full(tsnap(tlive(OPEN, "2026-12-10", trades=tr), now), now, TPLAN, [], root=os.path.join(tmp, "none"), fleet="", waiting=0, lvb="")
        check("t15. no NinjaTrader folder in the report (a test, the cloud): the trade list as before", "overnight ATLAS 25K -$100 (1 trade)"
              in next(x for x in f0["lines"] if x.startswith("Today:")))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def part_y():
    """night-ydtruth: the brief's Yesterday total for the status post (tools/pc_report core "yd" -> the phone's Trading footer)."""
    from engine import nt_recon as R
    snd = lambda a: True  # noqa: E731
    brief_t = ts(2026, 12, 10, 7, 30)
    want = {"d": "2026-12-09", "f": "2026-12-10", "u": -1094, "n": 5, "s": "b"}
    close = {k: round(OPEN[k] + DAY[k], 2) for k in OPEN}
    tmp = tempfile.mkdtemp(prefix="ydtruth_")
    try:
        for name, kw in (("y1 PC on all night", {}), ("y1 12-08's close known", {"seed_prev": True}), ("y1 PC off 17:50 -> 07:30", {"off_after": (17, 50)})):
            root = os.path.join(tmp, name[-6:].replace(" ", "_").replace(":", ""))
            L = treplay(root, **kw)
            y = MB.yday_tiny(tsnap(L, brief_t), brief_t, TPLAN, [], root)
            b = MB.build(tsnap(L, brief_t), brief_t, TPLAN, [], root=root, lvb={})
            check(f"{name}: yd = Dec 9, worked out on Dec 10, -$1,094 over 5 accounts, all by NinjaTrader's balance (= the brief's total)",
                  y == want and b["title"].endswith("-$1,094 yesterday"), (y, b["title"]))
        root = os.path.join(tmp, "all_night")
        L = treplay(root)
        raw = json.dumps({"yd": MB.yday_tiny(tsnap(L, brief_t), brief_t, TPLAN, [], root)}, separators=(",", ":"))
        check("y2 tiny: the 5 keys only, <= 80 bytes on the post, no label / NinjaTrader Name / id", len(raw) <= 80
              and not any(x in raw for x in ("acct_x", "Zlarior", "ATLAS", "Rapid", "x50")), raw)
        y = MB.yday_tiny(tsnap(tlive(close), brief_t), brief_t, TPLAN, [], os.path.join(tmp, "none"))
        check("y3 no NinjaTrader day at all (the old bug): the trade lists only, said 't' (-$672 over the 2 accounts that traded; the phone "
              "shows '—')", y == {"d": "2026-12-09", "f": "2026-12-10", "u": -672, "n": 2, "s": "t"}, y)
        L2 = tlive(close, extra=[{"id": "xr3", "name": "Rapid EOD 50K", "kind": "eval", "source": "pc", "plan": "MFFU Rapid EOD 50K",
                                  "broker_account": "acct_x6", "eval": {"balance": 49844.6, "room": 1800.0, "to_target": 3155.4},
                                  "trades": [{"src": "live", "entry_t": ts(2026, 12, 9, 9, 30), "exit_t": ts(2026, 12, 9, 9, 31), "usd": -155.4}]}])
        y = MB.yday_tiny(tsnap(L2, brief_t), brief_t, TPLAN, [], root)
        check("y4 a new account with no NinjaTrader day but a trade in its list: 'm' (some from the list), -$1,249 over 6", y == {**want, "u": -1249, "n": 6, "s": "m"}, y)
        L3 = tlive(close, extra=[{"id": "xr3", "name": "Rapid EOD 50K", "kind": "eval", "source": "pc", "plan": "MFFU Rapid EOD 50K",
                                  "broker_account": "acct_x6", "eval": {"balance": 50000.0, "room": 2000.0, "to_target": 3000.0}, "trades": []}])
        b3 = MB.build(tsnap(L3, brief_t), brief_t, TPLAN, [], root=root, lvb={})
        y = MB.yday_tiny(tsnap(L3, brief_t), brief_t, TPLAN, [], root)
        check("y5 a slot not in NinjaTrader yet and no trade (the Rapid 50K #3 on 12-10): $0, counts in neither, the day stays 'b' over 5 "
              "(the brief still says '+$0 (trade list)')", y == want and "Rapid EOD 50K +$0 (trade list)" in b3["lines"][0], (y, b3["lines"][0]))
        y = MB.yday_tiny(tsnap(L, ts(2026, 12, 11, 7, 30)), ts(2026, 12, 11, 7, 30), TPLAN, [], root)
        check("y6 the next morning with no 12-10 NinjaTrader day: Dec 10 from the trade lists = 't', never Dec 9's numbers again",
              y["d"] == "2026-12-10" and y["f"] == "2026-12-11" and y["s"] == "t" and y["u"] != -1094, y)
        # after the 18:00 roll: the day that just closed (from the pending snapshot, before the 18:05 reconcile) / no snapshot = 't'
        r9 = os.path.join(tmp, "roll")
        L9 = treplay(r9, off_after=(17, 50))
        y = MB.yday_tiny(tsnap(L9, ts(2026, 12, 9, 18, 2)), ts(2026, 12, 9, 18, 2), TPLAN, [], r9)
        y0 = MB.yday_tiny(tsnap(L9, ts(2026, 12, 9, 17, 58)), ts(2026, 12, 9, 17, 58), TPLAN, [], r9)
        y1 = MB.yday_tiny(tsnap(L9, ts(2026, 12, 10, 18, 1)), ts(2026, 12, 10, 18, 1), TPLAN, [], r9)
        check("y7 18:02 (after the roll, before the 18:05 reconcile): Dec 9 itself, worked out on Dec 10's trading date, -$1,094; 17:58 = "
              "still Dec 8; Dec 10 18:01 with no Dec 10 snapshot = 't'", y == want and y0["d"] == "2026-12-08" and y0["f"] == "2026-12-09"
              and y1["d"] == "2026-12-10" and y1["s"] == "t", (y, y0, y1))
        # Monday reads Friday; after Christmas Monday 12-28 reads Thursday 12-24 (the 13:15 half day; Fri 12-25 closed)
        root = os.path.join(tmp, "mon")
        c1 = {**OPEN, "x50": OPEN["x50"] + 410.0, "xr1": OPEN["xr1"] - 75.0}
        R.tick(now=ts(2026, 12, 10, 16, 30), root=root, sender=snd, inputs=(tlive(OPEN, "2026-12-10", trades=[]), tnt(OPEN, {})))
        R.tick(now=ts(2026, 12, 10, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 11, 16, 30), root=root, sender=snd, inputs=(tlive(c1, "2026-12-11", trades=[]), tnt(c1, {"x50": 410.0, "xr1": -75.0})))
        R.tick(now=ts(2026, 12, 11, 18, 5), root=root, sender=snd)
        mon = ts(2026, 12, 14, 7, 31)
        y = MB.yday_tiny(tsnap(tlive(c1, "2026-12-11", trades=[]), mon), mon, TPLAN, [], root)
        sun = MB.yday_tiny(tsnap(tlive(c1, "2026-12-11", trades=[]), ts(2026, 12, 13, 12, 0)), ts(2026, 12, 13, 12, 0), TPLAN, [], root)
        check("y8 Monday: Friday 12-11 +$335 by the balances, worked out on Monday's date; Sunday noon: Friday too (on Sunday's date)",
              y == {"d": "2026-12-11", "f": "2026-12-14", "u": 335, "n": 5, "s": "b"} and sun["d"] == "2026-12-11" and sun["f"] == "2026-12-13", (y, sun))
        root = os.path.join(tmp, "xmas")
        c2 = {**OPEN, "x25b": OPEN["x25b"] + 120.0}
        R.tick(now=ts(2026, 12, 23, 16, 30), root=root, sender=snd, inputs=(tlive(OPEN, "2026-12-23", trades=[]), tnt(OPEN, {})))
        R.tick(now=ts(2026, 12, 23, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 24, 13, 40), root=root, sender=snd, inputs=(tlive(c2, "2026-12-24", trades=[]), tnt(c2, {"x25b": 120.0})))
        R.tick(now=ts(2026, 12, 24, 18, 5), root=root, sender=snd)
        hol = ts(2026, 12, 28, 7, 31)
        y = MB.yday_tiny(tsnap(tlive(c2, "2026-12-24", trades=[]), hol), hol, TPLAN, [], root)
        check("y9 after Christmas: Monday 12-28 = Thu 12-24's half day (+$120), worked out on 12-28 (the phone trusts the PC's day then)",
              y == {"d": "2026-12-24", "f": "2026-12-28", "u": 120, "n": 5, "s": "b"}, y)
        # a payout day: ATLAS funded, $250 recorded, MFFU paid it: -$50 traded, not -$300
        root = os.path.join(tmp, "pay")
        os.makedirs(os.path.join(root, "data"))
        with open(os.path.join(root, "data", "payout_ledger.json"), "w", encoding="utf-8") as fh:
            json.dump({"rows": [{"key": "atlas", "day": "2026-12-08", "gross": 250.0, "to_you": 200.0, "kind": "builder"}]}, fh)
        p1 = {**OPEN, "atlas": OPEN["atlas"] - 300.0}
        R.tick(now=ts(2026, 12, 8, 16, 30), root=root, sender=snd, inputs=(tlive(OPEN, "2026-12-08", trades=[]), tnt(OPEN, {})))
        R.tick(now=ts(2026, 12, 8, 18, 5), root=root, sender=snd)
        R.tick(now=ts(2026, 12, 9, 16, 30), root=root, sender=snd, inputs=(tlive(p1, trades=[]), tnt(p1, {"atlas": -50.0})))
        R.tick(now=ts(2026, 12, 9, 18, 5), root=root, sender=snd)
        y = MB.yday_tiny(tsnap(tlive(p1, trades=[]), brief_t), brief_t, TPLAN, [], root)
        check("y10 a payout day: the $250 payout is left out (-$50 traded, never -$300)", y == {**want, "u": -50}, y)
        check("y11 no account row / a broken snapshot: None (no figure, never a made-up one)",
              MB.yday_tiny({"t": brief_t, "live": {}}, brief_t, {"accounts": []}, [], root) is None and MB.yday_tiny(None, brief_t) is None)
        check("y12 the trading date rolls at 18:00 ET (Tue 17:59 = Tue, 18:00 = Wed; Sat = Sat, Sun 18:00 = Mon)",
              [MB.trading_date(ts(2026, 12, 15, 17, 59)), MB.trading_date(ts(2026, 12, 15, 18, 0)), MB.trading_date(ts(2026, 12, 12, 10, 0)),
               MB.trading_date(ts(2026, 12, 13, 18, 0))] == ["2026-12-15", "2026-12-16", "2026-12-12", "2026-12-14"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    for f in (part_a, part_b, part_c, part_d, part_e, part_f, part_v2, part_t, part_t2, part_y):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{f.__name__} raised {e.__class__.__name__}: {e}", False)
    n, ok = len(RES), sum(RES)
    print(f"\ndaily brief: {ok}/{n} " + ("ALL PASS" if ok == n else "FAILED"))
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())
