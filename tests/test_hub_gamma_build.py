"""The Data hubs' builders (day-1219-hubs): tools/hubs/gamma_build.py (data/GEX_1d.csv -> nq/hubs/gamma.json) and
tools/hubs/twin_days_build.py (data/NQ_15m.csv -> nq/hubs/twin_days.json). Fixtures only, a few seconds.

    python -X utf8 -m tests.test_hub_gamma_build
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
import twin_days_build as T  # noqa: E402

RES = []


def check(name, ok, why=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else "  " + str(why)[:300]))


def gamma(tmp):
    src = os.path.join(tmp, "GEX_1d.csv")
    with open(src, "w") as fh:
        fh.write("date,price,dix,gex\n")
        d0 = dt.date(2025, 1, 1)
        for i in range(300):
            fh.write(f"{(d0 + dt.timedelta(days=i)).isoformat()},5000.5,{0.40 + (i % 10) / 100:.4f},{(i - 150) * 1e8:.2f}\n")
        fh.write("2025-12-01,1,nan,5\n")                              # bad row: dropped
        fh.write("garbage,1,0.4,1\n")
    out = os.path.join(tmp, "hubs", "gamma.json")
    rc = G.main(["--src", src, "--out", out, "--days", "250"])
    d = json.load(open(out, encoding="utf-8"))
    check("gamma: builds, id 'gamma', last 250 days", rc == 0 and d["id"] == "gamma" and len(d["rows"]) == 250 and d["days"] == 250, d.get("days"))
    check("gamma: rows are only [date, gex $bn, dix] (no price column)", all(len(r) == 3 for r in d["rows"]) and d["cols"] == ["date", "gex", "dix"]
          and d["rows"][-1] == ["2025-10-27", 14.9, 0.49], d["rows"][-1])
    check("gamma: last reading + its sign + percentile", d["last"]["sign"] == "positive" and d["last"]["pct"] == 1.0 and d["asof"] == "2025-10-27", d["last"])
    check("gamma: the bad rows were dropped", "2025-12-01" not in json.dumps(d))
    check("gamma: no account word in the file", not any(w in json.dumps(d).lower() for w in ("balance", "profit", "payout", "account")))
    rc2 = G.main(["--src", os.path.join(tmp, "none.csv"), "--out", os.path.join(tmp, "x.json")])
    check("gamma: a missing source = rc 1 and no file", rc2 == 1 and not os.path.exists(os.path.join(tmp, "x.json")))


def twins(tmp):
    et = ZoneInfo("America/New_York")
    rows, day, n = [], dt.date(2024, 1, 2), 0
    while n < 140:
        if day.weekday() < 5:
            start = dt.datetime.combine(day - dt.timedelta(days=1), dt.time(18, 0), et)
            base = 100 + n * 0.5
            shape = n % 4                                             # four shapes repeat: twins must be the same shape
            for k in range(92):
                t = start + dt.timedelta(minutes=15 * k)
                if t.hour == 17:
                    continue
                x = k / 92
                c = base + [10 * x, -10 * x, 10 * (1 - abs(2 * x - 1)), -10 * (1 - abs(2 * x - 1))][shape]
                rows.append((int(t.timestamp()), c, c + 2, c - 2, c))
            n += 1
        day += dt.timedelta(days=1)
    sess = T.sessions_from_bars(rows)
    check("twin days: sessions from 15m bars (18:00-17:00 ET, named by the end date)", len(sess) == 140 and sess[0]["d"] == "2024-01-02", (len(sess), sess[0]["d"]))
    d = T.build(sess, 5)
    sh_last = (len(sess) - 1) % 4
    same = all((sess.index(next(s for s in sess if s["d"] == t["d"])) % 4) == sh_last for t in d["twins"])
    check("twin days: 5 twins, all the same shape as the last session, all before it", len(d["twins"]) == 5 and same
          and all(t["d"] < d["asof"] and t["next_d"] <= d["asof"] for t in d["twins"]), [t["d"] for t in d["twins"]])
    check("twin days: each twin has its path and the next session's path (46 steps)",
          all(len(t["path"]) == 46 and len(t["next"]) == 46 for t in d["twins"]) and len(d["today"]["path"]) == 46)
    check("twin days: verdict + walk-forward score next to 'always up'", d["verdict"]["n"] == 5 and "twins went" in d["verdict"]["say"]
          and d["score"]["tries"] > 0 and "always_up" in d["score"], (d["verdict"], d["score"]))
    out = os.path.join(tmp, "hubs", "twin_days.json")
    src = os.path.join(tmp, "NQ_15m.csv")
    with open(src, "w") as fh:
        fh.write("time,open,high,low,close,volume\n" + "".join(f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]},1\n" for r in rows))
    rc = T.main(["--src", src, "--out", out])
    check("twin days: main writes the file the hub reads (id twin_days)", rc == 0 and json.load(open(out))["id"] == "twin_days")
    check("twin days: no account or bot word in the file", not any(w in open(out).read().lower() for w in ("balance", "profit", "account", "lit", "atlas")))


def main() -> int:
    tmp = tempfile.mkdtemp(prefix="hubbuild_")
    try:
        gamma(tmp)
        twins(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{sum(RES)}/{len(RES)} passed")
    return 0 if all(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
