"""python3 fetch.py HOME [branch]   puts the newest Olympus core in HOME/app: only the folders below and what their NEEDS.txt lists name, from the public repo, one fixed version, every file checked.
The whole repo is 2 GB, so its ready-made tarball is no use here: GitHub lists the folders and only those files are loaded (unchanged ones are taken from the copy
already here). The new copy replaces the old one only when it is complete, compiles and has opened a copy of his records; HOME/app.old is the one before.
python3 fetch.py --back HOME   puts that one back. Standard library only: it runs before the core exists."""
import concurrent.futures, contextlib, hashlib, json, os, pathlib, py_compile, shutil, socket, sqlite3, subprocess, sys, tempfile, time, urllib.error, urllib.parse, urllib.request

REPO, FOLDERS = "dcondax1-wq/Olympus", ("core", "connector", "friday", "agency/os", "docs/os")          # plus what each one's NEEDS.txt names: one file, or one folder/ , per line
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


def trial(app, home, new=False):
    """does this build start, and does it read his records? On a copy, so a bad build never touches them -> "" or its last words. A new one has to do more: every part for the Mac is whole, and the started
    program answers. The one before already ran here: nothing of that may stand in the way back to it"""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        if (home / "core.db").is_file():
            with contextlib.closing(sqlite3.connect(home / "core.db")) as a, contextlib.closing(sqlite3.connect(pathlib.Path(t) / "core.db")) as b: a.backup(b)
        try: r = subprocess.run([sys.executable, "-c", "import os, sys; from core import server, store, tools; tools.load(); store.find(limit=5); bad = [f'{k}: {v}' for k, v in tools.BROKEN.items() if k.startswith('tools_mac')] if os.environ.get('OLY_WHOLE') else []; print('fine' if not bad else bad[0], len(tools.TOOLS))"], cwd=app, env={**os.environ, "OLYMPUS_HOME": t, "OLYMPUS_TEST": "1", "PYTHONDONTWRITEBYTECODE": "1", **({"OLY_WHOLE": "1"} if new and (sys.platform == "darwin" or os.environ.get("OLY_MAC")) else {})}, capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as e: return type(e).__name__
        if r.returncode or not r.stdout.strip().split("\n")[-1].startswith("fine"): return ((r.stderr or r.stdout).strip().split("\n") or ["no words"])[-1][:200]
        return answers(app, t) if new else ""


def answers(app, t, wait=60):
    """the whole program, started for a moment with an empty home and on a free place: does it answer? No records of his are in there and his notes are out of reach, so nothing of his runs twice and nothing is written -> "" or why not"""
    with contextlib.closing(socket.socket()) as s: s.bind(("127.0.0.1", 0)); n = s.getsockname()[1]
    h = pathlib.Path(t) / "empty"; h.mkdir(); web = urllib.request.build_opener(urllib.request.ProxyHandler({})); end = time.time() + wait
    with open(h / "out", "w+b") as out:
        p = subprocess.Popen([sys.executable, "-m", "core"], cwd=app, env={**os.environ, "OLYMPUS_HOME": str(h), "OLYMPUS_VAULT": str(h / "none"), "OLYMPUS_PORT": str(n), "OLYMPUS_TEST": "1", "PYTHONDONTWRITEBYTECODE": "1"}, stdin=subprocess.DEVNULL, stdout=out, stderr=out)
        try:
            while time.time() < end and p.poll() is None:
                with contextlib.suppress(OSError, ValueError):
                    if "at" in json.loads(web.open(f"http://127.0.0.1:{n}/api/stamp", timeout=5).read()): return ""
                time.sleep(.2)
            out.seek(0); return (out.read().decode("utf-8", "replace").strip().split("\n")[-1] or "it does not answer")[:200] if p.poll() is not None else "it does not answer"
        finally:
            p.terminate()
            try: p.wait(10)
            except subprocess.TimeoutExpired: p.kill(); p.wait(10)


def back(home):
    """the build before this one, in one step; his records and settings are not in there, so they stay. A second "back" returns to the newer one"""
    home = pathlib.Path(home); app, old, side = home / "app", home / "app.old", home / "app.side"
    if not (old / "core").is_dir(): sys.exit("There is no version before this one on this computer.")
    if (why := trial(old, home)): sys.exit(f"The version before does not start with your records ({why}). Nothing was changed.")
    shutil.rmtree(side, True); os.chdir(home)
    try: app.exists() and app.rename(side)
    except OSError: sys.exit("Olympus is still running from that folder. Close it first (on Windows: sign out and in again), then say it again. Nothing was changed.")
    old.rename(app)
    if side.exists(): side.rename(old)
    print(f"Back to version {(app / 'VERSION').read_text().split()[-1][:8] if (app / 'VERSION').is_file() else 'before'}")


def blob(b): return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
def main(home, ref="pc"):
    home = pathlib.Path(home); app, new, old = home / "app", home / "app.new", home / "app.old"; c = get(f"{API}/repos/{REPO}/commits/{urllib.parse.quote(ref, safe='')}")
    if not c: sys.exit(f"There is no version called {ref}.")
    sha = json.loads(c)["sha"]; files = {}
    def add(d):
        t = json.loads(get(f"{API}/repos/{REPO}/git/trees/{sha}:{urllib.parse.quote(d)}?recursive=1") or b'{"tree": []}')
        if t.get("truncated"): sys.exit("The list of files came in incomplete.")
        files.update({f"{d}/{f['path']}": f["sha"] for f in t["tree"] if f["type"] == "blob" and f["mode"] in ("100644", "100755")})          # no links
    for d in FOLDERS: add(d)
    for f in [f for f in files if f.endswith("/NEEDS.txt")]:
        for l in (get(f"{RAW}/{REPO}/{sha}/{f}") or b"").decode().split("\n"):
            if (l := l.split("#")[0].strip()): add(l[:-1]) if l.endswith("/") else files.setdefault(l)
    if "core/__main__.py" not in files: sys.exit(f"The version {ref} has no Olympus core in it yet.")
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
    shutil.rmtree(new / ".check", True); (new / "VERSION").write_text(f"{ref} {sha}\n")
    if (why := trial(new, home, new=True)): shutil.rmtree(new, True); sys.exit(f"The new version did not start ({why}). The one you have stays as it is.")
    shutil.rmtree(old, True)
    if app.exists(): app.rename(old)
    new.rename(app); print(f"{n} files, version {sha[:8]}")


if __name__ == "__main__": back(sys.argv[2]) if sys.argv[1:2] == ["--back"] else main(*sys.argv[1:3])
