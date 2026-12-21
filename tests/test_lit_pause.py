"""LIT pause (owner 2026-12-21, engine/lit_pause.py + engine/live.LiveBot._lit_pause_apply): LIT runs in shadow, no new LIT entry
is routed on any account, ATLAS / the keep-alive / the fleet never see a shadow LIT trade, an open LIT trade is still managed.
  a. switch       missing / unreadable / odd file = PAUSED (fail-safe); only {"paused": false} resumes; pause needs nothing;
                  resume needs the typed phrase AND flat (a routed LIT position on the 50K or an extra account's copy refuses)
  b. real bot     the bot with the PC's state path reads the file (missing = paused); a harness only with cfg lit_pause
  c. strip        a shadow enter_now / position / setups leave the state (kept in lit_shadow), entry_t marked not routed on the
                  lead and on every extra account; a position an account HOLDS stays (managed to its exit); model_state honest
  d. ATLAS free   with the stripped state: ATLAS's lit_opposite, the keep-alive's LIT lane, the fleet's lead_positions and the
                  router's hedge-first see no LIT trade (they did before the strip)
  e. status       the bot light / run_everything show 'LIT paused (owner 12-21) - ATLAS trading' as OK, never an issue
    python -X utf8 -m tests.test_lit_pause        # ~2 s, fakes only: nothing armed or traded
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import lit_pause as LP  # noqa: E402

RESULTS = []


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:600]))


def _w(p, txt):
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(txt)


def part_a(tmp):
    p = os.path.join(tmp, "lit_pause.json")
    check("a. a missing file = PAUSED", LP.read(p)["paused"] is True and LP.read(p)["source"] == "missing")
    _w(p, "{not json")
    check("a. an unreadable file = PAUSED", LP.read(p)["paused"] is True)
    for bad in ('[]', '{}', '{"paused": "no"}', '{"paused": 0}', '{"paused": null}'):
        _w(p, bad)
        check(f"a. {bad} = PAUSED", LP.read(p)["paused"] is True, LP.read(p))
    _w(p, '{"paused": false}')
    check("a. only {\"paused\": false} resumes", LP.read(p)["paused"] is False)
    _w(p, '{"paused": true}')
    check("a. {\"paused\": true} = PAUSED", LP.read(p)["paused"] is True)
    sp = os.path.join(tmp, "live_state.json")
    r = LP.set_paused(False, "nope", path=p, state_path=sp)
    check("a. resume without the phrase refused, stays paused", not r["ok"] and LP.read(p)["paused"] is True, r)
    _w(sp, json.dumps({"open_routed": 1766000000, "open_src": None}))
    r = LP.set_paused(False, "I ACCEPT LIVE RISK", path=p, state_path=sp)
    check("a. resume with a LIT position open on the 50K refused (flat only)", not r["ok"] and LP.read(p)["paused"], r)
    _w(sp, json.dumps({"open_routed": 1766000000, "open_src": "macd_sweep"}))
    _w(os.path.join(tmp, "live_state_accounts.json"), json.dumps({"accounts": {"b25k_2": {"id": "b25k_2", "open_t": 1766000000}}}))
    r = LP.set_paused(False, "I ACCEPT LIVE RISK", path=p, state_path=sp)
    check("a. resume with a LIT copy open on 25K #2 refused (ATLAS's combo trade on the 50K is not LIT)", not r["ok"], r)
    _w(os.path.join(tmp, "live_state_accounts.json"), json.dumps({"accounts": {"b25k_2": {"id": "b25k_2", "open_t": None}}}))
    r = LP.set_paused(False, "i accept live risk", path=p, state_path=sp)
    check("a. resume flat + phrase -> {paused: false}", r["ok"] and LP.read(p)["paused"] is False, r)
    r = LP.set_paused(True, path=p)
    check("a. pause needs no phrase and no flat check", r["ok"] and LP.read(p)["paused"] is True, r)
    _w(sp, "{broken")
    r = LP.set_paused(False, "I ACCEPT LIVE RISK", path=p, state_path=sp)
    check("a. an unreadable bot state = not proven flat: resume refused", not r["ok"], r)


class _Acc:
    def __init__(self, open_t=None, seen=()):
        self.open_t, self.blocked, self.seen = open_t, set(), set(seen)


class _Router:
    def __init__(self, accs):
        self.accounts = accs


def _bot(tmp, state_path=None):
    from engine import live
    b = live.LiveBot()
    b.cfg = {}
    b.state_path = state_path or os.path.join(tmp, "harness_state.json")
    b.started_at = 1766000000 - 3600
    return b


def _state(et_en=1766000100, et_pos=None):
    st = {"model": "lit", "model_state": "LIT: ENTERING LONG at market now", "setups": {"short": {"limit": 1.0, "tapped_t": None}},
          "enter_now": {"entry_t": et_en, "dir": 1, "qty": 4, "entry": 21000.0, "stop": 20990.0, "target": 21080.0, "tf": "1m"},
          "position": None}
    if et_pos:
        st["position"] = {"entry_t": et_pos, "dir": -1, "qty": 2, "entry": 21010.0, "stop": 21020.0, "target": 20930.0}
        st["enter_now"] = None
    return st


def part_b(tmp):
    from engine import live
    b = _bot(tmp)
    check("b. a harness (own state_path) runs unpaused by default (the live = backtest suites route)", b._lit_pause_cfg() is None)
    b.cfg = {"lit_pause": True}
    check("b. a harness with cfg lit_pause true is paused", bool(b._lit_pause_cfg()))
    old_path = LP.PATH
    try:
        LP.PATH = os.path.join(tmp, "nofile", "lit_pause.json")
        rb = _bot(tmp, state_path=live.STATE_PATH)
        rb.cfg = {"lit_pause": False}
        check("b. the real bot with NO data/lit_pause.json is PAUSED (and a start cfg cannot un-pause it)", bool(rb._lit_pause_cfg()))
        os.makedirs(os.path.dirname(LP.PATH), exist_ok=True)
        _w(LP.PATH, '{"paused": false}')
        check("b. the real bot resumes only from the file", rb._lit_pause_cfg() is None)
    finally:
        LP.PATH = old_path


def part_c(tmp):
    b = _bot(tmp)
    b.cfg = {"lit_pause": True}
    x_free, x_seen = _Acc(), _Acc(seen={("entry", 1766000100)})
    b.accts = _Router([x_free, x_seen])
    b.state = _state()
    res = {"state": b.state, "trades": [{"entry_t": 1765999000, "exit_t": 1765999900, "dir": -1, "qty": 3, "pnl": -120.5,
                                         "exit_reason": "STOP"}]}
    b._lit_pause_apply(res, "NQ", 1766000105)
    st = b.state
    check("c. a shadow enter_now leaves the state (no account can route it)", st["enter_now"] is None
          and st["lit_shadow"]["enter_now"]["entry_t"] == 1766000100, st.get("lit_shadow"))
    check("c. armed setups leave the state (kept in lit_shadow)", st["setups"] == {} and st["lit_shadow"]["setups"])
    check("c. the shadow entry is marked not routed on the lead", 1766000100 in b._blocked_entries)
    check("c. ... and on every extra account that never routed it", 1766000100 in x_free.blocked and 1766000100 not in x_seen.blocked)
    check("c. a shadow trade that ended between polls is not routed either (no 'in case' flatten)",
          1765999000 in b._blocked_entries and 1765999000 in x_free.blocked)
    check("c. model_state says LIT PAUSED - ATLAS trading", st["model_state"].startswith("LIT PAUSED (owner 12-21) - ATLAS trading"), st["model_state"])
    check("c. the shadow entry is logged as would-have-traded", any("would have entered LONG 4 micros" in l["text"] for l in b.log))
    # the same entry closes later: its would-have $ logged once
    res2 = {"state": _state(), "trades": [{"entry_t": 1766000100, "exit_t": 1766000900, "dir": 1, "qty": 4, "pnl": 310.4,
                                           "exit_reason": "TARGET"}]}
    b.state = res2["state"]
    b.state["enter_now"] = None
    b._lit_pause_apply(res2, "NQ", 1766000905)
    b._lit_pause_apply(res2, "NQ", 1766000965)
    lines = [l["text"] for l in b.log if "would have closed TARGET for $+310.40" in l["text"]]
    check("c. the shadow exit logs the backtest twin's $ once", len(lines) == 1, lines)
    # held: an open LIT position (routed before the pause) stays in the state and is managed
    h = _bot(tmp)
    h.cfg = {"lit_pause": True}
    h._open_routed, h._open_src = 1766000200, None
    h.accts = _Router([_Acc(open_t=1766000200)])
    h.state = _state(et_pos=1766000200)
    h._lit_pause_apply({"state": h.state, "trades": []}, "NQ", 1766000300)
    check("c. a LIT position the 50K holds stays in the state (stop moves / exits still routed)",
          h.state["position"] and h.state["position"]["entry_t"] == 1766000200 and 1766000200 not in h._blocked_entries)
    check("c. ... and model_state says it is managed to its exit", "managing the open LIT trade" in h.state["model_state"])
    x = _bot(tmp)
    x.cfg = {"lit_pause": True}
    x.accts = _Router([_Acc(open_t=1766000200)])
    x.state = _state(et_pos=1766000200)
    x._lit_pause_apply({"state": x.state, "trades": []}, "NQ", 1766000300)
    check("c. a LIT copy only 25K #2 holds (the lead stood down) also stays", bool(x.state["position"]))
    check("c. red team: ... and the lead may NOT route it now (seen + not routed)", ("entry", 1766000200) in x.seen
          and 1766000200 in x._blocked_entries)
    r = _bot(tmp)
    r.cfg = {"lit_pause": True}
    r._open_routed, r._open_src = 1766000200, None
    waiting, holder = _Acc(), _Acc(open_t=1766000200)
    r.accts = _Router([holder, waiting])
    r.state = _state(et_pos=1766000200)
    r._lit_pause_apply({"state": r.state, "trades": []}, "NQ", 1766000300)
    check("c. red team: the lead holds it, a Rapid lane still waiting for its ATLAS close gets NO new copy",
          ("entry", 1766000200) in waiting.seen and 1766000200 in waiting.blocked and 1766000200 not in holder.blocked)
    # resume
    u = _bot(tmp)
    u.cfg = {"lit_pause": True}
    u.state = _state()
    u._lit_pause_apply({"state": u.state, "trades": []}, "NQ", 1766000105)
    u.cfg = {}
    u.state = _state(et_en=1766000400)
    u._lit_pause_apply({"state": u.state, "trades": []}, "NQ", 1766000405)
    check("c. resumed: the next entry stays in the state (routed as today)", u.state["enter_now"]["entry_t"] == 1766000400
          and not u.state["model_state"].startswith("LIT PAUSED") and any("LIT RESUMED" in l["text"] for l in u.log))


def part_d(tmp):
    from engine import account_b as AB, fleet as FL, keepalive as KA
    b = _bot(tmp)
    b.cfg = {"lit_pause": True}
    b.accts = _Router([])
    b.state = _state()
    b.ledger = []

    class _B:                                   # AccountB.lit_opposite reads only self.bot
        bot = b
    lo = lambda: AB.AccountB.lit_opposite(_B(), -1)
    before = (lo(), KA._lane_open("lit", None, b)[0], [p for p in FL.lead_positions(b) if p.get("rank") == 0])
    check("d. (control) unpaused, ATLAS short / keep-alive / fleet all see LIT's entry", before[0] and before[1] and before[2], before)
    b._lit_pause_apply({"state": b.state, "trades": []}, "NQ", 1766000105)
    after = (lo(), KA._lane_open("lit", None, b)[0], [p for p in FL.lead_positions(b) if p.get("rank") == 0])
    check("d. paused: ATLAS's lit_opposite is free (no shadow entry / armed setup blocks it)", after[0] is None, after[0])
    check("d. paused: the keep-alive's LIT lane is free", after[1] is False, after[1])
    check("d. paused: the fleet's no-hedge list holds no LIT entry", after[2] == [], after[2])


def part_e():
    from tools import pc_feed, run_everything as RE
    import time
    now = int(time.time())
    post = {"t": now - 30, "nx": 900, "model_state": "LIT PAUSED (owner 12-21) - ATLAS trading | shadow: LIT: waiting",
            "reporter": {"server": True, "nt": True, "nc": 1, "market_open": True, "problems": []}, "pc": {"running": True},
            "ar": {"lit": [1, 1], "atlas": [1, 1]}}
    li = pc_feed.light(post, now)
    check("e. bot light: OK (green) and says LIT paused (owner 12-21) - ATLAS trading", li["lvl"] == "ok" and LP.BANNER in li["text"], li)
    r = RE.check(post, now, off_days=[], hide=(), code={})
    check("e. run_everything: LIT paused shown, never an issue", r.get("lit_paused") == LP.BANNER and not any("LIT" in i for i in r["issues"])
          and LP.BANNER in RE.render(r), r)
    li2 = pc_feed.light({**post, "model_state": "LIT: waiting"}, now)
    check("e. unpaused post: no pause text", LP.BANNER not in li2["text"])


def main():
    tmp = tempfile.mkdtemp(prefix="litpause_")
    try:
        part_a(tmp)
        part_b(tmp)
        part_c(tmp)
        part_d(tmp)
        part_e()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
