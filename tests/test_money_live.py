"""MONEY LIVE (day-1218-moneylive; the lead: the Goals / Payday / Money plan pages still played the 50K eval from Nov 17's hand-typed
"$3,807 to pass, $1,025 of room" while the board said $1,544 / $1,377). Offline: fake boards, temp files, no Monte Carlo run.

  a. the Nov 17 hole never comes back: no money tool carries the old 50K / ATLAS numbers as code (AST: numbers and string
     pieces, docstrings and comments excepted), and no seat state is typed in at import (payday_plan.ZL, money_plan.ZLARIOR, ...
     are None until a run reads the board)
  b. the money tools read the BOARD's numbers (tools/money/acct_now.py = tools/board.gather): payday_plan's seats, money_plan's
     "now" rows + seats and the Goals page's "now" rows + "needs $X with $Y of room" words carry exactly a fake board's numbers,
     labelled with where + when; ATLAS funded from $0 (MFFU's way); a missing number is refused, never made up; the session
     count is worked out from the eval's start (Dec 18 = 43 sessions done on the 50K, Thanksgiving skipped)
  c. the board when the PC is silent past ntfy's 12 hours: the PC's last report (research/lab/last_report.json) fills the
     accounts with no PC number, labelled; only when the read uses its own sources; a future-dated row is ignored; the file is
     written only with NEWER PC numbers, names / numbers only (no account id); the "pr" room fills a lifecycle row
  d. the built pages agree with the board: no Nov 17 numbers in payday / plan / goals; each states where its numbers are from;
     when a page was built from the report the board shows now, its 50K numbers are the board's to the cent

    python -X utf8 -m tests.test_money_live
"""
from __future__ import annotations

import ast
import json
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools", "money")):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ["LE_PR_NO_NET"] = "1"

RES: list = []
MONEY = os.path.join(ROOT, "tools", "money")
BIZ = os.path.join(ROOT, "tools", "web_public", "business")
LAB = os.path.join(ROOT, "research", "lab")
GUARDED = ("acct_now.py", "money_plan.py", "payday_plan.py", "goals_build.py", "lit_two_evals.py", "fleet_plan.py", "fleet_months.py")
# the Nov 17 / 18 hand-typed holes: Zlarior 50K $49,192.78 (floor $48,168.20) = $3,807.22 to go, $1,024.58 room; ATLAS $24,887, -$113
OLD_NUMS = {3807, 3807.22, 1025, 1024.58, 49193, 49192.78, 48168.2, 24887, -113}
OLD_TEXT = ("3,807", "1,025", "49,193", "49,192", "24,887")


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:600]}"), flush=True)


def _code_constants(path):
    """(numbers, strings) in a module's code: every Constant except docstrings (comments are not in the tree) and the dated
    replay boards (payday_plan.ASOF: `--asof 2026-11-23` re-makes that night's run; dated, never a default)."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                docs.add(id(first.value))
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ASOF" for t in node.targets):
            docs.update(id(x) for x in ast.walk(node.value))
    nums, strs = [], []
    for node in ast.walk(tree):
        if id(node) in docs:
            continue
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) \
                and isinstance(node.operand.value, (int, float)) and not isinstance(node.operand.value, bool):
            nums.append((-node.operand.value, node.lineno))
        elif isinstance(node, ast.Constant) and id(node) not in docs:
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                nums.append((node.value, node.lineno))
            elif isinstance(node.value, str):
                strs.append((node.value, node.lineno))
    return nums, strs


def a_no_typed_hole():
    bad = []
    for f in GUARDED:
        nums, strs = _code_constants(os.path.join(MONEY, f))
        bad += [(f, ln, v) for v, ln in nums if v in OLD_NUMS]
        bad += [(f, ln, s[:60]) for s, ln in strs if any(t in s for t in OLD_TEXT)]
    check("a. no money tool carries the Nov 17 hole as code ($3,807 to go / $1,025 room / $49,193 / ATLAS $24,887, -$113)", not bad, bad)
    import importlib
    import payday_plan as PD
    import money_plan as MP
    import fleet_plan as FP
    PD, MP, FP = importlib.reload(PD), importlib.reload(MP), importlib.reload(FP)
    st = {"payday_plan": (PD.TODAY, PD.START, PD.ZL, PD.N25, PD.N25_S0, PD.A25_STATE), "money_plan": (MP.TODAY, MP.START, MP.ZLARIOR,
          MP.N25_HOLE, MP.N25_S0, MP.A25_STATE, MP.NOW), "fleet_plan": (FP.START, FP.ZLARIOR)}
    check("a. no seat state is typed in at import (payday_plan / money_plan / fleet_plan: None until a run reads the board)",
          all(v is None for vs in st.values() for v in vs) and MP.R25_JOIN == 0, st)


T = time.time() - 120                      # a fake PC post 2 minutes old: "PC live"


def fake_board(t=T, age=120.0, drop=()):
    rows = [
        {"key": "zlarior", "name": "Zlarior", "plan": "MFFU Builder 50K", "stage": "eval", "balance": 51234.56, "room": 1111.11,
         "floor": 50123.45, "to_pass": 1765.44},
        {"key": "atlas", "name": "ATLAS", "plan": "MFFU Builder 25K (funded)", "stage": "funded", "balance": 25400.0, "room": 700.0,
         "floor": 24700.0},
        {"key": "fresh25", "name": "Zlarior 25K #2", "plan": "MFFU Builder 25K", "stage": "eval", "balance": 25250.0, "room": 600.0,
         "floor": 24650.0, "to_pass": 1250.0},
        {"key": "rapid1", "name": "Rapid EOD 25K", "plan": "MFFU Rapid EOD 25K", "stage": "eval", "balance": 25100.0, "room": 900.0,
         "to_pass": 1400.0}]
    for r in rows:
        r.update(src="PC live", src_t=t, age_s=age)
    return {"accounts": [r for r in rows if r["key"] not in drop], "pc": {"t": t, "stale": False}}


def b_tools_read_the_board():
    import acct_now as AN
    import payday_plan as PD
    import money_plan as MP
    import goals_build as G
    check("b. session counts from each eval's start, Thanksgiving skipped: the 50K has 43 sessions done before Dec 18, the 25K #2 21",
          AN.session_count("zlarior", "2026-12-18") == 43 and AN.session_count("fresh25", "2026-12-18") == 21
          and AN.session_count("zlarior", "2026-12-07") == 34,
          (AN.session_count("zlarior", "2026-12-18"), AN.session_count("fresh25", "2026-12-18")))
    b = fake_board()
    cur = AN.read(board=b)
    z = cur["rows"]["zlarior"]
    check("b. acct_now: the board's numbers as they are, labelled 'PC live' (a 2-minute-old post)",
          (z["balance"], z["room"], z["to_pass"], z["kind"], z["label"]) == (51234.56, 1111.11, 1765.44, "live", "PC live"), z)
    st = PD.live_state(b, "2026-12-21")
    s = AN.session_count("zlarior", "2026-12-21")
    check("b. payday_plan: Zlarior 50K / 25K #2 holes = the board's room + $ to pass, ATLAS from $0 with the PC's room",
          st.get("zl") == {"room": 1111.11, "to_go": 1765.44, "session": s} and st.get("n25", {}).get("to_go") == 1250.0
          and st.get("n25", {}).get("room") == 600.0 and st["a25"]["bal"] == 400.0 and st["a25"]["room"] == 700.0
          and st.get("asof") == "PC live" and not st.get("missing"), st)
    keep = (PD.TODAY, PD.START, PD.ZL, PD.N25, PD.N25_S0, PD.A25_STATE, PD.KEYS, PD.ASOF_LABEL, dict(PD.BASE))
    try:
        note = PD.apply_live(st, "2026-12-21")
        ss = PD.start_state()
        check("b. payday_plan: the run's start state + note say the board's numbers and where they are from",
              ss["Z50"] == st["zl"] and ss["A25"]["bal"] == 400.0 and "PC live" in note and "Zlarior 50K $51,235" in note
              and "ATLAS 25K $400 (funded, from $0)" in note and "run a little late" in note, (ss, note))
    finally:
        PD.TODAY, PD.START, PD.ZL, PD.N25, PD.N25_S0, PD.A25_STATE, PD.KEYS, PD.ASOF_LABEL = keep[:8]
        PD.BASE.clear()
        PD.BASE.update(keep[8])
    keep = (MP.TODAY, MP.START, MP.ZLARIOR, MP.N25_HOLE, MP.N25_S0, MP.A25_STATE, MP.NOW, MP.ASOF_LABEL)
    try:
        MP.use(board=b)
        now = {r["key"]: r for r in MP.NOW}
        check("b. money_plan: the seats + the page's 'now' rows = the board (50K $51,234.56, $1,765.44 to pass, $1,111.11 room; "
              "ATLAS $400 profit from $0), each row with its source",
              MP.ZLARIOR == st["zl"] | {"session": AN.session_count("zlarior", MP.START)} and MP.A25_STATE["bal"] == 400.0
              and (now["Z50"]["balance"], now["Z50"]["to_pass"], now["Z50"]["room"], now["Z50"]["asof"]) == (51234.56, 1765.44, 1111.11, "PC live")
              and now["A25"]["balance"] == 400.0 and now["A25"]["from_zero"] and now["N25"]["to_pass"] == 1250.0
              and now["R25"]["balance"] == 25100.0 and MP.START == AN.start_day(cur["t"]), (MP.ZLARIOR, now))
        e = MP.n25_now()
        check("b. money_plan: the 25K #2's eval starts at its board hole ($250 up, floor $600 under, not a fresh $25,000 eval)",
              abs(e.bal - 250.0) < 1e-6 and abs(e.bal - e.floor - 600.0) < 1e-6, (e.bal, e.floor))
        raised = ""
        try:
            MP.use(board=fake_board(drop=("zlarior",)))
        except RuntimeError as x:
            raised = str(x)
        check("b. money_plan: no Zlarior 50K number on the board = refused (never a made-up start)", "Zlarior 50K" in raised, raised)
    finally:
        MP.TODAY, MP.START, MP.ZLARIOR, MP.N25_HOLE, MP.N25_S0, MP.A25_STATE, MP.NOW, MP.ASOF_LABEL = keep
    rows = {r["key"]: r for r in b["accounts"]}
    money = json.load(open(G.MONEY, encoding="utf-8")) if os.path.exists(G.MONEY) else None
    doc = G.build(offline=True, today="2026-12-18", rows=rows, pc={"stale": False}, money=money)
    nw = {r[0]: r[1] for r in doc["now"]}
    lad = {m["id"]: m for m in doc["ladder"]}
    z50 = next((v for k, v in nw.items() if k.startswith("Zlarior (")), "")
    atl = next((v for k, v in nw.items() if k.startswith("ATLAS")), "")
    check("b. goals: 'where you are now' = the board ($51,234.56, $1,765.44 to pass, $1,111.11 of room [PC live]); ATLAS as its "
          "profit from $0 with the board's payout line",
          "$51,234.56, $1,765.44 to pass, $1,111.11 of room [PC live]" in z50 and atl.startswith("$400 profit")
          and "First payout: $250 at $1,350 ($950 to go)" in atl, (z50, atl))
    check("b. goals: the 50K milestone says the board's hole ('Needs $1,765.44 more with $1,111.11 of room (PC live)'), the "
          "Rapid EOD 25K buy is done once the PC reports it",
          "Needs $1,765.44 more with $1,111.11 of room (PC live)" in lad.get("z50_pass", {}).get("detail", "")
          and lad.get("buy_r25", {}).get("status") == "done", (lad.get("z50_pass"), lad.get("buy_r25", {}).get("status")))
    rows2 = {k: v for k, v in rows.items() if k != "zlarior"}
    doc2 = G.build(offline=True, today="2026-12-18", rows=rows2, pc={"stale": True}, money=money)
    det = {m["id"]: m for m in doc2["ladder"]}.get("z50_pass", {}).get("detail", "")
    check("b. goals: no 50K numbers on the board = no 'needs $X' words at all (nothing made up)", "Needs $" not in det and det, det)


def c_board_last_report():
    import board as BD
    from engine import board_events as B
    tmp = tempfile.mkdtemp(prefix="lastrep_")
    path = os.path.join(tmp, "last_report.json")
    b = fake_board(t=T - 50000, age=50000.0)
    b["accounts"].append({"key": "blitz", "name": "BLITZ", "balance": 1.0, "src": "PC live", "src_t": T - 50000})
    b["accounts"].append({"key": "plan_only", "name": "x", "balance": 2.0, "src": "PLAN (owner, Nov 17)"})
    r1 = BD.save_last_report(b, path)
    doc = json.load(open(path, encoding="utf-8"))
    raw = json.dumps(doc)
    check("c. save: the PC's rows only (no hidden bot, no plan row), names + numbers only (no account id field)",
          r1["saved"] and sorted(doc["rows"]) == ["atlas", "fresh25", "rapid1", "zlarior"]
          and all(set(v) <= set(BD.LAST_FIELDS) | {"t"} for v in doc["rows"].values()) and "blitz" not in raw.lower(), (r1, doc))
    r2 = BD.save_last_report(fake_board(t=T - 60000, age=60000.0), path)
    r3 = BD.save_last_report(fake_board(t=T - 40000, age=40000.0, drop=("rapid1",)), path)
    doc3 = json.load(open(path, encoding="utf-8"))
    check("c. save: an older report is not kept; a newer one replaces the whole set (an account the PC dropped does not linger)",
          not r2["saved"] and r3["saved"] and sorted(doc3["rows"]) == ["atlas", "fresh25", "zlarior"], (r2, r3, sorted(doc3["rows"])))
    lk = BD.last_report(path, now=T)
    fut = BD.last_report(path, now=T - 50000)
    check("c. read: the rows with their time; a row from the future (a clock / copy mistake) is never used",
          lk and lk["rows"]["zlarior"]["room"] == 1111.11 and fut is None, (lk, fut))
    g = BD.gather(offline=True, now=int(T), last=lk)
    rows = {r["key"]: r for r in g.get("accounts") or []}
    z = rows.get("zlarior") or {}
    check("c. gather (its own sources, PC silent): the 50K shows the PC's last report, labelled, with its time, and a note says so",
          (z.get("balance"), z.get("room"), z.get("to_pass"), z.get("src")) == (51234.56, 1111.11, 1765.44, "PC last report")
          and any("last report" in n for n in g["sources"]["notes"]), (z, g["sources"]["notes"]))
    txt = "\n".join(BD.lines(g, now=int(T)))
    check("c. board.py read says the PC is silent and the accounts are its last report, not live numbers",
          "PC silent here" in txt and "last report" in txt, txt[:500])
    g2 = BD.gather(hb={"present": False, "reason": "test"}, offline=True, now=int(T))
    z2 = {r["key"]: r for r in g2.get("accounts") or []}.get("zlarior") or {}
    check("c. a caller that passes its own sources gets exactly those (no last report mixed in)",
          not str(z2.get("src") or "").startswith("PC"), z2)
    plan = B.plan().get("accounts")
    lite = {"t": T, "life": {"acc": {"x:b25k_2": {"bal": 25338.18, "stage": "eval", "label": "Zlarior 25K #2"}}},
            "mf": {"t": T, "a": [{"id": "b25k_2", "nm": "Zlarior 25K #2"}]}, "nt": {"t": T, "a": [["0000", "b25k_2", "F", 0, 25338, 0, None]]},
            "pr": {"v": 1, "a": [{"nm": "Zlarior 25K #2", "s": "eval", "rm": 457, "ps": 1162}]}}
    lv = BD.lite_live(lite, plan)
    f = lv.get("fresh25") or {}
    check("c. a lifecycle row gets its room from the same post's 'pr' line (the 25K #2: $457 of room, floor $24,881.18; was '-')",
          f.get("balance") == 25338.18 and f.get("room") == 457.0 and f.get("floor") == 24881.18, f)


def _usd(v):
    v = float(v)
    body = f"{abs(v):,.2f}" if abs(v - round(v)) >= 0.005 else f"{abs(round(v)):,}"
    return ("-$" if v < 0 else "$") + body


def d_pages_agree():
    import acct_now as AN
    files = {"business/plan.json": os.path.join(BIZ, "plan.json"), "business/payday.json": os.path.join(BIZ, "payday.json"),
             "business/goals.json": os.path.join(BIZ, "goals.json"), "research/lab/payday_plan.json": os.path.join(LAB, "payday_plan.json"),
             "research/lab/money_plan.json": os.path.join(LAB, "money_plan.json")}
    raw = {k: open(p, encoding="utf-8").read() for k, p in files.items() if os.path.exists(p)}
    goals, plan = json.loads(raw.get("business/goals.json", "{}")), json.loads(raw.get("business/plan.json", "{}"))
    now = {r.get("key"): r for r in plan.get("now") or []}
    bad = [k for k, t in raw.items() if any(s in t for s in ("$3,807", "$1,025 of room", "~$1,025", "$49,193", "$27,100 balance"))]
    z = now.get("Z50") or {}
    bad += ["plan.json now Z50 = Nov 18's"] if (z.get("to_pass"), z.get("room")) == (3807, 1025) else []
    check("d. no page carries the Nov 17 50K numbers ($3,807 to pass / $1,025 of room / $49,193) any more", not bad, bad)
    pd = json.loads(raw.get("research/lab/payday_plan.json", "{}"))
    mp = json.loads(raw.get("research/lab/money_plan.json", "{}"))
    check("d. each says where its numbers are from: payday + money plan (asof + start_state), plan.json now rows, goals sources",
          pd.get("asof") and pd.get("start_state", {}).get("Z50") and mp.get("asof") and mp.get("start_state", {}).get("Z50")
          and all(r.get("asof") for r in plan.get("now") or []) and plan.get("asof")
          and any("tools/board.py gather (" in s for s in goals.get("sources") or []),
          (pd.get("asof"), mp.get("asof"), [r.get("asof") for r in plan.get("now") or []], goals.get("sources")))
    cur = AN.read(offline=True)
    zr = cur["rows"].get("zlarior") or {}
    same, diff = [], []
    for nm, doc in (("payday_plan.json", pd), ("money_plan.json", mp)):
        if not doc.get("start"):
            continue
        st = AN.sim_state(cur, doc["start"])
        if st.get("asof") == doc.get("asof"):
            same.append(nm)
            ss = doc.get("start_state") or {}
            if ss.get("Z50") != st.get("zl") or {k: v for k, v in (ss.get("A25") or {}).items()} != {k: v for k, v in st["a25"].items() if k != "cyc"}:
                diff.append((nm, ss.get("Z50"), st.get("zl"), ss.get("A25"), st.get("a25")))
    zt = next((r[1] for r in goals.get("now") or [] if str(r[0]).startswith("Zlarior (")), "")
    if zr.get("label") and f"[{zr['label']}]" in zt:
        same.append("goals.json")
        want = f"{_usd(zr['balance'])}, {_usd(zr['to_pass'])} to pass, {_usd(zr['room'])} of room"
        if want not in zt:
            diff.append(("goals.json", zt, want))
        det = {m["id"]: m for m in goals.get("ladder") or []}.get("z50_pass", {}).get("detail", "")
        if f"Needs {_usd(zr['to_pass'])} more with {_usd(zr['room'])} of room" not in det:
            diff.append(("goals.json z50_pass", det[:200]))
    if (now.get("Z50") or {}).get("asof") == zr.get("label"):
        same.append("plan.json")
        if (now["Z50"].get("balance"), now["Z50"].get("to_pass"), now["Z50"].get("room")) != (zr.get("balance"), zr.get("to_pass"), zr.get("room")):
            diff.append(("plan.json", now["Z50"], zr))
    print(f"   (built from the report the board shows now: {', '.join(same) or 'none'}; the board: {zr.get('label')})")
    check("d. a page built from the report the board shows now has the board's 50K numbers to the cent (seats, now rows, needs $X)",
          not diff, diff)


def main() -> int:
    for f in (a_no_typed_hole, b_tools_read_the_board, c_board_last_report, d_pages_agree):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            import traceback
            traceback.print_exc()
            check(f"{f.__name__} raised", False, f"{e.__class__.__name__}: {e}")
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
