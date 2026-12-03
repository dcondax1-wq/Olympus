"""NINJATRADER TRUTH in the PC's core post (day-nttruth 2026-12-01; owner 11-30: the phone said "IN TRADE · SHORT · +$420 open" and
"$0 today" while NinjaTrader was flat and he was up ~$1,100). engine/nt_truth.tiny + tools/pc_report.py key "nt".

  a. rows: FLAT file + fresh row = "F" with today's realized $; a SHORT file = "S1" with its unrealized $; money open with no
     position file = None (never a made-up side); a stale row with no file = None; position-file-only account = dt None
  b. masking: never the full NinjaTrader name, only the last 4 digits; no digits + no PC id = left out; Sim / Playback left out
  c. ids: the PC account id from live.json broker_account / ATLAS's account B, also by the last 4 digits
  d. size: <= MAX_BYTES, at most MAX_ROWS rows; no folder / empty folder = None
  e. pc_report: gather's nt_folder -> full()["nt"]; the core post keeps it through the privacy pass; a hand-made snap (no nt_folder)
     never reads NinjaTrader; _fit_core leans it (ages, then cash), drops it only after the accounts block, the last-resort core keeps it;
     fingerprint / core_sig move on a NinjaTrader position change, not on its unrealized $
Run: python -X utf8 -m tests.test_nt_truth
"""
from __future__ import annotations

import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import nt_truth as N  # noqa: E402
from tools import pc_report as P  # noqa: E402

RESULTS = []
NOW = 1_795_800_000


def check(name, cond, info=""):
    RESULTS.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   -> {info!r}"[:500]))


def make_folder(td, rows, files):
    os.makedirs(os.path.join(td, "le_feed"), exist_ok=True)
    os.makedirs(os.path.join(td, "outgoing"), exist_ok=True)
    with open(os.path.join(td, "le_feed", "accounts.csv"), "w", encoding="utf-8") as fh:
        fh.write("name,time,cash,realized,unrealized,netliq\n")
        for r in rows:
            fh.write(",".join("" if x is None else str(x) for x in r) + "\n")
    for name, text in files.items():
        with open(os.path.join(td, "outgoing", name), "w", encoding="utf-8") as fh:
            fh.write(text)
    return td


A50, A25, AF, AR = "MFFUEVAL50K118812", "MFFUBLD25K00003345", "MFFUFUND7350", "RAPIDX77441"


def folder_case(td):
    rows = [(A50, NOW - 20, 51120.4, 1120.4, 0, ""),            # flat, up $1,120 today (the 11-30 case)
            (A25, NOW - 20, 25010.0, 0, 210.2, ""),            # short 1, +$210 open
            (AF, NOW - 20, 25401.0, 0, -35.0, ""),              # money open, NO position file: side unknown
            (AR, NOW - 4000, 24995.2, 0, 0, ""),                # stale row, no file
            ("Sim101", NOW - 20, 100000, 0, 0, ""),             # never posted
            ("Practice", NOW - 20, 25000, 0, 0, "")]            # no digits, no PC id: never posted
    files = {f"MNQ 12-26 Globex_{A50}_Position.txt": "FLAT;0;0",
             f"MNQ 12-26 Globex_{A25}_Position.txt": "SHORT;1;25020.25",
             "MNQ 12-26 Globex_Sim101_Position.txt": "LONG;3;25000",
             "MNQ 12-26 Globex_ONLYFILE5555_Position.txt": "LONG;2;25000"}
    return make_folder(td, rows, files)


IDS = {A50: "mffu50k_eval", "MFFU-BLD25K-00003345": "b25k_2", AF: "atlas"}   # b25k_2 named another way: matched by its last 4


def rows_case():
    with tempfile.TemporaryDirectory() as td:
        b = N.tiny(folder_case(td), now=NOW, ids=IDS)
    check("d. a block", isinstance(b, dict) and b.get("t") == NOW - 20, b)
    by = {r[0]: r for r in (b or {}).get("a", [])}
    r = by.get("8812")
    check("a. 50K: FLAT, +$1,120 today, cash $51,120, fresh (dt 0)", r == ["8812", "mffu50k_eval", "F", 0, 51120, 1120, 0], r)
    r = by.get("3345")
    check("a. 25K #2: SHORT 1, +$210 open; c. id by last 4", r and r[1] == "b25k_2" and r[2] == "S1" and r[3] == 210, r)
    r = by.get("7350")
    check("a. money open, no position file: side None (never made up), u -$35", r and r[2] is None and r[3] == -35 and r[1] == "atlas", r)
    r = by.get("7441")
    check("a. stale row, no file: position None, its age kept", r and r[2] is None and r[6] == 3980, r)
    r = by.get("5555")
    check("a. position file only: LONG 2, no $ (None), dt None", r and r[2] == "L2" and r[3] is None and r[4] is None and r[6] is None, r)
    txt = json.dumps(b)
    check("b. never a full NinjaTrader name", not any(n in txt for n in (A50, A25, AF, AR, "ONLYFILE", "MFFU", "RAPID")), txt)
    check("b. Sim101 / no-digit accounts left out", "Sim" not in txt and "Practice" not in txt and len(by) == 5, sorted(by))
    check("c. the bot's own accounts first", [x[1] for x in b["a"][:3]] == ["mffu50k_eval", "b25k_2", "atlas"], [x[1] for x in b["a"]])
    check("d. under MAX_BYTES", N._size(b) <= N.MAX_BYTES, N._size(b))


def side_rules():
    check("a. MIX on two sides", N.side_of([{"side": "LONG", "qty": 1}, {"side": "SHORT", "qty": 1}], None) == "MIX")
    check("a. two long files add up", N.side_of([{"side": "LONG", "qty": 1}, {"side": "LONG", "qty": 2}], None) == "L3")
    check("a. FLAT file alone = F", N.side_of([{"side": "FLAT", "qty": 0}], None) == "F")
    check("a. fresh row u 0, no file = F", N.side_of([], {"fresh": True, "unrealized": 0.2}) == "F")
    check("a. stale row u 0, no file = None", N.side_of([], {"fresh": False, "unrealized": 0}) is None)
    check("a. FLAT file but fresh money open = None", N.side_of([{"side": "FLAT", "qty": 0}], {"fresh": True, "unrealized": 80}) is None)


def size_and_none():
    with tempfile.TemporaryDirectory() as td:
        rows = [(f"MFFUACCT{1000 + i}", NOW - 10, 25000 + i, -1234.5, 999.5, 25500) for i in range(12)]
        b = N.tiny(make_folder(td, rows, {}), now=NOW)
        check("d. 12 accounts: <= MAX_ROWS rows, <= MAX_BYTES", b and len(b["a"]) <= N.MAX_ROWS and N._size(b) <= N.MAX_BYTES, b and (len(b["a"]), N._size(b)))
        b2 = N.tiny(make_folder(td, rows, {}), now=NOW, max_bytes=120)
        check("d. a tight cap drops rows, keeps one", b2 and 1 <= len(b2["a"]) < len(b["a"]) and (N._size(b2) <= 120 or len(b2["a"]) == 1), b2)
    with tempfile.TemporaryDirectory() as td:
        check("d. empty NinjaTrader folder = None", N.tiny(td, now=NOW) is None)
        check("d. only a Sim account = None", N.tiny(make_folder(td, [("Sim101", NOW, 1e5, 0, 0, "")], {}), now=NOW) is None)
    check("d. no folder = None", N.tiny(os.path.join(tempfile.gettempdir(), "no-such-nt-folder-x"), now=NOW) is None)
    check("d. a bad argument never raises", N.tiny(12345, now="x") is None)


def broker_ids_case():
    L = {"accounts": [{"id": "mffu50k_eval", "broker_account": A50, "source": "pc"}, {"id": "paper", "broker_account": "X1234", "source": "cloud"}],
         "board": {"atlas": {"broker": AF}}}
    m = N.broker_ids(L)
    check("c. broker_ids: live.json names -> PC ids, cloud twin left out", m == {A50: "mffu50k_eval", AF: "atlas"}, m)
    check("c. broker_ids(None) = {}", N.broker_ids(None) == {})


def snap_of(folder, live=None):
    return {"t": NOW, "hb": None, "hb_t": None, "hb_age": None, "server": False, "nt": True, "market_open": False, "entry_hours": False,
            "mode": None, "live": live, "nt_folder": folder}


def pc_report_case():
    live = {"accounts": [{"id": "mffu50k_eval", "broker_account": A50, "source": "pc", "kind": "eval", "eval": {"balance": 51000}},
                         {"id": "b25k_2", "broker_account": A25, "source": "pc", "kind": "eval", "eval": {"balance": 25010}}]}
    with tempfile.TemporaryDirectory() as td:
        f = folder_case(td)
        out = P.full(snap_of(f, live))
        check("e. full(): nt block with the PC ids", isinstance(out.get("nt"), dict) and {r[1] for r in out["nt"]["a"]} >= {"mffu50k_eval", "b25k_2"}, out.get("nt"))
        core, exts = P.split(out)
        check("e. nt rides the CORE post", isinstance(core.get("nt"), dict) and not any("nt" in _x.get("x", {}) for _x in exts), list(core))
        txt = json.dumps([core, exts])
        check("e. the posts never carry a full NinjaTrader name", not any(n in txt for n in (A50, A25, AF, AR)), "leak")
        check("e. core under MAX_STATUS_BYTES", P._size(core) <= P.MAX_STATUS_BYTES, P._size(core))
        no = P.full({k: v for k, v in snap_of(f, live).items() if k != "nt_folder"})
        check("e. a hand-made snap (no nt_folder) never reads NinjaTrader", "nt" not in no)
        check("e. nt_folder '' (a test root) = no nt", "nt" not in P.full(snap_of("", live)))
        # fingerprint / core_sig: a position change moves them, the open $ does not
        fp0, cs0 = P.fingerprint(out), P.core_sig(core)
        o2 = json.loads(json.dumps(out)); o2["nt"]["a"][0][3] = 999; c2 = json.loads(json.dumps(core)); c2["nt"]["a"][0][3] = 999
        check("e. unrealized $ alone: same fingerprint + core_sig", P.fingerprint(o2) == fp0 and P.core_sig(c2) == cs0)
        o3 = json.loads(json.dumps(out)); o3["nt"]["a"][1][2] = "F"; c3 = json.loads(json.dumps(core)); c3["nt"]["a"][1][2] = "F"
        check("e. a NinjaTrader position change (hand close): new fingerprint + core_sig", P.fingerprint(o3) != fp0 and P.core_sig(c3) != cs0)
    # _fit_core: lean first, accounts before nt, last resort keeps nt
    nt = {"t": NOW, "a": [["8812", "mffu50k_eval", "F", 0, 51120, 1120, 0], ["3345", "b25k_2", "S1", 210, 25010, 0, 0]]}
    big = {"v": 1, "kind": "le-live", "lite": True, "src": "pc_report", "t": NOW, "pc": {"running": True}, "reporter": {"t": NOW},
           "accounts": [{"id": "a%d" % i, "name": "x" * 300} for i in range(4)], "nt": json.loads(json.dumps(nt)), "board": {"t": NOW}}
    lim = P._size({**big, "accounts": [], "trimmed": True}) + 60
    fit = P._fit_core(json.loads(json.dumps(big)), lim)
    # day-autotruth: the bot's accounts keep NinjaTrader's cash (their real balance) unless the post is still over after the accounts went
    check("e. _fit_core: accounts go, nt stays (lean: no ages, the bot's accounts keep cash)", "accounts" not in fit
          and fit.get("nt", {}).get("a", [[0] * 7])[0][4] == 51120 and fit["nt"]["a"][0][6] is None
          and fit["nt"]["a"][0][2] == "F" and fit["nt"]["a"][0][5] == 1120, fit.get("nt"))
    fit2 = P._fit_core(json.loads(json.dumps({**big, "pc_verdict": {"reason": "y" * 3000}})), 900)
    check("e. last-resort core keeps nt", isinstance(fit2.get("nt"), dict), list(fit2))
    roomy = P._fit_core(json.loads(json.dumps(big)), 10_000)
    check("e. room enough: nt untouched", roomy["nt"] == nt, roomy.get("nt"))


def main() -> int:
    rows_case()
    side_rules()
    size_and_none()
    broker_ids_case()
    pc_report_case()
    print(f"\n{sum(RESULTS)}/{len(RESULTS)} passed")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
