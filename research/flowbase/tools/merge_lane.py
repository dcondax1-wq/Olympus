"""Captain only: python -X utf8 research/flowbase/tools/merge_lane.py <lane>
Fetches night-1225-of-<lane>, refuses it when it touches anything outside its own folder or carries a file that looks like raw market
records (public repo), then merges it and rebuilds the base. --look only reports."""
import os, subprocess, sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
RAW = (".parquet", ".feather", ".gz", ".zip", ".zst", ".dbn", ".bin", ".npy", ".npz", ".h5", ".db", ".sqlite", ".arrow", ".pkl")
def git(*a, ok=True):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if ok and r.returncode: sys.exit(f"git {' '.join(a)}\n{r.stdout}{r.stderr}")
    return r.stdout.strip()
def main():
    lane, look = sys.argv[1], "--look" in sys.argv
    git("fetch", "-q", "origin", f"night-1225-of-{lane}"); tip = git("rev-parse", "FETCH_HEAD"); base = git("merge-base", "HEAD", tip)
    stop, big = [], []
    for line in git("diff", "--name-status", "--no-renames", base, tip).splitlines():
        kind, path = line.split("\t", 1)
        if not path.startswith(f"research/flowbase/{lane}/") and not (lane == "z-skeptic" and path.startswith("research/flowbase/SKEPTIC")): stop.append(f"outside its folder: {kind} {path}")
        if kind == "D": continue
        size = int(git("cat-file", "-s", f"{tip}:{path}"))
        if path.lower().endswith(RAW): stop.append(f"looks like data: {path} ({size:,} bytes)")
        elif size > 300_000: big.append(f"big, look inside first: {path} ({size:,} bytes)")
    # a raw file added and removed again would still be public in the history
    for path in set(git("log", "--name-only", "--diff-filter=A", "--format=", f"{base}..{tip}").split("\n")):
        if path.lower().endswith(RAW) and not any(path in s for s in stop): stop.append(f"in the history: {path}")
    print(f"{lane} {tip[:8]}", *(stop + big or ["clean"]), sep="\n  ")
    if look: return 0
    if stop or (big and "--big-ok" not in sys.argv): return 1
    git("-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "merge", "--no-ff", "-q", "-m", f"Flow base: merge lane {lane}", tip)
    return subprocess.run([sys.executable, "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build.py")], cwd=ROOT).returncode
sys.exit(main())
