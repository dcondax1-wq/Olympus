"""How much of what he says does JARVIS get? One command, under two minutes, no key, no network, nothing of his:
    python tools/jarvis_exam.py            score by area and the ten worst misses (invented sentences, on the real page)
    python tools/jarvis_exam.py --all      every sentence, about three minutes
    python tools/jarvis_exam.py --only lists,money     one or two areas     --file f.txt   another exam     --json out.json   the numbers for a machine
Each night another mix of tests/brain/exam*.txt is said to the page, every line in a new talk; with the time up it stops, and says how many it got through.
The exam lines are kept out of what the reader learns from (tests/brain/data.py), so this is a fair figure and not a memory test. Needs node and playwright."""
import argparse, collections, datetime, json, os, pathlib, random, shutil, subprocess, sys, tempfile, time
ROOT = pathlib.Path(__file__).resolve().parent.parent; HERE = ROOT / "tests" / "brain"
WORST = {"wrong": 0, "asked": 2, "lost": 1}                                    # doing another thing than he said is worse than saying it did not get it
WORDS = {"wrong": "did or said something else", "lost": "did not get it", "asked": "asked him back"}


def kind(r):
    say = (r.get("text") or "").lower(); did = f"{r.get('did') or ''} {r.get('intent') or ''}".strip()
    return "lost" if not say or not did or any(x in did for x in ("no_answer", "ai_down", "tool_error", "nothing", "lost")) else "asked" if say.rstrip().endswith("?") else "wrong"


def main(a=None):
    p = argparse.ArgumentParser(); p.add_argument("--all", action="store_true"); p.add_argument("--only", default=""); p.add_argument("--file", action="append"); p.add_argument("--json"); p.add_argument("--seconds", type=int, default=85); p.add_argument("--model", default=""); o = p.parse_args(a)
    node = shutil.which("node")
    if not node: print("This needs node, which is not on this computer."); return 2
    lines = [l for f in (o.file or sorted(HERE.glob("exam*.txt"))) for l in pathlib.Path(f).read_text("utf-8").splitlines() if l.strip() and l[0] != "#"]; random.Random(datetime.date.today().toordinal()).shuffle(lines); t0 = time.time()
    with tempfile.TemporaryDirectory() as d:
        f, out = pathlib.Path(d, "lines.txt"), pathlib.Path(d, "out.json"); f.write_text("\n".join(lines), "utf-8")
        cmd = [node, str(HERE / "run.cjs"), str(f), "--out", str(out), "--pages", str(max(2, min(4, os.cpu_count() or 2)))] + ([] if o.all else ["--seconds", str(o.seconds)]) + (["--areas", o.only] if o.only else []) + (["--model", o.model] if o.model else [])
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=900)
        if r.returncode or not out.exists(): print("The exam did not run: " + ((r.stdout + r.stderr).strip().splitlines() or ["no reason given"])[-1][:300]); return 2
        rows = [x for x in json.loads(out.read_text("utf-8")) if x]
    if not rows: print("No sentence was asked."); return 2
    by = collections.defaultdict(lambda: [0, 0])
    for x in rows: by[x["area"]][1] += 1; by[x["area"]][0] += bool(x["ok"])
    good = sum(bool(x["ok"]) for x in rows); print(f"JARVIS got {good} of {len(rows)} sentences: {100 * good / len(rows):.0f}%  (no key, first day on a phone{', with its small model' if o.model else ''}; {time.time() - t0:.0f} seconds; {len(lines)} in the book)\n")
    for k, (g, n) in sorted(by.items(), key=lambda v: v[1][0] / v[1][1]): print(f"  {k:<10} {g:>3}/{n:<3} {100 * g / n:>4.0f}%  {'#' * round(20 * g / n)}")
    bad = sorted((x for x in rows if not x["ok"]), key=lambda x: (WORST[kind(x)], by[x["area"]][0] / by[x["area"]][1]))
    print(f"\nThe {min(10, len(bad))} worst of {len(bad)} misses:" if bad else "\nNo misses.")
    for x in bad[:10]: print(f"  \"{x['say']}\"  ({x['wish']}: {WORDS[kind(x)]})\n      {' '.join((x.get('text') or 'no answer').split())[:130]}")
    if o.json: pathlib.Path(o.json).write_text(json.dumps({"day": datetime.date.today().isoformat(), "good": good, "of": len(rows), "areas": {k: v for k, v in by.items()}, "worst": [{"q": x["say"], "wish": x["wish"], "why": kind(x)} for x in bad[:10]]}, indent=1), "utf-8")
    return 0


if __name__ == "__main__": sys.exit(main())
