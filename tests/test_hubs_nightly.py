"""Market Brain nightly (e5-nightly 2026-12-02, tools/hubs/nightly.py). Offline, fixtures, fake children (no data, no network):
  a. every hub rebuilt in index order; a hub that leaves a broken file gets its OLD file back byte for byte; the index lists the 7 ids
  b. grade -> scores.json: one row a day, re-grading a day replaces it, totals summed; each row carries score_detail.py's per-hub
     detail (hits, tries, Brier vs baseline), no temp file left
  e. order-flow restore (tools/of_backfill.py --restore-only) runs before the hubs so the orderflow hub is never stuck on an old
     file in a fresh container (data/pc_days is gitignored); skipped when orderflow is not built; a failed restore stops nothing
  c. a failing pull / grade never stops the other steps; the leak ledger runs only when its script exists
  d. static: nightly.py never touches trading (no control/, command.json, live_model, engine.live / ninjatrader / server import)

  python -X utf8 -m tests.test_hubs_nightly        # < 1 s
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from tools.hubs import nightly as N  # noqa: E402

RES = []
NOW = 1796259600          # Wed 2026-12-02 20:00 ET


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {str(detail)[:400]}"))


def grade(day, right, calls):
    return {"id": "today_grade", "day": day, "right": right, "calls": calls, "text": f"the brain called {right} of {calls} right",
            "hubs": [{"id": "dayplan", "right": right, "calls": calls}]}


DETAIL = {"liquidity": {"hits": 1, "tries": 1, "brier": 0.12, "base": 0.13}}


def fake_child(hubs_dir, log, pull_ok=True, grade_fix=None, restore_ok=True, detail_ok=True):
    def child(args, timeout):
        name = os.path.basename(args[0])
        log.append(name)
        if name == "data_pull.py":
            return {"ok": pull_ok, "rc": 0 if pull_ok else 1, "s": 0, "tail": "pulled" if pull_ok else "ntfy down"}
        if name == "grade_all.py":
            if grade_fix is None:
                return {"ok": False, "rc": 1, "s": 0, "tail": "no data"}
            out = args[args.index("--out") + 1]
            json.dump(grade_fix, open(out, "w", encoding="utf-8"))
            return {"ok": True, "rc": 0, "s": 0, "tail": "graded"}
        if name == "leak_ledger.py":
            return {"ok": True, "rc": 0, "s": 0, "tail": "leaks.json"}
        if name == "f7_paper.py":
            return {"ok": True, "rc": 0, "s": 0, "tail": "F7 paper: +1 night(s)"}
        if name == "of_backfill.py":
            ok = restore_ok and args[1:] == ["--restore-only"]           # never an ask to the PC, never a push
            return {"ok": ok, "rc": 0 if ok else 1, "s": 0, "tail": "57 order-flow days here" if ok else "branch of-store missing"}
        if name == "score_detail.py":
            if not detail_ok:
                return {"ok": False, "rc": 1, "s": 0, "tail": "grader crashed"}
            out = args[args.index("--out") + 1]
            json.dump(DETAIL, open(out, "w", encoding="utf-8"))
            return {"ok": True, "rc": 0, "s": 0, "tail": "detail"}
        if name in ("gamma_build.py", "twin_days_build.py", "crawler_build.py", "spider_calls.py", "bell_build.py", "earnings_build.py",
                    "rates_build.py", "terrain_vol_build.py", "events_build.py", "research_build.py", "liq_walls_build.py", "portfolio.py"):
            out = args[args.index("--out") + 1]
            json.dump({"id": os.path.basename(out)[:-5], "v": 1}, open(out, "w", encoding="utf-8"))
            return {"ok": True, "rc": 0, "s": 0, "tail": "built"}
        return {"ok": False, "rc": 2, "s": 0, "tail": "unexpected"}
    return child


def runner(hubs_dir, log, broken=("news",)):
    def run(hid):
        log.append(hid)
        p = os.path.join(hubs_dir, f"{hid}.json")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("{not json" if hid in broken else json.dumps({"id": hid, "asof": "2026-12-02T17:00", "v": 2}))
        return {"ok": hid not in broken, "rc": 0, "s": 0.1, "tail": "built"}
    return run


def check_score_detail(tmp):
    """tools/hubs/score_detail.py on fake graders (no data): each hub's hits / tries / error vs baseline; a crashing grader = error"""
    import types
    from tools.hubs import score_detail as SD
    fake = {
        "grade_dayplan": {"pieces": {"a": {"hit": True, "brier": 0.1, "brier_base": 0.2}, "b": {"hit": False, "brier": 0.3, "brier_base": 0.2},
                                     "c": {"text": "no yes/no"}}},
        "grade_liquidity": {"draw": {"reached": True, "p": 0.7}, "brier": 0.12, "brier_dist_only": 0.13},
        "grade_intermarket": {"range_in_band": True, "range_err": 120.0, "avg20_err": 300.0},
        "grade_news": {"hits": 3, "tries": 4},
        "grade_edge": {"range_ratio": 1.2, "range_inside": True, "dir_hit": None},
        "grade_twins": {"right": 2, "graded": 3, "naive_right": 1.5},
    }
    saved = {k: sys.modules.get(k) for k in list(fake) + ["grade_orderflow"]}
    try:
        for k, g in fake.items():
            sys.modules[k] = types.SimpleNamespace(grade=lambda day, g=g: g)
        sys.modules["grade_orderflow"] = types.SimpleNamespace(grade=lambda day: 1 / 0)
        d = SD.detail("2026-12-09")
        check("b. score_detail: dayplan 1 of 2 yes/no pieces, Brier 0.2 vs base 0.2; liquidity draw hit, Brier 0.12 vs 0.13",
              d["dayplan"]["hits"] == 1 and d["dayplan"]["tries"] == 2 and d["dayplan"]["brier"] == 0.2 and d["dayplan"]["base"] == 0.2
              and d["liquidity"] == {"hits": 1, "tries": 1, "brier": 0.12, "base": 0.13, "metric": "brier"}, d)
        check("b. score_detail: news 3/4 vs 3.2 expected, intermarket error 120 vs 300, edge |1.2-1| = 0.2 (no bias call), twins 2/3 vs 1.5",
              d["news"]["base_hits"] == 3.2 and d["intermarket"]["err"] == 120.0 and d["intermarket"]["base"] == 300.0
              and d["edge"]["err"] == 0.2 and d["edge"]["tries"] == 1 and d["twins"]["base_hits"] == 1.5, d)
        check("b. score_detail: a crashing grader gives {error}, never raises", set(d["orderflow"]) == {"error"} and "ZeroDivision" in d["orderflow"]["error"], d["orderflow"])
        p = os.path.join(tmp, "det.json")
        SD.main(["--day", "2026-12-09", "--out", p])
        check("b. score_detail --out writes the JSON nightly.py reads", json.load(open(p, encoding="utf-8"))["news"]["hits"] == 3)
    finally:
        for k, v in saved.items():
            if v is None:
                sys.modules.pop(k, None)
            else:
                sys.modules[k] = v


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="hubsnightly_")
    try:
        hd = os.path.join(tmp, "hubs")
        os.makedirs(hd)
        for h in N.IDS:
            json.dump({"id": h, "asof": "2026-11-30", "v": 1}, open(os.path.join(hd, f"{h}.json"), "w", encoding="utf-8"))
        old_news = open(os.path.join(hd, "news.json"), "rb").read()
        log, out = [], []
        ls = os.path.join(tmp, "leak_ledger.py")
        open(ls, "w").write("# fixture\n")
        st = N.nightly(pull=True, hubs_dir=hd, runner=runner(hd, log), child=fake_child(hd, log, grade_fix=grade("2026-12-02", 7, 10)),
                       now=NOW, leaks_script=ls, say=out.append)
        check("a. steps in order: pull, order-flow restore, the 7 hubs (index order), grade, score detail, leak ledger",
              log == ["data_pull.py", "of_backfill.py", *N.IDS, "grade_all.py", "score_detail.py", "leak_ledger.py", "f7_paper.py", "gamma_build.py",
                     "twin_days_build.py", "crawler_build.py", "spider_calls.py", "bell_build.py", "earnings_build.py", "rates_build.py",
                     "terrain_vol_build.py", "terrain_vol_build.py", "events_build.py", "research_build.py", "liq_walls_build.py",
                     "portfolio.py",
                     *[s for _h, s in N.DATA_HUBS[13:]],   # wave 12-26's hubs, the wall last
                     *(["nightly.py", "portfolio.py"] if os.path.exists(os.path.join(ROOT, "tools", "stocks", "nightly.py")) else [])], log)   # 4c stock lab, then Spider Picks again
        new = [h for h, _s in N.DATA_HUBS]
        check("a. the wall reads every hub's file, so it is built last; mood after web, auctions after rates; each hub once",
              new[-1] == "wall" and len(set(new)) == len(new) and new.index("rates") < new.index("auctions") and new.index("web") < new.index("mood"), new)
        check("a. a builder with one fixed file is never given --out",
              N.out_args("wall_build.py", "x") == [] and N.out_args("rates_build.py", "x") == ["--out", "x"])
        check("g. the Data hubs' files (gamma, twin days, the crawler, earnings, rates) are rebuilt into the hubs folder",
              st["steps"]["datahubs"]["gamma"]["ok"] and json.load(open(os.path.join(hd, "gamma.json")))["id"] == "gamma"
              and st["steps"]["datahubs"]["twin_days"]["ok"] and st["steps"]["datahubs"]["crawler"]["ok"] and st["steps"]["datahubs"]["bell"]["ok"]
              and json.load(open(os.path.join(hd, "bell.json")))["id"] == "bell"
              and json.load(open(os.path.join(hd, "crawler.json")))["id"] == "crawler"
              and st["steps"]["datahubs"]["earnings"]["ok"] and json.load(open(os.path.join(hd, "earnings.json")))["id"] == "earnings"
              and st["steps"]["datahubs"]["rates"]["ok"] and json.load(open(os.path.join(hd, "rates.json")))["id"] == "rates"
              and st["steps"]["datahubs"]["terrain"]["ok"] and json.load(open(os.path.join(hd, "terrain.json")))["id"] == "terrain"
              and st["steps"]["datahubs"]["vol"]["ok"] and json.load(open(os.path.join(hd, "vol.json")))["id"] == "vol", st["steps"].get("datahubs"))
        check("e. order-flow restore ran read-only (--restore-only) and its status is in the index",
              st["steps"]["ofrestore"]["ok"] is True and "order-flow days" in st["steps"]["ofrestore"]["tail"], st["steps"].get("ofrestore"))
        check("a. a hub that wrote a broken file: its old file is back byte for byte, status says kept old",
              open(os.path.join(hd, "news.json"), "rb").read() == old_news and st["steps"]["hubs"]["news"].get("kept_old")
              and st["failed"] == ["news"], st["steps"]["hubs"]["news"])
        check("a. a good hub's new file stays", json.load(open(os.path.join(hd, "dayplan.json")))["v"] == 2)
        ix = json.load(open(os.path.join(hd, "index.json")))
        check("a. index.json: the 7 ids in market.html's order + asof + nightly status", ix["hubs"] == N.IDS and ix["asof"].startswith("2026-12-02T20:00")
              and ix["nightly"]["failed"] == ["news"], ix)
        sc = json.load(open(os.path.join(hd, "scores.json")))
        check("b. scores.json: yesterday's row (7 of 10) + per-hub detail (Brier vs baseline), no temp file left",
              sc["days"] == [{"day": "2026-12-02", "right": 7, "calls": 10, "hubs": {"dayplan": [7, 10]}, "detail": DETAIL}]
              and sc["right"] == 7 and not os.path.exists(os.path.join(hd, ".score_detail.tmp.json")), sc)
        N.add_score(grade("2026-12-01", 3, 4), os.path.join(hd, "scores.json"))
        sc = N.add_score(grade("2026-12-02", 8, 10), os.path.join(hd, "scores.json"))
        check("b. re-grading a day replaces its row; days sorted; totals summed", [r["day"] for r in sc["days"]] == ["2026-12-01", "2026-12-02"]
              and sc["right"] == 11 and sc["calls"] == 14 and "11 of 14" in sc["text"], sc)
        check("b. grade day = the last finished session (Wed 20:00 ET -> Wed; Sat -> Fri; Mon 10:00 -> Fri)",
              N.last_finished_day(NOW) == "2026-12-02" and N.last_finished_day(NOW + 3 * 86400) == "2026-12-04"
              and N.last_finished_day(NOW + 5 * 86400 - 9 * 3600) == "2026-12-04",
              (N.last_finished_day(NOW), N.last_finished_day(NOW + 3 * 86400), N.last_finished_day(NOW + 5 * 86400 - 9 * 3600)))
        bp = os.path.join(tmp, "NQ_5m.csv")
        with open(bp, "w") as fh:  # last bar Wed 2026-12-16 05:00 ET (10:00 UTC): that day's RTH not in yet
            fh.write("t,o,h,l,c,v\n1797408000,1,1,1,1,1\n1797415200,1,1,1,1,1\n")
        gd, note = N.graded_day("2026-12-16", bp)
        check("f. a day the bars do not cover through 15:55 ET is not graded from part of it: the newest covered weekday instead",
              gd == "2026-12-15" and "not graded yet" in note and N.graded_day("2026-12-15", bp) == ("2026-12-15", "")
              and N.graded_day("2026-12-16", None) == ("2026-12-16", "")
              and N.graded_day("2026-12-16", os.path.join(tmp, "none.csv")) == ("2026-12-16", ""), (gd, note))
        log2 = []
        st2 = N.nightly(pull=True, hubs_dir=hd, runner=runner(hd, log2, broken=()), child=fake_child(hd, log2, pull_ok=False),
                        now=NOW, leaks_script=os.path.join(tmp, "missing.py"), say=out.append)
        check("c. pull down + grade failing: every hub still built, index written, ok = False",
              all(h in log2 for h in N.IDS) and not st2["ok"] and st2["steps"]["grade"]["ok"] is False
              and json.load(open(os.path.join(hd, "index.json")))["nightly"]["ok"] is False, st2)
        log5 = []
        fc = fake_child(hd, log5, grade_fix=grade("2026-12-02", 7, 10))
        st5 = N.nightly(pull=False, hubs_dir=hd, runner=runner(hd, log5, broken=()), now=NOW, leaks_script="", say=out.append,
                        child=lambda a, t: {"ok": False, "rc": 1, "s": 0, "tail": "boom"} if a[0].endswith("f7_paper.py") else fc(a, t))
        check("h. F7 paper step (tools/f7_paper.py) failing stops nothing: hubs, grade and data hubs still run, not in failed",
              "gamma_build.py" in log5 and st5["steps"]["f7_paper"]["ok"] is False and st5["ok"] and st5["failed"] == [], st5["steps"].get("f7_paper"))
        check("c. no leak_ledger.py in the checkout: skipped, said so", "leak_ledger.py" not in log2
              and "not in this checkout" in st2["steps"]["leaks"]["tail"], st2["steps"]["leaks"])
        sc2 = json.load(open(os.path.join(hd, "scores.json")))
        check("c. a failed grade never adds a scores row", len(sc2["days"]) == 2, sc2["days"])
        log3 = []
        st3 = N.nightly(pull=False, day="2026-12-03", hubs_dir=hd, runner=runner(hd, log3, broken=()), now=NOW, leaks_script="", say=out.append,
                        child=fake_child(hd, log3, grade_fix=grade("2026-12-03", 2, 3), restore_ok=False, detail_ok=False))
        sc3 = json.load(open(os.path.join(hd, "scores.json")))
        row3 = [r for r in sc3["days"] if r["day"] == "2026-12-03"]
        check("e. a failed restore stops nothing: every hub built, the day graded; a failed detail = the row without it",
              log3[0] == "of_backfill.py" and all(h in log3 for h in N.IDS) and "score_detail.py" in log3 and st3["steps"]["ofrestore"]["ok"] is False
              and row3 and "detail" not in row3[0] and not os.path.exists(os.path.join(hd, ".score_detail.tmp.json")), (log3, row3))
        log4 = []
        N.nightly(pull=False, only=["dayplan"], hubs_dir=hd, runner=runner(hd, log4, broken=()), now=NOW, leaks_script="", say=out.append,
                  child=fake_child(hd, log4, grade_fix=grade("2026-12-03", 2, 3)))
        check("e. --only without orderflow: no restore", "of_backfill.py" not in log4 and log4[0] == "dayplan", log4)
        check_score_detail(tmp)
        r = N.run_child(["-c", "import sys; print('hi'); sys.exit(3)"], 30)
        check("c. run_child: rc + last line, never raises", r["rc"] == 3 and r["tail"] == "hi" and not r["ok"], r)
        src = open(os.path.join(ROOT, "tools", "hubs", "nightly.py"), encoding="utf-8").read()
        code = "\n".join(ln for ln in src.splitlines() if not ln.lstrip().startswith("#"))
        body = code.split('"""', 2)[2]
        bad = [w for w in ("control/", "command.json", "live_model", "arm(", "place_order", "ninjatrader", "import server",
                           "engine.live", "from engine") if w in body]
        check("d. static: nightly.py never names control/, command.json, live_model, the bot or NinjaTrader", not bad, bad)
        check("d. static: it only writes the hubs folder (index / scores / restored hub files)",
              set(re.findall(r'open\(([^,]+), "w', body)) <= {"tmp", "path"} and "HUBS_DIR" in body, re.findall(r'open\(([^,]+), "w', body))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
