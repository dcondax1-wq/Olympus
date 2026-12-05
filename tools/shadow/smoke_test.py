#!/usr/bin/env python3
"""Smoke test (<1 min, stdlib only, writes only into shadow/_tmp). python smoke_test.py"""
import json, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import shadow, shadow_report, shadow_learn
os.makedirs(shadow.OUT, exist_ok=True); t0 = time.time(); T = os.path.join(shadow.OUT, "_smoke_tmp"); shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok: shutil.rmtree(T, ignore_errors=True); sys.exit(1)
reg = shadow.load_registry()
check(len(reg["strategies"]) == 7, "registry loads, 7 frozen strategies, sha ok")
bad = json.load(open(os.path.join(HERE, "strategies.json"))); bad["strategies"]["drive_s3"]["rules"]["thr"] = 0.2
json.dump(bad, open(os.path.join(T, "bad.json"), "w"))
try: shadow.load_registry(os.path.join(T, "bad.json")); check(False, "tampered registry must be refused")
except SystemExit: check(True, "tampered registry is refused")
ok, res = shadow.replay(reg, verbose=False)
check(ok and all(r[2] > 0 for r in res), "replay 2026 YTD == backtest lists (%d trades, all 7 strategies exact)" % sum(r[2] for r in res))
led = os.path.join(T, "ledger.jsonl")
n1 = shadow.daily(ledger_path=led, reg=reg, from_day="2026-11-01", quiet=True)
n2 = shadow.daily(ledger_path=led, reg=reg, from_day="2026-11-01", quiet=True)
check(n1 > 20 and n2 == 0, f"catch-up appended {n1} trades, second run appended {n2} (idempotent)")
rows = shadow.read_ledger(led)
need = {"id", "strat", "entry", "stop", "exit", "R", "usd_micro", "t_in", "t_out", "feat"}
check(all(need <= set(r) for r in rows) and all({"move_atr", "gap", "vix", "dow", "ovn_ext", "econ"} <= set(r["feat"]) for r in rows), "ledger rows carry entry/stop/exit/R/$ and all 6 entry features")
check(len({r["id"] for r in rows}) == len(rows), "no duplicate ids")
res, dec = shadow_report.build(led, T, quiet=True)
card = json.load(open(os.path.join(T, "phone_card.json")))
check(os.path.exists(os.path.join(T, "SCORECARD.md")) and len(card["strategies"]) == 7, "SCORECARD.md + phone_card.json written")
# kill-rule unit tests
kr = reg["kill_rules"]; spec = reg["strategies"]["drive_s3"]
mk = lambda xs: [dict(usd_micro=v, t_out=1790000000 + i * 86400 * 3) for i, v in enumerate(xs)]
check(shadow_report.evaluate(mk([-50, 60] * 20 + [-300] * 6), spec, kr, "2027-01")["status"] in ("KILL", "WATCH"), "a losing stream is flagged")
check(shadow_report.evaluate(mk([-60, 40] * 25), spec, kr, "2027-06")["status"] == "KILL", "PF<0.8 after 40 trades -> KILL")
check(shadow_report.evaluate(mk([5]), spec, kr, "2027-01")["status"] == "TOO EARLY", "1 trade -> TOO EARLY")
shadow_report.build(os.path.join(T, "none.jsonl"), T, quiet=True)
check(json.load(open(os.path.join(T, "phone_card.json")))["trades"] == 0, "empty ledger reports cleanly")
# open-trade guard: data cut at 12:00 ET on a drive day must not log that day's drive trade (still open)
import csv, datetime as dt
dd = os.path.join(T, "cut"); os.makedirs(dd)
for f in os.listdir(shadow.data_dir()):
    p = os.path.join(shadow.data_dir(), f)
    if f != "NQ_5m.csv": os.symlink(p, os.path.join(dd, f))
cut = int(dt.datetime(2026, 11, 20, 12, 0, tzinfo=shadow.ET).timestamp())
with open(os.path.join(shadow.data_dir(), "NQ_5m.csv")) as fi, open(os.path.join(dd, "NQ_5m.csv"), "w") as fo:
    fo.write(next(fi))
    for ln in fi:
        if int(ln.split(",", 1)[0]) < cut: fo.write(ln)
        else: break
led2 = os.path.join(T, "l2.jsonl"); shadow.daily(ledger_path=led2, ddir=dd, reg=reg, from_day="2026-11-01", quiet=True)
r2 = shadow.read_ledger(led2)
check(r2 and max(r["t_out"] for r in r2) <= cut and not any(r["strat"].startswith("drive") and r["day"] == "2026-11-20" for r in r2), "trades still open at the data end are not logged")
full_n = shadow.daily(ledger_path=led2, reg=reg, from_day="2026-11-01", quiet=True)
check(full_n > 0 and len({r["id"] for r in shadow.read_ledger(led2)}) == len(shadow.read_ledger(led2)), "later catch-up appends the rest, no duplicates")
lr = shadow_learn.run(led, T, force=True, quiet=True)
check(lr is not None and all("status" in v for v in lr.values()), "learning step runs (leads only)")
shutil.rmtree(T, ignore_errors=True)
print(f"SMOKE OK in {time.time() - t0:.0f}s"); 
