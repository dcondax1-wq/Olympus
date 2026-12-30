"""The release check of JARVIS: one real job on a clean test profile, with the power cut in the middle, and a page that says only what was seen.
    python3 tools/jarvis_release.py            run it, write docs/os/RELEASE.md        --show   print, write nothing        --skip   write the page without the job (it then says UNVERIFIED)
The job is the owner's own: "Prepare me for my next client meeting" in the invented world of tests/catalog/kit.py. The engine is the real program, started the way the installed one is
(python -m core), reached over its own address, killed (not closed) after the first finished step, and started again. No network, no AI, nothing outside this folder."""
import collections, contextlib, json, os, pathlib, platform, signal, socket, sqlite3, subprocess, sys, tempfile, threading, time, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent; Q = ROOT / "docs/os/queue"; ASK = "Prepare me for my next client meeting"
MAC, PC = 'bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/olympus.sh)"', "irm https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/scripts/desk/core.ps1 | iex"


class Core:
    """the real program on a home and a port of its own"""
    def __init__(self, home):
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); self.port = s.getsockname()[1]
        self.home, self.p = pathlib.Path(home), None
    def up(self):
        t = time.time(); self.p = subprocess.Popen([sys.executable, "-X", "utf8", "-m", "core"], cwd=ROOT, env={**os.environ, "OLYMPUS_HOME": str(self.home), "OLYMPUS_PORT": str(self.port), "OLYMPUS_TEST": "1"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        while time.time() - t < 40:
            try: self.api("status"); return round(time.time() - t, 1)
            except OSError: time.sleep(.1)
        raise RuntimeError("the program did not start in 40 seconds")
    def api(self, path, body=None):
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}/api/{path}", None if body is None else json.dumps(body).encode(), {} if body is None else {"X-Olympus": (self.home / "token").read_text(), "Content-Type": "application/json"})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=60) as f: return json.load(f)
    def kill(self): self.p and self.p.poll() is None and (self.p.send_signal(getattr(signal, "SIGKILL", signal.SIGTERM)), self.p.wait(20))
    def steps(self):
        """the finished steps right now, read straight from the file: fast enough to see the job half done"""
        with contextlib.closing(sqlite3.connect(f"file:{next(self.home.glob('*.db'))}?mode=ro", uri=True)) as q: x = q.execute("SELECT id, data FROM records WHERE kind='mission' ORDER BY made DESC").fetchone()
        return (x[0], [s for s in json.loads(x[1]).get("steps", []) if s["status"] == "done"]) if x else (None, [])
    def look(self, code):
        """read the home from outside, the way a second program would"""
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", f"import json\nfrom core import store\nprint(json.dumps({code}, default=str))"], cwd=ROOT, env={**os.environ, "OLYMPUS_HOME": str(self.home), "OLYMPUS_TEST": "1"}, capture_output=True, text=True, timeout=60); return json.loads(r.stdout or "null")


def job():
    """-> {"ok", "seen": [(what, right?, detail)]}"""
    seen = []; see = lambda what, ok, more="": seen.append([what, bool(ok), str(more)])
    with tempfile.TemporaryDirectory(prefix="release-", ignore_cleanup_errors=True) as d:
        c = Core(d); subprocess.run([sys.executable, "-X", "utf8", "-c", "from core import tools; tools.load()\nfrom tests.catalog import kit; kit.world()"], cwd=ROOT, env={**os.environ, "OLYMPUS_HOME": d, "OLYMPUS_TEST": "1"}, check=True, timeout=60)
        try:
            see("the program starts on a clean profile", True, f"{c.up()} s"); t = time.time()
            def ask():
                """in the background: a quick job is told with its result, so its answer comes only when all is done"""
                try: r = c.api("say", {"agent": "jarvis", "text": ASK}); r.get("kind") == "which" and c.api("say", {"agent": "jarvis", "text": "Maya Cole"})
                except (OSError, ValueError): pass                                    # the power went
            threading.Thread(target=ask, daemon=True).start(); id = None
            while time.time() - t < 30 and not (id and done): id, done = c.steps(); time.sleep(.002)
            see("one sentence starts the job", id, ASK)
            c.kill(); m = id and c.look(f"store.get({id!r})"); before = {s["id"]: s.get("ended") for s in (m or {}).get("steps", []) if s["status"] == "done"}; see("the power is cut in the middle", before, f"{len(before)} of {len((m or {}).get('steps', []))} steps were done"); back = c.up(); t = time.time()
            while id and time.time() - t < 60 and (m := c.look(f"store.get({id!r})"))["status"] in ("queued", "running", "waiting"): time.sleep(.3)
            see("it goes on by itself and finishes", m and m["status"] == "done", f"{m and m['status']}, back after {back} s"); see("finished steps did not run again", m and all(s.get("ended") == before[s["id"]] for s in m["steps"] if s["id"] in before), ", ".join(before))
            T, F, B = (c.look(f"store.find({k})") or [] for k in ("'task', limit=99", "'event', limit=99, what='focus'", "'brief', limit=99")); T = [x for x in T if x["title"].startswith("Prepare for")]
            see("one preparation task", len(T) == 1, "; ".join(x["title"] for x in T)); see("one timer", len(F) == 1, "; ".join(x["title"] for x in F)); b = next((x for x in B if x.get("type") == "meeting"), {}); see("the brief names where each fact is from", "[" in b.get("text", "") and "Maya" in b.get("text", ""), f"{len(b.get('text', ''))} letters"); see("nothing of the other client is in it", b and "Lund" not in b.get("text", ""))
        except Exception as e: see("the check itself", False, f"{type(e).__name__}: {e}")
        finally: c.kill()
    return {"ok": all(s[1] for s in seen), "seen": seen}


def page(j, ledger, rev, when=None):
    """j = what job() saw, or None when it was not run. Whatever was not run is called unverified, never fine"""
    n = collections.Counter(x["state"] for x in ledger.values()); skipped = [f"{i} {x['title']}" for i, x in ledger.items() if any("skipped" in str((x.get(k) or {}).get("why", "")) for k in ("normal", "edge"))]; gaps = [f"{i} {x['title']}: {x['state']}" + (f" ({x['needs']})" if x.get("needs") else "") for i, x in ledger.items() if x["state"] != "proven"]
    T = [f"# JARVIS, build {rev}", "", f"{when or time.strftime('%Y-%m-%d %H:%M')}, Python {platform.python_version()}. Written by `python3 tools/jarvis_release.py`; run it again to get the same page from this build.", "", "## Start it", "", f"- Mac: `{MAC}`", f"- PC: `{PC}`", "- On the phone: https://dcondax1-wq.github.io/renaissance/more.html", "- The version before, if this one misbehaves: `~/.olympus/bin/olympus back`", "",
         "## The whole job, on a clean profile", "", f"\"{ASK}\", with the power cut in the middle: " + ("**UNVERIFIED**, it was not run." if j is None else "**passed**" if j["ok"] else "**FAILED**"), ""]
    if j: T += [f"- {'yes' if ok else 'NO'}: {what}" + (f" ({more})" if more else "") for what, ok, more in j["seen"]] + [""]
    return "\n".join(T + ["## The task list", "", f"{n['proven']} of {len(ledger)} tasks proven (normal and hard case pass with invented data), {n['part']} half, {n['failing']} failing, {n['open']} without a test.", "", *([f"Skipped, so UNVERIFIED: {'; '.join(skipped)}", ""] if skipped else []), "## Not proven", "", *([f"- {g}" for g in gaps] or ["- Nothing."]),
                           "", "## Never tried for real", "", "- The owner's own Mac, PC, iPhone, Google, GitHub and ChatGPT accounts: every test uses invented data.", "- How the voice sounds and how fast it starts on a phone.", ""])


def main(a):
    git = lambda *x: subprocess.run(["git", "-C", str(ROOT), *x], capture_output=True, text=True).stdout.strip(); rev = git("rev-parse", "--short=10", "HEAD") + (" with unsaved changes" if git("status", "--porcelain", "--", "core", "agency/os", "friday", "connector") else "")
    j = None if "--skip" in a else job(); t = page(j, json.loads((Q / "LEDGER.json").read_text(encoding="utf-8")), rev)
    print(t if "--show" in a else "\n".join(f"{'ok ' if s[1] else 'RED'} {s[0]}  {s[2]}" for s in (j or {"seen": []})["seen"]) or "UNVERIFIED: the job was not run"); "--show" in a or (ROOT / "docs/os/RELEASE.md").write_text(t, encoding="utf-8"); return 0 if j and j["ok"] else 1


if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
