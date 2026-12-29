"""The one reading of the 15 frozen rules on June 2016 - Oct 15 2021 (PREREG.md here). The sealed exam's own code and limits, not one changed; only the source of the bars is new.

    python -X utf8 run.py OUT          # OUT/root from load.py; the result stays in OUT/private, a second run only shows it again"""
import datetime as dt, json, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); LANE = os.path.abspath(os.path.join(HERE, "..", "night1228", "oldyears")); sys.path.insert(0, LANE)
import exam
exam.SPANS = [s for s in exam.SPANS if s[0] != "2010-13"]                 # the file starts in 2016: two spans are left, the least the sealed plan allows

if __name__ == "__main__":
    out = os.path.abspath(sys.argv[1]); root = os.path.join(out, "root"); meta = json.load(open(f"{root}/data/meta.json")); keep = os.path.join(out, "private"); os.makedirs(keep, exist_ok=True); f = os.path.join(keep, "RESULT.json")
    if out.startswith(exam.REPO + os.sep): raise SystemExit("STOP: real bars and results may not lie inside the repo folder")
    if os.path.exists(f): print("Already read; one reading only, showing it again.\n" + open(os.path.join(keep, "RESULT.md")).read()); sys.exit()
    want = json.load(open(os.path.join(LANE, "seal.json")))["sha256"]; bad = [k for k, h in exam.seal().items() if want.get(k) != h]
    if bad: raise SystemExit(f"STOP: sealed files changed: {bad}")
    if not meta["overlap"]["ok"]: raise SystemExit("STOP: the Oct-Dec 2021 check has not passed. No reading.")
    yr = {int(y): n["full"] for y, n in meta["NQ"]["sessions_by_year"].items()}
    if sum(yr.get(y, 0) for y in (2016, 2017)) < 260 or sum(yr.get(y, 0) for y in (2018, 2019, 2020, 2021)) < 260: raise SystemExit("STOP: a span has too few sessions. No reading.")
    J = dict(kind=meta["kind"], read_at=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), data=meta, **exam.read(root, spans=exam.SPANS)); own = json.load(open(os.path.join(LANE, "own_years.json")))["month_today_size"]
    import contracts; off = contracts.change_days(); extra = {}                     # amendment 2: a pass must also stand without the days the file held the other contract
    for r in exam.PRIMARY + [x for x in exam.ALL if x not in exam.PRIMARY]:
        tr = [t for t in exam.TR[r] if t["day"] not in off]; v = [exam.usd(t, "NQ", exam.R.scale(t["day"])) for t in tr]; extra[r] = dict(p_money=exam.p_money(r, tr, v), month={n: exam.numbers(tr, v, a, z).get("month") for n, a, z in exam.SPANS})
    J["without_change_days"] = extra
    if meta["kind"] == "outside": exam.REAL = (*exam.REAL, "outside")
    md = exam.report(J, J["kind"], own) + "\nWithout the Fridays and Mondays the file held the next contract (a pass must stand here too): " + "; ".join(f"{r} {x['month']} luck {x['p_money']:.4f}" for r, x in extra.items()) + "\n"; json.dump(J, open(f, "w"), indent=1, default=float); open(os.path.join(keep, "RESULT.md"), "w").write(md); print(md)
