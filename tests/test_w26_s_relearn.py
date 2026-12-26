"""s-relearn (wave 12-26): the report's dollars are the result file's dollars and the verdict follows the rule fixed before the run.
python -X utf8 -m tests.test_w26_s_relearn"""
import json
import os

LANE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research", "wave26", "s-relearn")
D = json.load(open(os.path.join(LANE, "results.json"), encoding="utf-8"))
REP = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
P = ("2022-10..2025-12", "2026 Jan-Jun", "2026 Jul-Dec")
usd = lambda x: f"{'-' if x < 0 else ''}${abs(round(x)):,}"


def mo(row, cost, p):
    x = D["rows"][row]["BOOK"][cost][p]
    return x["mo"] if isinstance(x, dict) else x[0]


def test_table():
    for tag, row in (("**Re-learned", "re-learned, 12 months (main)"), ("Picked once", "FIXED-START"), ("Today's live", "LIVE")):
        line = next(x for x in REP.splitlines() if x.startswith("| " + tag))
        assert [c.strip() for c in line.split("|")[2:5]] == [f"{usd(mo(row, 'C1', p))} / {usd(mo(row, 'CM', p))}" for p in P], line
    line = next(x for x in REP.splitlines() if x.startswith("| Random"))
    a = lambda c, p: D["AVERAGE"][f"BOOK {c} {p}"]["mean_mo"]
    assert [c.strip() for c in line.split("|")[2:5]] == [f"{usd(a('C1', p))} / {usd(a('CM', p))}" for p in P], line


def test_verdict():
    m = "re-learned, 12 months (main)"
    ok = all(mo(m, c, p) > mo("FIXED-START", c, p) and D["AVERAGE"][f"BOOK {c} {p}"]["p_main"] < 0.05 for c in ("C1", "CM") for p in P)
    ok = ok and all(mo(m, c, p) > mo("LIVE", c, p) for c in ("C1", "CM") for p in (P[0], P[2]))
    assert ok is False and "**Verdict: NO**" in REP


if __name__ == "__main__":
    for f in (test_table, test_verdict):
        f()
        print("ok", f.__name__)
