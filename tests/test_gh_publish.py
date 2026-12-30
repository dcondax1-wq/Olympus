"""tools/gh_publish.py: the cloud build never claims an account is disconnected; runs/ never goes out; paced."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools import gh_publish as G

ok = bad = 0
def check(name, cond, info=""):
    global ok, bad
    if cond: ok += 1
    else: bad += 1; print("FAIL", name, info)

d = {"accounts": [{"name": "A", "connected": False}, {"name": "B", "connected": True}], "x": [{"connected": False}]}
n = G.unknown_connection(d)
check("connected False -> None everywhere, True kept", n == 2 and d["accounts"][0]["connected"] is None and d["accounts"][1]["connected"] is True and d["x"][0]["connected"] is None, d)
check("runs/ (233 MB of backtests) never goes out", "runs/" in G.SKIP)
import inspect  # noqa: E402
check("no daily maximum (owner 2026-12-30: 'get rid of that max update thing'); nothing changed = nothing pushed", not hasattr(G, "MAX_PER_DAY") and "[SKIP]" not in inspect.getsource(G.main)
      and "nothing changed: nothing pushed" in inspect.getsource(G.main))
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "pushes.log")
    open(p, "w").write("2026-11-18T10:00:00+00:00 a\n2026-11-18T12:00:00+00:00 b\n2026-11-17T09:00:00+00:00 c\n")
    check("pushes today counted from the log", G.pushes_today(p, "2026-11-18") == 2 and G.pushes_today(os.path.join(t, "none"), "2026-11-18") == 0)
with tempfile.TemporaryDirectory() as t:
    out, repo = os.path.join(t, "out"), os.path.join(t, "repo")
    for rel, txt in {"a.html": "A", "sub/b.json": "B", "runs/x.json": "R"}.items():
        os.makedirs(os.path.dirname(os.path.join(out, rel)), exist_ok=True); open(os.path.join(out, rel), "w").write(txt)
    for rel, txt in {".git/HEAD": "ref", "a.html": "A", "sub/b.json": "old", "gone/c.txt": "C", ".nojekyll": ""}.items():
        os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True); open(os.path.join(repo, rel), "w").write(txt)
    os.utime(os.path.join(repo, "a.html"), (1000, 1000))
    c, r = G.mirror(out, repo)
    got = sorted(os.path.relpath(os.path.join(d, f), repo) for d, _, fs in os.walk(repo) for f in fs)
    check("mirror: only the changed file copied, the gone file (and its empty folder) removed, .git kept, runs/ never",
          (c, r) == (1, 1) and got == [".git/HEAD", ".nojekyll", "a.html", "sub/b.json"] and open(os.path.join(repo, "sub/b.json")).read() == "B", (c, r, got))
    check("mirror: an unchanged file keeps its mtime (git does not re-hash it)", os.path.getmtime(os.path.join(repo, "a.html")) == 1000)
src = open(G.__file__, encoding="utf-8").read()
src_ = src.replace("import engine.nowindow", "")   # night-noflash 2026-12-05: the console-window guard is the one engine import allowed
check("never touches the bot or live models", "from engine" not in src_ and "import engine" not in src_ and "open(\"live_model" not in src_)
check("uses pc_publish's privacy-checked folder build", '"--provider", "folder"' in src and "site_privacy.private_file" in src)

# 2026-12-21: two publishes clashed on .olympus_manifest.json; the rebase stopped half-done, HEAD sat on the remote's commit and
# the retry pushed THAT ("Everything up-to-date") while printing "published". Now: our build wins the clash, remote-only files stay,
# and success means origin/main holds our commit.
import subprocess
def _g(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=main", *a], cwd=cwd,
                          text=True, capture_output=True)
with tempfile.TemporaryDirectory() as t:
    bare, a, b = (os.path.join(t, x) for x in ("bare.git", "a", "b"))
    _g(t, "init", "-q", "--bare", bare); _g(t, "clone", "-q", bare, a)
    for rel, txt in {"m.json": "base", "k.json": "k0"}.items():
        open(os.path.join(a, rel), "w").write(txt)
    _g(a, "add", "-A"); _g(a, "commit", "-qm", "base"); _g(a, "push", "-q", "origin", "HEAD:main")
    _g(t, "clone", "-q", bare, b)
    open(os.path.join(b, "m.json"), "w").write("other publish"); open(os.path.join(b, "k.json"), "w").write("kalshi run")
    _g(b, "commit", "-qam", "other"); _g(b, "push", "-q", "origin", "HEAD:main")
    open(os.path.join(a, "m.json"), "w").write("our newer build")
    _g(a, "commit", "-qam", "ours")
    okp, why = G.push_site(a)
    _g(a, "fetch", "-q", "origin")
    remote = {f: _g(a, "show", "origin/main:" + f).stdout for f in ("m.json", "k.json")}
    check("clash: our build wins, the remote-only change stays, the push really landed", okp and remote == {"m.json": "our newer build",
          "k.json": "kalshi run"} and not G._git_dir_busy(a), (okp, why, remote))
    # a rebase left half-done by an earlier run is aborted before the next publish
    _g(b, "pull", "-q", "--no-rebase", "origin", "main")
    open(os.path.join(b, "m.json"), "w").write("b2"); _g(b, "commit", "-qam", "b2"); _g(b, "push", "-q", "origin", "HEAD:main")
    open(os.path.join(a, "m.json"), "w").write("a2"); _g(a, "commit", "-qam", "a2")
    _g(a, "pull", "--rebase", "-q", "origin", "main")
    busy = G._git_dir_busy(a); G.clean_clone(a)
    check("a half-done rebase is found and aborted", busy and not G._git_dir_busy(a)
          and _g(a, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() == "main")
print(f"{ok}/{ok + bad} passed")
sys.exit(1 if bad else 0)
