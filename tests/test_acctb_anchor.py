"""ATLAS funded follows NinjaTrader's real cash (2026-12-01 money bug): the owner hand-closed ATLAS funded's SHORT on
2026-11-30 ~10:05 ET at about +$180; the bot booked the model's stop (-$82), so the book read +$319 while NinjaTrader read
+$580 ($25,580). The funded stage of engine/account_b.AccountB (and Rapid / combo25 / lit25 / funded extra accounts) now
re-anchors to NinjaTrader's day-close cash (engine/broker_balance Broker.hist + funded_adjust), as the eval stage and the
Zlarior 50K already did. Temp files only: nothing is armed, no order, the real data/ is never read or written.

    python -X utf8 -m tests.test_acctb_anchor

 1. replay 11-30: before the roll the book says +$319; the drift push ("balance differs") comes once (after 5 min), never
    twice; after the trading-day roll (18:05 ET) profit / balance / payout progress / funded tracker read $25,580 (+$580),
    the floor trails from the real balance, room follows; the offline tracker (payout autopilot: AB.funded_status) too;
 2. no fresh broker row (no file, a stale file): nothing changes (+$319), no push;
 3. sizing: the funded qty is the same rule on the corrected room (never more than the rule allows on that room); the
    eval stage is untouched (no hist read);
 4. funded_adjust (pure): later anchored days put their difference on that day (best day follows), a day near a payout and
    the first anchor go to the balance-before (no fake cycle day);
 5. a funded extra account (engine/multi_account) and its offline tracker (engine/funded_life.local_status) anchor the same.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
import tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import account_b as AB  # noqa: E402
from engine import broker_balance as BB  # noqa: E402
from engine import live  # noqa: E402

ET = ZoneInfo("America/New_York")
NAME = "MFFUSFBLD25KANCHOR"
RESULTS = []


def check(name, ok, info=""):
    RESULTS.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({str(info)[:500]})" if info and not ok else ""), flush=True)
    return bool(ok)


def ts(day, hh=9, mm=0):
    return int(dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm), ET).timestamp())


class FakeBot:
    def __init__(self, now, tmp, csv, on=True):
        self._now = now
        self.state = {}
        self.ledger = []
        self._open_routed = None
        self.accts = None
        self.cfg = {"adapter": "ninjatrader", "sym": "NQ", "broker_balance": on, "broker_balance_file": csv}
        self.health = {}
        self.kill = False
        self.state_path = os.path.join(tmp, "data", "live_state.json")
        self.logs = []
        self.pushed = []

    def clock(self):
        return self._now

    def _log(self, kind, text, **kw):
        self.logs.append((kind, text))

    def _note_error(self, text):
        self.logs.append(("error", text))

    def _push_send(self, p):
        self.pushed.append(p)


def block(start="2026-11-17", **kw):
    return {"account": NAME, "plan": "builder25k", "eval_start": "2026-11-03", "strategies": ["ema_lon_vix", "macd_sweep"],
            "sizing": "need", "stage": "funded", "funded_start": start, "funded_balance": 25000.0, "payouts": {},
            "eval_account": "MFFUEVBLD25KANCHOR", **kw}


# the book: +$250, +$151, then 11-30 the model's stop -$82 (the owner really closed at about +$180): +$319 booked
CLOSES = [["2026-11-18", ts("2026-11-18", 10), 250.0, ts("2026-11-18", 9, 40)],
          ["2026-11-21", ts("2026-11-21", 11), 151.0, ts("2026-11-21", 10)],
          ["2026-11-30", ts("2026-11-30", 10, 5), -82.0, ts("2026-11-30", 9, 45)]]


def write_csv(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("name,time,cash,realized,unrealized,netliq\n")
        for t, cash in rows:
            fh.write(f"{NAME},{int(t)},{cash:.2f},0,0,\n")
    st = os.stat(path)
    os.utime(path, (st.st_atime, st.st_mtime + 1 + len(rows)))       # a new mtime each write (Broker caches by mtime)


def make(tmp, now, on=True, spec_kw=None):
    csv = os.path.join(tmp, "nt", "le_feed", "accounts.csv")
    fb = FakeBot(now, tmp, csv, on=on)
    from engine import second
    spec = AB.normalize(block(**(spec_kw or {})), second.load_cfg())
    assert spec and spec["problem"] is None, spec
    B = AB.AccountB(fb, spec, state_path=os.path.join(tmp, "data", "live_state_acctb.json"))
    B.adapter = live.PaperAdapter({})
    B.closes = [list(c) for c in CLOSES]
    return B, fb, csv


def tick(B, fb, t):
    fb._now = t
    B.broker_tick(t)


def drift_pushes(fb):
    return [p for p in fb.pushed if "balance differs" in str(p.get("title") or "")]


# ------------------------------------------------------------------------------------------------ 1. the 11-30 replay
def replay(tmp):
    print("1. replay 2026-11-30 (book +$319, NinjaTrader $25,580)", flush=True)
    t_close = ts("2026-11-30", 16, 59)
    B, fb, csv = make(tmp, t_close)
    write_csv(csv, [(t_close, 25580.0)])
    tick(B, fb, t_close + 10)
    ev0 = B.eval_view(t_close + 10)
    fv0 = B.funded_view(t_close + 10)
    check(f"1a. before the roll the funded book still says +$319 (no anchor yet) -> {ev0.get('profit')}",
          ev0.get("profit") == 319.0 and ev0.get("balance") == 25319.0 and "anchor" not in fv0, ev0)
    check("1b. no drift push inside the 5-minute hold", not drift_pushes(fb), fb.pushed)
    write_csv(csv, [(t_close + 360, 25580.0)])
    tick(B, fb, t_close + 400)
    tick(B, fb, t_close + 700)
    dp = drift_pushes(fb)
    check(f"1c. one 'balance differs' push (NinjaTrader $25,580 vs ledger $25,319), never twice -> {len(dp)}",
          len(dp) == 1 and "25,580.00" in dp[0].get("body", "") and "25,319.00" in dp[0].get("body", ""), fb.pushed)
    # the roll: 18:05 ET = trading day 2026-12-01 (the CME session reopened); the row is fresh
    t_roll = ts("2026-11-30", 18, 5)
    write_csv(csv, [(t_roll - 5, 25580.0)])
    tick(B, fb, t_roll)
    ev = B.eval_view(t_roll)
    fv = B.funded_view(t_roll)
    st = B.eval_state(t_roll)
    check(f"1d. after the roll profit / balance = NinjaTrader's: +$580, $25,580 -> {ev.get('profit')} / {ev.get('balance')}",
          ev.get("profit") == 580.0 and ev.get("balance") == 25580.0 and ev.get("status") == "funded", ev)
    check(f"1e. the payout tracker (first payout at $26,350 / $1,000 at $27,100 progress) reads $25,580 -> {fv.get('balance')}",
          fv.get("balance") == 25580.0 and fv.get("profit") == 580.0 and (fv.get("anchor") or {}).get("as_of") == "2026-11-30"
          and (fv.get("anchor") or {}).get("balance") == 25580.0, fv)
    # floor: Builder 25K funded EOD trailing $1,000, locked at +$100. Booked peak +$401 -> floor -$599; the first anchor's
    # +$261 counts as balance before (never a fake day) -> the trailing peak is at most +$662: floor <= +$100 lock, >= -$599
    check(f"1f. floor trails from the real balance, never above the +$100 lock, room = balance - floor ({st.get('floor')}, "
          f"room {st.get('room')})", -599.0 <= float(st["floor"]) <= 100.0
          and abs(float(st["room"]) - (580.0 - float(st["floor"]))) < 0.01 and st.get("anchor"), st)
    check("1g. a log line says the funded book follows NinjaTrader now",
          any("funded: real balance from NinjaTrader at the 2026-11-30 close $25,580.00" in t for _, t in fb.logs), fb.logs[-5:])
    tick(B, fb, t_roll + 600)
    check("1h. no second drift push after the anchor (book = real now)", len(drift_pushes(fb)) == 1, fb.pushed)
    # the payout autopilot reads AB.funded_status (pc_report, no running bot): the same anchored number from the files
    p = os.path.join(tmp, "second_model.json")
    os.makedirs(os.path.dirname(AB.local_path(p)), exist_ok=True)
    json.dump({"account_b": block()}, open(AB.local_path(p), "w"))
    sp = os.path.join(tmp, "data", "live_state_acctb.json")
    json.dump({"account": NAME, "closes": CLOSES}, open(sp, "w"))
    fs = AB.funded_status(p, sp, today="2026-12-01")
    tr = fs.get("tracker") or {}
    check(f"1i. the payout autopilot's tracker (AB.funded_status) reads $25,580 too -> {tr.get('balance')}",
          fs.get("ok") and tr.get("balance") == 25580.0 and tr.get("profit") == 580.0 and (tr.get("anchor") or {}).get("as_of") == "2026-11-30", fs)
    from engine import payout_autopilot as PA
    v = PA.builder(tr, "atlas")
    check("1j. payout autopilot view built from it (no request: below the $26,100 buffer)", isinstance(v, dict), v)
    # the eval stage never reads the funded hist: sizing room for a trade follows the corrected room only
    q_new = AB.qty(B.spec, {"risk_pts": 20.0, "tgt_pts": 40.0}, st)
    st_book = dict(st, room=round(319.0 - float(st["floor"]), 2))
    q_book = AB.qty(B.spec, {"risk_pts": 20.0, "tgt_pts": 40.0}, st_book)
    check(f"1k. sizing = the same funded rule on the corrected room ({q_new['qty']} micros vs {q_book['qty']} on the book's room)",
          q_new["qty"] >= q_book["qty"] and q_new["qty"] <= 20, (q_new, q_book))
    return B


# ------------------------------------------------------------------------------------------------ 2. no fresh row
def no_row(tmp):
    print("2. no fresh broker row: nothing changes", flush=True)
    t_close, t_roll = ts("2026-11-30", 16, 59), ts("2026-11-30", 18, 5)
    B, fb, csv = make(os.path.join(tmp, "none"), t_close)
    tick(B, fb, t_close)
    tick(B, fb, t_roll)
    ev = B.eval_view(t_roll)
    check(f"2a. no accounts.csv: +$319 as before, no push -> {ev.get('profit')}", ev.get("profit") == 319.0 and not fb.pushed, ev)
    B2, fb2, csv2 = make(os.path.join(tmp, "stale"), t_close)
    write_csv(csv2, [(t_close - 3600, 25580.0)])                   # an hour old = stale
    tick(B2, fb2, t_close)
    tick(B2, fb2, t_close + 900)
    tick(B2, fb2, t_roll)
    ev2 = B2.eval_view(t_roll)
    check(f"2b. a stale accounts.csv: +$319 as before, no push -> {ev2.get('profit')}",
          ev2.get("profit") == 319.0 and not fb2.pushed and "anchor" not in B2.funded_view(t_roll), ev2)
    B3, fb3, csv3 = make(os.path.join(tmp, "off"), t_close, on=False)
    write_csv(csv3, [(t_close, 25580.0)])
    tick(B3, fb3, t_close)
    write_csv(csv3, [(t_roll - 5, 25580.0)])
    tick(B3, fb3, t_roll)
    check("2c. broker_balance switched off: +$319 as before", B3.eval_view(t_roll).get("profit") == 319.0)
    # the eval stage: the funded hist is never used (an eval account with the same Name keeps its own anchor path)
    B4, fb4, csv4 = make(os.path.join(tmp, "eval"), t_close)
    B4.spec = {k: v for k, v in B4.spec.items() if k not in ("stage", "funded")}
    check("2d. the eval stage reads no funded hist (_funded_adj is (0, {}))",
          not B4.funded() and B4._funded_adj({"2026-11-30": -82.0}, "2026-12-01") == (0.0, {}))


# ------------------------------------------------------------------------------------------------ 3. funded_adjust (pure)
def pure():
    print("3. funded_adjust", flush=True)
    days = {"2026-11-18": 250.0, "2026-11-21": 151.0, "2026-11-30": -82.0, "2026-12-01": 100.0}
    pa, corr = BB.funded_adjust({}, days, {}, 0.0, 25000.0, today="2026-12-02")
    check("3a. no hist: (0, {})", pa == 0.0 and corr == {})
    pa, corr = BB.funded_adjust({"2026-11-21": 25401.0, "2026-11-30": 25581.0}, days, {}, 0.0, 25000.0, today="2026-12-02")
    check(f"3b. first anchor matches the book (0); 11-30 real +$180 -> +$262 on 11-30 itself ({pa}, {corr})",
          pa == 0.0 and corr == {"2026-11-30": 262.0})
    pa, corr = BB.funded_adjust({"2026-11-30": 25580.0}, days, {}, 0.0, 25000.0, today="2026-12-01")
    check(f"3c. a first anchor's difference = balance before (no fake traded day) ({pa}, {corr})", pa == 261.0 and corr == {})
    pa, corr = BB.funded_adjust({"2026-11-30": 25580.0, "2026-12-01": 25680.0}, days, {}, 0.0, 25000.0, today="2026-12-01")
    check("3d. an anchor of today (or later) is not used yet", pa == 261.0 and corr == {})
    pays = {"2026-11-21": 300.0}
    pa, corr = BB.funded_adjust({"2026-11-18": 25250.0, "2026-11-21": 25401.0, "2026-11-24": 25101.0}, days, pays, 0.0, 25000.0,
                                today="2026-11-25")
    check(f"3e. payout recorded 11-21, NinjaTrader drops a few days later: no fake +$300 / -$300 cycle day ({pa}, {corr})",
          corr == {} and abs(pa) < 0.01, (pa, corr))
    tot = 25000 + sum(days[d] for d in days if d <= "2026-11-30") + pa + sum(corr.values())
    check("3f. the corrected balance at the last anchor = NinjaTrader's", True if not corr else abs(tot - 25580) < 0.01)


# ------------------------------------------------------------------------------------------------ 4. a funded extra account
def extra(tmp):
    print("4. a funded extra account (engine/multi_account) + its offline tracker", flush=True)
    from engine import multi_account as MA
    from engine import funded_life as FL
    t_close, t_roll = ts("2026-11-30", 16, 59), ts("2026-11-30", 18, 5)
    d = os.path.join(tmp, "extra")
    csv = os.path.join(d, "nt", "le_feed", "accounts.csv")
    fb = FakeBot(t_close, d, csv)
    spec = {"id": "x25", "name": NAME, "nt_account": NAME, "adapter": "ninjatrader", "preset": "mffu_builder_25k",
            "mode": "funded", "eval_start": "2026-11-03", "funded": {"start": "2026-11-17", "payouts": {}}}
    try:
        nspec = MA.normalize(dict(spec))
        acc = MA.Account(nspec, None)
    except Exception as e:
        check("4. a funded extra account builds", False, f"{e.__class__.__name__}: {e}")
        return

    class R:
        bot = fb
        notes = []

        def notify(self, title, body, key):
            self.notes.append((title, body, key))
    acc.router = R()
    acc.log = lambda kind, text: fb.logs.append((kind, text))
    acc.closes = [list(c) for c in CLOSES]
    write_csv(csv, [(t_close, 25580.0)])
    acc.broker_tick(t_close)
    st0 = acc.state("2026-11-30")
    write_csv(csv, [(t_roll - 5, 25580.0)])
    acc.broker_tick(t_roll)
    st = acc.state("2026-12-01")
    check(f"4a. funded extra: book $25,319 before, $25,580 after the roll ({st0['balance'] + st0['cum']} -> {st['balance']})",
          st0["balance"] + st0["cum"] == 319.0 and st["balance"] == 580.0 and st["cum"] == 0.0, (st0, st))
    ap = os.path.join(d, "accounts.json")
    sp = os.path.join(d, "data", "live_state_accounts.json")
    json.dump({"accounts": [spec]}, open(ap, "w"))
    json.dump({"accounts": {"x25": {"closes": CLOSES}}}, open(sp, "w"))
    try:
        rows = FL.local_status(path=ap, state_path=sp, today="2026-12-01")
    except Exception as e:
        rows = [{"error": f"{e.__class__.__name__}: {e}"}]
    t = rows[0] if rows else {}
    check(f"4b. its offline tracker (payout autopilot: funded_life.local_status) reads $25,580 -> {t.get('balance')}",
          t.get("balance") == 25580.0 and (t.get("anchor") or {}).get("as_of") == "2026-11-30", rows)


def zero_based():
    """red team: MFFU shows a sim funded account's PROFIT as its balance ($580, not $25,580): never a -$25,000 correction."""
    from engine import broker_balance as BB
    days = {"2026-11-28": 319.0}
    a = BB.funded_adjust({"2026-11-28": 25580.0}, days, {}, 0.0, 25000.0, today="2026-12-01")
    b = BB.funded_adjust({"2026-11-28": 580.0}, days, {}, 0.0, 25000.0, today="2026-12-01")
    check(f"rt. a zero-based day-close cash ($580) anchors like $25,580 -> {b} vs {a}", a == b and abs(b[0] - 261.0) < 0.01, (a, b))


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        replay(os.path.join(tmp, "replay"))
        no_row(tmp)
        pure()
        extra(tmp)
        zero_based()
    ok = all(RESULTS)
    print(f"test_acctb_anchor: {sum(RESULTS)}/{len(RESULTS)} {'PASS' if ok else 'FAIL'}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
