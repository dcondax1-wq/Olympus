"""python3 fetch.py HOME [branch]   puts the newest Olympus core in HOME/app: only the folders and files below, from the public repo, one fixed version, every file checked.
The whole repo is 2 GB, so its ready-made tarball is no use here: GitHub lists the folders and only their files are loaded (unchanged ones are taken from the copy
already here). The new copy replaces the old one only when it is complete and compiles; HOME/app.old is the one before. Standard library only: it runs before the core exists."""
import concurrent.futures, hashlib, json, os, pathlib, py_compile, shutil, sys, time, urllib.error, urllib.parse, urllib.request

REPO, FOLDERS = "dcondax1-wq/Olympus", ("core", "connector", "friday", "agency/os", "docs/os", "kalshilab/ledger")
ALSO = ("agency/__init__.py", "agency/pricing.json", "research/lit/mffu_rules.json", "research/lab/last_report.json", "research/missedledger/ledger.json", "research/kalshi_cloud/ledger.json",
        "trading_off.json", "data/board/shared.jsonl", "docs/omega/INCIDENT_HISTORY.md", "tools/live_trades.py", *(f"engine/{n}.py" for n in ("__init__", "cme_calendar", "instruments", "nowindow", "sizing")),
        *(f"tools/web_public/{n}" for n in ("trading/trades.json", "board/board.json", "status_feed.json")))
# single files the core and FRIDAY read, as fresh as the last update; one that is not there is left out. The pages never come from here: the start sets OLYMPUS_SITE to nothing
API, RAW = os.environ.get("OLY_API", "https://api.github.com"), os.environ.get("OLY_RAW", "https://raw.githubusercontent.com"); KEY = os.environ.get("OLY_TOKEN")           # tests only


def get(url, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "olympus-core", "Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {KEY}"} if KEY and url.startswith(API) else {})}), timeout=30) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code in (403, 429): sys.exit("GitHub allows only so many downloads per hour from one place. Try again in an hour.")
        except OSError: pass
        time.sleep(n * 2)
    sys.exit("The download did not come through. Is this computer online? The old copy, if there is one, is untouched.")


def blob(b): return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def main(home, ref="pc"):
    home = pathlib.Path(home); app, new, old = home / "app", home / "app.new", home / "app.old"; c = get(f"{API}/repos/{REPO}/commits/{urllib.parse.quote(ref, safe='')}")
    if not c: sys.exit(f"There is no version called {ref}.")
    sha = json.loads(c)["sha"]; files = {}
    for d in FOLDERS:
        t = json.loads(get(f"{API}/repos/{REPO}/git/trees/{sha}:{urllib.parse.quote(d)}?recursive=1") or b'{"tree": []}')
        if t.get("truncated"): sys.exit("The list of files came in incomplete.")
        files.update({f"{d}/{f['path']}": f["sha"] for f in t["tree"] if f["type"] == "blob" and f["mode"] in ("100644", "100755")})          # no links
    if "core/__main__.py" not in files: sys.exit(f"The version {ref} has no Olympus core in it yet.")
    files.update({p: None for p in ALSO})
    if any(".." in p.split("/") or p.startswith("/") or "\\" in p or ":" in p for p in files): sys.exit("The list of files looks wrong. Nothing was changed.")
    shutil.rmtree(new, True)
    def one(p):
        want, here = files[p], app / p; b = here.read_bytes() if here.is_file() else None
        if b is None or blob(b) != want: b = get(f"{RAW}/{REPO}/{sha}/{urllib.parse.quote(p)}")
        if b is None and not want: return 0
        if b is None or want and blob(b) != want: raise ValueError(p)
        f = new / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b)
        if p.endswith(".py"): py_compile.compile(str(f), doraise=True, cfile=str(new / ".check" / (blob(p.encode()) + ".pyc")))
        return 1
    try:
        with concurrent.futures.ThreadPoolExecutor(8) as e: n = sum(e.map(one, files))
    except (ValueError, py_compile.PyCompileError) as x: shutil.rmtree(new, True); sys.exit(f"A file came in damaged ({type(x).__name__}). Nothing was changed. Run the same line again.")
    shutil.rmtree(new / ".check", True); (new / "VERSION").write_text(f"{ref} {sha}\n"); shutil.rmtree(old, True)
    if app.exists(): app.rename(old)
    new.rename(app); print(f"{n} files, version {sha[:8]}")


if __name__ == "__main__": main(*sys.argv[1:3])
