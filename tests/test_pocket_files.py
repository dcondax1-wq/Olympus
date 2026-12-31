"""The phone's pack holds every file the phone's tools ask for (owner 2026-12-31: "house party protocol" on the phone failed, docs/omega/INCIDENT_HISTORY.md was not in it).
core/ is unpacked from the pack into an empty folder and run there the way boot.py runs it (no threads, no network); every tool is called, every protocol run, and every look for a file
that the repo has and the folder does not is written down. A second, plain reading of the packed code looks for file names that are only reached with input this run cannot make.
    python3 -X utf8 -m tests.test_pocket_files [--show]"""
import ast, json, os, pathlib, shutil, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
# looked for and rightly not there: what only the computer has (the owner's own files, the bot, real leads, programs), with why
ALLOWED = {
    ".git": "the Mac's own checkout",
    "data": "the bot's price files and his board notes: only on the computer",
    "kalshilab/ledger": "the other bot's own book: only on the computer",
    "research/web_leads": "real businesses: never on the site",
    "tools/web_public/agency/leads": "real businesses: never on the site",
    "tests": "run on the computer",
    "docs/ACCOUNT_RULES.md": "only named as where the numbers come from",
    "agency/os/sections/art": "440 KB of made pictures, left out to keep the pack small: the draft says Picture to come",
}


def run(pack_dir, home):
    """inside the unpacked folder (a process of its own: nothing of the repo can be imported)"""
    import concurrent.futures as cf, faulthandler, threading, urllib.error, urllib.request
    faulthandler.dump_traceback_later(int(os.environ.get("STUCK", "150")), exit=True)
    pack_dir, repo = os.path.realpath(pack_dir), os.environ["REPO"]; seen = {}; now = [""]
    real_stat, busy = os.stat, [False]
    def note(path):
        if busy[0]: return
        busy[0] = True
        try:
            p = os.fsdecode(os.fspath(path)) if not isinstance(path, int) else ""
            p = os.path.abspath(p) if p else ""
            if p.startswith(pack_dir + os.sep) and "__pycache__" not in p and not p.endswith(".pyc"):
                n = os.path.relpath(p, pack_dir)
                try: real_stat(p)
                except OSError:
                    try: real_stat(os.path.join(repo, n)); seen.setdefault(n, now[0])
                    except OSError: pass
        finally: busy[0] = False
    def stat(path, *a, **k):
        if str(path).startswith("/opt/pw-browsers"): raise FileNotFoundError(2, "no such file", str(path))      # a phone has no browser program to drive
        note(path); return real_stat(path, *a, **k)
    os.stat = stat
    sys.addaudithook(lambda ev, a: note(a[0]) if ev in ("open", "os.scandir", "os.listdir") and a and isinstance(a[0], (str, bytes, os.PathLike)) else None)
    threading.Thread.start = lambda self: None          # the phone has one thread (boot.py)
    class Inline(cf.Executor):
        def __init__(self, *a, **k): pass
        def submit(self, fn, /, *a, **k):
            f = cf.Future()
            try: f.set_result(fn(*a, **k))
            except BaseException as e: f.set_exception(e)
            return f
    cf.ThreadPoolExecutor = Inline
    def urlopen(*a, **k): raise urllib.error.URLError("there is no internet right now")
    urllib.request.urlopen = urlopen; subprocess.Popen = None
    sys.path.insert(0, pack_dir); os.chdir(pack_dir); os.environ["OLYMPUS_HOME"] = home; os.environ["OLYMPUS_PHONE"] = "1"
    from core import missions, server, store, tools, tools_core
    tools.load(); store.meta("first") or tools_core.first_run()
    def work():
        for _ in range(60):
            if not missions.work(): break
    fill = {"string": "Maya", "integer": 1, "number": 1, "boolean": False, "array": [], "object": {}}
    ran, fails = 0, {}
    for name, t in sorted(tools.TOOLS.items()):
        now[0] = name
        for args in ({k: (v.get("enum") or [fill.get(v.get("type", "string"), "Maya")])[0] for k, v in t["params"].items() if k in t["need"]},
                     {k: (v.get("enum") or [fill.get(v.get("type", "string"), "Maya")])[0] for k, v in t["params"].items()}):
            try: out = tools.call(name, args)
            except Exception as e: out = {"ok": False, "say": f"{type(e).__name__}: {e}"}
            ran += 1; say = str(out.get("say", ""))
            broke = "FileNotFoundError" in say or "No such file" in say or "ModuleNotFoundError" in say or "No module named" in say
            if broke and not out.get("ok") and not say.startswith("I cannot read "): fails[name] = say[:200]          # (a made-up file name of this test is rightly not found)
            if store.meta("stop"): store.meta("stop", None)
    for q in ("house party protocol", "house party", "clean slate protocol", "run the house party protocol"):
        now[0] = q
        try: out = server.post("say", {"text": q}); work()
        except Exception as e: out = {"ok": False, "say": f"{type(e).__name__}: {e}"}
        ran += 1
        if not out.get("ok"): fails[q] = str(out.get("say"))[:200]
    now[0] = "missions"; work()
    for m in store.find("mission", limit=200):
        s = json.dumps(m, default=str)
        if "FileNotFoundError" in s or "No such file" in s or "No module named" in s: fails["mission " + str(m.get("title"))] = s[s.find("No ") - 80:][:240]
        elif "house" in str(m.get("title", "")).lower() and m.get("status") in ("failed", "partial"): fails["mission " + str(m.get("title"))] = str([x for x in m.get("steps", []) if x.get("status") not in ("done", "waiting")])[:300]
    now[0] = "friday"
    for n in ("history",):
        from friday import learn
        try: learn.history() if n == "history" else None
        except Exception as e: fails["friday.learn." + n] = f"{type(e).__name__}: {e}"[:200]
    os.stat = real_stat
    print("@@" + json.dumps({"ran": ran, "seen": seen, "fails": fails}))


def named(D):
    """file names written in the packed code (whole, or put together with ROOT / "a" / "b"), that the repo has and the pack does not"""
    out = {}
    for n, b in D.items():
        if not n.endswith(".py") or n.startswith("tzdata/"): continue
        for node in ast.walk(ast.parse(b.decode("utf-8"))):
            parts = None
            if isinstance(node, ast.Constant) and isinstance(node.value, str): parts = node.value
            elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
                L, x = [], node
                while isinstance(x, ast.BinOp) and isinstance(x.op, ast.Div): L.append(x.right); x = x.left
                if all(isinstance(y, ast.Constant) and isinstance(y.value, str) for y in L): parts = "/".join(y.value for y in reversed(L))
            if parts and "/" in parts and len(parts) < 200 and not parts.startswith(("/", "http", "~")) and "\n" not in parts:
                if (ROOT / parts).is_file() and parts not in D: out.setdefault(parts, n)
    return out


def main():
    sys.path.insert(0, str(ROOT))
    from tools import pocket_build as B
    D, _ = B.pack(); bad = 0
    with tempfile.TemporaryDirectory() as t:
        pk, home = os.path.join(t, "olympus"), os.path.join(t, "home"); os.makedirs(home)
        for n, b in D.items():
            p = os.path.join(pk, n); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b)
        r = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(__file__).resolve()), "--inside", pk, home], capture_output=True, text=True, timeout=240, env={**os.environ, "REPO": str(ROOT), "PYTHONPATH": "", "PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}, cwd=t)
    line = next((l for l in r.stdout.splitlines() if l.startswith("@@")), None)
    if not line: print("FAIL the phone's engine did not run:\n" + r.stderr[-3000:]); return 1
    R = json.loads(line[2:]); N = named(D)
    import re
    LIVE = {a for a, _ in json.loads(re.search(r"const LIST = (\[.*?\]);  ", (ROOT / "tools/web_public/jarvis/pocket/worker.js").read_text("utf-8"))[1])}     # the worker fetches these from the site, fresh
    gone = {n: f"asked by {w or 'the start'}" for n, w in R["seen"].items() if n not in D and n not in LIVE}
    for n, w in N.items():
        if n not in LIVE: gone.setdefault(n, f"named in {w}")
    unknown = {n: w for n, w in gone.items() if not any(n == a or n.startswith(a.rstrip("/") + "/") for a in ALLOWED)}
    def check(name, ok, more=""):
        nonlocal bad; bad += not ok; print(f"{'PASS' if ok else 'FAIL'} {name}{'' if ok else ' | ' + more}")
    check(f"every tool runs on the phone's files ({R['ran']} calls) without a missing file or module", not R["fails"], json.dumps(R["fails"], indent=1)[:2500])
    check("no file the tools ask for is left out of the pack", not unknown, "".join(f"\n  {n}  ({w})" for n, w in sorted(unknown.items())))
    check("the incident history is in the pack", "docs/omega/INCIDENT_HISTORY.md" in D)
    if "--show" in sys.argv:
        for n, w in sorted(gone.items()): print("  left out:", n, "|", w, "| allowed" if n not in unknown else "")
    print(f"{3 - bad}/3"); return 1 if bad else 0


if __name__ == "__main__":
    if "--inside" in sys.argv: i = sys.argv.index("--inside"); run(sys.argv[i + 1], sys.argv[i + 2])
    else: sys.exit(main())
