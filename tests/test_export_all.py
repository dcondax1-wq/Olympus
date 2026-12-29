"""EXPORT ALL (tools/export_all.py, engine/export_hook.py, tools/data_pull_private.py, LE_HistoryGuard bulk mode), day-1221-exportall.

No network, no NinjaTrader: a stub NinjaTrader folder whose "NinjaTrader" is a fake clock callback, a fake git remote (a bare repo in a
temp dir), a fake GitHub API. Checks:
 a. time window + flat gate: nothing touches NinjaTrader / runs heavy inside 01:50-16:00 ET weekdays or when not flat (fails closed)
 b. the 1-minute request: from DATA_REQUEST.md, NQ newest first then ES, <= 14-day pieces, tag = the C# BulkTag (mono)
 c. add-on install: proof by the status line's build id; no proof -> removed (or the previous copy put back), others fresh again
 d. history answers -> data/nt_hist files + an honest per-contract report
 e. order flow per minute (m1 / fp1 / bk1) from the tick + depth stores; sums tie out; a second run rebuilds nothing
 f. upload: manifest sha256 / rows, commits as olympus-export, PRIVATE checked before every push, a public repo refused
 g. resume after a cut upload, and after the local staging copy is lost
 h. the cloud pull verifies the manifest (a changed file is caught) and installs where the tools read
 i. disk guard, one run at a time, the hook's gates, the status post key, the menu entry, the .bat, safety (no trading import)
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import traceback
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from tools import export_all as EX  # noqa: E402
from tools import data_pull_private as DP  # noqa: E402
from engine import ns_sync  # noqa: E402

ET = ZoneInfo("America/New_York")
RES = []
SAT = dt.datetime(2026, 12, 19, 20, 0, tzinfo=ET).timestamp()        # Saturday evening: any time is allowed
TUE_10 = dt.datetime(2026, 12, 22, 10, 0, tzinfo=ET).timestamp()     # inside the trading window
TUE_17 = dt.datetime(2026, 12, 22, 17, 0, tzinfo=ET).timestamp()


def check(name, ok, detail=""):
    RES.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"   <- {str(detail)[:600]}"))


class Clock:
    def __init__(self, t):
        self.t = float(t)
        self.hooks = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += float(s)
        for h in list(self.hooks):
            h(self.t)


def touch_status(path, build, t):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as fh:
        fh.write(f"2026-12-19T00:00:00Z,on=1,state=idle,v={build}\n")
    os.utime(path, (t, t))


def mkctx(tmp, clock, **kw):
    nt = kw.pop("nt", os.path.join(tmp, "nt"))
    if nt:
        os.makedirs(nt, exist_ok=True)
    d = dict(root=ROOT, work=os.path.join(tmp, "work"), nt=nt, now=clock.now, sleep=clock.sleep, flat=lambda: None,
             say=lambda t: None, hist_dirs=(os.path.join(tmp, "nt_hist"), os.path.join(tmp, "nt_hist_es")),
             tick_dir=os.path.join(tmp, "ticks"), depth_dir=os.path.join(tmp, "depth"), chronos_dir=os.path.join(tmp, "chronos"),
             pcdays_dir=os.path.join(tmp, "days"), free=lambda p: 100.0, budget_s=10 ** 7)
    d.update(kw)
    return EX.Ctx(**d)


# ------------------------------------------------------------------------------------------------ a. gates
def t_gates(tmp):
    check("a1. in_freeze: Tue 10:00 ET yes, Tue 17:00 no, Tue 01:45 no, Sat noon no",
          EX.in_freeze(TUE_10) and not EX.in_freeze(TUE_17) and not EX.in_freeze(dt.datetime(2026, 12, 22, 1, 45, tzinfo=ET).timestamp())
          and not EX.in_freeze(dt.datetime(2026, 12, 19, 12, 0, tzinfo=ET).timestamp()))
    check("a2. freeze_starts_in: Sat 20:00 ET -> Mon 01:50 ET", abs(EX.freeze_starts_in(SAT) - (29 * 3600 + 50 * 60)) < 2,
          EX.freeze_starts_in(SAT))
    c = Clock(TUE_10)
    ctx = mkctx(tmp, c)
    s = EX.load_state(ctx)
    st, why = EX.stage_nt(ctx, s)
    check("a3. inside 01:50-16:00 ET: the add-on is QUEUED, nothing copied", st == "queued" and not os.path.exists(EX.guard_dest(ctx.nt)), (st, why))
    for f in (EX.stage_of, EX.stage_push, EX.stage_raw):
        st, why = f(ctx, s)
        check(f"a4. inside the window: {f.__name__} queued", st == "queued", (st, why))
    c2 = Clock(SAT)
    ctx2 = mkctx(tmp, c2, flat=lambda: "an open MNQ leg in data/ninjatrader_state.json (working)")
    st, why = EX.stage_nt(ctx2, EX.load_state(ctx2))
    check("a5. not flat: queued (the reason shown)", st == "queued" and "not flat" in why, (st, why))
    real = EX._files_flat
    try:
        import engine.autoupdate as AU
        old = AU.files_flat_reason
        AU.files_flat_reason = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x"))
        check("a6. the flat check fails CLOSED (an exception = not flat)", bool(real()), real())
    finally:
        AU.files_flat_reason = old


# ------------------------------------------------------------------------------------------------ b. the request
def t_request(tmp):
    cs = EX.contracts()
    ls = EX.bulk_lines()
    check("b1. 18 contracts from DATA_REQUEST.md", len(cs) == 18 and cs[0]["nt_name"] == "NQ 12-21" and cs[-1]["nt_name"] == "NQ 03-26", len(cs))
    nq = [x for x in ls if x.startswith("NQ ")]
    es = [x for x in ls if x.startswith("ES ")]
    check("b2. NQ first (newest contract first), then the same ES contracts", ls[0].startswith("NQ 03-26,") and ls[len(nq)].startswith("ES 03-26,")
          and len(nq) == len(es) and ls.index(es[0]) == len(nq), (ls[0], ls[len(nq)]))
    spans = [(dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days for a, b in (x.split(",")[1:] for x in ls)]
    check("b3. every piece <= 14 days, covers each Download range exactly", max(spans) <= 13 and min(spans) >= 0
          and [x for x in nq if x.startswith("NQ 12-21,")][0].split(",")[1] == "2021-10-17"
          and [x for x in nq if x.startswith("NQ 12-21,")][-1].split(",")[2] == "2021-12-17", max(spans))
    c = Clock(SAT)
    ctx = mkctx(tmp, c)
    wrote = EX.write_bulk(ctx, ls)
    p = os.path.join(ctx.nt, "le_chronos", "bulk_requests.txt")
    head, body = open(p).read().split("\n", 1)
    h = head.split(" ")
    check("b4. bulk file: 'v1bulk <id> <tag>' + the lines; tag = bulk_tag(id, body)", wrote and h[0] == "v1bulk"
          and h[2] == EX.bulk_tag(h[1], body.strip()), head)
    check("b5. the same lines again -> not rewritten (the add-on rereads only on change)", EX.write_bulk(ctx, ls) is False)
    if shutil.which("mcs") and shutil.which("mono"):
        out = os.path.join(tmp, "cs")
        os.makedirs(out, exist_ok=True)
        stub = os.path.join(ROOT, "tests", "nt_stub")
        cs_ = os.path.join(ROOT, "tools", "ninjascript", "LE_HistoryGuard.cs")
        r = subprocess.run(["mcs", "-langversion:5", "-target:library", "-out:" + os.path.join(out, "a.dll"), os.path.join(stub, "NtStubs.cs"), cs_],
                           capture_output=True, text=True, timeout=180)
        check("b6. LE_HistoryGuard.cs (bulk mode) compiles as C# 5 against the NinjaTrader stubs", r.returncode == 0, (r.stdout + r.stderr)[-500:])
        exe = os.path.join(out, "bulk.exe")
        r = subprocess.run(["mcs", "-langversion:5", "-out:" + exe, os.path.join(stub, "NtStubsTick.cs"), os.path.join(stub, "HistoryGuardBulkDriver.cs"), cs_],
                           capture_output=True, text=True, timeout=180)
        check("b7. bulk driver compiles with the fake history server", r.returncode == 0, (r.stdout + r.stderr)[-500:])
        if r.returncode == 0:
            nd = os.path.join(tmp, "nt_bulk")
            os.makedirs(nd, exist_ok=True)
            r = subprocess.run(["mono", exe], capture_output=True, text=True, timeout=180, env={**os.environ, "LE_NTSTUB_DIR": nd})
            print(r.stdout[-2500:])
            check("b8. bulk driver: ALL PASS (tag refused, guard first, one at a time, window, disk guard, folder cap, kept answers)",
                  r.returncode == 0 and "ALL PASS" in r.stdout, (r.stdout + r.stderr)[-500:])
            tag = next((ln.split()[1] for ln in r.stdout.splitlines() if ln.startswith("TAG ")), "")
            check("b9. Python's bulk_tag == C#'s BulkTag", tag == EX.bulk_tag("x1", "NQ 12-21,2021-10-17,2021-10-30\nNQ 03-22,2021-12-09,2021-12-20"), tag)
        src = open(cs_, encoding="utf-8").read()
        check("b10. the .cs build id is stamped (the proof compares it)", ns_sync.stamped(src) == ns_sync.build_id(src))
        code = "\n".join(ln for ln in src.splitlines() if not ln.strip().startswith("//"))
        check("b11. LE_HistoryGuard.cs still has no Account / Order / Submit / ATI call",
              not any(w in code for w in ("Account.", "SubmitOrder", "CreateOrder", "OrderAction", "incoming")))
    else:
        print("SKIP b6-b11: mono (mcs) not installed")


# ------------------------------------------------------------------------------------------------ c. install + proof + rollback
def t_install(tmp):
    want = ns_sync.build_id(open(EX.GUARD_SRC, encoding="utf-8").read())
    # c1: NinjaTrader not running -> queued, nothing copied
    c = Clock(SAT)
    ctx = mkctx(tmp, c, nt=os.path.join(tmp, "nt_c1"))
    st, why = EX.stage_nt(ctx, EX.load_state(ctx))
    check("c1. no fresh LE add-on status line (NinjaTrader closed): queued, nothing copied", st == "queued"
          and not os.path.exists(EX.guard_dest(ctx.nt)), (st, why))
    # c2: proof within the wait -> done
    c = Clock(SAT)
    nt = os.path.join(tmp, "nt_c2")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_c2"))
    tick = os.path.join(nt, "le_ticks", "le_tickrec_status.txt")
    touch_status(tick, "abc", c.t)

    def nt_sim(t):                       # "NinjaTrader": keeps LE_TickRec alive; compiles the new add-on after 60 s
        touch_status(tick, "abc", t)
        if os.path.exists(EX.guard_dest(nt)) and t - SAT >= 60:
            touch_status(os.path.join(nt, EX.GUARD_STATUS), want, t)
    c.hooks.append(nt_sim)
    st, why = EX.stage_nt(ctx, EX.load_state(ctx))
    check("c2. copied into AddOns, status line with this build -> done", st == "done" and os.path.exists(EX.guard_dest(nt))
          and open(EX.guard_dest(nt), encoding="utf-8").read() == open(EX.GUARD_SRC, encoding="utf-8").read(), (st, why))
    st2, _ = EX.stage_nt(ctx, EX.load_state(ctx))
    check("c3. next run: proof still fresh -> done without copying again", st2 == "done")
    # c4: no proof -> removed again, others fresh again -> plain fail
    c = Clock(SAT)
    nt = os.path.join(tmp, "nt_c4")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_c4"))
    tick = os.path.join(nt, "le_ticks", "le_tickrec_status.txt")
    feed = os.path.join(nt, "le_feed", "le_feed_status.txt")
    touch_status(tick, "abc", c.t)
    touch_status(feed, "def", c.t)
    c.hooks.append(lambda t: (touch_status(tick, "abc", t), touch_status(feed, "def", t)))
    s = EX.load_state(ctx)
    st, why = EX.stage_nt(ctx, s)
    check("c4. no proof in 10 min: the file is REMOVED again; the others write fresh lines -> fail with plain words",
          st == "fail" and not os.path.exists(EX.guard_dest(nt)) and "removed" in why and "LE_TickRec" in why, (st, why))
    check("c5. the hook does not retry a failed build by itself", EX.stage_nt(ctx, s)[0] == "fail" and not os.path.exists(EX.guard_dest(nt)))
    # c6: a previous copy existed -> it is put back, not deleted
    c = Clock(SAT)
    nt = os.path.join(tmp, "nt_c6")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_c6"))
    os.makedirs(os.path.dirname(EX.guard_dest(nt)), exist_ok=True)
    open(EX.guard_dest(nt), "w").write("// the owner's older copy\n")
    tick = os.path.join(nt, "le_ticks", "le_tickrec_status.txt")
    touch_status(tick, "abc", c.t)
    c.hooks.append(lambda t: touch_status(tick, "abc", t))
    st, why = EX.stage_nt(ctx, EX.load_state(ctx))
    check("c6. no proof + an older copy installed before: the OLDER copy is put back", st == "fail"
          and open(EX.guard_dest(nt)).read() == "// the owner's older copy\n", (st, why))
    # c7: after the removal the others go silent -> says so
    c = Clock(SAT)
    nt = os.path.join(tmp, "nt_c7")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_c7"))
    tick = os.path.join(nt, "le_ticks", "le_tickrec_status.txt")
    touch_status(tick, "abc", c.t)
    c.hooks.append(lambda t: touch_status(tick, "abc", t) if os.path.exists(EX.guard_dest(nt)) else None)
    st, why = EX.stage_nt(ctx, EX.load_state(ctx))
    check("c7. others silent after the removal -> the message names them and the F5 check", st == "fail" and "LE_TickRec" in why
          and "did not write a fresh status line" in why and not os.path.exists(EX.guard_dest(nt)), (st, why))


def t_install2(tmp):
    want = ns_sync.build_id(open(EX.GUARD_SRC, encoding="utf-8").read())
    check("c8. NinjaScript compiles only while the market is closed: Tue 17:00 yes, Tue 18:30 no (ATLAS evening), Sun 18:00 no, Sat yes",
          EX.market_closed(TUE_17) and not EX.market_closed(TUE_17 + 5400) and not EX.market_closed(
              dt.datetime(2026, 12, 20, 18, 0, tzinfo=ET).timestamp()) and EX.market_closed(SAT))
    c = Clock(dt.datetime(2026, 12, 22, 17, 30, tzinfo=ET).timestamp())
    nt = os.path.join(tmp, "nt_c9")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_c9"))
    touch_status(os.path.join(nt, "le_ticks", "le_tickrec_status.txt"), "abc", c.t)
    st, why = EX.stage_nt(ctx, EX.load_state(ctx))
    check("c9. 17:30 ET: not enough closed-market time left for compile + rollback -> queued", st == "queued"
          and not os.path.exists(EX.guard_dest(nt)), (st, why))
    # c10: a run cut while waiting (pending saved): the next run removes the file first; a same-build leftover is never 'previous'
    c = Clock(SAT)
    nt = os.path.join(tmp, "nt_c10")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_c10"))
    os.makedirs(os.path.dirname(EX.guard_dest(nt)), exist_ok=True)
    shutil.copyfile(EX.GUARD_SRC, EX.guard_dest(nt))
    s = EX.load_state(ctx)
    s["nt"] = {"pending": want, "had": False}
    st, why = EX.stage_nt(ctx, s)
    check("c10. a cut install (pending, no proof) -> the next run removes the add-on first", st == "fail" and not os.path.exists(EX.guard_dest(nt))
          and "removed again" in why, (st, why))
    tick = os.path.join(nt, "le_ticks", "le_tickrec_status.txt")
    touch_status(tick, "abc", c.t)
    c.hooks.append(lambda t: touch_status(tick, "abc", t))
    shutil.copyfile(EX.GUARD_SRC, EX.guard_dest(nt))                    # a leftover of THIS build sits in AddOns
    ctx.interactive = True
    s2 = EX.load_state(ctx)
    st, why = EX.stage_nt(ctx, s2)
    check("c11. a leftover of the same build is not kept as 'the previous copy': no proof -> deleted", st == "fail"
          and not os.path.exists(EX.guard_dest(nt)), (st, why))

    def boom(_s):
        raise KeyboardInterrupt
    c = Clock(SAT)
    nt = os.path.join(tmp, "nt_c12")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_c12"), sleep=boom)
    touch_status(os.path.join(nt, "le_ticks", "le_tickrec_status.txt"), "abc", c.t)
    try:
        EX.stage_nt(ctx, EX.load_state(ctx))
        hit = False
    except KeyboardInterrupt:
        hit = True
    check("c12. the window closed while waiting (Ctrl+C): the add-on is removed before leaving", hit and not os.path.exists(EX.guard_dest(nt)))
    ctx = mkctx(tmp, Clock(dt.datetime(2026, 12, 22, 20, 0, tzinfo=ET).timestamp()), work=os.path.join(tmp, "w_c13"))
    s = EX.load_state(ctx)
    s["stages"]["hist"] = {"st": "done"}
    os.makedirs(ctx.hist_nq, exist_ok=True)
    open(os.path.join(ctx.hist_nq, "NQ_03-26_1m.csv"), "w").write("time\n1\n")
    ran = []
    ctx.run_verdict = lambda c_: ran.append(1) or (0, "")
    st, why = EX.stage_verdict(ctx, s)
    check("c13. the heavy verdict waits for the closed market too (Tue 20:00 ET -> queued)", st == "queued" and not ran, (st, why))


# ------------------------------------------------------------------------------------------------ d. history answers
def t_hist(tmp):
    c = Clock(SAT)
    nt = os.path.join(tmp, "nt_d")
    ctx = mkctx(tmp, c, nt=nt, work=os.path.join(tmp, "w_d"))
    ls = EX.bulk_lines()
    bd = os.path.join(nt, "le_chronos", "bulk")
    os.makedirs(bd, exist_ok=True)
    first = [x for x in ls if x.startswith("NQ 03-26,")]
    for ln in first:
        a = dt.datetime.fromisoformat(ln.split(",")[1]).replace(tzinfo=ET).timestamp()
        t = (np.arange(100) * 60 + int(a) // 60 * 60).astype(np.int64)
        pd.DataFrame({"time": t, "open": 21000.0, "high": 21001.0, "low": 20999.0, "close": 21000.5, "volume": 5}).to_csv(
            os.path.join(bd, EX.answer_base(ln) + ".csv"), index=False)
    for ln in [x for x in ls if x.startswith("NQ 12-21,")]:
        open(os.path.join(bd, EX.answer_base(ln) + ".none"), "w").write("v1 no 1-minute bars\n")
    s = EX.load_state(ctx)
    s["stages"]["nt"] = {"st": "done"}
    st, why = EX.stage_hist(ctx, s)
    f = os.path.join(ctx.hist_nq, "NQ_03-26_1m.csv")
    df = pd.read_csv(f) if os.path.exists(f) else pd.DataFrame()
    rep = json.load(open(os.path.join(ctx.work, "hist_report.json")))
    check("d1. answers -> data/nt_hist/NQ_03-26_1m.csv (bot layout, de-duplicated, sorted)", len(df) == 100 * len(first)
          and list(df.columns) == ["time", "open", "high", "low", "close", "volume"] and df["time"].is_monotonic_increasing, len(df))
    check("d2. honest per contract: NQ 12-21 = 0 bars, all pieces '.none' (said in the words)", rep["NQ 12-21"]["bars"] == 0
          and rep["NQ 12-21"]["none"] == rep["NQ 12-21"]["pieces"] and "NONE from NinjaTrader's server for 12-21" in why, why)
    check("d3. still waiting for the rest; % back is shown", st == "wait" and 0 < s["hist_pct"] < 100, (st, s.get("hist_pct")))
    check("d4. NinjaTrader's file name parses in tools/nt_hist_1m (contract_of)", __import__("tools.nt_hist_1m", fromlist=["x"]).contract_of(f) == "NQH26")
    ctx = mkctx(tmp, c, nt=os.path.join(tmp, "nt_d5"), work=os.path.join(tmp, "w_d5"))
    s2 = EX.load_state(ctx)
    s2["stages"]["nt"] = {"st": "fail"}
    st, why = EX.stage_hist(ctx, s2)
    check("d5. add-on failed -> the history says it waits for it (no request file written)", st == "fail"
          and not os.path.exists(os.path.join(tmp, "nt_d5", "le_chronos", "bulk_requests.txt")), (st, why))


# ------------------------------------------------------------------------------------------------ d2. gold and crude oil, after NQ / ES
def t_gold(tmp):
    import inspect
    today = dt.date(2026, 12, 19)
    gc, cl = EX.gold_lines("GC", today), EX.gold_lines("CL", today)
    check("m1. NQ / ES request untouched by gold / oil: only NQ and ES in it",
          {x.split(" ")[0] for x in EX.bulk_lines()} == {"NQ", "ES"})
    cs = {r: EX.gold_contracts(r, today) for r in EX.GOLD}
    over = all(new[1] < old[2] for r in cs for new, old in zip(cs[r], cs[r][1:]))
    front = {"GC 12-21": "2021-10-01", "GC 02-22": "2022-01-10", "GC 12-26": "2026-10-15", "CL 11-21": "2021-10-01", "CL 02-24": "2024-01-05", "CL 05-20": None}
    held = all(any(n == k and a <= d <= b for c in cs.values() for n, a, b in c) for k, d in front.items() if d)
    check("m2. contracts: gold G J M Q Z, crude all 12, newest first, 2021-10 on, each overlaps the next, the held month is inside",
          {int(n[3:5]) for n, *_ in cs["GC"]} == {2, 4, 6, 8, 12} and {int(n[3:5]) for n, *_ in cs["CL"]} == set(range(1, 13)) and over and held
          and cs["GC"][-1][0] == "GC 12-21" and cs["CL"][-1][0] == "CL 11-21" and cs["CL"][0][0] == "CL 02-27", (cs["GC"][:2], cs["CL"][:2], over, held))
    sp = [x.split(",") for x in gc + cl]
    check("m3. pieces <= 14 days, only past days, inside the add-on's 800 lines, names stay the same a week later",
          all((dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days <= 13 and b < today.isoformat() for _n, a, b in sp) and len(gc + cl) <= 800
          and set(gc + cl) <= set(EX.gold_lines("GC", today + dt.timedelta(7)) + EX.gold_lines("CL", today + dt.timedelta(7))), len(gc + cl))

    def mk(name):
        c = Clock(SAT)
        d = os.path.join(tmp, name)
        ctx = mkctx(tmp, c, nt=os.path.join(d, "nt"), work=os.path.join(d, "w"), hist_dirs=(os.path.join(d, "nt_hist"), os.path.join(d, "nt_hist_es")))
        s = EX.load_state(ctx)
        s["stages"].update(nt={"st": "done"}, hist={"st": "done"})
        os.makedirs(os.path.join(ctx.nt, "le_chronos", "bulk"), exist_ok=True)
        return c, ctx, s

    def ans(ctx, ln, ext):
        p = os.path.join(ctx.nt, "le_chronos", "bulk", EX.answer_base(ln) + ext)
        if ext == ".none":
            open(p, "w").write("v1 no 1-minute bars from the server for this session\n")
        else:
            a = int(dt.datetime.fromisoformat(ln.split(",")[1]).replace(tzinfo=ET).timestamp())
            pd.DataFrame({"time": [a, a + 60], "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 5}).to_csv(p, index=False)

    def asked(ctx):
        p = os.path.join(ctx.nt, "le_chronos", "bulk_requests.txt")
        return open(p).read().split("\n")[1:-1] if os.path.exists(p) else []
    real = EX.guard_knows
    try:
        c, ctx, s = mk("m_a")
        EX.guard_knows = lambda *a: False
        st, why = EX.stage_gold(ctx, s)
        check("m4. an add-on that takes only NQ / ES: skipped in plain words, nothing asked", st == "skip" and not asked(ctx), (st, why))
        EX.guard_knows = lambda *a: True
        s["stages"]["hist"] = {"st": "wait"}
        st, why = EX.stage_gold(ctx, s)
        check("m5. NQ / ES not complete: gold / oil waits, the request file is not touched", st == "queued" and not asked(ctx), (st, why))
        s["stages"]["hist"] = {"st": "done"}
        st, why = EX.stage_gold(ctx, s)
        q = asked(ctx)
        check("m6. first a small test: 3 pieces of gold, then 3 of crude", st == "wait" and [x[:2] for x in q] == ["GC"] * 3 + ["CL"] * 3, (st, q))
        for ln in q:
            ans(ctx, ln, ".none")
        st, why = EX.stage_gold(ctx, s)
        check("m7. no bars: 'gold: not in your data plan', done, no further request", st == "done" and "gold: not in your data plan" in why
              and "oil: not in your data plan" in why and asked(ctx) == q, (st, why))
        c, ctx, s = mk("m_b")
        for ln in EX.bulk_lines():
            ans(ctx, ln, ".none")
        EX.stage_gold(ctx, s)
        q = asked(ctx)
        st, why = EX.stage_hist(ctx, s)
        check("m8. complete NQ / ES: its hourly check leaves the gold / oil request in place", st == "done" and asked(ctx) == q and len(q) == 6, (st, asked(ctx)[:2]))
        for ln in q:
            ans(ctx, ln, ".csv" if ln.startswith("GC") else ".none")
        st, why = EX.stage_gold(ctx, s)
        q = asked(ctx)
        check("m9. gold there, crude not: every gold piece asked (newest first), crude said and left", st == "wait" and q[:len(gc)] == gc
              and len(q) == len(gc) + 3 and "oil: not in your data plan" in why, (st, why, len(q)))
        for ln in gc:
            ans(ctx, ln, ".csv")
        st, why = EX.stage_gold(ctx, s)
        fs = sorted(os.listdir(ctx.hist_gold["GC"]))
        check("m10. gold files in data/nt_hist_gc only (nothing among NQ / ES), then done", st == "done" and "GC_12-21_1m.csv" in fs
              and not any(os.path.exists(d) and os.listdir(d) for d in (ctx.hist_nq, ctx.hist_es)), (st, why, fs[:3]))
        sf = [r for r, _p in EX.staged_files(ctx)]
        check("m11. uploaded under hist/GC, last of all", sf[-1].startswith("hist/GC/") and all(x.startswith("hist/GC/") for x in sf[-len(cs["GC"]) + 1:]), sf[-2:])
        c, ctx, s = mk("m_c")
        sts = []
        for _ in range(EX.GOLD_GIVE_UP + 1):
            sts.append(EX.stage_gold(ctx, s))
            c.t += 3600
        check("m12. never an answer: given up after 6 hourly runs, done and said, no failure", [x[0] for x in sts] == ["wait"] * EX.GOLD_GIVE_UP + ["done"]
              and "gave no answer" in sts[-1][1], sts[-1])
        c, ctx, s = mk("m_d")
        for _ in range(20):
            st, why = EX.stage_gold(ctx, s)
            c.t += 60
        check("m13. twenty clicks in twenty minutes are not six hours of silence", st == "wait", (st, why))
    finally:
        EX.guard_knows = real
    src = inspect.getsource(EX.run)
    check("m14. NQ / ES first in the run; the verdict never looks at gold / oil", src.index("stage_hist") < src.index("stage_gold")
          and "gold" not in inspect.getsource(EX.stage_verdict))
    pt = os.path.join(ROOT, "research", "markets1229", "pc_addon", "gold_oil.patch")
    if not EX.guard_knows() and os.path.exists(pt) and shutil.which("git"):
        d = os.path.join(tmp, "patched")
        for f in ("tools/ninjascript/LE_HistoryGuard.cs", "tests/nt_stub/HistoryGuardBulkDriver.cs"):
            os.makedirs(os.path.dirname(os.path.join(d, f)), exist_ok=True)
            shutil.copyfile(os.path.join(ROOT, f), os.path.join(d, f))
        git("init", "-q", d)
        r = subprocess.run(["git", "apply", pt], cwd=d, capture_output=True, text=True)
        g = os.path.join(d, "tools", "ninjascript", "LE_HistoryGuard.cs")
        old, EX.GUARD_SRC = EX.GUARD_SRC, g
        try:
            src = open(g, encoding="utf-8").read()
            check("m15. the add-on patch applies, is stamped, and is what guard_knows waits for", r.returncode == 0 and EX.guard_knows()
                  and ns_sync.stamped(src) == ns_sync.build_id(src), r.stderr[-300:])
        finally:
            EX.GUARD_SRC = old
        if shutil.which("mcs") and shutil.which("mono"):
            exe, stub = os.path.join(d, "bulk.exe"), os.path.join(ROOT, "tests", "nt_stub")
            r = subprocess.run(["mcs", "-langversion:5", "-out:" + exe, os.path.join(stub, "NtStubsTick.cs"), os.path.join(d, "tests", "nt_stub", "HistoryGuardBulkDriver.cs"), g],
                               capture_output=True, text=True, timeout=180)
            nd = os.path.join(d, "nd")
            os.makedirs(nd, exist_ok=True)
            r2 = subprocess.run(["mono", exe], capture_output=True, text=True, timeout=180, env={**os.environ, "LE_NTSTUB_DIR": nd}) if r.returncode == 0 else r
            check("m16. the patched add-on compiles as C# 5 and its driver says ALL PASS", r2.returncode == 0 and "ALL PASS" in r2.stdout
                  and "bulk gold / crude" in r2.stdout, (r2.stdout + r2.stderr)[-400:])
        else:
            print("SKIP m16: mono (mcs) not installed")


# ------------------------------------------------------------------------------------------------ e. order flow
def synth_day(day="2026-12-17", n=20000, seed=3):
    rng = np.random.default_rng(seed)
    t0 = int(dt.datetime.fromisoformat(day + "T09:30").replace(tzinfo=ET).timestamp() * 1e9)
    t = t0 + np.sort(rng.integers(0, 3600 * 10 ** 9, n))
    p = 21000 + np.round(np.cumsum(rng.choice([-1, 0, 1], n)) * 0.25 / 0.25) * 0.25
    z = rng.choice([1, 1, 1, 2, 5, 12, 60], n)
    sd = rng.choice([1, -1, 0], n, p=[0.48, 0.48, 0.04]).astype(np.int8)
    return pd.DataFrame({"t_ns": t, "root": "NQ", "price": p, "size": z, "bid": p - 0.25, "ask": p, "side": sd})


def t_of(tmp):
    c = Clock(SAT)
    ctx = mkctx(tmp, c, work=os.path.join(tmp, "w_e"), nt=os.path.join(tmp, "nt_e"))
    os.makedirs(ctx.tick_dir, exist_ok=True)
    x = synth_day()
    x.to_csv(os.path.join(ctx.tick_dir, "2026-12-17.csv.gz"), index=False, compression="gzip")
    os.makedirs(ctx.depth_dir, exist_ok=True)
    from engine import tickrec
    cols = tickrec.depth_cols()
    t_ms = (x["t_ns"].values[::40] // 10 ** 6).astype(np.int64)
    dp = {"t_ms": t_ms, "bp": 21000.0}
    for c_ in cols[2:]:
        dp[c_] = 1 if c_[1] == "d" else 30
    pd.DataFrame(dp)[cols].to_csv(os.path.join(ctx.depth_dir, "NQ_2026-12-17.csv.gz"), index=False, compression="gzip")
    os.makedirs(os.path.join(ctx.pcdays_dir, "2026-12-17", "of"), exist_ok=True)
    open(os.path.join(ctx.pcdays_dir, "2026-12-17", "of", "NQ_bars5m.csv.gz"), "wb").write(EX.gz_bytes(b"t,o\n1,2\n"))
    s = EX.load_state(ctx)
    st, why = EX.stage_of(ctx, s)
    base = os.path.join(ctx.work, "out", "ofx", "NQ", "2026-12")
    m1 = pd.read_csv(os.path.join(base, "NQ_2026-12-17_m1.csv.gz"))
    fp = pd.read_csv(os.path.join(base, "NQ_2026-12-17_fp1.csv.gz"))
    bk = pd.read_csv(os.path.join(base, "NQ_2026-12-17_bk1.csv.gz"))
    check("e1. m1: 60 minutes, buy + sell + unk = vol, d = buy - sell, totals = the ticks", len(m1) == 60
          and (m1.buy + m1.sell + m1.unk == m1.vol).all() and (m1.d == m1.buy - m1.sell).all() and m1.vol.sum() == x["size"].sum()
          and m1.buy.sum() == x["size"][x.side > 0].sum() and m1.n.sum() == len(x), (len(m1), st, why))
    big = x[(x["size"] >= 10) & (x.side > 0)]
    check("e2. big trades (NQ >= 10 lots) counted per side; blocks (>= 50)", m1.b1b.sum() == len(big) and m1.v1b.sum() == big["size"].sum()
          and m1.b2s.sum() == len(x[(x["size"] >= 50) & (x.side < 0)]))
    check("e3. fp1 (footprint): a + b + u per minute = m1's volume; price = k * 0.25", fp.groupby("t")[["a", "b", "u"]].sum().sum(axis=1).values.tolist()
          == m1.vol.tolist() and np.allclose(fp.k.min() * 0.25, x.price.min()))
    check("e4. bk1: book per minute (imbalance, OFI, spread)", len(bk) > 0 and {"imb", "imb1", "ofi", "spread"} <= set(bk.columns), list(bk.columns))
    check("e5. the PC's own day summaries copied as they are", os.path.exists(os.path.join(ctx.work, "out", "pc_days", "2026-12-17", "of", "NQ_bars5m.csv.gz")))
    st2, why2 = EX.stage_of(ctx, s)
    check("e6. a second run: nothing rebuilt (resume by source signature)", st2 == "done" and "0 built now" in why2, why2)
    c.t = dt.datetime(2026, 12, 17, 12, 0, tzinfo=ET).timestamp() + 0   # a Thursday noon: inside the window -> queued
    check("e7. raw trades / of inside the window: queued", EX.stage_of(ctx, s)[0] == "queued")
    c.t = SAT
    st, why = EX.stage_raw(ctx, s)
    rp = os.path.join(ctx.work, "out", "ticks", "NQ", "2026-12", "2026-12-17.csv.gz")
    check("e8. raw NQ trades in the data/ticks layout, inside the budget", st == "done" and os.path.exists(rp)
          and list(pd.read_csv(rp, nrows=2).columns) == ["t_ns", "root", "price", "size", "bid", "ask", "side"], (st, why))
    ctx_low = mkctx(tmp, Clock(SAT), work=os.path.join(tmp, "w_e2"), nt=os.path.join(tmp, "nt_e"), free=lambda p: 2.0)
    st, why = EX.stage_of(ctx_low, EX.load_state(ctx_low))
    check("e9. disk guard: under 3 GB free -> nothing written, MAKE_ROOM named", st == "fail" and "MAKE_ROOM" in why
          and not os.path.exists(os.path.join(ctx_low.work, "out")), (st, why))
    st, why = EX.stage_raw(ctx_low, EX.load_state(ctx_low))
    check("e10. raw trades need 8 GB free: skipped below", st == "skip", (st, why))


# ------------------------------------------------------------------------------------------------ f/g. upload
def git(*a, cwd=None):
    return subprocess.run(["git"] + list(a), cwd=cwd, capture_output=True, text=True)


def fake_remote(tmp, name):
    r = os.path.join(tmp, name + ".git")
    git("init", "--bare", "-q", "-b", "main", r)
    git("--git-dir", r, "config", "uploadpack.allowFilter", "true")
    git("--git-dir", r, "config", "uploadpack.allowAnySHA1InWant", "true")
    return r


def put_out(ctx, rel, content: bytes):
    p = os.path.join(ctx.work, "out", *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(content)
    return p


def t_push(tmp):
    rem = fake_remote(tmp, "remote_f")
    vis = {"private": True}
    c = Clock(SAT)
    ctx = mkctx(tmp, c, work=os.path.join(tmp, "w_f"), nt=os.path.join(tmp, "nt_f"), remote_url=rem, visibility=lambda: vis["private"])
    s = EX.load_state(ctx)
    s["stages"]["repo"] = {"st": "done"}
    os.makedirs(ctx.hist_nq, exist_ok=True)
    pd.DataFrame({"time": [1, 61], "open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}).to_csv(os.path.join(ctx.hist_nq, "NQ_03-26_1m.csv"), index=False)
    put_out(ctx, "ofx/NQ/2026-12/NQ_2026-12-17_m1.csv.gz", EX.gz_bytes(b"t,o\n1,2\n3,4\n5,6\n"))
    put_out(ctx, "ofx/NQ/2026-12/NQ_2026-12-17_fp1.csv.gz", EX.gz_bytes(b"t,k\n1,2\n"))
    vis["private"] = False
    st, why = EX.stage_push(ctx, s)
    check("f1. the repo answers PUBLIC right before the push: refused, nothing pushed", st == "fail" and "not private" in why
          and git("--git-dir", rem, "rev-parse", "main").returncode != 0, (st, why))
    vis["private"] = True
    st, why = EX.stage_push(ctx, s)
    clone = os.path.join(tmp, "clone_f")
    git("clone", "-q", rem, clone)
    man = json.load(open(os.path.join(clone, "manifest.json")))
    e = man["files"].get("ofx/NQ/2026-12/NQ_2026-12-17_m1.csv.gz") or {}
    check("f2. pushed: files + manifest (sha256, bytes, rows, kind / root / day) + README", st == "done" and e.get("rows") == 3
          and e.get("sha256") == EX.sha256_file(os.path.join(clone, "ofx", "NQ", "2026-12", "NQ_2026-12-17_m1.csv.gz"))
          and e.get("root") == "NQ" and e.get("day") == "2026-12-17" and os.path.exists(os.path.join(clone, "README.md")), (st, why, e))
    h = man["files"].get("hist/NQ/NQ_03-26_1m.csv.gz") or {}
    check("f3. the history csv goes gzip'd with its contract and rows", h.get("contract") == "NQ 03-26" and h.get("rows") == 2, h)
    au = git("log", "-1", "--format=%an <%ae> / %cn <%ce>", cwd=clone).stdout.strip()
    check("f4. commits are made as olympus-export (never the PC's git user / the owner's email)",
          au == f"{EX.BOT_NAME} <{EX.BOT_MAIL}> / {EX.BOT_NAME} <{EX.BOT_MAIL}>", au)
    check("f5. pushed out/ copies are deleted (the history csv stays for nt_hist_1m)",
          not os.path.exists(os.path.join(ctx.work, "out", "ofx", "NQ", "2026-12", "NQ_2026-12-17_m1.csv.gz"))
          and os.path.exists(os.path.join(ctx.hist_nq, "NQ_03-26_1m.csv")))
    check("f5b. after the push the local staging repo is emptied (no second copy of the data on the PC's disk)",
          not os.path.isdir(os.path.join(ctx.work, "stage.git")))
    put_out(ctx, "ofx/NQ/2026-12/NQ_2026-12-18_m1.csv.gz", EX.gz_bytes(b"t,o\n1,2\n"))
    ctx.free = lambda p: 3.0
    st, why = EX.stage_push(ctx, s)
    check("f5c. upload refused when it would leave under 3 GB free (MAKE_ROOM named)", st == "fail" and "MAKE_ROOM" in why, (st, why))
    ctx.free = lambda p: 100.0
    EX.stage_push(ctx, s)
    check("f5d. cloud install skips unsafe manifest paths", not DP.safe_rel("pc_days/../../x") and not DP.safe_rel("/etc/x")
          and not DP.safe_rel("ofx/C:/x") and DP.safe_rel("ofx/NQ/2026-12/a.csv.gz"))
    n0 = git("--git-dir", rem, "rev-list", "--count", "main").stdout.strip()
    st, why = EX.stage_push(ctx, s)
    check("f6. nothing new -> no new commit", git("--git-dir", rem, "rev-list", "--count", "main").stdout.strip() == n0, why)

    # g. resume after a cut upload: small batches, the 2nd push fails
    old = EX.BATCH_MAX
    try:
        EX.BATCH_MAX = 1
        for i in range(3):
            put_out(ctx, f"ofx/ES/2026-12/ES_2026-12-1{i}_m1.csv.gz", EX.gz_bytes(f"t,o\n{i},1\n".encode()))
        real_git = ctx.git
        pushes = {"n": 0}

        def cut_git(*a, **k):
            if a and a[0] == "push":
                pushes["n"] += 1
                if pushes["n"] == 2:
                    return 128, "", "fatal: the remote end hung up unexpectedly"
            return real_git(*a, **k)
        ctx.git = cut_git
        st, why = EX.stage_push(ctx, s)
        m = json.loads(git("--git-dir", rem, "show", "main:manifest.json").stdout)
        es = [k for k in m["files"] if k.startswith("ofx/ES/")]
        check("g1. a cut upload: the first batch is in, the run says it continues", st == "fail" and "continues" in why and len(es) == 1, (st, why, es))
        ctx.git = real_git
        st, why = EX.stage_push(ctx, s)
        m = json.loads(git("--git-dir", rem, "show", "main:manifest.json").stdout)
        es = [k for k in m["files"] if k.startswith("ofx/ES/")]
        check("g2. next run: the rest goes, nothing sent twice", st == "done" and len(es) == 3, (st, why, es))
        # the local staging copy is lost (cleaned / a new PC): continue from what the remote holds
        shutil.rmtree(os.path.join(ctx.work, "stage.git"), ignore_errors=True)   # (the push already empties it after each batch)
        os.remove(os.path.join(ctx.work, "pushed.json"))
        put_out(ctx, "ofx/MNQ/2026-12/MNQ_2026-12-17_m1.csv.gz", EX.gz_bytes(b"t,o\n9,9\n"))
        head0 = git("--git-dir", rem, "rev-parse", "main").stdout.strip()
        st, why = EX.stage_push(ctx, s)
        m = json.loads(git("--git-dir", rem, "show", "main:manifest.json").stdout)
        parent = git("--git-dir", rem, "rev-parse", "main^").stdout.strip()
        check("g3. local copy lost: fetched the remote tip, pushed only the new file on top (history kept, old files kept)",
              st == "done" and "ofx/MNQ/2026-12/MNQ_2026-12-17_m1.csv.gz" in m["files"] and parent == head0
              and len([k for k in m["files"] if k.startswith("ofx/ES/")]) == 3, (st, why))
    finally:
        EX.BATCH_MAX = old

    # h. the cloud pull
    clone2 = os.path.join(tmp, "clone_h")
    git("clone", "-q", rem, clone2)
    v = DP.verify(clone2, rows=True)
    check("h1. cloud verify: every manifest file present, sha256 + bytes + rows match", v["ok"] and v["files"] >= 7, v["bad"])
    root2 = os.path.join(tmp, "root_h")
    n = DP.install(clone2, v["manifest"], root=root2)
    check("h2. installed: data/nt_hist/NQ_03-26_1m.csv (unzipped, nt_hist_1m reads it), ofx under data/of_private",
          os.path.exists(os.path.join(root2, "data", "nt_hist", "NQ_03-26_1m.csv")) and n["hist"] == 1
          and os.path.exists(os.path.join(root2, "data", "of_private", "ofx", "NQ", "2026-12", "NQ_2026-12-17_fp1.csv.gz")), n)
    check("h3. loaders find the day", "2026-12-17" in DP.days("NQ", base=os.path.join(root2, "data", "of_private"))
          and DP.load_m1("NQ", "2026-12-17", base=os.path.join(root2, "data", "of_private")) is not None)
    p = os.path.join(clone2, "ofx", "NQ", "2026-12", "NQ_2026-12-17_fp1.csv.gz")
    open(p, "ab").write(b"x")
    v2 = DP.verify(clone2)
    check("h4. a changed file is caught by the manifest check", not v2["ok"] and any("fp1" in b for b in v2["bad"]), v2["bad"])
    check("h5. report lists kinds, rows and the history contracts", any("NQ 03-26" in ln for ln in DP.report(v["manifest"])), DP.report(v["manifest"]))


# ------------------------------------------------------------------------------------------------ the real GitHub path (fake API)
def t_repo_api(tmp):
    calls = []
    repo = {"exists": False, "private": True, "owner": EX.OWNER}

    def api(method, path, body, token):
        calls.append((method, path, body))
        if path == "/user":
            return 200, {"login": "DCondax1-WQ"}
        if path == f"/repos/{EX.DATA_REPO}":
            if not repo["exists"]:
                return 404, {}
            return 200, {"private": repo["private"], "full_name": EX.DATA_REPO, "owner": {"login": repo["owner"]}}
        if path == "/user/repos" and method == "POST":
            repo["exists"] = True
            return 201, {}
        return 500, None
    c = Clock(SAT)
    ctx = mkctx(tmp, c, work=os.path.join(tmp, "w_api"), api=api, credential=lambda inter: ("ghp_" + "x" * 36, "gcm", ""))
    s = EX.load_state(ctx)
    st, why = EX.stage_auth(ctx, s)
    check("k1. sign-in: the saved credential + GitHub says it is the owner -> done (token in memory only)", st == "done" and ctx.token,
          (st, why))
    st, why = EX.stage_repo(ctx, s)
    post = [b for m, p, b in calls if m == "POST"]
    check("k2. missing repo -> created PRIVATE, then checked private", st == "done" and post and post[0]["private"] is True, (st, why, post))
    repo["private"] = False
    calls.clear()
    st, why = EX.stage_repo(ctx, s)
    check("k3. an existing PUBLIC repo -> refused, never 'fixed' by creating another", st == "fail" and "PUBLIC" in why
          and not any(m == "POST" for m, *_ in calls), (st, why))
    repo["private"], repo["owner"] = True, "someone-else"
    check("k4. a repo of another owner -> refused", EX.Ctx.visibility_ok(ctx)[0] is False)
    ctx2 = mkctx(tmp, c, work=os.path.join(tmp, "w_api2"), api=lambda m, p, b, t: (200, {"login": "other"}),
                 credential=lambda inter: ("ghp_" + "y" * 36, "gcm", ""))
    st, why = EX.stage_auth(ctx2, EX.load_state(ctx2))
    check("k5. signed in as another account -> refused, token dropped", st == "fail" and ctx2.token is None and "another" in why, (st, why))
    ctx3 = mkctx(tmp, c, work=os.path.join(tmp, "w_api3"), api=api, credential=lambda inter: (None, "", "none"))
    st, why = EX.stage_auth(ctx3, EX.load_state(ctx3))
    check("k6. no sign-in and not at the PC (hook) -> fail with the one step, no window opened", st == "fail" and "EXPORT_ALL.bat" in why, why)
    # k6b (12-21 17:15 ET on the PC): a DEAD saved sign-in (401) at the PC -> the window opens and the fresh one is used;
    # in the hidden hook the same dead one -> fail with the one step (no window)
    dead, fresh = "ghp_" + "d" * 36, "ghp_" + "f" * 36
    asked = []

    def cred(inter):
        asked.append(inter)
        return (fresh if inter else dead), "gcm", ""

    def api401(method, path, body, token):
        if path == "/user":
            return (200, {"login": EX.OWNER}) if token == fresh else (401, {})
        return api(method, path, body, token)
    ctx6 = mkctx(tmp, c, work=os.path.join(tmp, "w_api6b"), api=api401, credential=cred, interactive=True)
    st, why = EX.stage_auth(ctx6, EX.load_state(ctx6))
    check("k6b. dead saved sign-in AT the PC -> the GitHub window opens, the fresh sign-in is used -> done",
          st == "done" and ctx6.token == fresh and asked == [False, True], (st, why, asked))
    asked.clear()
    ctx7 = mkctx(tmp, c, work=os.path.join(tmp, "w_api6c"), api=api401, credential=cred)
    st, why = EX.stage_auth(ctx7, EX.load_state(ctx7))
    check("k6c. the same dead sign-in in the hidden hook -> fail with the one step, no window, no token kept",
          st == "fail" and "EXPORT_ALL.bat" in why and asked == [False] and ctx7.token is None, (st, why, asked))
    # k6d (12-22 20:30 ET on the PC: "GitHub said 0"): NO answer from GitHub is not a dead sign-in -> the saved one is
    # never rejected, no window, and the window says WHY (not a bare "(0)")
    asked.clear()
    rejected = []
    real_reject = EX._reject
    EX._reject = lambda ctx_, tok_: rejected.append(tok_)
    try:
        EX.NET_ERR["why"] = "SSLError: CERTIFICATE_VERIFY_FAILED"
        ctx8 = mkctx(tmp, c, work=os.path.join(tmp, "w_api6d"), api=lambda m, p, b, t: (0, None), credential=cred, interactive=True)
        st, why = EX.stage_auth(ctx8, EX.load_state(ctx8))
    finally:
        EX._reject = real_reject
    check("k6d. GitHub gives no answer (0) at the PC -> fail WITH the reason, sign-in kept (no reject), no window, no token",
          st == "fail" and "CERTIFICATE_VERIFY_FAILED" in why and "kept" in why and not rejected and asked == [False]
          and ctx8.token is None, (st, why, rejected, asked))
    # k6l-k6r (12-23 16:20 ET on the PC, hook run): GitHub refused the GCM sign-in and the export failed without trying the token
    # file the PC already has (engine/gh_auth, the "Olympus PC" token). Now: refused / another account -> the token file next.
    pat = "github_pat_" + "p" * 40
    tf_asked = []

    def tfile(val):
        def f():
            tf_asked.append(1)
            return val
        return f

    def api_tok(good_tok, user_st=None):
        def f(method, path, body, token):
            if path == "/user":
                if user_st is not None and token == good_tok:
                    return user_st
                return (200, {"login": EX.OWNER}) if token == good_tok else (401, {})
            return api(method, path, body, token)
        return f
    rejected = []
    EX._reject = lambda ctx_, tok_: rejected.append(tok_)
    try:
        for inter in (False, True):
            asked.clear()
            rejected.clear()
            cx = mkctx(tmp, c, work=os.path.join(tmp, f"w_tok_l{int(inter)}"), api=api_tok(pat), credential=cred,
                       token_file=tfile(pat), interactive=inter)
            sx = EX.load_state(cx)
            st, why = EX.stage_auth(cx, sx)
            check(f"k6l{'i' if inter else 'h'}. GCM sign-in refused (401) + token file OK ({'at the PC' if inter else 'hook'}) -> done "
                  "with the token file, no window, nothing rejected, no token in the words",
                  st == "done" and cx.token == pat and cx.token_src == "token" and sx["auth"]["src"] == "token"
                  and asked == [False] and not rejected and "token file" in why and pat not in why and dead not in why,
                  (st, why, asked, rejected))
        asked.clear()
        tf_asked.clear()
        cx = mkctx(tmp, c, work=os.path.join(tmp, "w_tok_m"), api=api_tok("nobody"), credential=cred, token_file=tfile(None))
        st, why = EX.stage_auth(cx, EX.load_state(cx))
        check("k6m. GCM refused + NO token file (hook) -> fail naming both sources tried and the one fix (sign in at the PC)",
              st == "fail" and cx.token is None and "GCM sign-in = refused 401" in why and "token file = none saved" in why
              and "EXPORT_ALL.bat" in why and tf_asked == [1] and len(why) <= 300 and dead not in why, why)
        cx = mkctx(tmp, c, work=os.path.join(tmp, "w_tok_n"), api=api_tok("nobody"), credential=cred, token_file=tfile(pat))
        st, why = EX.stage_auth(cx, EX.load_state(cx))
        check("k6n. GCM refused + token file refused too -> fail listing both refused, fix = renew the Olympus PC token",
              st == "fail" and cx.token is None and "GCM sign-in = refused 401" in why and "token file = refused 401" in why
              and "personal-access-tokens" in why and "GITHUB_TOKEN.bat" in why and pat not in why and len(why) <= 300, why)
        cx = mkctx(tmp, c, work=os.path.join(tmp, "w_tok_r"), api=lambda m, p_, b, t: (200, {"login": EX.OWNER if t == pat else "other"}),
                   credential=lambda inter: ("ghp_" + "o" * 36, "gcm-any", ""), token_file=tfile(pat))
        st, why = EX.stage_auth(cx, EX.load_state(cx))
        check("k6r. GCM sign-in is ANOTHER account + token file is the owner -> done with the token file",
              st == "done" and cx.token == pat and cx.token_src == "token", (st, why))
        # NO answer (0) is not a dead sign-in: never swap to the token file, never reject, the same words as before
        asked.clear()
        rejected.clear()
        tf_asked.clear()
        EX.NET_ERR["why"] = "SSLError: CERTIFICATE_VERIFY_FAILED"
        cx = mkctx(tmp, c, work=os.path.join(tmp, "w_tok_o"), api=lambda m, p_, b, t: (0, None), credential=cred,
                   token_file=tfile(pat), interactive=True)
        st, why = EX.stage_auth(cx, EX.load_state(cx))
        check("k6o. no answer (0) with a token file present -> the unchanged 'did not answer ... kept' words, token file never asked, "
              "no reject, no window", st == "fail" and why.startswith("GitHub did not answer this PC (SSLError") and "was kept" in why
              and not tf_asked and not rejected and asked == [False] and cx.token is None, (st, why, tf_asked, rejected, asked))
        rejected.clear()
        cx = mkctx(tmp, c, work=os.path.join(tmp, "w_tok_p"), api=api_tok(pat, user_st=(0, None)), credential=cred,
                   token_file=tfile(pat))
        st, why = EX.stage_auth(cx, EX.load_state(cx))
        check("k6p. GCM refused, then NO answer for the token file -> fail 'kept', not called a dead token, nothing rejected",
              st == "fail" and "did not answer" in why and "kept" in why and "CERTIFICATE_VERIFY_FAILED" in why and not rejected
              and cx.token is None and pat not in why, why)
    finally:
        EX._reject = real_reject
        EX.NET_ERR["why"] = ""
    # k6q: the token works but GitHub hides (404) / refuses (403) the private data repo -> said plainly (the token lacks access)
    posts = []

    def api_repo(code):
        def f(method, path, body, token):
            if path == "/user":
                return 200, {"login": EX.OWNER}
            if path == f"/repos/{EX.DATA_REPO}":
                return code, {"message": "Not Found"}
            if path == "/user/repos" and method == "POST":
                posts.append(1)
                return 403, {"message": "Resource not accessible by personal access token"}
            return 500, None
        return f
    for code in (404, 403):
        posts.clear()
        cx = EX.Ctx(root=ROOT, work=os.path.join(tmp, f"w_tok_q{code}"), nt=None, say=lambda t: None, api=api_repo(code),
                    credential=lambda inter: (pat, "token", ""))
        sq = EX.load_state(cx)
        a = EX.stage_auth(cx, sq)
        r = EX.stage_repo(cx, sq)
        v = cx.visibility_ok()
        check(f"k6q{code}. token works but the data repo answers {code} -> plain 'the Olympus PC token lacks access to olympus-data' "
              "+ where to add it (stage and the pre-push check)",
              a[0] == "done" and r[0] == "fail" and "lacks access to olympus-data" in r[1] and "personal-access-tokens" in r[1]
              and str(code) in r[1] and v[0] is False and "lacks access" in v[1] and (posts == [1]) == (code == 404)
              and len(r[1]) <= 300, (a, r, v, posts))
    # k6e: Python's own request gets no answer -> Windows' curl is asked; the token is in a header FILE, never in the command
    seen = {}
    real_u, real_c = EX._urllib_api, EX._CURL

    def fake_curl(cmd):
        seen["cmd"] = list(cmd)
        h = [a for a in cmd if a.startswith("@") and a.endswith("h.txt")]
        seen["hdr"] = open(h[0][1:], encoding="ascii").read() if h else ""
        return 0, b"200", b"", json.dumps({"login": EX.OWNER}).encode()
    EX._urllib_api = lambda *a, **k: (0, None, "URLError: SSL CERTIFICATE_VERIFY_FAILED")
    EX._CURL = fake_curl
    try:
        tok = "ghp_" + "c" * 36
        st, j = EX._http_api("GET", "/user", None, tok)
        hdr_dir = os.path.dirname([a for a in seen["cmd"] if a.endswith("h.txt")][0][1:])
        check("k6e. no answer to Python -> curl answers 200 with the owner; the token only in the header file (gone after), never in the command",
              st == 200 and (j or {}).get("login") == EX.OWNER and tok not in " ".join(seen["cmd"]) and tok in seen["hdr"]
              and not os.path.exists(hdr_dir), (st, j, seen.get("cmd")))
        EX._CURL = lambda cmd: (7, b"000", b"curl: (7) Failed to connect to api.github.com port 443", b"")
        st, j = EX._http_api("GET", "/user", None, tok)
        check("k6f. curl gets no answer either -> 0, and NET_ERR names both reasons (no token in it)",
              st == 0 and "CERTIFICATE_VERIFY_FAILED" in EX.NET_ERR["why"] and "Failed to connect" in EX.NET_ERR["why"]
              and tok not in EX.NET_ERR["why"], EX.NET_ERR)
        EX._CURL = lambda cmd: (0, b"401", b"", b'{"message": "Bad credentials"}')
        st, j = EX._http_api("GET", "/user", None, tok)
        check("k6g. curl answers 401 -> 401 passed on (a real dead sign-in), NET_ERR cleared", st == 401 and EX.NET_ERR["why"] == "", (st, j))
    finally:
        EX._urllib_api, EX._CURL = real_u, real_c
        EX.NET_ERR["why"] = ""
    # k6h-k6k (12-22 21:50 ET on the PC): `git credential fill` found the saved sign-in WITHOUT a user name, the export's own
    # fill (username=dcondax1-wq) did not -> "No GitHub sign-in on this PC yet". Second try without the name, used only after
    # GitHub says the login IS the owner; another account's sign-in is never used and never wiped.
    import engine.heartbeat as HB
    real_run = HB._run_cmd
    calls = []

    class _R:
        def __init__(self, rc, out=b""):
            self.returncode, self.stdout, self.stderr = rc, out, b""

    def fake_run(saved_named):
        def run(cmd, inp=b"", timeout=60, env=None, **k):
            calls.append((cmd[-1], inp.decode()))
            if cmd[-1] == "fill":
                named = "username=" in inp.decode()
                if named and not saved_named:
                    return _R(1)
                return _R(0, b"protocol=https\nhost=github.com\nusername=x\npassword=ghp_" + b"q" * 36 + b"\n")
            return _R(0)
        return run
    try:
        HB._run_cmd = fake_run(saved_named=False)
        cx = EX.Ctx(root=ROOT, work=os.path.join(tmp, "w_api7"), nt=None, say=lambda t: None)
        tok, src, _w = EX.credential(cx, False)
        check("k6h. sign-in saved without the user name -> found by the second fill (gcm-any)", tok and src == "gcm-any", (src, calls))
        calls.clear()
        cx = EX.Ctx(root=ROOT, work=os.path.join(tmp, "w_api8"), nt=None, say=lambda t: None,
                    api=lambda m, path, *a, **k: (200, {"login": EX.OWNER}))
        st8 = {}
        r = EX.stage_auth(cx, st8)
        appr = [i for c_, i in calls if c_ == "approve"]
        check("k6i. gcm-any + GitHub says it is the owner -> done, kept under the owner's name (approve), never rejected",
              r[0] == "done" and appr and ("username=" + EX.OWNER) in appr[0] and not [1 for c_, _ in calls if c_ == "reject"],
              (r, calls))
        calls.clear()
        cx = EX.Ctx(root=ROOT, work=os.path.join(tmp, "w_api9"), nt=None, say=lambda t: None,
                    api=lambda m, path, *a, **k: (200, {"login": "someone-else"}))
        r = EX.stage_auth(cx, {})
        check("k6j. gcm-any is ANOTHER GitHub account -> fail, token dropped, nothing approved or rejected",
              r[0] == "fail" and "another GitHub account" in r[1] and cx.token is None
              and not [1 for c_, _ in calls if c_ in ("approve", "reject")], (r, calls))
        calls.clear()
        HB._run_cmd = fake_run(saved_named=True)
        cx = EX.Ctx(root=ROOT, work=os.path.join(tmp, "w_api10"), nt=None, say=lambda t: None)
        tok, src, _w = EX.credential(cx, False)
        check("k6k. sign-in saved under the owner's name -> gcm, one fill only", src == "gcm" and len(calls) == 1, (src, calls))
    finally:
        HB._run_cmd = real_run
    e = mkctx(tmp, c, work=os.path.join(tmp, "w_api4"), remote_url=os.path.join(tmp, "some_remote.git"))
    e.token = "ghp_" + "z" * 36
    env = e.git_env()
    vals = " ".join(v for k, v in env.items() if k.startswith("GIT_CONFIG_VALUE_"))
    check("k7. a test / non-GitHub remote never gets the token header", "Authorization" not in vals)
    e2 = EX.Ctx(root=ROOT, work=os.path.join(tmp, "w_api5"), nt=None, now=c.now, say=lambda t: None)
    e2.token = "ghp_" + "z" * 36
    env = e2.git_env()
    keys = {env[k]: env.get("GIT_CONFIG_VALUE_" + k.split("_")[-1]) for k in env if k.startswith("GIT_CONFIG_KEY_")}
    hdr = [k for k in keys if k.endswith(".extraHeader")]
    check("k8. the real remote: the token goes ONLY as an extraHeader scoped to olympus-data, in the environment, prompts off",
          hdr and all("olympus-data" in k for k in hdr) and env["GIT_TERMINAL_PROMPT"] == "0" and env["GCM_INTERACTIVE"] == "never"
          and env["GIT_COMMITTER_EMAIL"] == EX.BOT_MAIL, hdr)
    check("k9. visibility cannot be skipped: the real remote without an API answer = not ok",
          EX.Ctx(root=ROOT, work=os.path.join(tmp, "w_api6"), nt=None, say=lambda t: None, api=lambda *a: (0, None)).visibility_ok()[0] is False)


# ------------------------------------------------------------------------------------------------ i. the rest
def t_misc(tmp):
    check("i1. scrub: Windows / home paths lose the user name",
          "<user>" in EX.scrub(r"C:\Users\Owner Name\Documents\x") and "Owner" not in EX.scrub(r"C:\Users\OwnerName\x")
          and "/home/<user>" in EX.scrub("/home/someone/x"))
    c = Clock(SAT)
    ctx = mkctx(tmp, c, work=os.path.join(tmp, "w_i"), nt=None, credential=lambda inter: (None, "", "none"))
    with EX.Lock(ctx) as a:
        res = EX.run(ctx)
    check("i2. one run at a time: a second run while the first holds the lock does nothing", a.ok and res.get("busy"), res)
    res = EX.run(ctx)
    check("i3. the hook never starts before the owner's click", res.get("not_clicked"), res)
    ctx.interactive = True
    res = EX.run(ctx)
    s = EX.load_state(ctx)
    tiny = json.load(open(os.path.join(ctx.work, "tiny.json")))
    check("i4. a click with no sign-in and no NinjaTrader: every stage has a plain status; tiny line <= 120 B",
          set(EX.STAGES) <= set(s["stages"]) and len(json.dumps({k: tiny[k] for k in tiny if k != "t"}, separators=(",", ":"))) <= 120
          and tiny.get("e", "").startswith("auth"), (s["stages"], tiny))
    words = "\n".join(EX.summary_words(s))
    check("i5. the window's words: what failed and the one thing to do", "The one thing to do" in words and "GitHub sign-in" in words, words)
    from engine import export_hook as H
    w = os.path.join(tmp, "w_hook")
    os.makedirs(w, exist_ok=True)
    started = []
    env1 = {"LE_EXPORT_ALL": "1"}
    check("i6. hook: not clicked -> no child", H.maybe_run(now=SAT, env=env1, work=w, spawn_fn=lambda w_: started.append(1) or 11) is None)
    check("i6b. the cloud's go file stands in for the click (and only it)", H.due(SAT, {}, {}, go=True)[0] and not H.due(SAT, {}, {})[0]
          and not H.due(TUE_10, {}, {}, go=True)[0])
    gor = os.path.join(tmp, "gor")
    os.makedirs(os.path.join(gor, "config"), exist_ok=True)
    json.dump({"go": True}, open(os.path.join(gor, "config", "export_all_go.json"), "w"))
    check("i6c. remote_go reads config/export_all_go.json {go: true} only", H.remote_go(gor) and not H.remote_go(tmp))
    json.dump({"clicked": 1, "stages": {}}, open(os.path.join(w, "state.json"), "w"))
    check("i7. hook: inside 01:50-16:00 ET -> no child", H.maybe_run(now=TUE_10, env=env1, work=w, spawn_fn=lambda w_: 11) is None)
    check("i8. hook: LE_EXPORT_ALL=0 -> no child", H.maybe_run(now=SAT, env={"LE_EXPORT_ALL": "0"}, work=w, spawn_fn=lambda w_: 11) is None)
    pid = H.maybe_run(now=SAT, env=env1, work=w, spawn_fn=lambda w_: 4242)
    check("i9. hook: clicked + evening -> one child", pid == 4242)
    check("i10. hook: not again within 55 minutes", H.maybe_run(now=SAT + 600, env=env1, work=w, spawn_fn=lambda w_: 4243) is None)
    H.finished({}, work=w)
    check("i11. hook: an hour later -> the next child", H.maybe_run(now=SAT + 3400, env=env1, work=w, spawn_fn=lambda w_: 4244) == 4244)
    from tools import pc_report as PR
    snap = {"t": SAT, "ex": {"t": SAT, "s": "hist", "p": 42, "q": 1, "v": "VALIDATED"}}
    out = {}
    try:
        built = PR.core_payload(snap) if hasattr(PR, "core_payload") else None
    except Exception:  # noqa: BLE001
        built = None
    src = open(os.path.join(ROOT, "tools", "pc_report.py"), encoding="utf-8").read()
    check("i12. pc_report: 'ex' read from data/export_all_tiny.json, in the core keys, cut first, put back last",
          '"ex"' in src and 'export_all_tiny.json' in src and 'lambda o: o.pop("ex", None)' in src and 'put(out, "ex"' in src, built)
    from engine import trade_home as th
    hit = [x for x in th.MORE_TOOLS if x[2] == "tools/bat/EXPORT_ALL.bat"]
    check("i13. menu M -> 55 opens tools/bat/EXPORT_ALL.bat", hit and hit[0][0] == "55", hit)
    raw = open(os.path.join(ROOT, "tools", "bat", "EXPORT_ALL.bat"), "rb").read()
    check("i14. EXPORT_ALL.bat: ASCII, CRLF, runs export_all.py run --interactive", raw.decode("ascii") and b"\n" not in raw.replace(b"\r\n", b"")
          and b"tools\\export_all.py run --interactive" in raw)
    bad = ("engine.live", "engine.ninjatrader", "engine.lit_live", "engine.tradovate", "engine.second", "engine.account_b", "engine.combo25",
           "engine.golive", "engine.atlas_exec", "engine.multi_account")
    for f in ("tools/export_all.py", "engine/export_hook.py", "tools/data_pull_private.py"):
        s_ = open(os.path.join(ROOT, f), encoding="utf-8").read()
        hits = [b for b in bad if b in s_ or f"import {b.split('.')[-1]}" in s_]
        check(f"i15. {f}: no trading import, never names NinjaTrader's incoming folder in code", not hits
              and "\"incoming\"" not in s_ and "'incoming'" not in s_, hits)
    gi = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
    check("i16. market data stays out of the public repo (.gitignore)", all(x in gi for x in ("data/export_all/", "data/nt_hist/", "data/nt_hist_es/", "data/nt_hist_gc/", "data/nt_hist_cl/",
                                                                                               "data/private/", "data/of_private/", "data/export_all_tiny.json")))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="exportall_t_")
    try:
        for f in (t_gates, t_request, t_install, t_install2, t_hist, t_gold, t_of, t_push, t_repo_api, t_misc):
            try:
                f(tmp)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
                check(f"{f.__name__} ran without an exception", False)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ok = all(RES)
    print(f"\n{sum(RES)}/{len(RES)} passed" + ("" if ok else "  FAILURES"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
