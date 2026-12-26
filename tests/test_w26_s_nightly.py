"""s-nightly: tools/nightly_strategy.py gives 5 lines, never a false green on broken inputs, and changes no file.  python -X utf8 -m tests.test_w26_s_nightly"""
import datetime as dt, json, os, subprocess, sys, tempfile

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import numpy as np  # noqa: E402
import nightly_strategy as N  # noqa: E402

bad = []


def ok(name, cond, got=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  got {got}"))
    if not cond:
        bad.append(name)


def git():
    return subprocess.run(["git", "-C", ROOT, "status", "--porcelain"], capture_output=True, text=True).stdout


def boom(*a, **k):
    raise FileNotFoundError("gone")


NOW, before = dt.datetime(2026, 12, 26, 18, 0, tzinfo=N.ET), git()
real, T = N.rerun, N.rerun()
N.rerun = lambda: T
out = N.run(NOW)
L = {x["name"]: x for x in out["lines"]}
ok("5 lines, 3 checks each", len(out["lines"]) == 5 and all(len(x["checks"]) == 3 for x in out["lines"]))
ok("no check broke", not any("could not be checked" in c["text"] for x in out["lines"] for c in x["checks"]), out)
ok("settings are the tested ones", L["Rules"]["checks"][0]["level"] == "GREEN", L["Rules"]["checks"][0])
ok("old trades come out the same", L["Rules"]["checks"][1]["level"] == "GREEN", L["Rules"]["checks"][1])
ok("the line shows its worst check", all(x["level"] == max((c["level"] for c in x["checks"]), key=N.RANK.get) for x in out["lines"]))
ok("ATLAS never holds two trades, max 2 a day", all(a["exit_t"] <= b["entry_t"] for a, b in zip(T["atlas"], T["atlas"][1:]))
   and max(sum(t["day"] == d for t in T["atlas"]) for d in {t["day"] for t in T["atlas"]}) <= 2)

# old bars, holes, impossible bars
df, bars = N.bars("NQ_5m.csv").iloc[-9000:], N.bars
ok("bars 10 days old = red", N.c_fresh(dt.datetime(2027, 1, 8, 18, 0, tzinfo=N.ET))["level"] == "RED")
t = df["time"].values
end = int(t[-1])
d1 = [dt.datetime.fromtimestamp(int(x), N.ET) + dt.timedelta(hours=6) for x in t]
hole = np.array([x.date().isoformat() == "2026-12-16" for x in d1])
g = N.c_gaps(df[~hole])
ok("one lost session = amber and named", g["level"] == "AMBER" and g["whole"] == ["2026-12-16"], g)
x = df.copy(); x.iloc[-50, x.columns.get_loc("high")] = 1.0
ok("an impossible bar = red", N.c_gaps(x)["level"] == "RED")
ok("whole bars = green (weekends are not holes)", N.c_gaps(df)["level"] == "GREEN")

# changed settings
base = json.load(open(N.BASE, encoding="utf-8"))
rj = N._json


def changed(p):
    d = rj(p)
    if p == "second_model.json":
        d["strategies"]["macd_sweep"]["on"] = "other"
    return d


N._json = changed
ok("a changed ATLAS setting = red", N.c_settings(base)["level"] == "RED")
N._json = lambda p: {**rj(p), **({"lit": {}} if p == "live_model_lit.json" else {})}
ok("two LIT files that differ = red", "do not agree" in N.c_settings(base)["text"])
N._json = rj
T2 = {**T, "lit": T["lit"][:100] + T["lit"][101:]}
ok("one old trade gone = not green", N.c_past(T2, base)["level"] == "AMBER", N.c_past(T2, base))

# pause
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "live_state.json"), "w").write("{}")
    ok("pause ordered but off = red", N.c_pause(base, NOW, d)["level"] == "RED")
    json.dump({"until": NOW.timestamp() + 9 * 86400}, open(os.path.join(d, "entry_pause.json"), "w"))
    r = N.c_pause(base, NOW, d)
    ok("pause on = green", r["level"] == "GREEN" and "until Mon Jan 4" in r["text"], r)
ok("no bot here = not checked", N.c_pause(base, NOW, tempfile.gettempdir() + "/none")["level"] == "NOT CHECKED")

# form alarm
ref = N.shuffled(N.by_day(T["atlas"], T["sess"], *N.TESTED), 2000)
ok("20 straight losses = red", N.form("atlas", [t["r"] for t in T["atlas"]] + [-1.0] * 20, ref)[0]["level"] == "RED")
ok("under 60 trades = not checked", N.form("lit", [1.0] * 59, ref)[0]["level"] == "NOT CHECKED")

# everything gone: no crash, no green line about the bots
N.rerun, N.bars, keep, N.BASE = boom, boom, N.BASE, "/nowhere.json"
o = N.run(NOW)
ok("all inputs gone: 5 lines, none green", len(o["lines"]) == 5 and not any(x["level"] == "GREEN" for x in o["lines"]), [x["level"] for x in o["lines"]])
ok("exit code is not 0 then", N.code(o) != 0)
N.rerun, N.bars, N.BASE = real, bars, keep
ok("no file changed", git() == before)
study = json.load(open(os.path.join(ROOT, "research", "wave26", "s-nightly", "study.json"), encoding="utf-8"))["sim"]
ok("false red under 2% of nights in the study", all(v["red_nights"] < 2 for k, v in study.items() if "there" in k))
print("FAILED: " + ", ".join(bad) if bad else "test_w26_s_nightly: ok")
sys.exit(bool(bad))
