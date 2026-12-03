"""Market Brain nightly (e5-nightly 2026-12-02, tools/hubs/nightly.py). Offline, fixtures, fake children (no data, no network):
  a. every hub rebuilt in index order; a hub that leaves a broken file gets its OLD file back byte for byte; the index lists the 7 ids
  b. grade -> scores.json: one row a day, re-grading a day replaces it, totals summed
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


def fake_child(hubs_dir, log, pull_ok=True, grade_fix=None):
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
        check("a. steps in order: pull, the 7 hubs (index order), grade, leak ledger",
              log == ["data_pull.py", *N.IDS, "grade_all.py", "leak_ledger.py"], log)
        check("a. a hub that wrote a broken file: its old file is back byte for byte, status says kept old",
              open(os.path.join(hd, "news.json"), "rb").read() == old_news and st["steps"]["hubs"]["news"].get("kept_old")
              and st["failed"] == ["news"], st["steps"]["hubs"]["news"])
        check("a. a good hub's new file stays", json.load(open(os.path.join(hd, "dayplan.json")))["v"] == 2)
        ix = json.load(open(os.path.join(hd, "index.json")))
        check("a. index.json: the 7 ids in market.html's order + asof + nightly status", ix["hubs"] == N.IDS and ix["asof"].startswith("2026-12-02T20:00")
              and ix["nightly"]["failed"] == ["news"], ix)
        sc = json.load(open(os.path.join(hd, "scores.json")))
        check("b. scores.json: yesterday's row (7 of 10)", sc["days"] == [{"day": "2026-12-02", "right": 7, "calls": 10, "hubs": {"dayplan": [7, 10]}}]
              and sc["right"] == 7, sc)
        N.add_score(grade("2026-12-01", 3, 4), os.path.join(hd, "scores.json"))
        sc = N.add_score(grade("2026-12-02", 8, 10), os.path.join(hd, "scores.json"))
        check("b. re-grading a day replaces its row; days sorted; totals summed", [r["day"] for r in sc["days"]] == ["2026-12-01", "2026-12-02"]
              and sc["right"] == 11 and sc["calls"] == 14 and "11 of 14" in sc["text"], sc)
        check("b. grade day = the last finished session (Wed 20:00 ET -> Wed; Sat -> Fri; Mon 10:00 -> Fri)",
              N.last_finished_day(NOW) == "2026-12-02" and N.last_finished_day(NOW + 3 * 86400) == "2026-12-04"
              and N.last_finished_day(NOW + 5 * 86400 - 9 * 3600) == "2026-12-04",
              (N.last_finished_day(NOW), N.last_finished_day(NOW + 3 * 86400), N.last_finished_day(NOW + 5 * 86400 - 9 * 3600)))
        log2 = []
        st2 = N.nightly(pull=True, hubs_dir=hd, runner=runner(hd, log2, broken=()), child=fake_child(hd, log2, pull_ok=False),
                        now=NOW, leaks_script=os.path.join(tmp, "missing.py"), say=out.append)
        check("c. pull down + grade failing: every hub still built, index written, ok = False",
              all(h in log2 for h in N.IDS) and not st2["ok"] and st2["steps"]["grade"]["ok"] is False
              and json.load(open(os.path.join(hd, "index.json")))["nightly"]["ok"] is False, st2)
        check("c. no leak_ledger.py in the checkout: skipped, said so", "leak_ledger.py" not in log2
              and "not in this checkout" in st2["steps"]["leaks"]["tail"], st2["steps"]["leaks"])
        sc2 = json.load(open(os.path.join(hd, "scores.json")))
        check("c. a failed grade never adds a scores row", len(sc2["days"]) == 2, sc2["days"])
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
