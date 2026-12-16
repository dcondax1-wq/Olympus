"""Report guard + hang timer + core retry (owner 2026-12-15: "the PC hasn't reported" again, make it keep itself running).
Fake boxes, temp folders: no network, no real task, no real process killed.

  python -X utf8 -m tests.test_report_guard        # ~3 s
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import report_guard as RG, report_keeper as RK  # noqa: E402
from tools import pc_report as PR, task_audit as TA  # noqa: E402

RES = []


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + ("" if ok else f"  -> {detail}"))


def write_last(root, **kw):
    p = os.path.join(root, "data", "pc_report")
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, "last.json"), "w", encoding="utf-8") as fh:
        json.dump(kw, fh)


class FakeBox:
    def __init__(self, root, procs=(), post_after=True, now=0):
        self.root, self.windows = root, True
        self._procs, self.post_after, self.now = list(procs), post_after, now
        self.killed, self.ran, self.nets = [], 0, 0

    def procs(self):
        return list(self._procs)

    def kill(self, pid):
        self.killed.append(pid)
        self._procs = [p for p in self._procs if p["pid"] != pid]
        return 0

    def net(self):
        self.nets += 1
        return "ok"

    def report(self):
        self.ran += 1
        if self.post_after:
            write_last(self.root, t=self.now, status_t=self.now)
        return 0


def guard_tests(tmp):
    now = 1_797_390_000
    root = os.path.join(tmp, "g1")
    write_last(root, t=now - 60, status_t=now - 300)
    b = FakeBox(root, now=now)
    r = RG.step(b, now=now, env={})
    check("G1. a good post 5 min ago -> quiet, nothing run", r["act"] == "quiet" and b.ran == 0 and not b.killed, r)
    # silent 50 min, a report run hung 40 min, the lock left behind
    write_last(root, t=now - 3000, status_t=now - 3000, post_err="ntfy answered nothing URLError")
    lock = os.path.join(root, "data", "pc_report", "run.lock")
    open(lock, "w").write("1")
    os.utime(lock, (now - 2400, now - 2400))
    b = FakeBox(root, procs=[{"pid": 4242, "age_s": 2400}, {"pid": 77, "age_s": 30}], now=now)
    r = RG.step(b, now=now, env={})
    check("G2. silent + a 40-min-old report run -> that pid alone killed (the fresh one kept)", b.killed == [4242], b.killed)
    check("G3. a fresh run still there -> the lock is kept (that run may own it)", os.path.exists(lock))
    check("G4. the network watch asked, the report run again, posted -> 'fixed'", b.nets == 1 and b.ran == 1 and r["act"] == "fixed", r)
    st = json.load(open(os.path.join(root, "data", "pc_report", RG.STATE_NAME)))
    check("G5. guard.json keeps the fix + when", st.get("fix_t") == now and "killed a stuck report run" in st.get("fix", ""), st)
    tny = RG.tiny(root, now=now + 60)
    check("G6. tiny(): {t, ok 1, n 1} for the core's dg 'gd'", tny == {"t": now, "ok": 1, "n": 1}, tny)
    check("G6b. tiny() forgets it after 24 h", RG.tiny(root, now=now + 86400 + 61) is None)
    # stale lock with no report process left -> removed
    root2 = os.path.join(tmp, "g2")
    write_last(root2, t=now - 3000, status_t=now - 3000)
    lock2 = os.path.join(root2, "data", "pc_report", "run.lock")
    open(lock2, "w").write("1")
    os.utime(lock2, (now - 1800, now - 1800))
    b = FakeBox(root2, procs=[{"pid": 9, "age_s": 1800}], post_after=False, now=now)
    r = RG.step(b, now=now, env={})
    check("G7. stuck run killed + stale lock removed, still no post -> 'tried' (not 'fixed')",
          b.killed == [9] and not os.path.exists(lock2) and r["act"] == "tried", (r, b.killed))
    b2 = FakeBox(root2, now=now + 60)
    r = RG.step(b2, now=now + 60, env={})
    check("G8. one fix per FIX_GAP_S: a look 1 min later waits", r["act"] == "wait" and b2.ran == 0, r)
    r = RG.step(FakeBox(root2, now=now + RG.FIX_GAP_S + 1), now=now + RG.FIX_GAP_S + 1, env={})
    check("G9. after the gap it tries again (and the post came: fixed)", r["act"] == "fixed", r)
    log = open(os.path.join(root2, RG.LOG_REL), encoding="utf-8").read()
    check("G10. the log says SILENT / TRIED / FIXED", "SILENT since" in log and "TRIED:" in log and "FIXED:" in log, log[-300:])
    write_last(root2, t=now + 900, status_t=now + 900)
    r = RG.step(FakeBox(root2, now=now + 900), now=now + 960, env={})
    check("G11. posts again -> quiet + one BACK line", r["act"] == "quiet" and "BACK:" in open(os.path.join(root2, RG.LOG_REL)).read())
    check("G12. LE_REPORT_GUARD=0 -> off, nothing run", RG.step(FakeBox(root2), now=now + 9000, env={"LE_REPORT_GUARD": "0"})["act"] == "off")
    root3 = os.path.join(tmp, "g3")
    b = FakeBox(root3, now=now)
    r = RG.step(b, now=now, env={})
    check("G13. never posted at all (no last.json) -> the report is run", b.ran == 1, r)
    check("G14. parse_procs reads 'pid secs' lines only",
          RG.parse_procs("4242 2400\r\nnoise\n77 30\n") == [{"pid": 4242, "age_s": 2400}, {"pid": 77, "age_s": 30}])
    seen = []
    real = RG.Box(root, windows=True, run=lambda argv, t: (seen.append(argv), (0, ""))[1])
    real.kill(4242)
    check("G15. kill = taskkill /PID <pid> /F, never /T (a child may be NinjaTrader)",
          seen and seen[-1] == ["taskkill", "/PID", "4242", "/F"] and "/T" not in seen[-1], seen)
    check("G16. not Windows -> no process list, no kill", RG.report_procs(windows=False) == [] and RG.Box(root, windows=False).kill(1) == -1)


def keeper_tests(tmp):
    calls = []

    def run(argv, timeout):
        calls.append(list(argv))
        return (1, "") if argv[0] == "schtasks" else (0, "")
    k = RK.Keeper(work=os.path.join(tmp, "k"), run=run, is_windows=True, log=lambda *_: None)
    r = k.ensure_guard_task(env={})
    check("K1. the keeper installs OlympusReportGuard when missing",
          r == "installed" and any(c[0].startswith("powershell") and c[-3].endswith("report_guard_task.ps1") for c in calls), (r, calls))
    calls.clear()
    k2 = RK.Keeper(work=os.path.join(tmp, "k"), run=lambda a, t: (calls.append(a), (0, ""))[1], is_windows=True, log=lambda *_: None)
    check("K2. already there -> 'there', no install", k2.ensure_guard_task(env={}) == "there" and not any(c[0].startswith("powershell") for c in calls))
    check("K3. LE_REPORT_GUARD=0 -> 'off'", RK.Keeper(work=tmp, run=run, is_windows=True).ensure_guard_task(env={"LE_REPORT_GUARD": "0"}) == "off")
    check("K4. not Windows -> 'skip'", RK.Keeper(work=tmp, run=run, is_windows=False).ensure_guard_task(env={}) == "skip")
    check("K5. the task audit knows it as ours", "OlympusReportGuard" in TA.OUR_TASKS)
    ps1 = open(os.path.join(ROOT, "scripts", "report_guard_task.ps1"), encoding="utf-8").read()
    check("K6. the task: pythonw -m engine.report_guard, every 5 min, IgnoreNew, limited rights, 10-min limit",
          "-m engine.report_guard" in ps1 and "-Minutes 5" in ps1 and "IgnoreNew" in ps1 and "RunLevel Limited" in ps1
          and "-ExecutionTimeLimit (New-TimeSpan -Minutes 10)" in ps1)


def report_tests(tmp):
    # 429 words + retry
    check("R1. ntfy 42901 named (too many requests a minute)", "42901" in PR.ntfy_limit_words('{"code":42901,"http":429}'))
    check("R2. no code -> the old words", PR.ntfy_limit_words("") == "(too many messages today): next run tries again")
    seq = [(False, "ntfy.sh rate limit 42901 (...)"), (False, "ntfy answered nothing URLError"), (True, "ok")]
    slept = []
    ok, why, n = PR.post_retry(lambda: seq.pop(0), waits=(8, 15, 25), sleep=slept.append)
    check("R3. refused, dropped, then posted: 3 tries, waits 8 + 15 s", ok and n == 3 and slept == [8, 15], (ok, why, n, slept))
    ok, why, n = PR.post_retry(lambda: (False, "ntfy answered 500 oops"), waits=(8, 15), sleep=slept.append)
    check("R4. another error is not retried", not ok and n == 1)
    ok, why, n = PR.post_retry(lambda: (False, "ntfy.sh rate limit x"), waits=(1, 1, 1), sleep=lambda s: None)
    check("R5. at most len(waits)+1 tries", not ok and n == 4)
    ok, why, n = PR.post_retry(lambda: (False, "ntfy.sh rate limit x"), waits=(), sleep=lambda s: None)
    check("R6. no waits (a test's fake http) -> one try", n == 1)
    # hang timer
    dump = ('Current thread 0x0000abcd (most recent call first):\n  File "C:\\\\Users\\\\x\\\\olympus\\\\tools\\\\pc_report.py", line 2900 in fire\n\n'
            'Thread 0x00001111 (most recent call first):\n  File "C:\\\\Users\\\\someone\\\\olympus\\\\engine\\\\ops_checks.py", line 12 in wev\n'
            '  File "C:\\\\Users\\\\someone\\\\olympus\\\\tools\\\\pc_report.py", line 570 in gather\n  File "/x/pc_report.py", line 9 in main\n')
    fr = PR.hang_frames(dump)
    check("R7. hang_frames: the hung thread's frames, file names only (no user folder)",
          fr[:2] == ["ops_checks.py:12 wev", "pc_report.py:570 gather"] and not any("someone" in f for f in fr), fr)
    work = os.path.join(tmp, "hw")
    exited = []
    lk = PR.run_lock(work)
    t = PR.arm_hang_timer("tick", work, exit_fn=exited.append, secs=0.2)
    time.sleep(1.0)
    h = json.load(open(os.path.join(work, PR.HANG_JSON)))
    check("R8. the timer fires: exit 4, hang.json written, the run lock freed",
          exited == [4] and h.get("mode") == "tick" and not os.path.exists(lk) and t is not None, (exited, h))
    check("R9. hang.txt holds every thread's stack", "Thread 0x" in open(os.path.join(work, "hang.txt")).read())
    tiny = PR.hang_tiny(work, now=time.time() + 120)
    check("R10. hang_tiny for the dg 'hg' (<= 90 chars, minutes ago + mode)", tiny and tiny.startswith("2m tick") and len(tiny) <= 90, tiny)
    exited.clear()
    t = PR.arm_hang_timer("tick", work, exit_fn=exited.append, secs=0.3)
    t.cancel()
    time.sleep(0.6)
    check("R11. a run that finishes cancels it (no exit)", exited == [])
    os.environ["LE_PR_HANG"] = "0"
    check("R12. LE_PR_HANG=0 -> no timer", PR.arm_hang_timer("full", work) is None)
    os.environ.pop("LE_PR_HANG", None)
    dg = PR.dg_block({"t": 100, "hg": "3m full pc_report.py:570 gather", "gd": {"t": 90, "ok": 1, "n": 2}})
    check("R13. the core's dg carries hg + gd", (dg or {}).get("hg", "").startswith("3m full") and (dg or {}).get("gd", {}).get("n") == 2, dg)


def main():
    tmp = tempfile.mkdtemp(prefix="rguard_")
    try:
        guard_tests(tmp)
        keeper_tests(tmp)
        report_tests(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    n, ok = len(RES), sum(RES)
    print(f"\n{ok}/{n} passed")
    return 0 if ok == n else 1


if __name__ == "__main__":
    raise SystemExit(main())
