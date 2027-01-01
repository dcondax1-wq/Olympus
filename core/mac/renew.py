"""The helper on his Mac renews itself. The work is done by the installed copy's own core/mac/fetch.py: one fixed version of the public repo, every file checked, a trial start on a copy of his
records, then the swap; the version before stays as app.old. Here: is there something newer, run that, start again, and go back when the new one keeps falling over.

Nothing he says reaches this file: the branch stands in app/VERSION, the repo in fetch.py. What is kept in store.meta: renew.last (the version that came last and how often it started), renew.bad
(versions that did not run here), renew.codes (what the program folders of a version hold; most commits of the repo touch none of them, and those are no update)."""
import hashlib, http.client, json, os, pathlib, re, subprocess, sys, threading, time, urllib.error, urllib.parse, urllib.request
from .. import store
from ..tools import Refused

ROOT, LABEL, STARTS = pathlib.Path(__file__).resolve().parents[2], "io.github.dcondax1-wq.olympus", 3
LINE = 'bash -c "$(curl -fsSL https://raw.githubusercontent.com/dcondax1-wq/Olympus/pc/docs/mac/olympus.sh)"'          # the one line of docs/os/MAC.md
REF, SHA, _one = re.compile(r"[\w./-]{1,80}", re.A), re.compile(rb'\s*(?:\{\s*"sha"\s*:\s*")?([0-9a-f]{40})\b'), threading.Lock()
def fetch(): from . import fetch as f; return f                          # only when it is needed: the phone never is


def here():
    """the version this program was installed as -> {"ref", "sha", "at": when it came}, or None: it runs from the repo or from another folder, then nothing ever updates"""
    try:
        f = store.home() / "app/VERSION"
        if ROOT != f.parent.resolve(): return None
        ref, sha = f.read_text().split(); return {"ref": ref, "sha": sha, "at": f.stat().st_mtime} if REF.fullmatch(ref) and re.fullmatch("[0-9a-f]{40}", sha) else None
    except (OSError, ValueError): return None


def ask(path, accept="application/vnd.github+json"):
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{os.environ.get('OLY_API', 'https://api.github.com')}/repos/{fetch().REPO}/{path}", headers={"User-Agent": "olympus-core", "Accept": accept}), timeout=12) as r: return r.read(5_000_000)
    except urllib.error.HTTPError as e:
        if e.code == 404: return b""
        if e.code in (403, 429): raise Refused("GitHub lets me look only so often in one hour. Ask me again in an hour.", "limit") from None
        raise Refused("GitHub did not show me the newest version. Ask me again later.", "no_connection") from None
    except (OSError, http.client.HTTPException): raise Refused("I cannot see right now whether there is a newer version. Is this Mac online?", "no_connection") from None
def newest(ref):
    """the version that branch stands at now"""
    if not REF.fullmatch(ref or ""): raise Refused("This copy does not know where it came from.", "failed")
    if not (m := SHA.match(ask(f"commits/{urllib.parse.quote(ref, safe='')}", "application/vnd.github.sha"))): raise Refused("GitHub did not show me the newest version. Ask me again later.", "no_connection")
    return m[1].decode()
def parts():
    """what counts as the program: the folders fetch.py installs and the single files the Mac parts need. The data files of the other lists change every hour; they come along with the next version"""
    f = ROOT / "core/mac/NEEDS.txt"; return [*fetch().FOLDERS, *[l for x in (f.read_text("utf-8").split("\n")[:60] if f.is_file() else []) if (l := x.split("#")[0].strip().rstrip("/"))]]
def code(sha, of=None):
    """one short word for what the program is in this version: a few small lists of GitHub, kept. "" = not known, then the versions themselves are compared"""
    of = of or parts(); K, k = store.meta("renew.codes") or {}, f"{sha[:12]}:{hashlib.sha1(repr(of).encode()).hexdigest()[:8]}"
    if k in K: return K[k]
    try: F = [d.rpartition("/")[::2] for d in of]; T = {p: {e["path"]: e["sha"] for e in json.loads(ask(f"git/trees/{sha}" + (f":{urllib.parse.quote(p)}" if p else "")) or b'{"tree": []}')["tree"]} for p in {p for p, _ in F}}; T[""]["core"]; c = hashlib.sha1(" ".join(T[p].get(n, "") for p, n in F).encode()).hexdigest()
    except (Refused, ValueError, KeyError, TypeError): return ""
    store.meta("renew.codes", dict([*K.items(), (k, c)][-6:])); return c
def look(h):
    """-> {"sha", "code", "new": there is something newer for him, "bad": there is, but it did not run on this Mac}"""
    sha = newest(h["ref"])
    if sha == h["sha"]: return {"sha": sha, "code": "", "new": False, "bad": False}
    a, b, no = code(h["sha"]), code(sha), store.meta("renew.bad") or []; new = not (a and a == b); bad = new and (sha in no or bool(b) and b in no); return {"sha": sha, "code": b, "new": new and not bad, "bad": bad}


def run(script, *args, wait=900):
    """fetch.py with this same Python, a fixed list, no shell -> (it worked, its last words)"""
    try: r = subprocess.run([sys.executable, "-I", str(script), *map(str, args)], cwd=store.home(), capture_output=True, encoding="utf-8", errors="replace", timeout=wait, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: return False, "It took too long."
    except OSError as e: return False, type(e).__name__
    return r.returncode == 0, store.clean(((r.stdout if r.returncode == 0 else r.stderr).strip().split("\n"))[-1])[:400]
def plain(words):
    """what fetch.py says when it stops, as he hears it; a fault of Python itself gets words of its own"""
    words = re.sub(r" \(.*?\)(?=\.)", "", words).replace("Run the same line again.", "Say it again later."); return words if re.fullmatch(r"(?!\w+:)[A-Z].* .*\.", words) else "The update did not work. The version you have stays as it is."
def renew(wait=900, asked=False):
    """-> {"ok", "say"}. Whatever goes wrong, the version he has stays. ok = the new one lies in place and runs from the next start on"""
    if not (h := here()): return {"ok": False, "say": "This copy cannot update itself."}
    if not _one.acquire(blocking=False): return {"ok": False, "say": "I am already updating."}
    try:
        app, old, of = store.home() / "app", store.home() / "app.old", parts(); ok, words = run(app / "core/mac/fetch.py", store.home(), h["ref"], wait=wait)
        if not app.exists() and (old / "core").is_dir(): old.rename(app)                  # cut off between its last two moves
        n = here()
        if n and n["sha"] != h["sha"]: store.meta("renew.last", {"sha": n["sha"], "was": h["sha"], "code": code(n["sha"], of), "at": time.time(), "starts": 0, "fine": 0, "asked": asked}); return {"ok": True, "say": "The new version is here."}
        if ok: return {"ok": False, "say": "You have the newest version."}
        return {"ok": False, "say": plain(words), "why": words}
    finally: _one.release()
def going(): return _one.locked()


def launched():
    """did launchd start this very process (docs/mac/olympus.sh)? Only then it comes back by itself. A child of it has the same environment, but another parent"""
    if sys.platform != "darwin" or os.getppid() != 1: return False
    if os.environ.get("XPC_SERVICE_NAME") == LABEL: return True
    try: r = subprocess.run(["/bin/launchctl", "print", f"gui/{os.getuid()}/{LABEL}"], capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL); return bool(re.search(rf"^\s*pid = {os.getpid()}$", r.stdout, re.M))
    except (OSError, subprocess.TimeoutExpired): return False
def leave(stop=None):
    """the next version starts: this process ends, and launchd (KeepAlive) starts the program again from the same folder. Better than launchctl kickstart -k, which would have to outlive the process it
    kills. First everything here is told to stop, so that the microphone and his records are closed properly. -> False when nobody would start it again"""
    if not launched(): return False
    if stop: stop.set()
    time.sleep(2); os._exit(0)


def born():
    """the first thing a started program does: it counts the starts of a version that came last. Three without one good minute: the version before comes back, once -> True, then this process has to end"""
    h, l = here(), store.meta("renew.last")
    if not h or not l or l["fine"] or l["sha"] != h["sha"]: return False
    if l["starts"] < STARTS: store.meta("renew.last", {**l, "starts": l["starts"] + 1}); return False
    store.meta("renew.last", {**l, "fine": time.time(), "back": True}); store.meta("renew.bad", [*(store.meta("renew.bad") or []), *filter(None, (l["sha"], l.get("code")))][-40:])          # noted before it is tried: it is tried once
    ok, words = run(store.home() / "app.old/core/mac/fetch.py", "--back", store.home(), wait=300)          # the older one's own: that one is known to work
    store.log("jarvis", "The new version did not run well on this Mac, so I went back to the one before." if ok else f"The new version does not run well on this Mac, and going back did not work: {words}", level="tell" if ok else "error"); return ok
def fine():
    """this version has run for a minute"""
    l = store.meta("renew.last")
    if l and not l["fine"] and (here() or {}).get("sha") == l["sha"]: store.meta("renew.last", {**l, "fine": time.time()})
    return True
