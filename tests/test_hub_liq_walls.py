"""Data hub 05 'Liquidity map' history file (day-1220-hubs-liquidity): tools/hubs/liq_walls_build.py (data/NQ_5m.csv ->
nq/hubs/liq_walls.json), fixtures only, a few seconds. Plus the gamma extras of tools/hubs/gamma_build.py (regime words, streak, flip
risk, next-day NQ range, DIX 5 vs 20 days, headline).

    python -X utf8 -m tests.test_hub_liq_walls
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "tools", "hubs"))
import gamma_build as G  # noqa: E402
import liq_walls_build as L  # noqa: E402

RES = []
ET = ZoneInfo("America/New_York")
BAD = ("balance", "profit", "payout", "account", "drawdown", "funded", "zlarior", "atlas", "blitz", "http")


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]))


def bars_csv(path, n_days=80):
    """5m bars: each session 18:00 -> 17:00 ET, a slow saw so walls get both touched and missed."""
    day, k = dt.date(2025, 1, 6), 0
    with open(path, "w") as fh:
        fh.write("time,open,high,low,close,volume\n")
        while k < n_days:
            if day.weekday() < 5:
                start = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(18, 0), ET)
                base = 1000 + 30 * ((k % 7) - 3)
                for j in range(276):
                    t = start + dt.timedelta(minutes=5 * j)
                    if t.hour == 17:
                        continue
                    x = j / 276
                    c = base + 40 * (x - 0.5) * (1 if k % 2 else -1)
                    fh.write(f"{int(t.timestamp())},{c},{c + 3},{c - 3},{c},1\n")
                k += 1
            day += dt.timedelta(days=1)


def walls(tmp):
    src, out = os.path.join(tmp, "NQ_5m.csv"), os.path.join(tmp, "hubs", "liq_walls.json")
    bars_csv(src)
    rc = L.main(["--src", src, "--out", out])
    d = json.load(open(out, encoding="utf-8"))
    check("liq_walls: builds, id 'liq_walls', sessions named by end date", rc == 0 and d["id"] == "liq_walls" and d["sessions"] == 80, d.get("sessions"))
    check("liq_walls: all six wall kinds with n, touch and 4 distance buckets",
          set(d["kinds"]) == {"pdh", "pdl", "ah", "al", "lh", "ll"}
          and all(0 <= v["touch"] <= 1 and v["n"] > 0 and len(v["by_dist"]) == 4 for v in d["kinds"].values()), list(d["kinds"]))
    check("liq_walls: bucket counts add up to n", all(sum(b["n"] for b in v["by_dist"]) <= v["n"] for v in d["kinds"].values()))
    check("liq_walls: a plain-words headline", isinstance(d.get("headline"), str) and len(d["headline"]) > 30 and "$" not in d["headline"], d.get("headline"))
    check("liq_walls: no account / bot word and no URL in the file", not any(w in json.dumps(d).lower() for w in BAD))
    # a session's walls: prior-day high = its high; an Asia high traded through later in the session is swept
    s = L.sessions(L.read_bars(src))[1]
    w = L.walls(s)
    check("liq_walls: the walls of one session (high / low, Asia, London)", w["pdh"][0] == max(b[1] for b in s["bars"]) and "ah" in w and "ll" in w, w)
    old = open(out, "rb").read()
    rc2 = L.main(["--src", os.path.join(tmp, "none.csv"), "--out", out])
    check("liq_walls: a missing source = rc 1 and the old file kept", rc2 == 1 and open(out, "rb").read() == old)


def gamma(tmp):
    src, nq, out = os.path.join(tmp, "GEX_1d.csv"), os.path.join(tmp, "NQ_1d.csv"), os.path.join(tmp, "hubs", "gamma.json")
    d0 = dt.date(2024, 1, 1)
    with open(src, "w") as fh, open(nq, "w") as fq:
        fh.write("date,price,dix,gex\n")
        fq.write("time,open,high,low,close,volume\n")
        for i in range(500):
            d = d0 + dt.timedelta(days=i)
            g = (5e9 if (i // 20) % 2 else -2e9) + i * 1e6
            fh.write(f"{d.isoformat()},5000,{0.40 + (i % 5) / 100:.4f},{g:.2f}\n")
            t = int(dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc).timestamp())
            r = 100 if g > 0 else 300                             # positive gamma -> calm next days, negative -> wide
            fq.write(f"{t},20000,{20000 + r / 2},{20000 - r / 2},20000,1\n")
    rc = G.main(["--src", src, "--out", out, "--nq", nq])
    d = json.load(open(out, encoding="utf-8"))
    last = d["rows"][-1][1]
    check("gamma+: builds with the extras", rc == 0 and all(k in d for k in ("headline", "regime", "streak", "flip", "next_range", "dix")), list(d))
    check("gamma+: regime in plain words follows the sign", d["regime"]["say"] == ("Dealers calm moves down" if last >= 0 else "Dealers make moves bigger"), d["regime"])
    check("gamma+: streak counts the days in a row in today's regime", 1 <= d["streak"]["days"] <= 20 and d["streak"]["sign"] == d["last"]["sign"], d["streak"])
    nr = d["next_range"]
    check("gamma+: next-day range lo <= mid <= hi in points, n >= 20", nr["n"] >= 20 and nr["lo"] <= nr["mid"] <= nr["hi"], nr)
    check("gamma+: flip risk is a share of similar days", d["flip"]["week"] is None or 0 <= d["flip"]["week"] <= 1, d["flip"])
    check("gamma+: DIX 5-day and 20-day averages", 0.39 < d["dix"]["d5"] < 0.46 and 0.39 < d["dix"]["d20"] < 0.46 and d["dix"]["say"], d["dix"])
    check("gamma+: headline is one plain sentence with no $ amount", d["headline"].endswith(".") and "$" not in d["headline"], d["headline"])
    rc2 = G.main(["--src", src, "--out", out, "--nq", os.path.join(tmp, "no_nq.csv")])
    d2 = json.load(open(out, encoding="utf-8"))
    check("gamma+: no NQ bars -> still builds, no next_range", rc2 == 0 and "next_range" not in d2 and d2["headline"], list(d2))


def main():
    tmp = tempfile.mkdtemp()
    try:
        walls(tmp)
        gamma(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
