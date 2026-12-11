"""w1211 of-live REHEARSAL: POSEIDON through the REAL LiveBot (engine/live.py, model LIT) on replayed 2026 days: the 50K primary
(Sim101, LIT) + the extra account Sim252 (the 25K #2, its LIT lane) with the harness block "poseidon" ON for it, a fake NinjaTrader
(tests/test_second_route.Harness, tests/test_combo_25k's day bot without the ATLAS combo), polled on the PC bot's schedule.
The order-flow signal is planted at the 10:25 bar close each day (the first-hour price direction; stop 1 tick beyond the first hour,
as HC): the rehearsal is about the bot's plumbing, not the rule (the rule's parity is tests/test_of_hc.py).
  a. the lane starts inside the bot (harness block), never on a real bot without the owner's switch
  b. each day: POSEIDON routes on Sim252 or refuses with a plain reason (quiet day / size / one position / hedge); no poll error
  c. ONE position on the 25K: LIT's lane and POSEIDON never both hold it at the same poll (LIT entering closes POSEIDON first)
  d. no hedge: the 50K's LIT and POSEIDON never hold opposite sides at the same poll
  e. every POSEIDON trade is closed by the end of the day (bracket / 15:55 / LIT priority) and booked in the 25K's shared book
    python -X utf8 -m tests.test_poseidon_live [--days N]
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "money")):
    if p not in sys.path:
        sys.path.insert(0, p)

import pandas as pd  # noqa: E402

from engine import account_b as AB  # noqa: E402
from engine import live  # noqa: E402
from engine import multi_account as MA  # noqa: E402
from engine import ninjatrader as nt  # noqa: E402
from tests import test_combo_50k as T5  # noqa: E402
from tests import test_second_route as TR  # noqa: E402
from tests.test_second_route import Harness, at, hm  # noqa: E402

check = TR.check
RESULTS = TR.RESULTS
NAME25 = "Sim252"
DAYS = ["2026-09-02", "2026-09-03", "2026-09-04", "2026-09-08", "2026-09-09", "2026-09-10", "2026-10-02", "2026-10-05"]


def plant_signal(d_dir, day, B5):
    """The first-hour direction at the 10:25 bar close, HC-shaped (stop 1 tick beyond 09:30-10:25)."""
    g = B5[(B5.time >= at(day, 9, 30)) & (B5.time <= at(day, 10, 25))]
    if len(g) < 12:
        return None
    px = float(g.close.iloc[-1]) - float(g.open.iloc[0])
    if px == 0:
        return None
    d = 1 if px > 0 else -1
    stop = float(g.low.min()) - 0.25 if d > 0 else float(g.high.max()) + 0.25
    sig = {"day": day, "rule": "HC", "d": d, "stop": stop, "t_sig": at(day, 10, 25), "entry_t": at(day, 10, 30),
           "decided_t": at(day, 10, 30) + 1, "model_px": float(g.close.iloc[-1]), "risk_pts": abs(float(g.close.iloc[-1]) - stop)}
    os.makedirs(os.path.join(d_dir, "data"), exist_ok=True)
    with open(os.path.join(d_dir, "data", "poseidon_signal.json"), "w") as fh:
        json.dump(sig, fh)
    return sig


def day_bot(H, day, eval_start):
    d = os.path.join(H.tmp, "poseidon")
    nd = os.path.join(d, day)
    folder = os.path.join(nd, "NinjaTrader 8")
    fake = nt._FakeNT(folder, price=25000.0)
    clock = H.clock

    def nt_sleep(s_, fake=fake):
        fake.process()
        clock.base += s_

    def fac(_x, cfg):
        if cfg.get("adapter") != "ninjatrader":
            return live.ADAPTERS[cfg["adapter"]](cfg)
        ad = nt.NinjaTraderAdapter({**cfg, "nt_folder": folder}, clock=clock)
        ad._sleep = nt_sleep
        ad._alert_fn = lambda *a_, **kw: None
        return ad
    MA.ADAPTER_FACTORY = fac
    AB.ADAPTER_FACTORY = fac
    acc = {"id": "z25b", "name": "Zlarior 25K #2", "adapter": "ninjatrader", "nt_account": NAME25, "preset": "mffu_builder_25k",
           "mode": "two_week", "eval_start": eval_start, "armed": False}
    start_t = at(day, 1, 45)
    H.rp.now = int(start_t)
    H.clock.base, H.clock.running = float(start_t), False
    b = live.LiveBot()
    b.clock = H.clock
    b.read_hist, b.fetch_recent = H.rp.read_hist, H.rp.fetch_recent
    b.state_path = os.path.join(d, "live_state.json")
    b._remember = lambda *a_, **kw: None
    cfg = {"sym": "NQ", "tf": "5m", "adapter": "ninjatrader", "armed": True, "nt_folder": folder, "nt_account": "Sim101",
           "model": "lit", "model_params": H.ref.lit_p, "params": {"max_micros": 40, "flat_mod": 955},
           "nt_state_path": os.path.join(nd, "nt_state.json"), "nt_audit_log": os.path.join(nd, "oif.log"),
           "eval_start": eval_start, "accounts": [acc], "accounts_parallel": False, "account_b": None, "account_c": None,
           "fleet": None, "poseidon": {"on": True, "account": "Zlarior 25K #2", "risk_usd": 400.0}}
    r = b.start(cfg, spawn=False)
    assert r.get("ok"), r
    ad = b.adapter
    ad.clock = clock
    ad._alert_fn = lambda *a_, **kw: None
    ad._sleep = nt_sleep
    return b, fake, d


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    n_days = int(argv[argv.index("--days") + 1]) if "--days" in argv else len(DAYS)
    t0 = time.time()
    ref = TR.Ref()
    H = Harness(ref, lm_extra={"lit_sizing": T5.lit_sizing()})
    B5 = pd.read_csv(os.path.join(ROOT, "data", "NQ_5m.csv"))
    errors, both, hedge, routed, refused, not_closed, booked, started = [], [], [], [], [], [], [], []
    try:
        for day in DAYS[:n_days]:
            b, fake, d_dir = day_bot(H, day, "2026-09-02" if day < "2026-10-01" else "2026-10-02")
            for f in ("poseidon_state_z25b.json",):
                try:
                    os.remove(os.path.join(d_dir, f))
                except OSError:
                    pass
            sig = plant_signal(d_dir, day, B5)
            errs = []

            def on_poll(bot, w):
                acc = next((a for a in bot.accts.accounts if a.id == "z25b"), None)
                px_ = (getattr(bot, "poseidon", None) or {}).get("z25b")
                if px_ is not None and "z25b" not in [s_[1] for s_ in started if s_[0] == day]:
                    started.append((day, "z25b"))
                if acc is not None and px_ is not None and acc.open_t is not None and px_.open_t is not None:
                    both.append((day, hm(int(w))))
                pos = getattr(bot, "state", {}).get("position") or {}
                if px_ is not None and px_.open_t is not None and pos and pos.get("entry_t") and bot._open_routed is not None:
                    dd = int(next(iter(px_.prov.values()))["dir"])
                    if int(pos.get("dir") or 0) == -dd:
                        hedge.append((day, hm(int(w))))
            times = T5.poll_times(day, [])
            H.run(b, fake, times, errs, on_poll=on_poll)
            errors += [f"{day} {e}" for e in errs]
            errors += [f"{day} {x['text']}" for x in b.log if x.get("kind") == "error" and "POSEIDON" in x["text"]]
            px_ = (getattr(b, "poseidon", None) or {}).get("z25b")
            if px_ is not None:
                for t in px_.trades:
                    if t.get("filled"):
                        routed.append((day, t.get("rule"), t.get("d"), t.get("qty"), t.get("status"), t.get("why"), t.get("pnl")))
                        if t.get("status") != "closed":
                            not_closed.append((day, t))
                    elif t.get("status") == "refused":
                        refused.append((day, t.get("why")))
                acc = next(a for a in b.accts.accounts if a.id == "z25b")
                cl = [c for c in acc.all_closes() if len(c) > 3 and c[3] == "poseidon"]
                booked.append(len(cl) == sum(1 for t in px_.trades if t.get("filled") and t.get("status") == "closed"))
            print(f"   {day}: signal {'none' if not sig else ('LONG' if sig['d'] == 1 else 'SHORT')}, POSEIDON "
                  f"{[(t.get('status'), t.get('qty'), t.get('why')) for t in (px_.trades if px_ else [])]}, {time.time() - t0:.0f} s",
                  flush=True)
            b.stop()
    finally:
        MA.ADAPTER_FACTORY = None
        AB.ADAPTER_FACTORY = None
        H.close()
    check(f"a. the POSEIDON lane started inside the real LiveBot on the 25K #2 ({len(started)} of {n_days} days)",
          len(started) == n_days, started)
    check(f"b. POSEIDON routed {len(routed)} trade(s) on Sim252 and refused {len(refused)} with a plain reason; no poll error",
          not errors and len(routed) + len(refused) >= 1 and all(w for _, w in refused), (errors[:5], refused[:5]))
    check("c. ONE position on the 25K: LIT's lane and POSEIDON never held it at the same poll", not both, both[:5])
    check("d. no hedge: the 50K's LIT and POSEIDON never held opposite sides at the same poll", not hedge, hedge[:5])
    check("e. every POSEIDON trade closed by the end of its day and booked in the 25K's shared book (all_closes)",
          not not_closed and all(booked), (not_closed[:2], booked))
    print("   routed:", routed)
    print("   refused:", refused)
    n_ok = sum(1 for _, ok in RESULTS if ok)
    print(f"\n{n_ok}/{len(RESULTS)} checks passed ({time.time() - t0:.0f} s)")
    return 0 if n_ok == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
