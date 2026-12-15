"""ATLAS E4 "protected late entry" (night-1215 atlase4; research research/night-1215/atlaslate/RESULT.md). Behind the switch
data/account_b.json "late_entry" (OFF by default). Run: python -X utf8 -m tests.test_atlas_e4

  1. flag OFF = today: a replay of the last 40 days of real NQ bars (every ATLAS member signal, probed at +12 / +62 / +90 /
     +130 s) gives the same orders and the same held reasons as the pre-E4 base (loopspeed d9714f7f, when git has it) and the
     same on-time orders with the flag ON; a late open with the flag OFF is held "late (max 45 s)", nothing sent
  2. limit math: open -/+ min(2 pts, 0.10 x stop), rounded to a tick toward the open, long and short
  3. expiry: past the limit / the stop / the target, less than 1:1 left, no price now, no 1m bar at the open, older than 120 s,
     an adapter without limit entries: held with a reason, nothing sent
  4. sizing from the limit price (the worst fill), never above the on-time size; the order carries entry_limit
  5. the real NinjaTrader adapter (its _FakeNT): the OIF line is a well-formed LIMIT with the price and DAY; the stop + target
     OCO only after the fill; unfilled -> CANCEL after nt_pending_timeout_s, account B drops the entry (nothing open, no P&L)
  6. the switch: set_late_entry needs the live phrase; OFF removes it; write_local keeps it; subclasses never use it
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import account_b as AB  # noqa: E402
from engine import second  # noqa: E402
from tests import test_atlas_miss as M  # noqa: E402

RES = []
TB, KEY, SIG = M.TB, M.KEY, M.SIG          # S/R LONG at the 10:10 ET open: entry 26289.50, stop 26210.75, target 26440.25
REF_COMMIT = "d9714f7f"                     # night-1215-loopspeed, the base E4 is built on (pre-E4)


def check(name, cond, info=""):
    RES.append(bool(cond))
    print(("[PASS] " if cond else "[FAIL] ") + name + ("" if cond else f"  -> {str(info)[:500]}"), flush=True)


class NTLimit(M.NTStub):
    LIMIT_ENTRY = True


def mk(tmp, adapter=None, late=True, mod=AB):
    bot = M.FakeBot(TB + 12)
    B = mod.AccountB(bot, M.spec(), state_path=os.path.join(tmp, f"b_{len(os.listdir(tmp))}.json"))
    B.adapter = adapter if adapter is not None else NTLimit()
    if mod is AB:
        B.spec["late_entry"] = {"on": True} if late else {"on": False}
    return bot, B


def frames_open(open_px=26289.5):
    df5, df1 = M.frames()
    df1 = pd.concat([df1, pd.DataFrame([{"time": TB, "open": open_px, "high": open_px + 3, "low": open_px - 2,
                                         "close": open_px + 1, "volume": 50.0}])], ignore_index=True)
    return df5, df1


def go(B, now, price, trade=SIG, df1_open=True):
    B.bot.state["price"] = price
    B.bot._now = now
    real = second.run
    second.run = lambda *a, **k: {"strategies": {KEY: {"short": "S/R", "trades": [dict(trade)]}}}
    try:
        df5, df1 = frames_open() if df1_open else M.frames()
        B.entry(df5, df1, {"strategies": {KEY: {"short": "S/R", "route": True}}}, [KEY], "NQ", now)
    finally:
        second.run = real
    return [a for a in getattr(B.adapter, "sent", []) if a.get("side") in ("buy", "sell")], (B.held.get(str(TB)) or {})


# ------------------------------------------------------------------------------------------------ 1. flag OFF = today
def _ref_module():
    try:
        src = subprocess.run(["git", "show", f"{REF_COMMIT}:engine/account_b.py"], cwd=ROOT, capture_output=True, text=True,
                             timeout=30)
        if src.returncode != 0 or "class AccountB" not in src.stdout:
            return None
        d = tempfile.mkdtemp(prefix="ab_ref_")
        p = os.path.join(d, "account_b_ref.py")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(src.stdout)
        spec = importlib.util.spec_from_file_location("engine._account_b_ref", p)
        m = importlib.util.module_from_spec(spec)
        m.__package__ = "engine"
        spec.loader.exec_module(m)
        return m
    except Exception:
        return None


def replay(tmp):
    d5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    d1 = pd.read_csv(os.path.join(ROOT, "data", "NQ_1m.csv"))
    w5 = d5[d5["time"] >= d5["time"].max() - 86400 * 40].reset_index(drop=True)
    w1 = d1[d1["time"] >= w5["time"].min()].reset_index(drop=True)
    keys = M.spec()["keys"]
    scfg = second.load_cfg()
    sub = {**scfg, "strategies": {k: {**scfg["strategies"][k], "route": True} for k in keys}}
    pr = second.run(w5, one_min=w1, now=int(w5["time"].max()) + 300, cfg=sub, lit=[])
    tbs = sorted({int(t["entry_t"]) for k in keys for t in ((pr["strategies"].get(k) or {}).get("trades") or [])
                  if int(t["entry_t"]) > int(w5["time"].min()) + 86400 * 10})
    ref = _ref_module()

    def one(mod, tb, age, late):
        bot = M.FakeBot(tb + age)
        B = mod.AccountB(bot, M.spec(), state_path=os.path.join(tmp, f"r_{len(os.listdir(tmp))}.json"))
        B.adapter = NTLimit()
        if mod is AB:
            if late is None:
                B.spec.pop("late_entry", None)
            else:
                B.spec["late_entry"] = {"on": late}
        now = tb + age
        df5 = w5[w5["time"] <= tb - 300].reset_index(drop=True)
        df1 = w1[w1["time"] + 60 <= now].reset_index(drop=True)
        bot.state["price"] = float(df1["close"].iloc[-1]) if len(df1) else None
        B.entry(df5, df1, sub, keys, "NQ", now)
        sent = [{k: a.get(k) for k in ("side", "qty", "stop", "target", "entry", "entry_t", "src", "entry_limit")}
                for a in B.adapter.sent]
        return json.dumps({"sent": sent, "held": B.held}, sort_keys=True, default=str)

    real_read = AB.read_late_entry
    AB.read_late_entry = lambda *a, **k: None      # "absent" = no switch file key (never the PC's real file)
    try:
        same_ref, same_absent, same_on_time, late_off_ok, routed_on_time, n = True, True, True, True, 0, 0
        bad = []
        for tb in tbs:
            for age in (12, 62, 90, 130):
                off = one(AB, tb, age, False)
                absent = one(AB, tb, age, None)
                n += 1
                if absent != off:
                    same_absent = False
                    bad.append(("absent", tb, age))
                if ref is not None:
                    r = one(ref, tb, age, None)
                    if r != off:
                        same_ref = False
                        bad.append(("ref", tb, age, r[:200], off[:200]))
                if age == 12:
                    on = one(AB, tb, age, True)
                    routed_on_time += '"sent": [{' in off
                    if on != off:
                        same_on_time = False
                        bad.append(("on12", tb))
                elif age <= 299:
                    j = json.loads(off)
                    h = j["held"].get(str(tb)) or {}
                    if j["sent"] or (age < 300 and h.get("code") != "late") or "max 45 s" not in h.get("why", ""):
                        late_off_ok = False
                        bad.append(("late_off", tb, age, h))
    finally:
        AB.read_late_entry = real_read
    check(f"1. replay ({len(tbs)} real ATLAS signals x 4 ages, {routed_on_time} routed on time): flag OFF = no switch key",
          same_absent and tbs, bad[:3])
    if ref is not None:
        check(f"1. ... flag OFF = the pre-E4 code ({REF_COMMIT}) byte for byte: same orders, same held reasons", same_ref, bad[:3])
    else:
        print(f"[SKIP] 1. pre-E4 reference ({REF_COMMIT}) not in this git checkout: compared OFF = absent only", flush=True)
    check("1. ... the flag changes nothing for an open checked on time (+12 s: same orders, ON vs OFF)", same_on_time, bad[:3])
    check("1. ... flag OFF: every late open (+62 / +90 / +130 s) held 'late (max 45 s)', nothing sent", late_off_ok, bad[:3])


# ------------------------------------------------------------------------------------------------ 2. limit math
def part2():
    a = AB.late_limit(26289.5, 26210.75, 26440.25, 1, 26290.0)      # stop 78.75 pts: 10% = 7.9 -> the 2-pt cap
    check("2. long, stop 78.75 pts: cap = 2 pts, limit 26291.50, risk 80.75, R:R 1.84",
          a["ok"] and a["limit"] == 26291.5 and a["cap"] == 2.0 and a["risk_pts"] == 80.75 and a["tgt_pts"] == 148.75, a)
    b = AB.late_limit(26289.5, 26278.5, 26330.0, 1, 26289.75)        # stop 11 pts: 10% = 1.1 pts -> 26290.60 -> tick DOWN 26290.50
    check("2. long, stop 11 pts: cap = 0.10 x stop = 1.10, limit floored to the tick toward the open (26290.50, never 26290.75)",
          b["ok"] and b["limit"] == 26290.5 and abs(b["cap"] - 1.1) < 1e-9, b)
    c = AB.late_limit(26289.5, 26300.5, 26200.0, -1, 26289.0)        # short, stop 11 -> 26288.40 -> tick UP 26288.50
    check("2. short, stop 11 pts: limit 26288.50 (ceil toward the open), risk 12.00",
          c["ok"] and c["limit"] == 26288.5 and c["risk_pts"] == 12.0, c)
    e = AB.late_limit(26289.5, 26389.5, 26000.0, -1, 26288.0)        # short, stop 100 -> the 2-pt cap
    check("2. short, stop 100 pts: cap 2 pts, limit 26287.50", e["ok"] and e["limit"] == 26287.5, e)
    f = AB.late_limit(26289.5, 26210.75, 26440.25, 1, 26291.5)       # exactly at the limit: still marketable, ok
    check("2. the price exactly AT the limit: entered (marketable)", f["ok"], f)


# ------------------------------------------------------------------------------------------------ 3. expiry
def part3(tmp):
    cases = [
        ("past the limit (26292.00 > 26291.50)", 26292.0, SIG, "past the limit"),
        ("past the stop", 26205.0, SIG, "past the stop"),
        ("past the target", 26445.0, SIG, "past the target"),
        ("less than 1:1 left from the limit", 26290.0, {**SIG, "target": 26360.0, "stop": 26210.75}, "reward to risk"),
        ("no price now", None, SIG, "no price now"),
    ]
    for name, px, tr, want in cases:
        _, B = mk(tmp)
        sent, h = go(B, TB + 62, px, trade=tr)
        check(f"3. late +62 s, {name}: expired, nothing sent, reason kept", not sent and want in h.get("why", ""), (sent, h))
    g = AB.late_limit(26289.5, 26210.75, 26360.0, 1, 26290.0)
    check("3. ... R:R from the limit 0.85 < 1: late_limit says no", not g["ok"] and g["rr"] < 1, g)
    _, B = mk(tmp)
    sent, h = go(B, TB + 62, 26290.0, df1_open=False)
    check("3. late +62 s, no 1m bar at the open (the price now is never used as the open): expired",
          not sent and "no 1m bar at the open" in h.get("why", ""), (sent, h))
    _, B = mk(tmp)
    sent, h = go(B, TB + 125, 26290.0)
    check("3. first seen 125 s late (> 120): held 'late (max 120 s)', not probed",
          not sent and h.get("code") == "late" and "max 120 s" in h.get("why", ""), h)
    _, B = mk(tmp, adapter=M.NTStub())                    # an adapter that cannot place a LIMIT entry (MARKET only)
    sent, h = go(B, TB + 62, 26290.0)
    check("3. flag ON but the adapter has no limit entries (Tradovate-like): held 'late (max 45 s)', nothing sent",
          not sent and h.get("code") == "late" and "max 45 s" in h.get("why", ""), h)
    _, B = mk(tmp, late=False)
    sent, h = go(B, TB + 62, 26290.0)
    check("3. flag OFF: the same +62 s open is held 'late (max 45 s)' as today", not sent and h.get("code") == "late"
          and "max 45 s" in h.get("why", ""), h)


# ------------------------------------------------------------------------------------------------ 4. sizing + the order
def part4(tmp):
    _, B = mk(tmp)
    seen, real = [], B.size
    B.size = lambda tr, *a, **k: seen.append((float(tr["risk_pts"]), float(tr["tgt_pts"]))) or real(tr, *a, **k)
    sent, h = go(B, TB + 62, 26290.25)
    q_late = sent[0]["qty"] if sent else None
    check("4. late +62 s within the limit: ONE order, entry_limit 26291.50, stop / target unchanged (26210.75 / 26440.25 ticked)",
          len(sent) == 1 and sent[0].get("entry_limit") == 26291.5 and sent[0]["stop"] == AB._tick(26210.75, 1)
          and sent[0]["target"] == AB._tick(26440.25, 1, target=True) and sent[0]["entry"] == 26289.5, (sent, h))
    check("4. ... sized from the limit: risk 80.75 pts (26291.50 - stop), reward 148.75; the on-time size checked too",
          seen and seen[0] == (80.75, 148.75) and (78.75, 150.75) in seen, seen)
    _, B0 = mk(tmp)
    sent0, _ = go(B0, TB + 12, 26289.5)
    q0 = sent0[0]["qty"] if sent0 else None
    check("4. ... never more micros than the same signal on time", q_late is not None and q0 is not None and q_late <= q0,
          (q_late, q0))
    check("4. ... on time (+12 s) is a MARKET entry as today (no entry_limit)", sent0 and "entry_limit" not in sent0[0], sent0)
    pv = B.prov.get(TB) or {}
    check("4. ... the book remembers the limit and the age (for the unfilled-limit reconcile)",
          pv.get("limit") == 26291.5 and pv.get("late_s") == 62 and B.open_t == TB, pv)
    _, B2 = mk(tmp)
    B2.size = lambda tr, *a, **k: {"qty": 99, "reasons": ["spy"]} if float(tr["risk_pts"]) > 79 else {"qty": 3, "reasons": []}
    sent2, h2 = go(B2, TB + 62, 26290.0)
    check("4. red team: a sizing that would give MORE micros late is capped at the on-time size (3)",
          sent2 and sent2[0]["qty"] == 3, (sent2, h2))


# ------------------------------------------------------------------------------------------------ 5. real adapter: OIF + cancel
def part5(tmp):
    from engine import of_lane as L
    from engine.ninjatrader import _FakeNT, validate_line
    ok = {}
    for case, fake_px in (("fill", 26290.0), ("nofill", 26296.0)):
        td = tempfile.mkdtemp(prefix="e4nt_", dir=tmp)
        fk = _FakeNT(os.path.join(td, "nt"), price=fake_px)
        now = [float(TB + 62)]
        ad = L.make_adapter({**L.DEFAULT_CFG, "on": True}, td, os.path.join(td, "nt"), clock=lambda: now[0])
        ad._sleep = lambda s: (fk.process(), now.__setitem__(0, now[0] + s))
        ad._alert_fn = lambda *_: None
        bot, B = mk(tmp, adapter=ad)
        B.clock = lambda: now[0]
        # the market now is inside the limit at decision time; for "nofill" it runs away before NinjaTrader reads the file
        sent, h = go(B, TB + 62, 26290.0)
        fk.process()
        lines = [ln for f in fk.files for ln in f[1]]
        ent = [ln for ln in lines if ln.startswith("PLACE") and ln.split(";")[10].endswith("E")]
        bad = [ln for ln in lines if validate_line(ln)]
        ok[case + "_line"] = (len(ent) == 1 and ent[0].split(";")[5] == "LIMIT" and ent[0].split(";")[6] == "26291.50"
                              and ent[0].split(";")[8] == "DAY" and ent[0].split(";")[3] == "BUY" and not bad, ent, bad)
        if case == "fill":
            fk.move(26290.0)                                  # the next trade prints inside the limit: the LIMIT fills
            ad.tick(); fk.process(); ad.tick()
            lines = [ln for f in fk.files for ln in f[1]]
            oco = [ln for ln in lines if ln.startswith("PLACE") and ln.split(";")[5] in ("STOPMARKET", "LIMIT")
                   and ln.split(";")[3] == "SELL"]
            lg = ad.legs[0] if ad.legs else {}
            ok["fill"] = (lg.get("status") == "protected" and len(oco) == 2 and lg.get("target") == AB._tick(26440.25, 1, target=True)
                          and lg.get("stop") == AB._tick(26210.75, 1) and B.open_t == TB, lg.get("status"), oco)
            B.reconcile_unplaced(now[0])
            ok["fill_kept"] = (B.open_t == TB and not (B.prov.get(TB) or {}).get("not_placed"), B.prov.get(TB))
        else:
            ad.tick(); fk.process(); ad.tick()
            before = (len(ad.legs) == 1 and ad.legs[0]["status"] == "pending"
                      and not any(ln.split(";")[5] == "STOPMARKET" for ln in lines if ln.startswith("PLACE")))
            B.reconcile_unplaced(now[0])
            kept_while_working = B.open_t == TB
            now[0] += float(ad.pending_timeout) + 1
            ad.tick(); fk.process(); ad.tick()
            lines = [ln for f in fk.files for ln in f[1]]
            canc = [ln for ln in lines if ln.startswith("CANCEL")]
            B.reconcile_unplaced(now[0])
            pv = B.prov.get(TB) or {}
            ok["nofill"] = (before and kept_while_working and len(canc) == 1 and not ad.legs and B.open_t is None
                            and pv.get("not_placed") and "not filled" in pv["not_placed"].get("error", "")
                            and not any(v[0] for v in fk.pos.values())
                            and B.entries_today(AB.trading_day(TB)) == 0, before, kept_while_working, canc, pv, ad.legs)
        ad.release_lock()
    check("5. real adapter: the entry OIF line is a well-formed LIMIT BUY at 26291.50, DAY (grammar-checked)",
          ok["fill_line"][0], ok["fill_line"][1:])
    check("5. ... filled: the stop (STOPMARKET) + target (LIMIT) OCO go in only after the fill, at the unchanged stop / target",
          ok["fill"][0], ok["fill"][1:])
    check("5. ... filled: account B keeps it open (no false 'not placed')", ok["fill_kept"][0], ok["fill_kept"][1:])
    check("5. ... not filled (the price ran away): no stop / target sent, kept while working, CANCEL after "
          "nt_pending_timeout_s, then account B drops it (nothing open, flat, no P&L, not one of the 2 a day)", ok["nofill"][0], ok["nofill"][1:])


# ------------------------------------------------------------------------------------------------ 6. the switch
def part6(tmp):
    cfg = os.path.join(tmp, "second_model.json")
    with open(cfg, "w", encoding="utf-8") as fh:
        json.dump({}, fh)
    check("6. no file: OFF", AB.read_late_entry(cfg) is None)
    r = AB.set_late_entry(True, "nope", path=cfg)
    check("6. ON without the live phrase: refused, nothing written", not r["ok"] and AB.read_late_entry(cfg) is None, r)
    from engine.go import LIVE_PHRASE
    r = AB.set_late_entry(True, LIVE_PHRASE, path=cfg, today="2026-12-15")
    check("6. ON with the phrase: {on, max_age_s 120}", r["ok"] and AB.read_late_entry(cfg) == {"on": True, "max_age_s": 120}, r)
    AB.write_local({"account": "Sim101", "plan": "builder25k"}, path=cfg, why="test")
    check("6. a block rewrite (write_local) keeps the switch", AB.read_late_entry(cfg) == {"on": True, "max_age_s": 120})
    r = AB.set_late_entry(False, path=cfg)
    check("6. OFF: the key is gone", r["ok"] and AB.read_late_entry(cfg) is None and "late_entry" not in json.load(
        open(AB.local_path(cfg), encoding="utf-8")), r)
    check("6. unusable values = OFF ({'on': 1}, max_age_s 30); a max_age_s above 120 is clamped to 120",
          AB.late_norm({"on": 1}) is None and AB.late_norm({"on": True, "max_age_s": 30}) is None
          and AB.late_norm({"on": True, "max_age_s": 600}) == {"on": True, "max_age_s": 120})

    class Sub(AB.AccountB):
        pass
    bot = M.FakeBot(TB)
    S = Sub(bot, M.spec(), state_path=os.path.join(tmp, "sub.json"))
    S.spec["late_entry"] = {"on": True}
    check("6. a subclass lane (Rapid / lit25 / combo ATLAS) never uses the switch", S.late_cfg() is None)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        replay(tmp)
        part2()
        part3(tmp)
        part4(tmp)
        part5(tmp)
        part6(tmp)
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
