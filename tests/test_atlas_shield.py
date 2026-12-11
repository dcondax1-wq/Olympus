"""ATLAS shield SW1 PAPER shadow (engine/atlas_shield.py, WAVE 1211 lane shield-shadow).

    python -X utf8 -m tests.test_atlas_shield          # ~15 s

 a. the rule flags = the research's: R1 (ADX), R2 (V09), R3 (EMA 03h), SH on every 10th ATLAS trade 2021-26 of
    research/wave1211/atlas-shield/flags.csv (data/NQ_5m.csv, closed bars only), 0 mismatches
 b. the switch (shield.py switch_states): off while < 40 trades; ON when the last 40 sum < -1.58R; stays ON between -1.58 and 0;
    OFF at >= 0R; a session's own trades never count for that session
 c. the line's trades: every ATLAS lane + the kept eval files, one per (member, entry_t), R = (pnl / q) / ((risk + 0.25) x 2 + 1.90)
 d. tag(): one row per signal in the PC-only log (gitignored logs/), would_skip = ON and a rule fires, garbage never raises
 e. tiny() <= 60 bytes (worst case), its $ = the would-skip trades' closed $; pc_report.full -> core "ab"."sw"
 f. NEVER CHANGES AN ORDER: AccountB.entry on a real 2026 signal the shield would SKIP (shield ON, R3 fires): the routed orders,
    ledger, position record, seen / held and log lines are identical with the shadow off, on (in-thread and its own thread) and
    crashing; the hook sits after the order in account_b + combo25
"""
from __future__ import annotations

import copy
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd  # noqa: E402

from engine import account_b as AB  # noqa: E402
from engine import atlas_shield as S  # noqa: E402
from engine import second  # noqa: E402

NY = ZoneInfo("America/New_York")
RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:500]}"), flush=True)


def ts(day, h, m=0):
    y, mo, d = map(int, day.split("-"))
    return int(dt.datetime(y, mo, d, h, m, tzinfo=NY).timestamp())


DF5 = None


def df5():
    global DF5
    if DF5 is None:
        DF5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv")).drop_duplicates("time").sort_values("time").reset_index(drop=True)
    return DF5


# ------------------------------------------------------------------ a. parity with the research flags
def part_a():
    fl = pd.read_csv(os.path.join(ROOT, "research", "wave1211", "atlas-shield", "flags.csv"))
    lv = pd.read_csv(os.path.join(ROOT, "research", "wave1211", "filters-levels", "atlas_features.csv.gz"))
    side = {(i.split("-")[1], int(i.split("-")[2])): int(s) for i, s in zip(lv["id"], lv["side"])}
    inv = {v: k for k, v in S.MEMBER.items()}
    D = df5()
    bad, n, fired = [], 0, {"R1": 0, "R2": 0, "R3": 0}
    for _, r in fl.iloc[::10].iterrows():
        d = side.get((r.member, int(r.entry_t)))
        if d is None:
            continue
        f = S.flags(inv[r.member], int(r.entry_t), d, D)
        n += 1
        for k, col in (("r1", "R1"), ("r2", "R2"), ("r3", "R3"), ("sh", "SH")):
            if int(f[k]) != int(r[col]):
                bad.append((k, r.member, r.day, int(r.entry_t), f))
            if col in fired and int(r[col]):
                fired[col] += 1
    check(f"a. flags = research flags.csv on {n} ATLAS trades 2021-26 (R1 fired {fired['R1']}, R2 {fired['R2']}, R3 {fired['R3']}): "
          f"{len(bad)} mismatches", n >= 140 and not bad and min(fired.values()) > 0, bad[:3])


# ------------------------------------------------------------------ b. the switch
def trades_r(rs, start="2026-01-05"):
    d0 = dt.date.fromisoformat(start)
    out = []
    for i, r in enumerate(rs):
        day = (d0 + dt.timedelta(days=i)).isoformat()
        out.append({"key": "macd_sweep", "entry_t": 1000 + i, "exit_t": 2000 + i, "day": day, "pnl": r * 100, "r": r})
    return out


def part_b():
    T = trades_r([-0.05] * 39)
    s = S.switch(T, "2026-03-01")
    check("b. 39 trades: warming up (line None) -> off", not s["on"] and s["line"] is None and s["n"] == 39, s)
    T = trades_r([-0.05] * 40)                                  # -2.0R
    s = S.switch(T, "2026-03-01")
    check(f"b. 40 trades at -2.00R < -1.58R -> ON (line {s['line']})", s["on"] and s["line"] == -2.0, s)
    s = S.switch(T, T[-1]["day"])
    check("b. a session's own trades do not count for it (40th closes that day: 39 before -> off)", not s["on"] and s["line"] is None, s)
    T2 = trades_r([-0.05] * 40 + [0.03] * 20)                   # last 40: 20 x -0.05 + 20 x 0.03 = -0.4R: between -> stays ON
    s = S.switch(T2, "2026-06-01")
    check(f"b. after ON, line {s['line']} (between -1.58 and 0) -> stays ON (hysteresis)", s["on"] and s["line"] == -0.4, s)
    T3 = trades_r([-0.04] * 40)                                 # -1.6 < -1.58 -> on
    T4 = trades_r([-0.039] * 40)                                # -1.56 -> never on
    check("b. -1.60R -> ON; -1.56R -> off (the -1.58R line)", S.switch(T3, "2026-06-01")["on"] and not S.switch(T4, "2026-06-01")["on"])
    T5 = trades_r([-0.05] * 40 + [0.06] * 40)                   # back to +2.4 -> OFF
    s = S.switch(T5, "2026-06-01")
    check(f"b. line back to {s['line']} >= 0R -> OFF", not s["on"] and s["line"] == 2.4, s)
    T6 = trades_r([-0.05] * 40 + [0.05] * 20)                   # exactly 0.0 -> OFF
    check("b. line exactly 0.00R -> OFF", not S.switch(T6, "2026-06-01")["on"])


# ------------------------------------------------------------------ c. the line's trades from the lane state files
def lane_file(path, closes, prov):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"closes": closes, "prov": {str(k): v for k, v in prov.items()}}, fh)


def part_c(tmp):
    d = os.path.join(tmp, "c")
    os.makedirs(d)
    e1, e2, e3, e4 = ts("2026-12-01", 3, 10), ts("2026-12-01", 9, 40), ts("2026-12-02", 10, 0), ts("2026-11-20", 9, 45)
    pv = lambda k, q, r: {"key": k, "qty": q, "risk_pts": r}
    lane_file(os.path.join(d, "live_state_acctb.json"), [["2026-12-01", e1 + 900, -240.0, e1], ["2026-12-01", e2 + 900, 300.0, e2]],
              {e1: pv("ema_lon_vix", 4, 14.0), e2: pv("sr_nyreclaim", 3, 20.0)})
    lane_file(os.path.join(d, "live_state_acctr.json"), [["2026-12-01", e2 + 900, 900.0, e2], ["2026-12-02", e3 + 600, -100.0, e3]],
              {e2: pv("sr_nyreclaim", 9, 20.0), e3: pv("macd_sweep", 0, 10.0)})            # e3: qty 0 -> skipped
    lane_file(os.path.join(d, "live_state_acctb.eval_Sim999.json"), [["2026-11-20", e4 + 600, 150.0, e4]], {e4: pv("macd_sweep", 5, 8.0)})
    lane_file(os.path.join(d, "live_state_acctc.json"), [["2026-12-01", e1 + 60, 5000.0, e1 + 5]], {e1 + 5: pv("blitz", 1, 5.0)})  # not ATLAS
    T = S.closed_trades(d)
    want = {(e1, round(-240 / 4 / ((14.25) * 2 + 1.9), 6)), (e2, round(300 / 3 / ((20.25) * 2 + 1.9), 6)), (e4, round(150 / 5 / ((8.25) * 2 + 1.9), 6))}
    got = {(z["entry_t"], round(z["r"], 6)) for z in T}
    check(f"c. lanes + kept eval file, one row per (member, entry_t) (B's row kept), qty 0 / BLITZ skipped, R per micro: {len(T)} trades",
          got == want and [z["entry_t"] for z in T] == [e4, e1, e2], (got, want))
    check("c. no data dir / broken file -> [] (never raises)", S.closed_trades(os.path.join(tmp, "nope")) == [])


# ------------------------------------------------------------------ d/e. tag + tiny
def seed_on(d, before, n=40, r_usd=-100.0):
    """n losing ATLAS trades (1 micro, 10-pt risk: R = -100 / 22.4 = -4.46 each) in a Rapid lane file over the 60 days before the
    day `before` -> shield ON that day."""
    d0 = dt.date.fromisoformat(before) - dt.timedelta(days=61)
    closes, prov = [], {}
    for i in range(n):
        e = ts((d0 + dt.timedelta(days=i % 60)).isoformat(), 9, 40) + i
        closes.append([(d0 + dt.timedelta(days=i % 60)).isoformat(), e + 600, r_usd, e])
        prov[e] = {"key": "macd_sweep", "qty": 1, "risk_pts": 10.0}
    lane_file(os.path.join(d, "live_state_acctr.json"), closes, prov)
    return closes


# a real 2026 London EMA signal outside 03:00 (research flags R3 = 1 -> SH): 2026-01-07 04:20 ET
def real_signal():
    fl = pd.read_csv(os.path.join(ROOT, "research", "wave1211", "atlas-shield", "flags.csv"))
    r = fl[(fl.member == "EMA") & (fl.SH == 1) & (fl.R3 == 1) & (fl.day >= "2026-01-01") & (fl.day <= "2026-11-30")].iloc[0]
    lv = pd.read_csv(os.path.join(ROOT, "research", "wave1211", "filters-levels", "atlas_features.csv.gz"))
    side = {int(i.split("-")[2]): int(s) for i, s in zip(lv["id"], lv["side"]) if i.split("-")[1] == "EMA"}
    return int(r.entry_t), side[int(r.entry_t)], str(r.day)


def part_d(tmp):
    d = os.path.join(tmp, "d")
    os.makedirs(d)
    log = os.path.join(d, "logs", "shadow.jsonl")
    et_, side, day = real_signal()
    seed_on(d, day)
    D = df5()
    D5 = D[D["time"] + 300 <= et_]
    row = S.tag("ema_lon_vix", et_, side, D5, lane="acctb", now=et_ + 5, data_dir=d, path=log)
    check(f"d. a real {day} EMA signal at {dt.datetime.fromtimestamp(et_, NY):%H:%M} ET with the shield ON: would_skip, why ema03",
          row and row["on"] and row["would_skip"] and "ema03" in row["why"] and row["m"] == "EMA" and row["paper"] is True
          and row["n"] == 40 and row["line"] is not None and row["line"] < -1.58, row)
    again = S.tag("ema_lon_vix", et_, side, D5, lane="acctr", now=et_ + 6, data_dir=d, path=log)
    rows = S._read_log(log)
    check("d. the same signal on a 2nd lane is not tagged twice (1 row)", again is None and len(rows) == 1, rows)
    d2 = os.path.join(tmp, "d2")
    os.makedirs(d2)
    row2 = S.tag("ema_lon_vix", et_ + 300, side, D[D["time"] + 300 <= et_ + 300], data_dir=d2, path=os.path.join(d2, "s.jsonl"))
    check("d. shield OFF (no trades yet): tagged, sh true, would_skip false", row2 and not row2["on"] and row2["sh"] and not row2["would_skip"], row2)
    check("d. garbage (no bars, bad dir) never raises -> None", S.tag("x", "bad", 1, None, data_dir=d2, path=os.path.join(d2, "g.jsonl")) is None
          and S.hook(object(), "x", 1, 1, None) is None)
    ig = subprocess.run(["git", "check-ignore", "-q", os.path.relpath(S.LOG, ROOT)], cwd=ROOT).returncode
    check(f"d. the log {os.path.relpath(S.LOG, ROOT)} is gitignored (PC-only: the repo is public)", ig == 0, ig)
    # e. tiny
    closes = json.load(open(os.path.join(d, "live_state_acctr.json")))["closes"]
    lane_file(os.path.join(d, "live_state_acctr.json"), closes + [[day, et_ + 1800, -420.0, et_]],
              {**{str(c[3]): {"key": "macd_sweep", "qty": 1, "risk_pts": 10.0} for c in closes},
               str(et_): {"key": "ema_lon_vix", "qty": 2, "risk_pts": 12.0}})
    tn = S.tiny(d, path=log, now=et_ + 86400 * 3)
    b = len(json.dumps(tn, separators=(",", ":")).encode())
    check(f"e. tiny {json.dumps(tn, separators=(',', ':'))} ({b} B): ON, 40 trades, 1 tagged, 1 would skip, its $ -420",
          tn and tn["on"] == 1 and tn["n"] == 40 and tn["t"] == 1 and tn["w"] == 1 and tn["u"] == -420 and b <= 60, tn)
    worst = {"on": 1, "l": -178.62, "n": 40, "t": 99999, "w": 99999, "u": -999999}
    wb = len(json.dumps(worst, separators=(",", ":")).encode())
    check(f"e. worst-case block {wb} B <= 60 (inside ab, the CORE post)", wb <= 60, wb)
    from tools import pc_report as PR
    o = PR.full({"t": et_ + 86400 * 3, "ab_dir": d, "ash_log": log})
    core = PR.split({"t": et_ + 86400 * 3, "v": 1, "kind": "le-live", "ab": o.get("ab")})[0]
    check("e. pc_report.full puts it in the core 'ab' block as 'sw' (every 15-minute post)",
          (o.get("ab") or {}).get("sw") == tn and (core.get("ab") or {}).get("sw") == tn, (o.get("ab"), core.get("ab")))
    check("e. tiny with nothing on disk: off, 0 trades, never raises", (S.tiny(os.path.join(tmp, "none"), path=os.path.join(tmp, "n.jsonl")) or {}).get("on") == 0)


# ------------------------------------------------------------------ f. never changes an order
class FakeBot:
    def __init__(self, now, price):
        self._now = now
        self.state = {"price": price}
        self.ledger, self.logs, self.pushed = [], [], []
        self.accts = None
        self.cfg = {"adapter": "paper", "sym": "NQ"}
        self.health = {}
        self.kill = False
        self.state_path = None

    def clock(self):
        return self._now

    def _log(self, kind, text, **kw):
        self.logs.append((kind, text))

    def _note_error(self, text):
        self.logs.append(("error", text))

    def _push_send(self, p):
        self.pushed.append(p)


class CapAdapter:
    def __init__(self):
        self.sent = []

    def send(self, action):
        self.sent.append(copy.deepcopy(action))
        return {"ok": True, "id": f"o{len(self.sent)}"}


def one_entry(tmp, tag_, mode, et_, side):
    """AccountB.entry on the signal; mode: off (hook no-op) | sync | thread | crash. Returns what the bot did."""
    d = os.path.join(tmp, tag_)
    os.makedirs(d)
    seed_on(d, AB.trading_day(et_))                            # the shield is ON in every mode
    D = df5()
    D5 = D[D["time"] + 300 <= et_].tail(3000).reset_index(drop=True)
    px = float(D5["close"].iloc[-1])
    sig = {"entry_t": et_, "exit_kind": "OPEN", "dir": side, "entry": px, "stop": px - side * 15.0, "target": px + side * 45.0, "qty": 3}
    sc = second.load_cfg()
    spec = AB.normalize({"account": "Sim102", "plan": "builder25k", "eval_start": "2026-01-02", "strategies": ["ema_lon_vix"],
                         "sizing": "need"}, sc)
    fb = FakeBot(et_ + 4, px)
    B = AB.AccountB(fb, spec, state_path=os.path.join(d, "live_state_acctb.json"))
    B.adapter = CapAdapter()
    for nm, fn in (("startup_block", lambda now: None), ("life_block", lambda now: None), ("lit_opposite", lambda dd: None),
                   ("guard", lambda a, t, n: None), ("_c_yield", lambda *a, **k: None), ("_keepalive_yield", lambda a: None),
                   ("_life_routed", lambda *a: None), ("eval_view", lambda now=None: {"status": "active"}),
                   ("eval_state", lambda now=None: {"room": 1000.0}), ("size", lambda *a, **k: {"qty": 4, "reasons": ["test size"]})):
        setattr(B, nm, fn)
    old_run, old_hook, old_flags, old_log, old_sync = second.run, S.hook, S.flags, S.LOG, S.SYNC
    second.run = lambda *a, **k: {"strategies": {"ema_lon_vix": {"trades": [dict(sig)]}}}
    S.LOG = os.path.join(d, "logs", "shadow.jsonl")
    S.SYNC = mode != "thread"
    if mode == "off":
        S.hook = lambda *a, **k: None
    if mode == "crash":
        S.flags = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("shadow crash"))
    try:
        B.entry(D5, None, {"strategies": {"ema_lon_vix": {**sc["strategies"]["ema_lon_vix"], "route": True}}}, ["ema_lon_vix"], "NQ", et_ + 4)
        th = [t for t in __import__("threading").enumerate() if t.name == "atlas-shield-shadow"]
        for t in th:
            t.join(30)
    finally:
        second.run, S.hook, S.flags, S.LOG, S.SYNC = old_run, old_hook, old_flags, old_log, old_sync
    strip = lambda L: [{k: v for k, v in r.items()} for r in L]
    return {"sent": B.adapter.sent, "ledger": strip(B.ledger), "prov": copy.deepcopy(B.prov), "open_t": B.open_t,
            "seen": sorted(map(str, B.seen)), "held": dict(B.held), "logs": [x for x in fb.logs],
            "shadow": S._read_log(os.path.join(d, "atlas_shield_shadow.jsonl"))}


def part_f(tmp):
    et_, side, day = real_signal()
    R = {m: one_entry(tmp, "f_" + m, m, et_, side) for m in ("off", "sync", "thread", "crash")}
    base = {k: v for k, v in R["off"].items() if k != "shadow"}
    check(f"f. shadow off: the {day} EMA {'LONG' if side == 1 else 'SHORT'} is routed (1 order, 4 micros) and nothing is logged",
          len(base["sent"]) == 1 and base["sent"][0]["qty"] == 4 and base["open_t"] == et_ and not R["off"]["shadow"], base["sent"])
    sh = R["sync"]["shadow"]
    check("f. a bot in a temp folder (replays, tests) logs next to its own state, never into the PC's logs/atlas_shield log",
          len(sh) == 1 and not os.path.exists(os.path.join(tmp, "f_sync", "logs", "shadow.jsonl")))
    check("f. shadow on: the shield is ON and WOULD SKIP this signal (ema03) ...", len(sh) == 1 and sh[0]["on"] and sh[0]["would_skip"], sh)
    for m in ("sync", "thread", "crash"):
        got = {k: v for k, v in R[m].items() if k != "shadow"}
        diff = [k for k in base if base[k] != got[k]]
        check(f"f. ... and with the shadow {m}: identical orders, ledger, position record, seen / held, log lines ({len(got['sent'])} "
              f"order, {got['sent'][0]['side'] if got['sent'] else '-'} {got['sent'][0]['qty'] if got['sent'] else 0})",
              not diff, [(k, base[k], got[k]) for k in diff][:2])
    check("f. thread mode logged the same row as in-thread; crash mode logged nothing", R["thread"]["shadow"] and
          {k: v for k, v in R["thread"]["shadow"][0].items() if k != "t"} == {k: v for k, v in sh[0].items() if k != "t"}
          and not R["crash"]["shadow"], (R["thread"]["shadow"], R["crash"]["shadow"]))
    for p in ("engine/account_b.py", "engine/combo25.py"):
        s = open(os.path.join(ROOT, p), encoding="utf-8").read()
        i_route, i_hook = s.rfind("rr = self.route(act)"), s.find("_ash.hook(self, k, tb, d, df5)")
        blk = s[i_hook - 420:i_hook + 120]
        check(f"f. {p}: the hook comes after the order (route) inside try/except, once", s.count("_ash.hook(") == 1 and 0 < i_route < i_hook
              and "try:" in blk and "except Exception" in blk, (i_route, i_hook))
    src = open(os.path.join(ROOT, "engine", "atlas_shield.py"), encoding="utf-8").read()
    bad = [w for w in ("route(", ".send(", "adapter", "armed", "qty(", "live_model", "set_account_b") if w in src.split('"""', 2)[2]]
    check("f. engine/atlas_shield.py never routes, sends, sizes, arms or touches a live config (no such call in its code)", not bad, bad)


def main():
    tmp = tempfile.mkdtemp(prefix="le_shield_")
    try:
        part_a()
        part_b()
        part_c(tmp)
        part_d(tmp)
        part_f(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"atlas shield shadow: {sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
