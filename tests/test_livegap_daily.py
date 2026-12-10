"""tools/livegap_daily.py on a fake audit (no data, no network): rows per account/day, the difference kinds, no duplicates;
+ night-livegap 2026-12-10: account by "ak", COMBO / UNSEEN / ONE_POSITION / SIZE_TWIN, livegap gaps / holder / cover / rule_qty.
    python -X utf8 -m tests.test_livegap_daily
"""
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tools import livegap_daily as LD  # noqa: E402

FAILS = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else f"  {info}"))
    if not ok:
        FAILS.append(name)


R = {"bars_to": "2026-11-20", "pc_days_pulled": ["2026-11-20"], "accounts": {
    "z50k": {"name": "Z", "trades": [
        {"day": "2026-11-10", "when": "Tue Nov 10 03:33", "side": "LONG", "twin_usd": -347.7, "twin_qty": 4, "live_qty": None,
         "live_usd": 0.0, "parts": {"MISSED": 347.7}, "cause": "MISSED: PC BOT OFF"},
        {"day": "2026-11-16", "when": "Mon Nov 16 06:16", "side": "LONG", "twin_usd": -129.0, "twin_qty": 1, "live_qty": 1,
         "live_usd": -129.4, "parts": {"SIZE": 0.0, "SLIPPED": -1.5}, "cause": "traded"},
        {"day": "2026-11-17", "when": "Tue Nov 17 04:00", "side": "SHORT", "twin_usd": 300.0, "twin_qty": 2, "live_qty": 3,
         "live_usd": 420.0, "parts": {"SIZE": 150.0, "SLIPPED": -30.0}, "cause": "traded"}]},
    "atlas25": {"name": "A", "trades": [
        {"day": "2026-11-18", "when": "Wed Nov 18 04:50", "member": "MACD", "side": "SHORT", "twin_usd_est": -128.0,
         "one_position_skip": True, "live_qty": None, "live_usd": 0.0, "parts": {}}]}}}
LIVE = [{"src": "live", "bot": "LIT", "acct": "zlarior", "t": 1000, "side": "LONG", "day": "2026-11-19", "hm": "03:00", "q": 2, "usd": -80.0},
        {"src": "live", "bot": "LIT", "acct": "zlarior", "t": 5000, "side": "SHORT", "day": "2026-11-17", "hm": "04:00", "q": 3, "usd": 420.0}]
TW = {"LIT": [{"entry_t": 5100, "dir": -1}], "ATLAS": []}

daily, lines = LD.build(R, LIVE, TW, today="2026-11-26T03:00")
kinds = sorted(j["kind"] for j in lines)
check("4 kinds: MISSED, SIZE, SLIPPED (>= $5 only), EXTRA (live with no twin); the -$1.50 slip and the one-position skip are not diffs",
      kinds == ["EXTRA", "MISSED", "SIZE", "SLIPPED"], kinds)
by = {(r["account"], r["day"]): r for r in daily["rows"]}
check("one row per account-day, gap = live - twin", by[("z50k", "2026-11-17")]["gap_usd"] == 120.0
      and by[("z50k", "2026-11-19")]["live_trades"] == 1 and ("atlas25", "2026-11-18") not in by, list(by))
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "j.jsonl")
    new = LD.append_new(lines, path=p, stamp="x")
    with open(p, "w") as fh:
        fh.write("\n".join(__import__("json").dumps(j) for j in new) + "\n")
    again = LD.append_new(lines, path=p, stamp="y")
    check("journal: a re-run adds nothing twice", len(new) == 4 and again == [], (len(new), again))

# ---- night-livegap 2026-12-10 (the 12-10 nightly's SIZE / EXTRA / MISSED rows, verified against the PC's own trades)
from tools import livegap as G  # noqa: E402

check("acct_of_row: the row's trades.json key wins (the 25K #2's rows say acct 'zlarior' too; they were filed on the 50K)",
      [LD.acct_of_row("zlarior", "LIT", "z25k2"), LD.acct_of_row("zlarior", "LIT", "z50k"), LD.acct_of_row("zlarior", "LIT"),
       LD.acct_of_row("atlas", "ATLAS", "atlas25f"), LD.acct_of_row("zlarior", "LIT", "rapid2")]
      == ["z25k2", "z50k", "z50k", "atlas25", "rapid2_25k"])
R2 = {"bars_to": "2026-12-03", "accounts": {"z50k": {"name": "Z", "trades": [
    {"day": "2026-12-02", "when": "Wed Dec 02 05:34", "side": "LONG", "twin_usd": 0.1, "twin_qty": 1, "live_qty": None, "live_usd": 0.0,
     "parts": {"ONE_POSITION": -0.1}, "cause": "ONE POSITION (rule)"},
    {"day": "2026-12-03", "when": "Thu Dec 03 04:29", "side": "LONG", "twin_usd": -106.4, "twin_qty": 1, "live_qty": 2,
     "live_usd": -212.8, "rule_qty_real": 2, "real_profit_before": 2113.0, "parts": {"SIZE": -104.52, "SLIPPED": 0.0}}]},
    "atlas25": {"name": "A", "trades": [
        {"day": "2026-11-30", "when": "Mon Nov 30 02:10", "member": "MACD", "side": "SHORT", "twin_usd_est": -126.3, "live_qty": None,
         "live_usd": 0.0, "parts": {"UNSEEN": 126.3}, "cause": "UNSEEN"}]}}}
T0 = 1796196600                       # Wed Dec 02 02:30 ET: ATLAS MACD LONG on 4 accounts, the 50K + 25K #2 rows tagged LIT
LIVE2 = [{"src": "live", "bot": "LIT", "acct": "zlarior", "ak": "z25k2", "t": T0, "side": "LONG", "day": "2026-12-02", "hm": "02:30", "q": 1, "usd": 338.1},
         {"src": "live", "bot": "LIT", "acct": "zlarior", "ak": "z50k", "t": T0, "side": "LONG", "day": "2026-12-02", "hm": "02:30", "q": 3, "usd": 1014.3},
         {"src": "live", "bot": "LIT", "acct": "zlarior", "ak": "z50k", "t": T0 + 7 * 86400, "side": "SHORT", "day": "2026-12-09", "hm": "03:05", "q": 2, "usd": -240.79}]
TW2 = {"LIT": [], "ATLAS": [{"entry_t": T0, "dir": 1, "member": "MACD", "exit": "TARGET", "r": 7.955}]}
d2, l2 = LD.build(R2, LIVE2, TW2, today="2026-12-10T00:00")
k2 = sorted((j["account"], j["kind"], j["usd"]) for j in l2)
check("12-02 02:30: the LIT-tagged rows that match the ATLAS twin are COMBO on their OWN accounts (50K +$1,014.30, 25K #2 +$338.10), "
      "not one EXTRA +$338 on the 50K; a live trade after the bars (12-09) is no EXTRA",
      ("z50k", "COMBO", 1014.3) in k2 and ("z25k2", "COMBO", 338.1) in k2 and not any(k == "EXTRA" for _, k, _ in k2), k2)
check("12-03: live 2 = the rule on the real balance -> SIZE_TWIN (the twin's book), not SIZE; UNSEEN / ONE_POSITION are their own kinds",
      ("z50k", "SIZE_TWIN", -104.52) in k2 and not any(k == "SIZE" for _, k, _ in k2) and ("atlas25", "UNSEEN", 126.3) in k2
      and ("z50k", "ONE_POSITION", -0.1) in k2 and not any(k == "MISSED" for _, k, _ in k2), k2)
check("journal keys: the two accounts' 12-02 02:30 rows are two keys (was one: the 50K's +$1,014.30 row was dropped)",
      len({LD.jkey(j) for j in l2}) == len(l2), [LD.jkey(j) for j in l2])
check("livegap.in_gap: 'auto-update HELD BACK' is info only (never a miss cause); the Dec 8 freeze is; the Nov 27 stuck record only "
      "on ATLAS funded / the 25K #2",
      G.in_gap(1796112000) is None and "FROZE" in (G.in_gap(1796743800) or {}).get("what", "")
      and G.in_gap(1795792200, "atlas25") is not None and G.in_gap(1795792200, "z50k") is None,
      (G.in_gap(1796112000), G.in_gap(1796743800), G.in_gap(1795792200, "z50k")))
rows_h = [{"src": "live", "ak": "z50k", "acct": "zlarior", "t": T0, "xt": T0 + 17520, "side": "LONG"},
          {"src": "live", "ak": "z25k2", "acct": "zlarior", "t": T0 - 9000, "xt": T0 + 99999, "side": "LONG"}]
atl = [{"entry_t": T0 - 86400 - 9000, "exit_t": T0 - 86400 + 23700, "one_position_skip": False}]
check("livegap.holder: the 50K's own open combo trade (live row) or the ATLAS twin once the combo ran; never the 25K #2's row",
      (G.holder("z50k", T0 + 11040, rows_h, atl, "2026-12-02") or ("",))[0] == "live"
      and (G.holder("z50k", T0 - 86400 + 23040, rows_h, atl, "2026-12-01") or ("",))[0] == "twin"
      and G.holder("z50k", T0 - 600, rows_h, [], "2026-12-02") is None
      and G.holder("z50k", T0 - 86400 + 23040, rows_h, atl, "2026-11-20") is None)
cov = G.ledger_cover({"data_branch": {"from": "2026-12-02", "to": "2026-12-04"}})
check("livegap.ledger_cover: the data-branch days + days to the last pulled folders (Nov 26); not Nov 30 / Dec 1 / Dec 9",
      {"2026-12-02", "2026-12-03", "2026-12-04", "2026-11-26"} <= cov and not {"2026-11-30", "2026-12-01", "2026-12-09"} & cov)
t12 = {"risk": 52.0, "tgt": 298.88}
A50 = {"target": 3000.0, "mll": 2000.0, "lock": 100.0, "dll": 1000.0, "max_micros": 40, "scale": 1.0}
check("livegap.rule_qty: Dec 3 04:29 LONG on the 50K: the live rule at the real +$2,113 = 2 micros (need $887 / $595.86 a micro); "
      "at the twin's book -$1,693 (room $306) = 1",
      G.rule_qty(t12, 2113.0, A50) == 2 and G.rule_qty(t12, -1693.1, A50) == 1, (G.rule_qty(t12, 2113.0, A50), G.rule_qty(t12, -1693.1, A50)))
sys.exit(1 if FAILS else 0)
