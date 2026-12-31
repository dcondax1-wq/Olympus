"""A project's code, from "what is broken" to "continue tomorrow" (J401-J420). He speaks; git, the project's own tests and the files answer. No free command anywhere.

Three walls: (1) his folder is only read. Every change is made in a trial: a second copy on a branch of its own under ~/.olympus/trials. (2) Lines an AI wrote run only after his yes to exactly those
lines (code_run, level ask, tied to the fingerprint of the change). (3) Back into his folder only with code_take, his yes again. Nothing here deploys, pushes or opens a private file such as .env."""
import ast, datetime as dt, hashlib, http.server, json, os, pathlib, plistlib, re, shutil, signal, socket, subprocess, sys, threading, time
from . import brain, connections as C, context as X, store, tools, tools_docs as TD, tools_mac as M
from .tools import Refused, tool
from .tools_docs import join, n_

DEV, T, S = "Projects and coding", {"type": "string", "maxLength": 300}, {"type": "string", "maxLength": 6000}
SRC = {".py", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".css", ".html", ".sh", ".swift", ".sql", ".json", ".toml", ".yml", ".yaml", ".md"}; LANG = SRC - {".json", ".toml", ".yml", ".yaml", ".md"}
SKIP = {"node_modules", "__pycache__", "dist", "build", "venv", "vendor", "coverage", "target"}
GITENV = {"GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1", "GIT_OPTIONAL_LOCKS": "0", "GIT_PAGER": "cat"}
def ready(): return True if shutil.which("git", path=M.PATH) else "Work on code needs git. It is on your Mac or PC, not in this phone."
def clean(k): return {**{a: b for a, b in os.environ.items() if a.upper() in ("HOME", "LANG", "TMPDIR", "SYSTEMROOT", "COMSPEC", "PATHEXT", "USERPROFILE", "TEMP", "TMP", "APPDATA", "LOCALAPPDATA")}, "PATH": M.PATH, **k}
def git(f, *a, ok=True, feed=None):
    """git without hooks, helpers or a question; "" on failure unless ok"""
    q = subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", "-c", "core.quotepath=false", "-c", "user.name=JARVIS", "-c", "user.email=jarvis@localhost", "-C", str(f), *a], input=feed, capture_output=True, timeout=60, env=clean(GITENV))
    if q.returncode and ok: raise Refused("Git said: " + (store.clean(q.stderr.decode("utf-8", "replace")).strip().split("\n")[-1][:160] or "no"), "failed")
    return "" if q.returncode else q.stdout.decode("utf-8", "replace").strip("\n")
def isgit(f): return (pathlib.Path(f) / ".git").exists()
def slug(t): return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40] or "try"
def words(t): return [w for w in re.findall(r"[a-z0-9]+", str(t).lower()) if len(w) > 2 and w not in STOP]
STOP = set("the this that and for with into from does why find where what which build better make add new show how can you please our your his her its was were are has have feature workflow behavior behaviour implemented code project thing one safely again now get".split())


# ------------------------------------------------------------------ which project, which files
def cur(q=""):
    """(the project record, its folder)"""
    q = re.sub(r"^(?:the|this|my|that) |\b(?:project|repo|code|app)$", "", q.strip(), flags=re.I).strip(); p = M.project(q) if q else X.project()
    if not p:
        L = [x for x in store.find("project", limit=200) if x.get("folder") and isgit(x["folder"])]
        if len(L) != 1: raise Refused("Which project?" if L else "No project with code is here yet. Say: approve the folder, and its name.", "which" if L else "not_ready", **({"slot": "project", "choices": [{"id": x["title"], "title": x["title"]} for x in L[:6]]} if L else {}))
        p = L[0]
    return p, M.workspace(p)
def files(f, kinds=SRC, most=4000):
    """the project's own files, nothing private, nothing it only downloaded"""
    f = pathlib.Path(f); L = git(f, "ls-files", "-co", "--exclude-standard", ok=False).split("\n") if isgit(f) else [str(pathlib.Path(d, n).relative_to(f)) for d, sub, N in os.walk(f) if not sub.__setitem__(slice(None), [s for s in sub if s not in SKIP and not M.NEVER.match(s)]) for n in N]
    return [x for x in dict.fromkeys(L) if x and pathlib.Path(x).suffix.lower() in kinds and not SKIP & set(x.split("/")) and not any(M.NEVER.match(y) for y in x.split("/")) and not (f / x).is_symlink() and (f / x).is_file() and (f / x).stat().st_size < 400_000][:most]
def body(f, x): return (pathlib.Path(f) / x).read_text(encoding="utf-8", errors="replace")
DEF = re.compile(r"^[ \t]*(?:export )?(?:default )?(?:async )?(?:def|function|class)\*? +(?P<a>\w+)|^[ \t]*(?:export )?(?:const|let|var) (?P<b>\w+) *= *(?:async )?(?:\([^)\n]*\)|\w+) *=>|^[ \t]*(?:export )?(?:const|let|var) (?P<c>\w+) *= *(?:async )?function", re.M)
def names(t): return [(m["a"] or m["b"] or m["c"], t.count("\n", 0, m.start(m.lastgroup)) + 1) for m in DEF.finditer(t)]
def istest(x): return bool(re.search(r"(?:^|/)(?:tests?|spec|__tests__)/|(?:^|/)test_|[._](?:test|spec)\.", x))
def split(w): return set(re.findall(r"[a-z0-9]+", re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", w).lower()))
def hits(f, q, tests=False):
    """[(score, file, line, name)]: definitions whose name, comment or lines carry his words"""
    W, out = words(q), []; same = lambda a, B: any(a == b or len(a) > 4 and (b.startswith(a[:-1]) or a.startswith(b)) and len(b) > 3 for b in B)
    for x in files(f, LANG):
        if istest(x) != tests: continue
        t = body(f, x); L = t.split("\n"); N = names(t)
        for i, (n, ln) in enumerate(N):
            own = split(n); near = set(re.findall(r"[a-z0-9]+", " ".join(L[max(0, ln - 3):min(len(L), (N[i + 1][1] - 1) if i + 1 < len(N) else ln + 40)]).lower())); s = sum(3 if same(w, own) else 1 if same(w, near) else 0 for w in W)
            if s: out.append((s, x, ln, n))
    return sorted(out, key=lambda h: (-h[0], h[1], h[2]))
def at(h): return f"{h[1]}:{h[2]}"


def own(): return pathlib.Path(__file__).resolve().parents[1]
def places():
    out = []
    for r in M.roots():
        for d, sub, N in os.walk(r):
            if ".git" in sub or ".git" in N: out.append(pathlib.Path(d)); sub[:] = []; continue
            sub[:] = [] if len(pathlib.Path(d).relative_to(r).parts) > 3 else [s for s in sub if s not in SKIP and not M.NEVER.match(s) and not s.endswith(".app")]
    return out + ([own()] if isgit(own()) and own() not in out else [])
def pack(f):
    try: return json.loads(body(f, "package.json"))
    except (OSError, ValueError): return {}
def launch(f):
    """how this project starts, as it says itself"""
    f = pathlib.Path(f); s = pack(f).get("scripts") or {}
    return "npm dev" if "dev" in s else "npm start" if "start" in s else "python app" if (f / "app.py").is_file() else "static site" if (f / "index.html").is_file() else "python core" if (f / "core/__main__.py").is_file() else ""
RUN = {"npm dev": "npm run dev", "npm start": "npm start", "python app": "python3 app.py", "static site": "python3 -m http.server", "python core": "python3 -m core", "python tests": "python3 -m unittest discover -s tests", "node tests": "node --test", "npm test": "npm test", "npm build": "npm run build", "olympus smoke": "python3 tests/smoke.py", "git status": "git status"}


@tool("code_source", "Find a project's active source: repository, branch, instructions, how it starts", DEV, "read", {"name": T}, ready=ready, hear=[r"^(?:find|where is|where's|show(?: me)?|locate) (?:the )?(?:active |real |right |current )?(?P<name>.+?)(?:'s)? (?:source(?: code)?|repo(?:sitory)?|code ?base)$"])
def code_source(ctx, name="this"):
    W = [w for w in words(name) if w not in ("source", "active")]; L = []
    for f in places():
        t = git(f, "log", "-1", "--format=%ct|%h|%s", ok=False).split("|", 2); url = re.sub(r"//[^/@]*@", "//", git(f, "config", "--get", "remote.origin.url", ok=False)); title = " ".join([f.name, url, (body(f, "README.md")[:200] if (f / "README.md").is_file() else "")]).lower()
        if not W or all(w in title for w in W): L.append({"folder": str(f), "repository": url, "branch": git(f, "branch", "--show-current", ok=False) or "no branch", "commit": t[1] if len(t) > 2 else "", "last": t[2] if len(t) > 2 else "no commit yet", "when": float(t[0] or 0), "guides": [n for n in ("CLAUDE.md", "AGENTS.md", "README.md", "CONTRIBUTING.md") if (f / n).is_file()], "start": launch(f)})
    if not L:
        apps = [p for r in [pathlib.Path("/Applications"), pathlib.Path.home() / "Applications", *M.roots()] if r.is_dir() for p in [*r.glob("*.app"), *r.glob("*/*.app")] if all(w in p.name.lower() for w in W)]
        if apps:
            try: v = plistlib.loads((apps[0] / "Contents/Info.plist").read_bytes()).get("CFBundleShortVersionString", "")
            except Exception: v = ""
            return {"say": f"Only the installed app is here: {apps[0].name}{' ' + v if v else ''}. That is the finished product, not its source: a change in it is lost with the next update. Approve the folder that holds the source, or tell me its repository.", "app": str(apps[0]), "source": None}
        raise Refused(f"I find no source{' for ' + ' '.join(W) if W else ''} in the folders you approved.", "not_ready")
    L.sort(key=lambda x: -x["when"]); a = L[0]; more = [x for x in L[1:]]
    return {"say": f"{pathlib.Path(a['folder']).name}, branch {a['branch']}, last change “{a['last'][:70]}”{' on ' + store.nice(dt.datetime.fromtimestamp(a['when']), '%b %d') if a['when'] else ''}. {'Instructions: ' + join(a['guides']) + '.' if a['guides'] else 'No instructions file in it.'} {'It starts with ' + RUN[a['start']] + '.' if a['start'] else 'It does not say how it starts.'}" + (f" There {'is' if len(more) == 1 else 'are'} {n_(len(more), 'older copy', 'older copies')}: {join(x['folder'] for x in more[:3])}. I take the one changed last." if more else ""), "source": a, "others": more}


# ------------------------------------------------------------------ the project's own checks
OFF = re.compile(r"ECONNREFUSED|connection refused|could not connect|ENOTFOUND|getaddrinfo|name or service not known|no route to host|max retries exceeded", re.I); HOST = re.compile(r"\b((?:localhost|\d{1,3}(?:\.\d{1,3}){3}|[a-z][\w-]*(?:\.[\w-]+)+)[: ]+(?:port )?\d{2,5})\b", re.I)
def found(f):
    """[(check, sub folder)] this project has"""
    f, out = pathlib.Path(f), []
    for sub in ["", *sorted(d.name for d in f.iterdir() if d.is_dir() and not d.is_symlink() and d.name not in SKIP and not M.NEVER.match(d.name))]:
        d = f / sub; s = pack(d).get("scripts") or {}; js = any(re.search(r"\.(?:test|spec)\.m?js$", x.name) for x in [*d.glob("*.js"), *d.glob("*.mjs"), *d.glob("test*/*.*js")])
        if (d / "tests").is_dir() and any((d / "tests").glob("test*.py")): out.append(("python tests", sub))
        if s.get("test") and "no test specified" not in s["test"]: out.append(("npm test", sub))
        elif js: out.append(("node tests", sub))
    return out
def data(f): return {x: hashlib.sha256((pathlib.Path(f) / x).read_bytes()).hexdigest()[:16] for x in files(f, {".json", ".csv", ".yml", ".yaml", ".sql", ".txt"}) if re.search(r"(?:^|/)(?:fixtures?|testdata|test_data|samples?)/|(?:^|/)tests?/.*\.(?:json|csv|ya?ml|txt)$", x)}
def may(p, f, check, sub=""): return f"{p['id']}|{pathlib.Path(f) / sub if sub else f}|{check}" in (store.meta("checks") or [])
def execute(cmd, f, timeout=240, **env):
    exe = shutil.which(cmd[0], path=M.PATH)
    if not exe: raise Refused(f"{cmd[0]} is not installed on this computer.", "not_ready")
    q = subprocess.Popen([exe, *cmd[1:]], cwd=f, env=clean({"CI": "1", "PYTHONDONTWRITEBYTECODE": "1", **env}), stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=not M.WIN, creationflags=0x08000000 if M.WIN else 0)
    try: out = q.communicate(timeout=timeout)[0]
    except subprocess.TimeoutExpired: halt(q); q.communicate(); raise Refused("That took longer than 4 minutes, so I stopped it.", "limit")
    return q.returncode, store.clean(out[-60_000:])
def halt(q):
    try: M.run(["taskkill", "/F", "/T", "/PID", str(q.pid)]) if M.WIN else os.killpg(q.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError): pass
def read(code, out):
    """what a test run said: how many, which failed, and which only failed because something it needs was off"""
    F = {}
    for b in re.split(r"\n(?=={20,}\n)", "\n" + out)[1:]:
        if m := re.search(r"^(?:FAIL|ERROR): (\S+)(?: \(([^)]*)\))?", b, re.M): F[(m[2] if m[2] and m[1] in m[2] else f"{m[2]}.{m[1]}" if m[2] else m[1]).replace("unittest.loader._FailedTest.", "")] = b
    if not F:
        for m in re.finditer(r"^\s*(?:not ok \d+ - |✖ |✕ |× |● )(.+?)(?: \([\d.]+ ?ms\))?$", out, re.M): F.setdefault(m[1].strip(), out[m.start():m.start() + 2500])
    off = {n: (HOST.search(b) or ["a service it needs"])[0] for n, b in F.items() if OFF.search(b)}; why = {n: next((l.strip() for l in reversed(b.strip().split("\n")) if re.match(r"\s*(?:\w+(?:Error|Exception)\b|error:)", l)), "")[:200] for n, b in F.items()}
    c = re.search(r"^Ran (\d+) test", out, re.M) or re.search(r"^# tests (\d+)", out, re.M) or re.search(r"Tests?:.*?(\d+) total", out)
    return {"passed": code == 0, "count": int(c[1]) if c else None, "fails": [n for n in F if n not in off], "off": off, "why": why, "tail": out[-3000:]}
def rev(f): return git(f, "rev-parse", "--short", "HEAD", ok=False) if isgit(f) else ""
def dirty(f): return [l[3:].split(" -> ")[-1].strip('"') for l in git(f, "status", "--porcelain", ok=False).split("\n") if l] if isgit(f) else []
def baseline(ctx, p, f):
    L = found(f)
    if not L: raise Refused(f"{p['title']} has no tests I know how to run.", "not_ready")
    no = [(c, s) for c, s in L if not may(p, f, c, s)]
    if no: a = tools.call("check_allow", {"project": p["title"], "check": no[0][0], **({"sub": no[0][1]} if no[0][1] else {})}, ctx["agent"]); raise Refused(f"May I run {RUN[no[0][0]]} in {p['title']}{'/' + no[0][1] if no[0][1] else ''}? It is the project's own code. Your OK once is enough, then ask me again.", "waiting", approval=a.get("approval"))
    R = [{"check": c, "sub": s, **read(*execute(M.CHECKS[c], pathlib.Path(f) / s))} for c, s in L]
    return store.put("checkrun", {"title": f"Checks of {p['title']}", "project": p["id"], "folder": str(f), "commit": rev(f), "dirty": dirty(f), "checks": R, "good": all(r["passed"] for r in R), "data": data(f)}, client=p["client"], by=ctx["agent"])
def last(p, **k): return next(iter(store.find("checkrun", limit=1, project=p["id"], **k)), None)


@tool("code_checks", "Run a project's own tests and say what is broken, what was already broken and what only needs a service that is off", DEV, "write", {"project": T}, ready=ready, hear=[r"^(?:what is|what's|show me what is) (?:already |currently |now )?broken(?: (?:in|with) (?P<project>.+))?$", r"^(?:run|do) (?:all )?the (?:checks|tests)(?: (?:in|of|for) (?P<project>.+))?$"])
def code_checks(ctx, project=""):
    p, f = cur(project); old = last(p); r = baseline(ctx, p, f); F = [n for c in r["checks"] for n in c["fails"]]; off = {n: h for c in r["checks"] for n, h in c["off"].items()}; was = {n for c in (old or {}).get("checks", []) for n in c["fails"]}; N = sum(c["count"] or 0 for c in r["checks"])
    odd = [c for c in r["checks"] if not c["passed"] and not c["fails"] and not c["off"]]
    return {"say": (f"{n_(len(F), 'test fails', 'tests fail')} of {N}: " + "; ".join(f"{n.split('.')[-1]} ({next(c['why'].get(n) for c in r['checks'] if n in c['fails']) or 'no reason given'}{', new since the last run' if old and n not in was else ', known' if old else ''})" for n in F[:4]) + ". " if F else f"Nothing in the code is broken: {n_(N - len(off), 'test passes', 'tests pass')}. " if not odd else "")
        + (f"{n_(len(off), 'test')} could not say anything, because {join(sorted(set(off.values())))} is off: {join(n.split('.')[-1] for n in list(off)[:4])}. That is not a fault of the code; start it and ask again. " if off else "") + "".join(f"{RUN[c['check']]} stopped before it reached a test. " for c in odd) + ("Saved as the state before we change anything." if not old else ""), "run": r["id"], "fails": F, "off": off, "known": sorted(was & set(F)), "commit": r["commit"]}


# ------------------------------------------------------------------ a brief, and who builds what
def jsonof(say):
    m = re.search(r"\{[\s\S]*\}", say or "")
    try: d = json.loads(m[0]) if m else None
    except ValueError: d = None
    return d if isinstance(d, dict) else None
def ask(ctx, q, material=""):
    r = brain.ask(q, ctx["agent"], {"kind": "deep", "data": material[:28_000]})
    if r["route"] == "none": return None
    if r["route"] == "kept": raise Refused(r["say"], "denied")
    return r["say"]
def outline(f, most=9000): return "\n".join(f"{x}: {', '.join(n for n, _ in names(body(f, x))[:30])}" for x in files(f, LANG))[:most]


@tool("feature_brief", "A feature as a brief: what he does, what is saved, when it is done, and what is already there", DEV, "write", {"what": S, "project": T}, ready=ready, need=["what"], hear=[r"^build (?:a |an |the )?(?P<what>(?:better|new|simpler|faster) .+?)$", r"^(?:write|make|draft) (?:a |the )?feature brief for (?P<what>.+?)$"])
def feature_brief(ctx, what, project=""):
    p, f = cur(project); W = words(what); H = [h for h in hits(f, what) if h[0] >= 3][:6]
    a = jsonof(ask(ctx, f"Plan this feature for the project whose files and functions are in the data: “{what}”. Return only JSON: {{\"flow\": [what the user does, step by step], \"data\": [what is newly saved or changed], \"done\": [things one can check], \"parts\": [{{\"name\": short name, \"files\": [paths]}}]}}. Use existing files where they fit; a new file goes in an existing folder. Do not plan what is already there.", outline(f)) or "") or {}
    flow, saved, done = ([str(s)[:300] for s in a.get(k) or [] if isinstance(s, (str, int, float))][:10] for k in ("flow", "data", "done")); ok = lambda x: isinstance(x, str) and re.fullmatch(r"[\w./ -]{1,160}", x) and ".." not in x and not x.startswith("/") and not any(M.NEVER.match(y) for y in x.split("/")) and ((pathlib.Path(f) / x).is_file() or (pathlib.Path(f) / x).parent.is_dir())
    parts = [{"name": str(q.get("name") or "Part")[:80], "files": [x for x in q.get("files") or [] if ok(x)][:12]} for q in a.get("parts") or [] if isinstance(q, dict)][:12]; have = [q["name"] for q in parts if any(set(words(q["name"])) <= split(h[3]) | set() for h in H) and words(q["name"])]
    sec = [{"id": "flow", "head": "What he does", "text": "\n".join(f"- {s}" for s in flow) or "[Missing: who uses it and what they do, step by step]"}, {"id": "data", "head": "What is saved", "text": "\n".join(f"- {s}" for s in saved) or "[Missing: what is saved or changed]"}, {"id": "done", "head": "Done when", "text": "\n".join(f"- {s}" for s in done) or "[Missing: how we see that it is done]"},
           {"id": "have", "head": "Already there", "text": "\n".join(f"- {h[3]} in {at(h)}" for h in H) or "Nothing with these words is in the code yet."}, {"id": "parts", "head": "Parts", "text": "\n".join(f"- {q['name']}{' (there already, change it, do not build it again)' if q['name'] in have else ''}: {join(q['files']) or 'no file named'}" for q in parts) or "[Missing: the parts]"}]
    d = TD.save(ctx, f"Feature: {what[:80]}", "feature brief", sec, client=p["client"], project=p["id"], parts=[q for q in parts if q["name"] not in have], covered=have); gaps = [s["head"] for s in sec if s["text"].startswith("[Missing")]
    return TD.answer(d, (f"Part of it is already there: {join(f'{h[3]} ({at(h)})' for h in H[:3])}. The brief changes that instead of building it twice. " if H else "Nothing like it is in the code yet. ") + (f"The brief has {n_(len(flow), 'step')}, {n_(len(saved), 'change')} in the data and {n_(len(done), 'way')} to see that it is done. Next: divide this build across workers." if not gaps else f"Still open in the brief: {join(gaps)}." + ("" if a else " No AI was there to propose them.")), covered=have, there=[{"name": h[3], "at": at(h)} for h in H], parts=d["parts"], gaps=gaps)


def uses(f, x):
    """which project files this file imports"""
    t, A, out = body(f, x) if (pathlib.Path(f) / x).is_file() else "", set(files(f, LANG)), set(); base = pathlib.PurePosixPath(x).parent
    for m in re.finditer(r"^\s*(?:from ([\w.]+) import ([\w, ]+)|import ([\w., ]+))|(?:from|import|require\() *['\"](\.[^'\"]+)['\"]", t, re.M):
        C_ = [os.path.normpath(str(base / m[4]))] if m[4] else [q.strip().replace(".", "/") for q in ([m[1], *(f"{m[1]}/{n.strip()}" for n in m[2].split(","))] if m[1] else m[3].split(","))]
        for c in C_: out |= {y for y in (c, c + ".py", c + ".js", c + ".mjs", c + ".ts", str(base / (c + ".py"))) if y in A and y != x}
    return out
def face(f, x): return [re.sub(r"\s+", " ", l.strip())[:120] for n, ln in names(body(f, x)) if not n.startswith("_") for l in [body(f, x).split("\n")[ln - 1]]][:12] if (pathlib.Path(f) / x).is_file() else []


@tool("work_split", "Divide a build across workers: distinct files for each, shared files first", DEV, "write", {"n": {"type": "string", "maxLength": 10}, "project": T}, ready=ready, hear=[r"^(?:divide|split|spread) (?:this|the) (?:build|work|feature) (?:across|between|among|over) (?:the )?(?P<n>two|three|four|2|3|4)? ?(?:workers|agents|builders|people)$"])
def work_split(ctx, n="", project=""):
    p, f = cur(project); b = next(iter(store.find("doc", limit=1, form="feature brief", project=p["id"])), None)
    if not b or not b.get("parts"): raise Refused("There is no build to divide yet. Say what to build first, for example: build a better lead review.", "bad_input")
    k = {"two": 2, "three": 3, "four": 4}.get(n) or int(n or 2); P = b["parts"]; own_ = {}
    for q in P: [own_.setdefault(x, set()).add(q["name"]) for x in q["files"]]
    need = {x: {q["name"] for q in P for y in q["files"] if x in uses(f, y)} for x in own_}; both = {x for x in own_ if len(own_[x]) > 1 or need[x] - own_[x]}
    crew = [{"name": f"Worker {i + 1}", "parts": [], "files": []} for i in range(min(k, len(P)))]
    for q in sorted(P, key=lambda q: -len(q["files"])): w = min(crew, key=lambda w: len(w["files"])); w["parts"].append(q["name"]); w["files"] += [x for x in q["files"] if x not in both and x not in w["files"]]
    first = [{"file": x, "for": sorted(own_[x] | need[x]), "face": face(f, x)} for x in sorted(both)]; assert not set(crew[0]["files"]) & {x for w in crew[1:] for x in w["files"]}
    r = store.put("split", {"title": f"Who builds what: {b['title']}", "brief": b["id"], "project": p["id"], "first": first, "crew": crew}, key=f"split:{b['id']}", client=p["client"], by=ctx["agent"])
    return {"say": (f"First, by one alone, before the others start: {join(x['file'] for x in first)}, because {join(sorted({y for x in first for y in x['for']}))} need it. " + (f"Its functions keep their names: {join(re.split(r'[:{]$', c)[0] for c in first[0]['face'][:3])}. " if first[0]["face"] else "") if first else "Nobody waits for anybody. ") + " ".join(f"{w['name']}: {join(w['parts'])} ({join(w['files']) or 'after the shared file'})." for w in crew) + " No file has two workers.", "split": r["id"], "first": first, "crew": crew}


# ------------------------------------------------------------------ the trial: a copy where a change may fail
def trials(): f = store.home() / "trials"; f.mkdir(exist_ok=True); return f
def path(t):
    f = pathlib.Path(t["path"]).resolve()
    if not f.is_relative_to(trials().resolve()) or not f.is_dir(): raise Refused("That trial copy is gone. Say: try this feature safely.", "not_ready")
    return f
def trial(p=None):
    t = store.get(store.meta("trial_now") or ""); return t if t and not t["gone"] and (not p or t["project"] == p["id"]) and pathlib.Path(t["path"]).is_dir() else None
def begin(ctx, p, f, title, commit="HEAD"):
    """a new branch in a folder of its own; what he has not saved to git yet comes along as a copy"""
    if not isgit(f): raise Refused(f"{p['title']} is not under git yet, so there is no safe way back. That is a step for you: git init in its folder.", "not_ready")
    if not rev(f): raise Refused(f"{p['title']} has no first commit yet, so there is nothing to branch from.", "not_ready")
    for o in store.find("trial", limit=200, project=p["id"]):          # my own old copies: two weeks, a proven change stays
        if o["state"] != "good" and o.get("until", 9e18) < time.time() and (q := pathlib.Path(o["path"])).is_dir() and q.resolve().parent == trials().resolve(): git(f, "worktree", "remove", "--force", str(q), ok=False)
    d = trials() / f"{slug(p['title'])}-{slug(title)}-{hashlib.sha256(f'{time.time()}'.encode()).hexdigest()[:5]}"; b = f"jarvis/{d.name}"; git(f, "worktree", "add", "-q", "-b", b, str(d), commit); mine = []
    if commit == "HEAD" and (D := dirty(f)):
        diff = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(f), "diff", "--no-ext-diff", "--no-textconv", "--binary", "HEAD"], capture_output=True, timeout=60, env=clean(GITENV)).stdout
        if diff.strip(): git(d, "apply", "--whitespace=nowarn", "-", feed=diff)
        for x in git(f, "ls-files", "-o", "--exclude-standard").split("\n"):
            if x and not any(M.NEVER.match(y) for y in x.split("/")) and not (f / x).is_symlink() and (f / x).stat().st_size < 20_000_000: (d / x).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f / x, d / x)
        mine = [x for x in D if (d / x).exists() or not (f / x).exists()]; git(d, "add", "-A"); git(d, "commit", "-q", "--no-verify", "--allow-empty", "-m", "Start: his own changes that were not saved to git yet")
    t = store.put("trial", {"title": title, "project": p["id"], "path": str(d), "branch": b, "base": git(d, "rev-parse", "HEAD"), "mine": mine, "state": "empty", "goal": "", "from": rev(f), "until": time.time() + 14 * 86400}, client=p["client"], by=ctx["agent"]); store.meta("trial_now", t["id"]); return t
def diff(t): f = path(t); git(f, "add", "-A"); return git(f, "diff", "--cached", "--no-ext-diff", "--no-textconv", t["base"])
def mark(t): return hashlib.sha256(diff(t).encode()).hexdigest()[:20]
def touched(t): f = path(t); git(f, "add", "-A"); return [l.split("\t")[-1] for l in git(f, "diff", "--cached", "--name-status", t["base"]).split("\n") if l]
def bots(f, x):
    """the trading bot's own code: my hands stay off it, in a trial copy too"""
    p = pathlib.PurePosixPath(x).parts; return (pathlib.Path(f) / "trading_off.json").exists() and (p[0] in ("engine", "ninjatrader") or p[-1] in ("server.py", "trading_off.json") and len(p) == 1 or p[-1].startswith("live_model"))
def change(t, L):
    """put small exact replacements into the trial, all or none"""
    f, new = path(t), {}
    if not isinstance(L, list) or not 0 < len(L) <= 8: raise Refused("The answer was no clear change, so I touched nothing.", "failed")
    for c in L:
        x, a, b = (str(c.get(k) or "") for k in ("file", "old", "new")) if isinstance(c, dict) else ("", "", ""); q = pathlib.PurePosixPath(x)
        if not x or q.is_absolute() or ".." in q.parts or any(M.NEVER.match(y) for y in q.parts) or q.suffix.lower() not in SRC or not (f / x).resolve().is_relative_to(f): raise Refused(f"The change wanted to touch {x or 'an unnamed file'}. That is not a source file of this project, so I touched nothing.", "denied")
        if bots(f, x): raise Refused(f"{x} belongs to the trading bot. I do not change it.", "denied")
        now = new.get(x, body(f, x) if (f / x).is_file() else None)
        if now is None: new[x] = b if not a else None
        elif a and now.count(a) == 1: new[x] = now.replace(a, b)
        else: raise Refused(f"The change does not fit {x} as it is now{'' if a else ': the file exists already'}, so I touched nothing.", "failed")
        if new[x] is None: raise Refused(f"There is no file {x}, so I touched nothing.", "failed")
    if sum(abs(len(b.split("\n"))) for b in (str(c.get("new")) for c in L)) > 400 or len(new) > 5: raise Refused("That change is too big for one step. I touched nothing.", "limit")
    for x, b in new.items(): (f / x).parent.mkdir(parents=True, exist_ok=True); (f / x).write_text(b, encoding="utf-8")
    return list(new)
def later(ctx, t, say, **k):
    """his yes to exactly these lines, then they run"""
    D = diff(t); t = store.put("trial", {"state": "written", **k}, id=t["id"], by=ctx["agent"]); a = tools.call("code_run", {"trial": t["id"], "mark": mark(t)}, ctx["agent"]); n = sum(l[:1] in "+-" and l[:3] not in ("+++", "---") for l in D.split("\n"))
    return {"say": f"{say} {n_(n, 'line')} in {join(touched(t))}, only in the trial copy. It runs after your OK.", "trial": t["id"], "diff": D[:12_000], "approval": a.get("approval"), "files": touched(t)}
def python(f): return [sys.executable, "-m", "unittest"]


@tool("code_try", "Open a trial copy on a branch of its own, with his unsaved changes in it; his folder stays as it is", DEV, "write", {"title": T, "project": T}, ready=ready, hear=[r"^try (?:this|the|that) (?P<title>.+? )?(?:feature|change|idea|fix) (?:safely|in isolation|on a branch|without risk)$", r"^(?:open|make|start) (?:a |the )?(?:trial|safe copy|branch)(?: for (?P<title>.+))?$"])
def code_try(ctx, title="", project=""):
    p, f = cur(project); b = next(iter(store.find("doc", limit=1, form="feature brief", project=p["id"])), None); was = {x: (f / x).stat().st_mtime_ns for x in files(f)}; t = begin(ctx, p, f, title.strip() or (b and b["title"].replace("Feature: ", "")) or "A new idea"); assert was == {x: (f / x).stat().st_mtime_ns for x in files(f)}
    return {"say": f"A trial copy of {p['title']} is open on the branch {t['branch']}. " + (f"Your {n_(len(t['mine']), 'unsaved change')} ({join(t['mine'][:4])}) came along as a copy. " if t["mine"] else "") + "Your own folder is exactly as you left it. Nothing goes back into it before you say: take it over.", "trial": t["id"], "path": t["path"], "branch": t["branch"], "mine": t["mine"]}


# ------------------------------------------------------------------ a bug: steps, cause, fix, a test that keeps it away
STEP = re.compile(r"^STEP (.+?) \| (.*?)(?: \| (\S+:\d+))?$", re.M); WANT = re.compile(r"^WANT (.*)$", re.M)
FORM = "The script imports the project's own code, uses only a temporary folder, no network. It prints one line for each thing a user does: STEP <what he does> | <what is there now> | <file:line that did it>, and one line WANT <what should be there at the end>. It prints the truth, it never repairs anything."
def trace(out): L = [(a.strip(), b.strip(), c or "") for a, b, c in STEP.findall(out)]; w = (WANT.findall(out) or [""])[-1].strip(); return L, w
def firstbad(L, w):
    """the first step after which the right state is lost; before it was ever right, only the last step counts"""
    good = next((i for i, s in enumerate(L) if s[1] == w), None); return next((i for i, s in enumerate(L) if s[1] != w and i > good), None) if good is not None else (len(L) - 1 if L else None)
SORT = (("twice", r"duplicat|twice|double"), ("gone", r"disappear|vanish|lost|gone"), ("crash", r"crash|freez|hang"))
def bug(q="", p=None):
    """the open bug he means: the same sort of fault or a word of its title; "this bug" = the newest"""
    L = [b for b in store.find("bug", limit=50, status="open") if not p or b["project"] == p["id"]]; sort = lambda t: {k for k, rx in SORT if re.search(rx, t, re.I)}; W = set(words(q)) - {"bug", "error", "source", "fix", "race"}; return next((b for b in L if sort(q) & sort(b["title"])), None) or next((b for b in L if W & set(words(b["title"])) and not sort(q)), None) or (L[0] if L and not W else None)
def material(f, q, more=()):
    seen, out = set(), []
    for x in [*more, *(h[1] for h in hits(f, q)[:8])]:
        if x not in seen and (pathlib.Path(f) / x).is_file(): seen.add(x); out.append(f"=== {x}\n{body(f, x)[:9000]}")
    return "\n".join(out)[:26_000]


@tool("bug_steps", "Write the steps that show a bug as a small script, run them in the trial copy and name the first step where it goes wrong", DEV, "write", {"what": S, "project": T}, ready=ready, need=["what"], hear=[r"^why (?:does|do) (?P<what>(?:the |my |a |this )?.+? (?:disappear|vanish|crash|freeze|get lost|show up twice|appear twice|come back))(?: .+)?$", r"^(?:reproduce|show me) (?:the |this )?bug:? (?P<what>.+)$"])
def bug_steps(ctx, what, project=""):
    p, f = cur(project); t = begin(ctx, p, f, f"steps {what}"); a = jsonof(ask(ctx, f"A bug: “{what}”. Write one short Python script that shows it step by step with the project code in the data. {FORM} Always include closing and opening the program again (a step called reload) if anything is saved. Return only JSON: {{\"script\": the script}}.", material(f, what)) or "")
    if not a or not isinstance(a.get("script"), str) or "STEP " not in a["script"]: raise Refused("I need the steps for that. Tell me what you do right before it, or connect Claude so it can read the code with me.", "not_ready")
    change(t, [{"file": "repro_bug.py", "old": "", "new": a["script"]}]); b = store.put("bug", {"title": what, "status": "open", "project": p["id"], "script": a["script"], "steps": [], "first": None}, key=f"bug:{p['id']}:{slug(what)}", client=p["client"], by=ctx["agent"])
    return later(ctx, t, f"I wrote the steps for “{what}” as a small script.", goal="steps", bug=b["id"])


@tool("bug_cause", "Run the steps of a bug again and again and find the earliest place where a good and a bad run part", DEV, "write", {"what": T, "project": T}, ready=ready, hear=[r"^(?:find|what is|what's) the (?:source|cause|root cause|reason) (?:of|for|behind) (?:this |the |that )?(?P<what>duplicate.*|bug.*|crash.*|error.*|race.*|disappearing .+)$"])
def bug_cause(ctx, what="", project=""):
    p, f = cur(project); b = bug(what, p)
    if not b: return bug_steps(ctx, what or "this bug", project)
    t = begin(ctx, p, f, f"cause {b['title']}"); change(t, [{"file": "repro_bug.py", "old": "", "new": b["script"]}]); return later(ctx, t, f"I run the steps of “{b['title']}” ten times and compare the runs.", goal="cause", bug=b["id"], times=10)


def calls(f, n):
    """[(file, line, kinds of the arguments)] of every call of a Python function"""
    out = []
    for x in files(f, {".py"}):
        try: tree = ast.parse(body(f, x))
        except SyntaxError: continue
        for c in ast.walk(tree):
            if isinstance(c, ast.Call) and (getattr(c.func, "id", None) or getattr(c.func, "attr", None)) == n: out.append((x, c.lineno, [type(a.value).__name__ if isinstance(a, ast.Constant) else type(a).__name__.lower() for a in c.args] + [k.arg or "**" for k in c.keywords]))
    return out


@tool("bug_fix", "Fix a bug in the trial copy with the smallest change, then run its steps and every test again", DEV, "write", {"what": T, "project": T}, ready=ready, hear=[r"^fix (?:the |this |that )?(?P<what>duplicate .+|disappearing .+|.*\bbug\b.*|crash.*)$"])
def bug_fix(ctx, what="", project=""):
    p, f = cur(project); b = bug(what, p)
    if not b or b.get("first") is None: raise Refused("First I have to see it happen. Say: why does, and what goes wrong.", "not_ready")
    s = b["steps"][b["first"]]; here = [s[2].split(":")[0]] if s[2] else []; a = jsonof(ask(ctx, f"Fix this bug with the smallest change: “{b['title']}”. It goes wrong at the step “{s[0]}”: there is {s[1]}, there should be {b['want']}. {('The place: ' + s[2] + '. ') if s[2] else ''}Other callers must keep working. Return only JSON: {{\"why\": one sentence, \"changes\": [{{\"file\": path, \"old\": exact text that stands there once, \"new\": text}}]}}.", material(f, b["title"], here)) or "")
    if not a: raise Refused("No AI gave me a clean change for that. The steps are saved, so nothing is lost.", "not_ready")
    t = begin(ctx, p, f, f"fix {b['title']}"); L = change(t, a.get("changes")); d = path(t); N = {n for x in L for n, ln in names(body(d, x)) if any(str(c.get("new")).strip() and (n in str(c["new"]) or re.search(rf"\b{n}\b[\s\S]{{0,1500}}{re.escape(str(c['new']).strip()[:60])}", body(d, x))) for c in a["changes"])}
    K = [(n, c) for n in sorted(N) for c in calls(d, n)]; forms = {}; [forms.setdefault(n, {}).setdefault(tuple(c[2]), []).append(f"{c[0]}:{c[1]}") for n, c in K]; odd = {n: v for n, v in forms.items() if len(v) > 1}
    change(t, [{"file": "repro_bug.py", "old": "", "new": b["script"]}]); r = later(ctx, t, f"{str(a.get('why') or 'Here is the change.')[:300]} " + "".join(f"{n} is also called in another way, so I run those callers too: {join(w for v in list(k.values())[:4] for w in v[:2])}. " for n, k in odd.items()).strip(), goal="fix", bug=b["id"], callers=[[n, *c[:2]] for n, c in K]); return {**r, "callers": odd and {n: {" ".join(k): v for k, v in d_.items()} for n, d_ in odd.items()}}


@tool("test_cover", "Write a test for a fix or a workflow and prove that the old version fails it", DEV, "write", {"what": T, "project": T}, ready=ready, hear=[r"^(?:cover|write a test for|test) (?:this|the|that) (?P<what>.*?(?:workflow|fix|bug|regression|case))(?: with a test)?$"])
def test_cover(ctx, what="this fix", project=""):
    p, f = cur(project); t = trial(p); b = store.get((t or {}).get("bug") or "") or bug("", p)
    if not t or t["goal"] != "fix" or t["state"] != "good": raise Refused("There is no proven fix to cover yet. Fix something first, then I write the test that keeps it fixed.", "not_ready")
    d = path(t); a = jsonof(ask(ctx, f"Write one small unittest file for this project that fails before the change in the data and passes after it. The bug: “{b['title'] if b else what}”. Only the project's own code, a temporary folder, no network. Return only JSON: {{\"file\": \"tests/test_….py\", \"text\": the file}}.", diff(t) + "\n" + material(d, b["title"] if b else what, touched(t))) or "")
    if not a or not re.fullmatch(r"tests/test_\w{1,60}\.py", str(a.get("file"))) or "def test" not in str(a.get("text")): raise Refused("No AI gave me a usable test. The fix stays as it is.", "not_ready")
    change(t, [{"file": a["file"], "old": "", "new": a["text"]}]); return later(ctx, t, f"I wrote {a['file']}. It has to fail on the old version and pass on the new one.", goal="cover", test=a["file"])


@tool("review_apply", "Take a review comment: is it still true? Then the smallest change for it, in the trial copy", DEV, "write", {"comment": S, "project": T}, ready=ready, hear=[r"^(?:apply|use|handle|take) (?:this|the|that) (?:review )?(?:comment|feedback|remark)(?:: ?(?P<comment>[\s\S]+))?$"])
def review_apply(ctx, comment="", project=""):
    p, f = cur(project); spot = re.compile(r"(?P<f>[\w./-]+\.\w{1,5}):(?P<l>\d+)")
    if not comment: comment = next((str(r.get("text")) for k in ("note", "thread", "doc") for r in store.find(k, limit=30, scope=None) if spot.search(str(r.get("text")))), "")
    m = spot.search(comment)
    if not m: raise Refused("Paste the comment with it, for example: apply this review comment: app.py:12 …", "bad_input")
    x = next((y for y in files(f) if y == m["f"] or y.endswith("/" + m["f"])), None); q = [z for z in re.findall(r"`([^`]{4,300})`", comment)]; L = body(f, x).split("\n") if x else []; ln = int(m["l"]); norm = lambda s: re.sub(r"\s+", " ", s).strip()
    here = [i + 1 for i, l in enumerate(L) if q and norm(q[0]) in norm(l)]
    if not x or q and not here or ln > len(L) + 20:
        h = (git(f, "log", "-1", "--format=%h|%s|%ct", f"-S{q[0]}", "--", x or m["f"], ok=False) if q else git(f, "log", "-1", "--format=%h|%s|%ct", "--diff-filter=D", "--", m["f"], ok=False)).split("|")
        return {"say": f"That comment is about code that is no longer there: {'`' + q[0] + '`' if q else m['f']}" + (f" went away with “{h[1]}” ({h[0]}, {store.nice(dt.datetime.fromtimestamp(int(h[2])), '%b %d')})" if len(h) > 2 else "") + f". I changed nothing. Answer for the reviewer: this was already changed{' in ' + h[0] if len(h) > 2 else ''}, please look again.", "stale": True, "since": h[0] if len(h) > 2 else None}
    a = jsonof(ask(ctx, f"A reviewer wrote: “{comment[:1500]}”. First check whether it is true for the code in the data. Return only JSON: {{\"true\": yes or no, \"why\": one sentence, \"changes\": [{{\"file\": path, \"old\": exact text that stands there once, \"new\": text}}]}}. Change nothing the comment does not ask for.", f"=== {x}\n" + "\n".join(f"{l}" for l in L[max(0, (here or [ln])[0] - 40):(here or [ln])[0] + 40])) or "")
    if not a: raise Refused("The comment still fits the code, but no AI gave me a clean change for it.", "not_ready")
    if str(a.get("true")).lower() in ("no", "false"): return {"say": f"I checked it and the reviewer is not right here: {str(a.get('why'))[:300]} I changed nothing.", "stale": False, "agree": False}
    t = begin(ctx, p, f, f"review {pathlib.PurePosixPath(x).name}"); change(t, a.get("changes")); r = later(ctx, t, f"The comment is right: {str(a.get('why'))[:300]}", goal="review", where=f"{x}:{(here or [ln])[0]}"); other = [y for y in touched(store.get(t["id"])) if y != x]
    return {**r, "agree": True, "say": r["say"] + (f" It also had to touch {join(other)}." if other else "")}


@tool("code_run", "Run the lines you just saw, in the trial copy only", DEV, "ask", {"trial": T, "mark": T}, ready=ready, need=["trial", "mark"])
def code_run(ctx, trial, mark):
    t = store.get(trial); f = path(t); g = t["goal"]; p = store.get(t["project"]); py = [sys.executable]
    if globals()["mark"](t) != mark: raise Refused("Those are not the lines you said yes to any more, so I ran nothing.", "denied")
    b = store.get(t.get("bug") or ""); out = {}; end = lambda say, good, **k: {"say": say, "good": good, "trial": store.put("trial", {"state": "good" if good else "failed", **k}, id=t["id"], by=ctx["agent"])["id"], **k}
    steps = lambda d=f: trace(execute([*py, "repro_bug.py"], d, 60)[1]); T_ = lambda d=f, x=None: read(*execute([*py, "-m", "unittest", *(["discover", "-s", "tests"] if not x else [x.removesuffix(".py").replace("/", ".")])], d)) if x or ("python tests", "") in found(d) else {"passed": True, "count": 0, "fails": [], "off": {}, "why": {}}
    if g == "steps":
        L, w = steps(); i = firstbad(L, w)
        if not L: return end("The script stopped before its first step, so it shows nothing yet.", False)
        if i is None: store.put("bug", {"steps": L, "want": w, "first": None}, id=b["id"]); return end(f"All {n_(len(L), 'step')} went right: {join(s[0] for s in L)}. It does not happen this way. Tell me what else you do before it.", False, steps=L)
        store.put("bug", {"steps": L, "want": w, "first": i}, id=b["id"]); again = re.search(r"\b(?:reload|reopen|restart|open(?:s|ed|ing)? (?:it )?again|start(?:s|ed|ing)? again)\b", L[i][0], re.I)
        return end(f"I see it. {' → '.join(s[0] for s in L[:i])}: right. Then {L[i][0]}: there is {L[i][1]}, there should be {w}." + (" It is fine until the program starts again, so it is shown but not saved." if again else "") + (f" The place: {L[i][2]}." if L[i][2] else ""), True, steps=L, first=L[i][0], after_reload=bool(again))
    if g == "cause":
        R = [steps() for _ in range(int(t.get("times") or 10))]; good, bad = [r for r in R if r[0] and r[0][-1][1] == r[1]], [r for r in R if r[0] and r[0][-1][1] != r[1]]
        if not bad: return end(f"{len(R)} runs, all right. I cannot name a cause for something I do not see.", False, bad=0, runs=len(R))
        if good:
            i = min((next((k for k, (x, y) in enumerate(zip(q[0], r[0])) if x != y), 99) for q in bad for r in good)); q = min(bad, key=lambda q: next((k for k, (x, y) in enumerate(zip(q[0], good[0][0])) if x != y), 99))[0]; s = q[min(i, len(q) - 1)]
            store.put("bug", {"steps": q, "want": good[0][1], "first": q.index(s), "race": True}, id=b["id"]); return end(f"It goes wrong in {len(bad)} of {len(R)} runs, so two things race. The runs are the same until “{q[i - 1][0] if i else 'the start'}”; the first difference is “{s[0]}”: {s[1]} instead of {good[0][0][min(i, len(good[0][0]) - 1)][1]}." + (f" The place: {s[2]}." if s[2] else ""), True, bad=len(bad), runs=len(R), place=s[2], first=s[0])
        L, w = bad[0]; i = firstbad(L, w); s = L[i]; store.put("bug", {"steps": L, "want": w, "first": i}, id=b["id"]); h = f.joinpath(s[2].split(":")[0]) if s[2] else None; line = h.read_text(encoding="utf-8", errors="replace").split("\n")[int(s[2].split(":")[1]) - 1].strip() if h and h.is_file() and int(s[2].split(":")[1]) <= h.read_text(encoding="utf-8", errors="replace").count("\n") + 1 else ""
        return end(f"It happens in every run. The first thing that goes wrong is “{s[0]}”: {s[1]} instead of {w}." + (f" The place: {s[2]}{', `' + line[:120] + '`' if line else ''}. What comes after it only shows it." if s[2] else ""), True, bad=len(bad), runs=len(R), place=s[2], first=s[0])
    if g in ("fix", "review"):
        (L, w) = steps() if g == "fix" else ([], ""); again = g == "fix" and (not L or L[-1][1] != w); r = T_(); hurt = [c for c in t.get("callers") or [] if any(pathlib.PurePosixPath(c[1]).stem in r["why"].get(n, "") + n or c[0] in r["tail"] for n in r["fails"])] if r["fails"] else []
        if not again and r["passed"]: (f / "repro_bug.py").unlink(missing_ok=True); b and store.put("bug", {"status": "fixed in the trial"}, id=b["id"]); return end(("The steps end right now: " + L[-1][1] + ". " if L else "") + (f"All {n_(r['count'], 'test')} pass." if r["count"] else "The project has no tests, so only the steps prove it.") + " It is still only in the trial copy. Say: take it over.", True, tests=r["count"])
        return end((f"Not fixed: after “{L[-1][0]}” there is still {L[-1][1]}, not {w}. " if again and L else "The steps no longer run. " if again else "The steps end right, but it breaks something else. ") + (f"{n_(len(r['fails']), 'test fails', 'tests fail')} now: {join(n.split('.')[-1] for n in r['fails'][:3])}" + (f", because {hurt[0][1]}:{hurt[0][2]} calls {hurt[0][0]} with another input" if hurt else "") + f" ({next(iter(r['why'].values()), '')}). " if r["fails"] else "") + "Your folder has none of it.", False, fails=r["fails"], callers=t.get("callers"))
    if g == "cover":
        x = t["test"]; new = T_(x=x); d = trials() / f"old-{slug(t['id'])}"; git(path(t), "worktree", "add", "-q", "--detach", str(d), t["base"])
        try: (d / x).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f / x, d / x); old = T_(d, x)
        finally: git(path(t), "worktree", "remove", "--force", str(d), ok=False)
        if new["passed"] and not old["passed"] and old["fails"]: return end(f"The test is worth something: the old version fails it ({next(iter(old['why'].values()), '') or join(old['fails'][:1])}) and the new one passes. It stays with the fix.", True, goal="fix", old=False, new=True)
        (f / x).unlink(missing_ok=True); return end(f"The old version passes this test too, so it does not catch the bug and proves nothing. I took it out again." if new["passed"] and old["passed"] else f"The test does not pass on the fixed version either ({next(iter(new['why'].values()), '')}), so I took it out again.", False, goal="fix", state="good", old=old["passed"], new=new["passed"])
    r = T_(); return end(f"All {n_(r['count'], 'test')} pass in the trial copy." if r["passed"] else f"{n_(len(r['fails']), 'test fails', 'tests fail')} there: {join(n.split('.')[-1] for n in r['fails'][:3])}.", r["passed"], tests=r["count"])


@tool("code_take", "Take the change from the trial copy into your folder", DEV, "ask", {"trial": T, "mark": T}, ready=ready, need=["trial", "mark"])
def code_take(ctx, trial, mark):
    t = store.get(trial); p = store.get(t["project"]); f = M.workspace(p); D = diff(t)
    if globals()["mark"](t) != mark or t["state"] != "good": raise Refused("That change is not the tested one any more, so your folder stays as it is.", "denied")
    if x := next((x for x in touched(t) if bots(f, x)), ""): raise Refused(f"{x} belongs to the trading bot. I do not change it, so your folder stays as it is.", "denied")
    b = (D + "\n").encode(); subprocess_ok = subprocess.run(["git", "-C", str(f), "apply", "--check", "--whitespace=nowarn", "-"], input=b, capture_output=True, env=clean(GITENV)).returncode == 0
    if not subprocess_ok: raise Refused("Your folder has changed in the same lines since. I did not mix the two; the trial copy is still there.", "failed")
    git(f, "apply", "--whitespace=nowarn", "-", feed=b); store.put("trial", {"state": "taken"}, id=t["id"], by="owner"); [store.put("bug", {"status": "fixed"}, id=t["bug"])] if t.get("bug") else None
    return {"say": f"It is in your folder now: {join(touched(t))}. Not committed, so you can look at it first.", "files": touched(t)}
@tool("code_take_ask", "Ask to take the tested change over", DEV, "write", {}, ready=ready, hear=[r"^take (?:it|the change|the fix) over$", r"^(?:put|bring) (?:it|the change|the fix) into (?:my|the) (?:folder|project)$"])
def code_take_ask(ctx):
    t = trial()
    if not t: raise Refused("There is no trial copy.", "not_ready")
    if t["state"] != "good" or not touched(t): raise Refused("The change in the trial copy is not proven yet, so I do not offer it." if touched(t) else "Nothing was changed in the trial copy.", "not_ready")
    a = tools.call("code_take", {"trial": t["id"], "mark": mark(t)}, ctx["agent"]); return {"say": f"Take {join(touched(t))} into your folder? It waits for your OK.", "approval": a.get("approval"), "diff": diff(t)[:12_000]}


# ------------------------------------------------------------------ reading a project
@tool("code_where", "Where something happens in the code: the way in, the function, its tests", DEV, "read", {"what": T, "project": T}, ready=ready, need=["what"], hear=[r"^where (?:is|are|do we|does it) (?P<what>(?:this|that|the) .+?|.+?) (?:implemented|coded|programmed|handled in the code)$", r"^which (?:file|function|code) (?:does|handles|makes) (?P<what>.+)$"])
def code_where(ctx, what, project=""):
    p, f = cur(project); q = what
    if not [w for w in words(what) if w not in ("feature", "part")]: r = next((r for k in ("bug", "doc") for r in store.find(k, limit=5, project=p["id"]) if k == "bug" or r.get("form") == "feature brief"), None); q = r["title"].replace("Feature: ", "") if r else ""
    if not q: raise Refused("Which behavior? Say for example: where is adding a task implemented.", "bad_input")
    H = hits(f, q)
    if not H: raise Refused(f"No function in {p['title']} carries those words.", "bad_input")
    best = [h for h in H if h[0] == H[0][0]]; n = best[0][3]; same = [h for h in H if h[3] == n]; A = files(f, LANG); T0 = {x: body(f, x) for x in A}
    who = lambda h: sorted(x for x in A if x != h[1] and h[1] in uses(f, x) and re.search(rf"\b{re.escape(n)}\b", T0[x])); tests = [x for x in A if istest(x) and re.search(rf"\b{re.escape(n)}\b", T0[x])]
    way = [(x, t.count("\n", 0, m.start()) + 1, m[0].strip()[:90]) for x, t in T0.items() if not istest(x) for m in re.finditer(rf"^.*(?:@\w+[\w.]*\(|route|addEventListener|onclick|app\.(?:get|post)|if __name__|hear=).*$", t, re.M) if n in "\n".join(t.split("\n")[t.count("\n", 0, m.start()):t.count("\n", 0, m.start()) + 3])][:4]
    if len(same) > 1: U_ = {at(h): who(h) for h in same}; live = [k for k, v in U_.items() if [x for x in v if not istest(x)]]; return {"say": f"Two places have a function called {n}: {join(U_)}. " + (f"The one in use is {live[0]}, called by {join(x for x in U_[live[0]] if not istest(x))}. Nobody calls the other one." if len(live) == 1 else f"Both are used: {'; '.join(k + ' by ' + (join(v) or 'nobody') for k, v in U_.items())}."), "same": U_, "live": live, "tests": tests}
    return {"say": f"{n} in {at(best[0])} does it." + (f" The way in: {way[0][0]}:{way[0][1]}, `{way[0][2]}`." if way else "") + (f" It is used by {join(who(best[0])[:4])}." if who(best[0]) else "") + (f" Tests: {join(tests)}." if tests else " No test touches it."), "at": at(best[0]), "name": n, "way": way, "tests": tests, "others": [f"{h[3]} {at(h)}" for h in H[1:6]]}


ABOUT = {"flask": "web server", "django": "web server", "fastapi": "web server", "uvicorn": "runs the web server", "express": "web server", "requests": "asks other servers", "httpx": "asks other servers", "axios": "asks other servers", "numpy": "fast sums on tables of numbers", "pandas": "tables of data", "pillow": "pictures", "pyyaml": "reads YAML files", "jinja2": "fills page templates", "react": "the parts of the page", "vite": "builds and serves the page", "next": "website framework", "typescript": "checks types before it runs", "tailwindcss": "styles", "three": "3D", "playwright": "drives a browser for tests", "pytest": "runs tests", "eslint": "finds slips in the code", "stripe": "payments", "sqlalchemy": "database", "redis": "fast memory store", "lodash": "small helpers", "beautifulsoup4": "reads web pages"}
IMPORT = {"pyyaml": "yaml", "pillow": "PIL", "beautifulsoup4": "bs4", "scikit-learn": "sklearn", "python-dotenv": "dotenv"}
def deps(f):
    """[(name, version, what for, optional?)] as the project declares them"""
    f, out = pathlib.Path(f), []; j = pack(f); [out.append((n, v, "js", k == "optionalDependencies" or k == "devDependencies" and None)) for k in ("dependencies", "devDependencies", "optionalDependencies") for n, v in (j.get(k) or {}).items()]
    for r in f.glob("requirements*.txt"): [out.append((m[1], (m[2] or "").strip(), "py", "optional" in r.name)) for l in r.read_text(encoding="utf-8", errors="replace").split("\n") if (m := re.match(r"\s*([A-Za-z][\w.-]*)(?:\[[^\]]*\])?\s*([<>=~!][^#;]*)?", l))]
    if (f / "pyproject.toml").is_file():
        import tomllib; d = (tomllib.loads(body(f, "pyproject.toml")).get("project") or {}); [out.append((m[1], m[2].strip(), "py", o)) for o, L in [(False, d.get("dependencies") or []), *((True, v) for v in (d.get("optional-dependencies") or {}).values())] for x in L if (m := re.match(r"([A-Za-z][\w.-]*)(?:\[[^\]]*\])?\s*([^;]*)", x))]
    return list({(n.lower(), k): (n, v, k, o) for n, v, k, o in out}.values())
def there(f, n, kind):
    if kind == "js": return (pathlib.Path(f) / "node_modules" / n).is_dir()
    import importlib.util
    try: return importlib.util.find_spec(IMPORT.get(n.lower(), n.replace("-", "_")).split(".")[0]) is not None or any(pathlib.Path(f).glob(f"*venv/lib/*/site-packages/{IMPORT.get(n.lower(), n.replace('-', '_'))}*"))
    except (ImportError, ValueError): return False


@tool("code_packages", "The packages a project uses: what for, where, and which are missing or unused", DEV, "read", {"project": T}, ready=ready, hear=[r"^(?:what|which) (?:packages|dependencies|libraries) (?:does|do) (?P<project>.+?) (?:use|need|have)$", r"^(?:list|show)(?: me)? (?:the |all )?(?:packages|dependencies)(?: (?:of|in|for) (?P<project>.+))?$"])
def code_packages(ctx, project=""):
    p, f = cur(project); D = deps(f); T0 = {x: body(f, x) for x in files(f, LANG)}; out = []
    if not D: return {"say": f"{p['title']} declares no packages. It uses only what comes with the language.", "packages": []}
    for n, v, kind, opt in D:
        i = IMPORT.get(n.lower(), n.replace("-", "_") if kind == "py" else n); rx = re.compile(rf"^(?P<in>[ \t]*)(?:from {re.escape(i)}\b|import {re.escape(i)}\b)" if kind == "py" else rf"(?P<in>)(?:from|require\(|import) *\(?['\"]{re.escape(n)}(?:/[^'\"]*)?['\"]", re.M); W = [(x, t.count("\n", 0, m.start()) + 1, bool(m["in"]) and bool(re.search(r"try:\s*(?:#.*)?$", t[:m.start()].rstrip().split("\n")[-1]))) for x, t in T0.items() for m in rx.finditer(t)]
        if not W and kind == "js": W = [("package.json", 0, False)] if any(re.search(rf"\b{re.escape(n)}\b", c) for c in (pack(f).get("scripts") or {}).values()) else []
        soft = bool(opt) or bool(W) and all(w[2] for w in W); out.append({"name": n, "version": v, "for": ABOUT.get(n.lower(), ""), "where": sorted({w[0] for w in W}), "optional": soft, "here": there(f, n, kind)})
    use, dead, gone = [d for d in out if d["where"]], [d for d in out if not d["where"]], [d for d in out if not d["here"]]; hard = [d for d in gone if not d["optional"]]; soft = [d for d in gone if d["optional"]]; tell = lambda d: f"{d['name']}{' (' + d['for'] + ')' if d['for'] else ''} in {join(d['where'][:2])}"
    return {"say": f"{n_(len(out), 'package')}. {'; '.join(map(tell, use[:6]))}. " + (f"Declared but used nowhere: {join(d['name'] for d in dead)}. " if dead else "") + (f"Not installed here, and it does not start without: {join(d['name'] for d in hard)}. " if hard else "") + (f"Not installed here, but optional: {join(d['name'] for d in soft)}. The project runs without; only that part is off." if soft else ""), "packages": out, "unused": [d["name"] for d in dead], "missing": [d["name"] for d in hard], "optional_missing": [d["name"] for d in soft]}


CONF, DATA = re.compile(r"(?:^|/)(?:package(?:-lock)?\.json|requirements[^/]*\.txt|pyproject\.toml|[^/]*\.config\.\w+|[^/]*\.(?:toml|ini|cfg|ya?ml)|Dockerfile|Makefile|\.env\.example)$"), re.compile(r"(?:^|/)(?:fixtures?|testdata|test_data|samples?|data|migrations)/|\.(?:csv|sql)$|(?:^|/)tests?/.*\.(?:json|txt)$")
def sorts(L): return {"code": [x for x in L if not CONF.search(x) and not DATA.search(x)], "config": [x for x in L if CONF.search(x)], "data": [x for x in L if DATA.search(x) and not CONF.search(x)]}
def rows(f, x, r=None):
    t = git(f, "show", f"{r}:{x}", ok=False) if r else body(f, x) if (pathlib.Path(f) / x).is_file() else ""
    try: d = json.loads(t); return len(d) if isinstance(d, (list, dict)) else 1
    except ValueError: return len([l for l in t.split("\n") if l.strip()])


@tool("code_since", "What changed since the last run where every test passed: code, settings, data", DEV, "read", {"project": T}, ready=ready, hear=[r"^what (?:has )?changed since (?:the |my )?last (?:good|green|working|passing) (?:run|version|build|test)$"])
def code_since(ctx, project=""):
    p, f = cur(project); g = last(p, good=True)
    if not g: raise Refused("There is no good run on record yet. Say: what is already broken. The first run where all is well is kept to compare with.", "not_ready")
    L = [l for l in git(f, "log", "--format=%h|%an|%s", f"{g['commit']}..HEAD", ok=False).split("\n") if l]; F = [l.split("\t")[-1] for l in git(f, "diff", "--name-status", g["commit"], ok=False).split("\n") if l] + git(f, "ls-files", "-o", "--exclude-standard").split("\n"); K = sorts([x for x in dict.fromkeys(F) if x]); now = data(f); D = [x for x in {*now, *g["data"]} if now.get(x) != g["data"].get(x)]
    fix = "".join(f"{x} {'is new' if x not in g['data'] else 'is gone' if x not in now else 'changed' + (f' ({rows(f, x, g_)} rows then, {rows(f, x)} now)' if (g_ := g['commit']) else '')}. " for x in sorted(D)[:3])
    return {"say": f"The last good run was {store.nice(dt.datetime.fromtimestamp(g['made']), '%b %d')} at {g['commit']}. " + (f"Careful: the tests use other test data now. {fix}So the two runs cannot be compared before that is the same again. " if D else "") + (f"Since then {n_(len(L), 'commit')}: {join('“' + l.split('|', 2)[2] + '”' for l in L[:4])}. " if L else "No commit since then. ") + " ".join(f"{k.capitalize()}: {join(v[:5])}." for k, v in (("code", K["code"]), ("settings", K["config"]), ("data", [x for x in K["data"] if x not in D])) if v), "since": g["commit"], "commits": L, "files": K, "fixtures": sorted(D), "comparable": not D}


@tool("code_report", "What Claude changed: what it does now, files, tests, what is still a risk; his own changes stay apart", DEV, "read", {"project": T}, ready=ready, hear=[r"^what (?:did|has) (?:claude|jarvis|the ai) (?:modify|modified|change|changed|do to the code)(?: (?:in|on) (?P<project>.+))?$"])
def code_report(ctx, project=""):
    p, f = cur(project); G = [g.split("\x1f") for g in git(f, "log", "-60", "--format=%H\x1f%an\x1f%s\x1f%b\x1e", ok=False).split("\x1e") if g.strip()]; AI = re.compile(r"\b(?:claude|jarvis)\b", re.I); C1 = [g for g in G if len(g) > 3 and (AI.search(g[1]) or re.search(r"^co-authored-by:.*claude", g[3], re.I | re.M))]; C2 = [g for g in G if g not in C1]; t = trial(p); base = g0 = None
    if C1: run_ = [g for i, g in enumerate(G) if g in C1][:12]
    else: run_ = []
    F = list(dict.fromkeys(x for g in run_ for x in git(f, "show", "--name-only", "--format=", g[0].strip()).split("\n") if x)); mine = dirty(f); T0 = {x: body(f, x) for x in files(f, LANG) if istest(x)}; bare = [x for x in F if pathlib.Path(x).suffix in LANG and not istest(x) and (f / x).is_file() and not any(n in t_ for t_ in T0.values() for n, _ in names(body(f, x)))]; r = last(p); K = sorts(F)
    if not run_ and not (t and touched(t)): return {"say": f"Nothing in {p['title']} comes from Claude, as far as git knows. " + (f"Your own open changes: {join(mine[:5])}." if mine else ""), "files": [], "mine": mine}
    ok = r and r["commit"] == rev(f)
    return {"say": (f"{n_(len(run_), 'change')} by Claude: {join('“' + g[2] + '”' for g in run_[:4])}. Files: {join(F[:6])}. " if run_ else "") + (f"In the trial copy, not in your folder yet: {join(touched(t))}. " if t and t["state"] != "taken" and touched(t) else "") + (f"Tests on this version: {'all ' + str(sum(c['count'] or 0 for c in r['checks'])) + ' pass' if r['good'] else join(n.split('.')[-1] for c in r['checks'] for n in c['fails'][:3]) + ' fail'}. " if ok else "The tests have not run on this version yet. ") + (f"Risk: no test touches {join(bare[:3])}. " if bare else "") + (f"Risk: settings changed too ({join(K['config'][:3])}). " if K["config"] else "") + (f"Yours, not Claude's, and not saved to git: {join(mine[:5])}." if mine else ""), "commits": [[g[0].strip()[:9], g[2]] for g in run_], "files": F, "mine": mine, "untested": bare, "tested": bool(ok)}


# ------------------------------------------------------------------ start it, look at it
PROCS = {}
class Site(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_head(self):
        parts = [x for x in self.path.split("?")[0].split("/") if x]
        if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost") or any(M.NEVER.match(__import__("urllib.parse").parse.unquote(x)) for x in parts) or not pathlib.Path(self.translate_path(self.path)).resolve().is_relative_to(pathlib.Path(self.directory).resolve()): self.send_error(404); return None
        return super().send_head()
    def list_directory(self, path): self.send_error(404); return None
def free(port):
    """nobody answers there, and it can be taken"""
    with socket.socket() as s:
        s.settimeout(.3)
        if s.connect_ex(("127.0.0.1", port)) == 0: return False
    with socket.socket() as s:
        if not M.WIN: s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try: s.bind(("127.0.0.1", port)); return True
        except OSError: return False
def fetch(port, route="/"):
    """(status, body) from this computer only"""
    with socket.socket() as s:
        s.settimeout(3); s.connect(("127.0.0.1", port)); s.sendall(f"GET {route} HTTP/1.0\r\nHost: 127.0.0.1:{port}\r\n\r\n".encode()); b = b""
        while len(b) < 300_000 and (c := s.recv(65536)): b += c
    h, _, t = b.partition(b"\r\n\r\n"); return int(h.split()[1]) if len(h.split()) > 1 else 0, t.decode("utf-8", "replace")
def port_of(f, kind): t = " ".join((pack(f).get("scripts") or {}).values()) + (body(f, "app.py") if (pathlib.Path(f) / "app.py").is_file() else ""); m = re.search(r"(?:--port[ =]|-p |PORT['\"]?, *['\"]?|PORT *(?:\|\||\?\?) *)(\d{4,5})", t); return int(m[1]) if m else 8000 if kind != "npm dev" else 5173
LACK = re.compile(r"KeyError: ['\"]([A-Z][A-Z0-9_]{2,})['\"]|[Mm]issing (?:required )?(?:env(?:ironment)?(?: variable)?:? ?)?['\"]?([A-Z][A-Z0-9_]{2,})|\b([A-Z][A-Z0-9_]{2,}) (?:is )?(?:not set|required|missing|undefined)")
def wanted(f): return [m[1] for n in (".env.example", ".env.sample", "env.example") if (pathlib.Path(f) / n).is_file() for l in body(f, n).split("\n") if (m := re.match(r"\s*(?:export )?([A-Z][A-Z0-9_]+)\s*=\s*$", l))]
def raise_(p, f, ctx, route="/"):
    """start the project and ask it for one page -> {"port", "status", "title", "moved", "lack"}"""
    k = launch(f); want = port_of(f, k); port = next((x for x in range(want, want + 30) if free(x)), None); key = str(f)
    if not k or k == "python core": raise Refused(f"{p['title']} does not say how it starts: no start script, no app.py, no index.html.", "not_ready")
    if key in PROCS: down(key); port = next((x for x in range(want, want + 30) if free(x)), None)
    if k == "static site":
        h = http.server.ThreadingHTTPServer(("127.0.0.1", port), lambda *a: Site(*a, directory=str(f))); threading.Thread(target=h.serve_forever, daemon=True).start(); PROCS[key] = (port, h)
    else:
        if not may(p, f, k): a = tools.call("check_allow", {"project": p["title"], "check": k}, ctx["agent"]); raise Refused(f"May I start {p['title']} with {RUN[k]}? It is the project's own code. Your OK once is enough, then ask me again.", "waiting", approval=a.get("approval"))
        cmd = {"npm dev": ["npm", "run", "dev", "--", "--port", str(port)], "npm start": ["npm", "start"], "python app": [sys.executable, "-u", "app.py"]}[k]; log = store.home() / "preview.log"; w = open(log, "wb"); exe = shutil.which(cmd[0], path=M.PATH)
        if not exe: raise Refused(f"{cmd[0]} is not installed on this computer.", "not_ready")
        q = subprocess.Popen([exe, *cmd[1:]], cwd=f, env=clean({"PORT": str(port), "HOST": "127.0.0.1", "PYTHONDONTWRITEBYTECODE": "1"}), stdin=subprocess.DEVNULL, stdout=w, stderr=subprocess.STDOUT, start_new_session=not M.WIN, creationflags=0x08000000 if M.WIN else 0); w.close(); PROCS[key] = (port, q); t0 = time.time()
        while free(port) and q.poll() is None and time.time() - t0 < 25: time.sleep(.05)
        if q.poll() is not None or free(port): out = log.read_text(encoding="utf-8", errors="replace")[-4000:]; down(key); m = LACK.search(out); return {"port": None, "lack": next((x for x in m.groups() if x), None) if m else None, "why": store.clean(out.strip().split("\n")[-1])[:200], "how": k}
    st, t = fetch(port, route); return {"port": port, "status": st, "title": (re.search(r"<title>([^<]*)", t) or ["", ""])[1].strip(), "moved": want if port != want else None, "lack": None, "how": k, "url": f"http://127.0.0.1:{port}{route}"}
def down(key):
    port, q = PROCS.pop(key); q.shutdown() or q.server_close() if hasattr(q, "serve_forever") else (halt(q), q.wait())


@tool("code_setup", "Get a project running on this computer: what it needs, what is missing, and does it answer", DEV, "write", {"project": T}, ready=ready, hear=[r"^get (?P<project>.+?) (?:running|started|going)(?: (?:locally|here|on (?:this|my) (?:computer|mac|pc)))?$", r"^set up (?P<project>this project|the project)(?: (?:locally|here))?$"])
def code_setup(ctx, project=""):
    p, f = cur(project); W = wanted(f); lack = W if W and not (f / ".env").exists() else []; D = [n for n, v, k, o in deps(f) if not o and not there(f, n, k)]
    if lack: return {"say": f"Not yet: it needs {n_(len(lack), 'value')} that only you have: {join(lack)}. Copy .env.example to .env in {f.name} and fill {'it' if len(lack) == 1 else 'them'} in there, not here in the chat. I never open that file. Then say it again.", "missing": lack, "running": False}
    if D: return {"say": f"Not yet: {join(D)} {'is' if len(D) == 1 else 'are'} not installed. Installing downloads code from the internet, so that one is yours: {'npm install' if (f / 'package.json').is_file() else 'python3 -m pip install -r requirements.txt'} in {f.name}.", "packages": D, "running": False}
    r = raise_(p, f, ctx)
    if not r["port"]: return {"say": f"It started and stopped again: " + (f"the value {r['lack']} is missing. Put it into .env in {f.name}, not here in the chat." if r["lack"] else r["why"]), "missing": [r["lack"]] if r["lack"] else [], "running": False}
    store.put("setup", {"title": f"Set-up of {p['title']}", "project": p["id"], "how": r["how"], "sub": "", "port": r["port"], "ok": r["status"] == 200, "commit": rev(f)}, key=f"setup:{p['id']}", client=p["client"], by=ctx["agent"])
    return {"say": f"{p['title']} runs: {RUN[r['how']]}, at {r['url']}, and it answers{' with “' + r['title'] + '”' if r['title'] else ''}." + (f" Port {r['moved']} was taken, so it uses {r['port']}." if r["moved"] else "") + " Say: stop the preview, when you are done.", "running": r["status"] == 200, "missing": [], **r}
@tool("code_preview", "Show the feature running: the trial copy if there is one, on a free port, and check the page answers", DEV, "write", {"route": T, "project": T}, ready=ready, hear=[r"^(?:show me|open|start) the (?:working feature|feature running|preview(?: of (?:the )?(?:project|feature|code|app))?)$", r"^(?:show me|preview) the feature(?: at (?P<route>/\S*))?$"])
def code_preview(ctx, route="", project=""):
    p, f = cur(project); t = trial(p); d = path(t) if t and t["state"] != "taken" else f; r = raise_(p, d, ctx, route if route.startswith("/") else "/")
    if not r["port"]: raise Refused("It does not start: " + (f"the value {r['lack']} is missing." if r["lack"] else r["why"]), "failed")
    if r["status"] != 200: return {"say": f"It runs, but {r['url']} answers {r['status']}, so the feature is not there yet.", **r}
    return {"say": f"It works{' in the trial copy' if d != f else ''}: {r['url']}{' shows “' + r['title'] + '”' if r['title'] else ' answers'}." + (f" Port {r['moved']} was in use by something else, which I left alone; this one is on {r['port']}." if r["moved"] else ""), "open": r["url"], **r}
@tool("preview_stop", "Stop the previews I started", DEV, "write", {}, hear=[r"^(?:stop|close|end) the preview(?:s)?$"])
def preview_stop(ctx): L = list(PROCS); [down(k) for k in L]; return {"say": f"Stopped {n_(len(L), 'preview')}." if L else "No preview of mine is running."}


# ------------------------------------------------------------------ instructions, release, the way back, tomorrow
@tool("docs_setup", "Write the set-up part of the README from the commands that really worked here", DEV, "write", {"project": T}, ready=ready, hear=[r"^(?:update|write|fix|refresh) (?:the |my )?(?:project )?set-?up (?:instructions|guide|steps)(?: (?:for|of) (?P<project>.+))?$"])
def docs_setup(ctx, project=""):
    p, f = cur(project); r = last(p); s = next(iter(store.find("setup", limit=1, project=p["id"])), None); L = []
    if s and s["ok"]: L.append(("Start it", s.get("sub", ""), RUN[s["how"]]))
    for c in (r or {}).get("checks", []):
        if c["passed"] or c["fails"]: L.append(("Run the tests", c["sub"], RUN[c["check"]]))
    if not L: raise Refused("I write only what I tried. Say first: get this project running locally, or: what is already broken.", "not_ready")
    ver = [f"Python {sys.version_info[0]}.{sys.version_info[1]}"] if any("python" in x[2] for x in L) else []; n = shutil.which("node", path=M.PATH); ver += ["Node " + subprocess.run([n, "--version"], capture_output=True, text=True, timeout=10).stdout.strip().lstrip("v").split(".")[0]] if n and any(x[2].startswith(("np", "node")) for x in L) else []
    t = f"## Set up\n\nTested on {store.nice(dt.date.today(), '%b %d, %Y')} with {join(ver)}, from the top folder of the project.\n" + (f"\nCopy `.env.example` to `.env` and fill in {join(f'`{w}`' for w in wanted(f))}.\n" if wanted(f) else "") + "".join(f"\n{h}:\n\n```\n{f'(cd {sub} && {c})' if sub else c}\n```\n" for h, sub, c in L); q = begin(ctx, p, f, "set-up instructions"); d = path(q); R = d / "README.md"; old = R.read_text(encoding="utf-8") if R.is_file() else f"# {p['title']}\n"
    m = re.search(r"^#{1,3} +(?:set-?up|install(?:ation|ing)?|getting started|development)\b.*\n[\s\S]*?(?=^#{1,3} |\Z)", old, re.M | re.I); new = old[:m.start()] + t + ("\n" if old[m.end():] else "") + old[m.end():] if m else old.rstrip() + "\n\n" + t; R.write_text(new, encoding="utf-8"); store.put("trial", {"state": "good", "goal": "docs"}, id=q["id"]); sub = [(h, s_) for h, s_, _ in L if s_]
    return {"say": f"The set-up part of the README has {n_(len(L), 'command')}, each one tried here{'; the old part is replaced' if m else ''}." + (f" {sub[0][0]} works only inside {sub[0][1]}, so the command goes there by itself." if sub else "") + " It is in the trial copy. Say: take it over.", "text": t, "trial": q["id"], "commands": [f"(cd {s_} && {c})" if s_ else c for _, s_, c in L]}


SECRET = re.compile(r"\b(?:sk_live_\w{8,}|sk-ant-[\w-]{12,}|AKIA[0-9A-Z]{16}|gh[pousr]_\w{20,}|AIza[\w-]{30,}|AQ\.[\w-]{20,})\b|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY")
@tool("release_check", "Rehearse a release: tests, open changes, version, notes, keys, connections. Nothing goes out", DEV, "write", {"project": T}, ready=ready, hear=[r"^(?:prepare|rehearse|check) (?P<project>this|the project|.+?) for (?:a |the )?release$", r"^(?:do a |run a )?release (?:check|rehearsal)$"])
def release_check(ctx, project=""):
    p, f = cur("" if project.lower() in ("this", "this one", "it", "the project") else project); r = baseline(ctx, p, f); tag = git(f, "describe", "--tags", "--abbrev=0", ok=False); v = str(pack(f).get("version") or (re.search(r'^version *= *"([^"]+)"', body(f, "pyproject.toml"), re.M) or ["", ""])[1] if (f / "pyproject.toml").is_file() or pack(f) else ""); log = next((body(f, n) for n in ("CHANGELOG.md", "CHANGES.md") if (f / n).is_file()), ""); D = dirty(f); keys = [f"{x}:{t[:m.start()].count(chr(10)) + 1}" for x in files(f) if (m := SECRET.search(t := body(f, x)))]
    need = list(dict.fromkeys([*(p.get("needs") or []), *wanted(f)])); miss = [n for n in need if not (C.pulse(n.lower()).get("read") if n in (p.get("needs") or []) else (f / ".env").exists())]; F = [n.split(".")[-1] for c in r["checks"] for n in [*c["fails"], *c["off"]]]; s = pack(f).get("scripts") or {}; built = None
    if "build" in s and may(p, f, "npm build"): t = begin(ctx, p, f, "release rehearsal"); built = execute(["npm", "run", "build"], path(t))[0] == 0
    L = [("Every test passes", r["good"], join(F[:3])), ("Everything is saved to git", not D, join(D[:4])), ("The version is new", bool(v) and v.lstrip("v") != tag.lstrip("v"), f"{v or 'none'}, the last release was {tag or 'none'}"), ("The notes name this version", bool(v) and v in log, "no entry in CHANGELOG.md"), ("No key stands in the code", not keys, join(keys[:3])), ("Everything it talks to is connected", not miss, join(miss) + " missing"), *([("It builds", bool(built), "npm run build failed" if built is False else "npm run build waits for your OK")] if "build" in s else [])]
    d = TD.save(ctx, f"Release check: {p['title']} {v}".strip(), "release check", [{"id": "list", "head": "Checklist", "rows": [["Point", "State", "Detail"]] + [[a, "ready" if b else "OPEN", "" if b else c] for a, b, c in L]}, {"id": "after", "head": "Going out", "text": "Nothing went out. The release itself is your step."}], client=p["client"], project=p["id"]); no = [(a, c) for a, b, c in L if not b]
    return TD.answer(d, (f"Not ready: {n_(len(no), 'point')} of {len(L)} open. " + " ".join(f"{a}: no, {c}." for a, c in no) if no else f"Ready: all {len(L)} points hold for version {v}.") + " This was a rehearsal; nothing went out.", ready=not no, open=[a for a, _ in no], missing=miss)


@tool("code_back", "Go back to the last tested version, in a trial copy, and see that it still works", DEV, "write", {"project": T}, ready=ready, hear=[r"^(?:go|take me|roll) back to the (?:last )?(?:tested|good|working) version$", r"^rehearse (?:a |the )?rollback$"])
def code_back(ctx, project=""):
    p, f = cur(project); g = next((r for r in store.find("checkrun", limit=50, project=p["id"], good=True) if not r["dirty"]), None)
    if not g: raise Refused("There is no version on record where every test passed and everything was saved to git.", "not_ready")
    t = begin(ctx, p, f, "back to the tested version", g["commit"]); d = path(t); L = [(c["check"], c["sub"]) for c in g["checks"]]; R = [read(*execute(M.CHECKS[c], d / s)) for c, s in L if may(p, f, c, s)]; good = bool(R) and all(r["passed"] for r in R); store.put("trial", {"state": "good" if good else "failed", "goal": "back"}, id=t["id"])
    S1 = [x for x in git(f, "diff", "--name-only", g["commit"], ok=False).split("\n") if re.search(r"(?:^|/)migrations?/|schema|\.sql$", x, re.I)] + [x for x in files(f, {".py", ".js", ".ts"}) if re.search(r"SCHEMA\w* *= *\d+|user_version", body(f, x)) and re.findall(r"SCHEMA\w* *= *(\d+)|user_version *= *(\d+)", body(f, x)) != re.findall(r"SCHEMA\w* *= *(\d+)|user_version *= *(\d+)", git(f, "show", f"{g['commit']}:{x}", ok=False))]
    return {"say": f"The tested version {g['commit']} from {store.nice(dt.datetime.fromtimestamp(g['made']), '%b %d')} is open in a trial copy" + (f" and {n_(sum(r['count'] or 0 for r in R), 'test passes', 'tests pass')} there. " if good else ", but its tests do not pass here any more. ") + (f"Careful: the data has another shape since then ({join(sorted(set(S1))[:3])}). The old version cannot read today's data. The copy uses none of it; before you really go back, save the data first. " if S1 else "") + "Your folder is still on today's version.", "commit": g["commit"], "good": good, "schema": sorted(set(S1)), "trial": t["id"], "path": str(d)}


@tool("work_handoff", "Stop for today: the exact next command, the failing test, what is open", DEV, "write", {"project": T}, ready=ready, hear=[r"^continue (?:this|the work|this work) (?:tomorrow|later|next time)$", r"^(?:save|park) (?:this|the work) for tomorrow$"])
def work_handoff(ctx, project=""):
    p, f = cur(project); t = trial(p); d = path(t) if t and t["state"] != "taken" else f; r = last(p); bad = next(((c, n) for c in (r or {}).get("checks", []) for n in c["fails"]), None); b = bug("", p); sub = bad[0]["sub"] if bad else ""; one = f"python3 -m unittest tests.{bad[1]}" if bad and bad[0]["check"] == "python tests" and not bad[1].startswith("tests.") else f"python3 -m unittest {bad[1]}" if bad and bad[0]["check"] == "python tests" else RUN[bad[0]["check"]] if bad else ""
    next_ = f"cd \"{d}{'/' + sub if sub else ''}\" && {one}" if bad else f"cd \"{d}\" && git status"; D = dirty(d); tr = str(p.get("tracker") or ""); on = bool(tr) and bool(C.pulse(tr.lower().split()[0]).get("read")); why = (bad[0]["why"].get(bad[1]) if bad else "") or ""
    text = f"Next command:\n{next_}\n" + (f"\nFailing test: {bad[1]}\n{why}\n" if bad else "\nNo test fails on record.\n") + (f"\nOpen bug: {b['title']}" + (f", goes wrong at “{b['steps'][b['first']][0]}”" if b.get("first") is not None else "") + "\n" if b else "") + (f"\nTrial copy: {t['title']} on {t['branch']}, state: {t['state']}\n" if t else "") + (f"\nNot saved to git: {', '.join(D[:10])}\n" if D else "")
    h = store.put("handoff", {"title": f"Tomorrow: {p['title']}", "project": p["id"], "next": next_, "failing": bad and bad[1], "text": text, "trial": t and t["id"], "for_day": (dt.date.today() + dt.timedelta(1)).isoformat()}, key=f"code:{p['id']}", client=p["client"], by=ctx["agent"]); store.put("task", {"title": f"Go on with {p['title']}", "status": "open", "due": (dt.date.today() + dt.timedelta(1)).isoformat(), "why": f"Next: {next_}", "room": "build"}, key=f"code:{p['id']}", client=p["client"], source=h["id"]); w = tr and not on and store.put("draft", {"type": "ticket", "title": f"For {tr}: {p['title']}", "body": text, "status": "draft", "sent": False}, key=f"ticket:{p['id']}", client=p["client"])
    return {"say": f"Saved for tomorrow. First command: {next_}." + (f" It fails with: {why or bad[1]}." if bad else "") + (f" {tr} is not connected here, so the note stays with me and the text for it waits as a draft." if w else ""), "next": next_, "failing": bad and bad[1], "handoff": h["id"], "text": text, "tracker": "waiting" if w else "none" if not tr else "ready"}
