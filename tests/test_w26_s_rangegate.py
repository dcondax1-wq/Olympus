"""s-rangegate (wave 12-26): the table's dollars are the result file's dollars, the gate only uses earlier days, the verdict follows PREREG.
python -X utf8 -m tests.test_w26_s_rangegate"""
import json
import os

LANE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research", "wave26", "s-rangegate")
D = json.load(open(os.path.join(LANE, "results.json"), encoding="utf-8"))
REP = open(os.path.join(LANE, "REPORT.md"), encoding="utf-8").read()
usd = lambda x: f"{'-' if x < 0 else ''}${abs(x):,}"


def test_table():
    for tag, n in (("**LIT**", "LIT"), ("**ATLAS**", "ATLAS"), ("**Opening-range", "OPENING RANGE")):
        c = [x.strip().strip("*") for x in next(x for x in REP.splitlines() if x.startswith("| " + tag)).split("|")[2:-1]]
        g = lambda p, t: D["s"][n]["table"][p][t]["CM"]["mo"]
        assert c[:4] == [usd(g("2021-25", "everything")), usd(g("2021-25", "kept")), usd(g("2021-25", "skipped")), f"{usd(g('2026 Jan-Jun', 'everything'))} / {usd(g('2026 Jan-Jun', 'kept'))}"], c
        assert float(c[4]) == D["verdict"][n]["p"]


def test_neighbours():
    q = "neighbours [kept $, skipped $, kept n]"
    lose = {n: sum(v["2021-25"][1] < 0 for t, v in D["s"][n][q].items() if t != "1.0%") for n in ("LIT", "ATLAS", "OPENING RANGE")}
    assert lose == {"LIT": 8, "ATLAS": 8, "OPENING RANGE": 0}, lose


def test_verdict():
    v = D["verdict"]
    assert v["WORD"] == "UNPROVEN" and "## Verdict: UNPROVEN" in REP and not any(v[n]["PASS"] for n in ("LIT", "ATLAS", "OPENING RANGE"))


def test_no_peeking():
    src = open(os.path.join(LANE, "run.py"), encoding="utf-8").read()
    assert src.count("rolling(") == src.count(".mean().shift(1)")               # every average ends the day before


if __name__ == "__main__":
    for f in (test_table, test_neighbours, test_verdict, test_no_peeking):
        f()
        print("ok", f.__name__)
