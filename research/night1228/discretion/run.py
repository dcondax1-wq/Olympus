"""One command reruns the whole lane: python research/night1228/discretion/run.py  -> all json/csv files + results.json (about a minute)."""
import json, os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
def go(*jobs):
    P = [(j, subprocess.Popen([sys.executable, *j.split()], cwd=H, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for j in jobs]
    for j, p in P:
        o = p.communicate()[0]; print("ok  " if p.returncode == 0 else "FAIL", j)
        if p.returncode: print(o[-1500:]); sys.exit(1)
go("test_lane.py", "part1.py", "part2.py"); go(*(f"systems.py {s}" for s in ("S1", "S2", "S3", "N"))); go(*(f"systems.py {s} all" for s in ("S1", "S2", "S3", "N"))); go("part3.py", "practice.py final", *(f"placebo.py {s}" for s in ("S1", "S2", "S3")))
L = lambda f: json.load(open(os.path.join(H, f)))
R = dict(lane="discretion", fills="1 MNQ, 4 ticks in / 2 ticks out worse, $1.90 costs", part1=L("part1.json"), part2=L("part2.json"), systems_all_days={s: L(f"sys_{s}_all.json") for s in ("S1", "S2", "S3", "N")}, systems_without_practice_days={s: L(f"sys_{s}.json") for s in ("S1", "S2", "S3", "N")}, part3=L("part3.json"), random_twins={s: L(f"placebo_{s}.json") for s in ("S1", "S2", "S3")}, practice={f"round{i}": L(f"practice/graded_r{i}.json") for i in (1, 2, 3)})
json.dump(R, open(os.path.join(H, "results.json"), "w"), indent=1); print("results.json written")
