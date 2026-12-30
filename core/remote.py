"""His phone as the remote control of this computer, through his own private notes repository on GitHub (the phone cannot reach the Mac directly).

  phone   writes  phone/<id>.json   its open commands, sealed        this computer looks every few seconds (GitHub's "nothing new" answer costs nothing),
  Mac     writes  mac/<id>.json     its answers and progress, sealed  runs each command once through the same door as the page (core/server.py) and writes back

Both files lie on a branch of their own (BRANCH), so Obsidian never sees them. Sealed = encrypted and signed with a key only this phone and this computer have: whoever can read or
write the repository can neither read a command nor give one. The key is made when he types the code from this screen on the phone, once (tools_remote.py). Every command has a
number that only goes up, and a last minute: an old one, sent again, is refused; one that waited too long is dropped and said so. Nothing at all runs before a phone is paired."""
import base64, hashlib, hmac, json, os, pathlib, re, secrets, struct, subprocess, threading, time, urllib.error, urllib.parse, urllib.request
from . import missions, store, tools
from .tools import Refused

API, BRANCH, ROUNDS, LIFE, KEEP, CODE = "https://api.github.com", "olympus-remote", 300_000, 600, 7 * 86400, "ABCDEFGHJKMNPQRSTVWXYZ23456789"
PEND, SEEN, RUNS, SENT, LOCK, HUB, WAKE = {}, {}, {}, {}, threading.RLock(), {}, threading.Event()           # the open code; file versions already read; commands and their answers; what was written last
SKEW = [0.0]                                                            # GitHub's clock minus this one
b64, un64 = lambda b: base64.b64encode(b).decode(), lambda s: base64.b64decode(str(s))
now = lambda: time.time() + SKEW[0]


# ------------------------------------------------------------------ the seal: HMAC-SHA512 as the stream, HMAC-SHA256 over everything (only the standard library, the same in the phone's browser)
def _sub(key, way, use): return hmac.new(key, f"olympus {use} {way}".encode(), hashlib.sha256).digest()
def _stream(key, nonce, data): k = b"".join(hmac.new(key, nonce + struct.pack(">I", i), hashlib.sha512).digest() for i in range(-(-len(data) // 64))); return bytes(a ^ b for a, b in zip(data, k))
def _sign(key, who, n, t, nonce, c): return hmac.new(key, f"1|{who}|{n}|{t}|".encode() + nonce + c, hashlib.sha256).digest()
def seal(key, way, who, n, obj, t=None):
    """way: "p" = from the phone, "m" = from this computer"""
    t, nonce = int(t or now()), secrets.token_bytes(16); c = _stream(_sub(key, way, "hide"), nonce, json.dumps(obj, default=str).encode()); return {"v": 1, "who": who, "n": n, "t": t, "nonce": b64(nonce), "c": b64(c), "s": b64(_sign(_sub(key, way, "sign"), who, n, t, nonce, c))}
def unseal(key, way, who, b):
    """-> what was sealed, or None when one bit is not right"""
    try: nonce, c, s = un64(b["nonce"]), un64(b["c"]), un64(b["s"]); good = b["v"] == 1 and b["who"] == who and hmac.compare_digest(s, _sign(_sub(key, way, "sign"), who, int(b["n"]), int(b["t"]), nonce, c)); return json.loads(_stream(_sub(key, way, "hide"), nonce, c)) if good else None
    except (KeyError, ValueError, TypeError): return None


# ------------------------------------------------------------------ what this computer keeps: the paired phones and their keys, readable by him alone, never in core.db, the log or the notes
def _file(): return store.home() / "remote.json"
def phones():
    try: return json.loads(_file().read_text("utf-8"))
    except (OSError, ValueError): return {}
def keep(who, **d):
    with LOCK:
        P = phones(); P[who] = {**P.get(who, {}), **d} if d else None; P = {k: v for k, v in P.items() if v}; t = _file().with_suffix(".new"); fd = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with open(fd, "w", encoding="utf-8") as f: json.dump(P, f)
        os.replace(t, _file()); return P


# ------------------------------------------------------------------ GitHub
def hub():
    """(owner/name of his notes, the key git already uses for them on this computer)"""
    if HUB.get("until", 0) > time.time(): return HUB["repo"], HUB["key"]
    from . import journal
    v = journal.vault()
    if not v or not (pathlib.Path(v) / ".git").exists(): raise Refused("Your notes folder is not connected to GitHub on this computer, so a phone cannot reach it.", "not_ready")
    git = lambda *a, text=None: subprocess.run(["git", "-C", str(v), *a], input=text, capture_output=True, text=True, timeout=20, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}).stdout.strip(); m = re.search(r"github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?/?$", git("config", "--get", "remote.origin.url")); k = re.search(r"^password=(.+)$", git("credential", "fill", text="protocol=https\nhost=github.com\n\n"), re.M) if m else None
    if not k: raise Refused("GitHub's sign-in for your notes is missing on this computer. Run the Obsidian line once more.", "not_ready")
    HUB.update(repo=m[1], key=k[1], until=time.time() + 3600); return m[1], k[1]


def api(method, path, body=None, etag=None, raw=False):
    """-> (status, answer, etag). Only GitHub, only his notes repository; the key is never written anywhere"""
    repo, key = hub(); h = {"Authorization": f"Bearer {key}", "Accept": "application/vnd.github.raw+json" if raw else "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "olympus-core", **({"If-None-Match": etag} if etag else {}), **({"Content-Type": "application/json"} if body is not None else {})}
    try: r = urllib.request.urlopen(urllib.request.Request(f"{API}/repos/{repo}{path}", None if body is None else json.dumps(body).encode(), h, method=method), timeout=20)
    except urllib.error.HTTPError as e: r = e
    with r:
        import email.utils
        if d := r.headers.get("Date"): SKEW[0] = 0.0 if abs(x := email.utils.parsedate_to_datetime(d).timestamp() - time.time()) < 5 else x
        if r.status == 401: HUB.clear()
        t = r.read().decode("utf-8", "replace"); return r.status, json.loads(t) if t and r.status != 304 else None, r.headers.get("ETag")


def make():
    """the branch for the two mailboxes: one commit of its own, nothing of his notes in it"""
    s, r, _ = api("GET", "")
    if s != 200: raise Refused("GitHub does not show your notes to this computer.", "not_ready")
    if not r.get("private"): raise Refused("Your notes on GitHub are not private, so I will not put commands there.", "denied")
    if api("GET", f"/git/ref/heads/{BRANCH}")[0] == 200: return
    f = lambda p, t: {"path": p, "mode": "100644", "type": "blob", "content": t}; _, tree, _ = api("POST", "/git/trees", {"tree": [f("README.md", "Sealed messages between your phone and your computer (Olympus). You can delete this branch: then the phone has to be paired again.\n"), f("phone/none.txt", ""), f("mac/none.txt", "")]})
    _, c, _ = api("POST", "/git/commits", {"message": "Olympus: phone and computer", "tree": tree["sha"], "parents": []}); s, r, _ = api("POST", "/git/refs", {"ref": f"refs/heads/{BRANCH}", "sha": c["sha"]})
    if s not in (201, 422): raise Refused("GitHub did not let me make the place for the messages.", "not_ready")


def write(name, obj):
    """one of our own files; the answer is only told as written when GitHub has it"""
    for _ in range(3):
        s, r, _ = api("PUT", f"/contents/{name}", {"message": "Olympus", "branch": BRANCH, "content": b64(json.dumps(obj).encode()), **({"sha": SEEN[name]} if SEEN.get(name) else {})})
        if s in (200, 201): SEEN[name] = r["content"]["sha"]; return True
        if s not in (409, 422): return False
        s, r, _ = api("GET", f"/contents/{name}?ref={BRANCH}"); SEEN[name] = r["sha"] if s == 200 else None
    return False


# ------------------------------------------------------------------ pairing
def stretch(code, repo): return hashlib.pbkdf2_hmac("sha256", re.sub(r"[^A-Z0-9]", "", code.upper()).encode(), f"olympus remote|{repo.lower()}".encode(), ROUNDS)
def code():
    """a new code for ten minutes, for one phone"""
    make(); c = "".join(secrets.choice(CODE) for _ in range(12)); PEND.clear(); PEND.update(key=stretch(c, hub()[0]), until=time.time() + LIFE, wrong=0); WAKE.set(); return f"{c[:4]}-{c[4:8]}-{c[8:]}"
def pair(who, blob):
    """a phone nobody knows writes: does it have the code from this screen?"""
    if PEND.get("until", 0) < time.time(): PEND.clear(); return False
    d = unseal(PEND["key"], "p", who, blob)
    if not d or d.get("do") != "pair" or abs(now() - blob["t"]) > KEEP:
        PEND["wrong"] += 1; write(f"mac/{who}.json", {"v": 1, "no": "code"})
        if PEND["wrong"] >= 5: PEND.clear(); store.log("jarvis", "Five wrong codes from a phone, so the code no longer works. Ask for a new one.", level="warn")
        return False
    mine = secrets.token_bytes(32); key = hmac.new(PEND["key"], b"olympus pair" + un64(d["r"]) + mine, hashlib.sha256).digest(); name = re.sub(r"[^\w .'-]", "", str(d.get("name") or "Phone"))[:30]
    keep(who, name=name, key=b64(key), n=0, seq=0, out=1, made=time.time()); SENT.pop(who, None); old = PEND["key"]; PEND.clear(); store.log("jarvis", f"{name} is paired with this computer.", level="warn"); return write(f"mac/{who}.json", {"v": 1, "hello": seal(old, "m", who, 0, {"r": b64(mine), "name": os.environ.get("OLYMPUS_DEVICE") or "Mac"})})


# ------------------------------------------------------------------ commands
FAR = threading.local()                                                 # on = this thread does something for a phone: a phone can let no other phone in (tools_remote.py)
def serve(c):
    """one command from the phone -> the same answer the page on this computer gets"""
    from . import server
    FAR.on = True; p, _, q = str(c.get("path") or "").partition("?"); b = c.get("body") if isinstance(c.get("body"), dict) else {}
    try:
        if c.get("method") != "POST": q = dict(urllib.parse.parse_qsl(q)); r = server.record(p[7:]) if p.startswith("record/") else server.GET[p](q) if p in server.GET else None
        elif p in ("say", "run", "approve", "stop", "sync") or p.startswith("mission/"):
            r = server.post(p, b)
        else: r = None
        return r if r is not None else {"ok": False, "say": "Nothing there."}
    except Refused as e: return {"ok": False, "say": str(e), "kind": e.kind, **e.more}
    except Exception as e: store.log("jarvis", f"From the phone, {p} failed: {type(e).__name__}: {e}", level="error"); return {"ok": False, "say": "That did not work. It is in the activity log of your Mac."}
    finally: FAR.on = False


def spawn(f, *a): threading.Thread(target=f, args=a, daemon=True).start()
def _run(who, a, c):
    out = serve(c); a.update(out={k: v for k, v in out.items() if k != "code"}, state="done", mission=out.get("mission") if isinstance(out.get("mission"), str) else None); WAKE.set()


def take(who, d, blob):
    """a newer letter from a paired phone: every command in it that was not done yet"""
    P = phones()[who]
    if int(blob["n"]) <= P["seq"]: return 0                              # an older letter, put there again
    L = RUNS.setdefault(who, {}); fresh, n = [], P["n"]
    for c in sorted((c for c in d.get("cmds") or [] if isinstance(c, dict) and isinstance(c.get("n"), int) and isinstance(c.get("at"), (int, float))), key=lambda c: c["n"])[:40]:
        if c["n"] <= n: continue
        n = c["n"]; end = c["at"] + (KEEP if c.get("keep") else LIFE); a = L[n] = {"n": n, "state": "working", "at": time.time()}
        if c["at"] > now() + 120: a.update(state="clock")                # the phone's clock runs ahead: it hears the right time and sends again
        elif now() > end: a.update(state="late", out={"ok": False, "say": "That was too old when I saw it, so I did not do it."})
        else: fresh.append((a, c))
    keep(who, seq=int(blob["n"]), n=n, seen=time.time())                 # noted before anything runs: after a crash it is told, never done twice
    for k in sorted(L)[:-10]: del L[k]
    for a, c in fresh:
        if c.get("path") == "stop": _run(who, a, c)                      # never waits behind a long one
        else: spawn(_run, who, a, c)
    return len(fresh)


def answers(who):
    """what the phone should know now, sealed when it differs from the last letter"""
    P = phones().get(who); L = RUNS.get(who)
    if not P or L is None: return False
    out = []
    for k in sorted(L):
        a = L[k]; m = store.get(a["mission"]) if a.get("mission") else None; x = {"n": a["n"], "state": a["state"], **({"out": a["out"]} if "out" in a else {}), **({"live": missions.live(m)} if m else {})}
        out.append(x if len(json.dumps(x, default=str)) < 600_000 else {"n": a["n"], "state": a["state"], "out": {"ok": False, "say": "The answer is too long for the phone. It is on your Mac."}})
    while len(json.dumps(out, default=str)) > 800_000: out.pop(0)
    s = hashlib.sha256(json.dumps([{**x, "live": {**x["live"], "now": 0}} if x.get("live") else x for x in out], default=str).encode()).hexdigest(); was = SENT.get(who, ("", 0))
    if s == was[0] or time.time() - was[1] < 3 and all(x["state"] == "working" for x in out): return False
    n = P["out"] + 1; keep(who, out=n)
    if write(f"mac/{who}.json", {"v": 1, "box": seal(un64(P["key"]), "m", who, n, {"answers": out, "now": now(), "done": P["n"]})}): SENT[who] = (s, time.time()); return True
    return False


def put_out(who):
    """a phone may no longer steer this computer; it is told, and then its key is gone here"""
    P = phones().get(who)
    if not P: return
    try: write(f"mac/{who}.json", {"v": 1, "box": seal(un64(P["key"]), "m", who, P["out"] + 1, {"answers": [], "bye": True, "now": now()})})
    except (Refused, OSError): pass                                     # no internet: the key is gone all the same
    keep(who); RUNS.pop(who, None); SENT.pop(who, None)


def look():
    """one look at GitHub -> how long to wait until the next"""
    P = phones()
    if not P and not PEND: return 5
    s, L, tag = api("GET", f"/contents/phone?ref={BRANCH}", etag=SEEN.get("etag")); new = 0
    if s == 404: SEEN.clear(); make(); return 5
    if s == 200:
        SEEN["etag"] = tag
        for f in L:
            who = f["name"].removesuffix(".json")
            if not re.fullmatch(r"[0-9a-f]{16}\.json", f["name"]) or SEEN.get(f["path"]) == f["sha"] or who not in P and not PEND: continue
            s, blob, _ = api("GET", f"/contents/{f['path']}?ref={BRANCH}", raw=True)
            if s != 200 or not isinstance(blob, dict): continue
            SEEN[f["path"]] = f["sha"]
            if who not in P: new += bool(pair(who, blob)); continue
            d = unseal(un64(P[who]["key"]), "p", who, blob)
            if d is None: store.log("jarvis", "A message that is not from your phone was in the mailbox. I did not read it.", level="warn"); continue
            if who not in RUNS: RUNS[who] = {}; fresh = True
            else: fresh = False
            new += take(who, d, blob)
            if fresh: [RUNS[who].setdefault(c["n"], {"n": c["n"], "state": "done", "at": time.time(), "out": {"ok": False, "say": "Your Mac was started again in the middle of this. Look at the missions before you ask again."}}) for c in d.get("cmds") or [] if isinstance(c, dict) and isinstance(c.get("n"), int) and c["n"] <= P[who]["n"]]
    elif s != 304: return 30
    for who in P: answers(who)
    busy = any(a["state"] == "working" or a.get("mission") and (store.get(a["mission"]) or {}).get("status") in missions.OPEN for L in RUNS.values() for a in L.values()); return 2 if new or busy or PEND else 3 if max((p.get("seen", 0) for p in P.values()), default=0) > time.time() - 600 else 7


def forever(stop):
    """in a thread of its own; while no phone is paired it does nothing at all"""
    fails = 0
    while not stop.is_set():
        try: n = look() if phones() or PEND else 5; fails = 0
        except Exception as e:                                          # no internet, GitHub down: wait longer, say it once
            fails += 1; n = min(120, 5 * 2 ** min(fails, 5))
            if fails == 3: store.log("jarvis", f"The mailbox of the phone cannot be reached: {type(e).__name__}. I keep trying.", level="warn")
        WAKE.wait(n); WAKE.clear()
        if n > 0: stop.wait(.3)
