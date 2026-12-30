"""EDITH's day: one job, safe to stop anywhere and start again. Every finished step and every looked-at business is saved at once.

A day runs once. Days the computer was off are counted and caught up with ONE run, never one per day. Two copies never work at the same time."""
import datetime as dt, json, os, pathlib, secrets, subprocess, sys, tempfile, time
from core import store
from . import leads as L, mail

QUIET, MINUTES = 300, 11          # no sign of life for this long, or its program is gone = the other run is dead; one go stops itself before the mission runner's 15 minutes


class Busy(Exception): "another run is working on it"
class Halt(Exception): "stopped by him, or out of time: the rest goes on in the next run"


def day_of(now): return dt.datetime.fromtimestamp(now).date().isoformat()
def runs(scope): return sorted(store.find("run", scope=scope, limit=1000, job="agency_day"), key=lambda r: (r["day"], r["n"]))


def alive(r, now):
    if now - r["beat"] >= QUIET: return False
    if os.name != "posix" or not r.get("pid"): return True
    try: os.kill(r["pid"], 0); return True
    except ProcessLookupError: return False
    except OSError: return True


def _open(now, scope, again):
    day = day_of(now)
    with store.db():
        all_ = runs(scope); today = [r for r in all_ if r["day"] == day]; r = today[-1] if today else None
        left = next((x for x in all_[::-1] if x["status"] in ("running", "failed", "paused")), None)       # yesterday's half-done run is finished first, it is not started over
        if left and (not r or r["status"] != "done"): r = left
        if r and r["status"] == "running" and alive(r, now): raise Busy("The agency day is already running.")
        if r and r["status"] == "done" and not again: return r, False
        if not r or r["status"] == "done":
            done = [x["day"] for x in all_ if x["status"] == "done"]; missed = max(0, (dt.date.fromisoformat(day) - dt.date.fromisoformat(done[-1])).days - 1) if done else 0
            n = len(today) + 1; r = store.put("run", {"job": "agency_day", "day": day, "n": n, "steps": {}, "todo": None, "counts": {}, "missed": missed, "cost": {"usd": 0, "pages": 0}, "title": f"Agency day {day}"}, key=f"agency_day:{day}" + (f":{n}" if n > 1 else ""), scope=scope, by=L.WHO)
        return store.put("run", {"status": "running", "holder": secrets.token_hex(6), "beat": now, "pid": os.getpid(), "why": "", "began": r.get("began") or L.iso(now), "goes": (r.get("goes") or 0) + 1, "day": r["day"] if r["steps"] else day}, id=r["id"], keep=False), True


def run(ctx=None, clock=time.time, scope="real", again=False, sources=None, look=None, box=None, inbox=None):
    """-> {"say", "run", "counts"}. sources / look / box / inbox are the test's stand-ins; without them the real, read-only ones are used. There is no real outbox."""
    r, go = _open(clock(), scope, again)
    if not go: return {"say": "Today's agency work is already done. Nothing was repeated.", "run": r["id"], "counts": r["counts"], "fresh": False}
    me, start = r["holder"], clock()

    def save(**d):
        nonlocal r
        with store.db():
            now = store.get(r["id"])
            if now["holder"] != me: raise Busy("Another run took over.")
            r = store.put("run", {**d, "beat": clock()}, id=r["id"], keep=False)

    def go_on():
        m = store.get((ctx or {}).get("mission") or "") or {}
        if store.meta("stop") or mail.policy()["paused"] or m.get("status") in ("paused", "cancelled"): raise Halt("Stopped by you. It goes on from here.")
        if clock() - start > MINUTES * 60: raise Halt("Enough for one go. The rest is saved and comes next.")
        save()

    def add(**c): save(counts={k: r["counts"].get(k, 0) + c.get(k, 0) for k in {**r["counts"], **c}})

    def recover(): return mail.reconcile(box, scope, clock())

    def answers():
        n = 0
        for m in inbox() if inbox else _threads(scope):
            go_on(); had = store.find("message", scope=scope, limit=1, mid=m["id"]); x = mail.receive(m, scope, clock()); n += not had
            if not had: add(replies=1, **({"opt_outs": 1} if x["sort"] == "unsubscribe" else {}))
        return {"new": n}

    def again_look():
        said = {}
        for x in store.find("lead", scope=scope, limit=100000):
            ds = [d for d in store.linked(x["id"], "for", "draft") if d.get("step") in mail.STEPS and d["status"] in mail.OPEN]
            if not ds or not mail._old(x.get("checked"), L.FRESH_DAYS - 1, clock()): continue
            go_on(); c = L.recheck(x["id"], look or L.look)
            if c: said[x["name"]] = c
            for d in ds: mail.check(store.get(d["id"]), clock())
        return said

    def out():
        n = 0
        if box and scope != "real":
            today = sum(m["when"][:10] == L.iso(clock(), True) for m in store.find("message", scope=scope, limit=1000, way="out"))
            for d in mail.drafts(scope):
                if d["status"] == "approved" and n + today < mail.policy()["per_day"]: go_on(); n += mail.deliver(d["id"], box, clock())["status"] == "delivered"
        return {"test mails": n}

    def find():
        rows, said = L.discover(sources=sources); have = store.find("company", scope=scope, limit=100000); by = {x["company"]: x for x in store.find("lead", scope=scope, limit=100000)}; todo = []
        for row in rows:
            c, _ = L.match({**row, "site": row.get("website")}, scope, have); x = by.get(c["id"]) if c else None
            if x and not (x["stage"] == "rejected" and x.get("again") and mail._old(x.get("checked"), 0, clock())): continue
            todo.append(row)
        todo = sorted(todo, key=lambda w: not w.get("website"))[:L.profile()["looks"]]                    # those with a website first: only they can be looked at
        save(todo=todo); add(seen=len(rows), same_twice=said["same twice"]); return said

    def look_at():
        want = L.profile()["batch"]
        while r["todo"]:
            if r["counts"].get("qualified", 0) >= want: save(todo=[]); break
            go_on(); row = r["todo"][0]
            try: s = (look or L.look)(row["website"]) if row.get("website") else None
            except Exception as e: s = {"url": row["website"], "up": None, "why": f"the look failed ({type(e).__name__})", "found": [], "emails": {}, "checked": L.iso(clock()), "title": "", "no_mail": False}
            with store.db():                                                                              # the lead and the shorter list are saved together: a crash repeats nothing and loses nothing
                x = L.take(row, s, scope); save(todo=r["todo"][1:], cost={**r["cost"], "pages": r["cost"]["pages"] + len((s or {}).get("pages", [])) + bool(s)}); add(**{"rejected" if x["stage"] == "rejected" else "qualified": 1})
        return {k: r["counts"].get(k, 0) for k in ("qualified", "rejected")}

    def write():
        n = 0
        if why := L.held(scope): return {"held": why}
        for x in store.find("lead", scope=scope, limit=100000):
            if x["stage"] in ("new", "ready") and (x.get("route") or {}).get("how") == "email": go_on(); had = store.find("draft", scope=scope, limit=1, lead=x["id"], step="first"); d = mail.write(x["id"], now=clock()); n += bool(d and not had)
        add(drafts=n); return {"new drafts": n}

    def tasks():
        q = mail.queue(scope, clock()); b = briefing(scope, clock())
        if b["decisions"]: store.put("task", {"title": f"EDITH: {len(b['decisions'])} thing{'s' * (len(b['decisions']) != 1)} to decide", "status": "open", "due": "", "next": b["decisions"][0]["do"], "why": f"{len(q)} emails wait", "room": "Agency"}, key="agency:decide", scope=scope, by=L.WHO)
        return {"waiting": len(q)}

    try:
        for f in (recover, answers, again_look, out, find, look_at, write, tasks):
            if f.__name__ in r["steps"]: continue
            go_on(); res = f(); save(steps={**r["steps"], f.__name__: res})
        save(status="done", ended=L.iso(clock()), todo=[], why="")
    except Halt as e: save(status="paused", why=str(e)); return {"say": str(e), "run": r["id"], "counts": r["counts"], "fresh": True}
    except Busy: raise
    except Exception as e: save(status="failed", why=store.clean(f"{type(e).__name__}: {e}")[:300]); raise
    c = r["counts"]; return {"say": f"Agency day done: {c.get('seen', 0)} businesses seen, {c.get('qualified', 0)} worth writing to, {c.get('rejected', 0)} turned down, {c.get('drafts', 0)} new drafts." + (f" It caught up once for {r['missed']} missed day{'s' * (r['missed'] != 1)}." if r["missed"] else ""), "run": r["id"], "counts": c, "fresh": True}


def _threads(scope):
    """the agency mailbox, when he connected it (core/connections.py reads it, read only)"""
    for t in store.find("thread", scope=scope, limit=100000, box="agency"):
        for m in t["msgs"]:
            if not m.get("mine") and not m.get("bulk") and m.get("mid"): yield {"id": m["mid"], "from": m["from"], "subject": m.get("subject") or t["title"], "text": m.get("text", ""), "reply_to": next((i for i in reversed(m.get("refs") or [])), "")}


# ------------------------------------------------------------------ what he reads
def briefing(scope="real", now=None):
    now = now or time.time(); all_ = runs(scope); last = next((r for r in all_[::-1] if r["status"] == "done"), None); cur = all_[-1] if all_ else None; X = store.find("lead", scope=scope, limit=100000); q = mail.queue(scope, now); say = store.find("message", scope=scope, limit=100000)
    why = {}
    for x in X:
        if x["stage"] == "rejected": k = x["reason"].split(":")[0] if x["reason"].startswith("website not checked") else x["reason"]; why[k] = why.get(k, 0) + 1
    unsure = [d for d in mail.drafts(scope) if d["status"] == "unsure"]; ready = [d for d in q if d["status"] == "ready"]; D = []
    if h := L.held(scope): D.append({"do": "Bring over the do-not-contact lists, or say there are none", "why": h[0].upper() + h[1:] + ". Until then no email is written or approved.", "ids": []})
    if s := L.setup(): D.append({"do": "Decide once: " + ", ".join(x["ask"] for x in s), "why": f"{len(q)} email{'s wait' if len(q) != 1 else ' waits'} for this. Nothing can go out without it.", "ids": []})
    if ready: D.append({"do": f"Read {len(ready)} email{'s' * (len(ready) != 1)} and say yes or no", "why": "They passed every check.", "ids": [d["id"] for d in ready]})
    if unsure: D.append({"do": f"Say if {len(unsure)} email{'s' * (len(unsure) != 1)} arrived", "why": "The post office did not answer. Held, never sent twice.", "ids": [d["id"] for d in unsure]})
    if p := [d for d in q if any(w.startswith("proof they are open") for w in d["why"])]: D.append({"do": f"Look up {len(p)} business{'es' * (len(p) != 1)} on Google (10 seconds each): how many reviews, how many stars, when was the last one", "why": "House rule: 10 reviews, 4.3 stars, one from the last year, before anybody is written to.", "ids": [d["lead"] for d in p]})
    if a := [x for x in X if x["stage"] == "talking" and str(x.get("next", "")).startswith("Answer")]: D.insert(0, {"do": f"Answer {', '.join(x['name'] for x in a[:3])}", "why": "They wrote back.", "ids": [x["id"] for x in a]})
    sch = store.find("schedule", asked="agency_day:day", limit=1); from core import missions
    nxt = None if not sch or not sch[0]["on"] else missions.slot(sch[0]["when"], now + 86400)
    return {"scope": scope, "leads": {k: sum(x["stage"] in v for x in X) for k, v in {"open": ("new", "ready"), "contacted": ("contacted",), "talking": ("talking", "proposal"), "won": ("won",), "rejected": ("rejected",), "stopped": ("stopped", "lost")}.items()},
            "asked us": sum(x["type"] != "prospect" for x in X), "turned down because": dict(sorted(why.items(), key=lambda k: -k[1])), "emails": {"ready": len(ready), "waiting": len(q), "sent": sum(m["way"] == "out" for m in say), "held": len(unsure), "replies": sum(m["way"] == "in" for m in say)},
            "previews": sum(bool(store.linked(x["id"], "preview", "site")) for x in X), "due": sorted(({"title": t["title"], "due": t["due"], "id": t["id"]} for t in store.find("task", scope=scope, status="open", room="Agency", limit=1000) if t.get("due")), key=lambda t: t["due"])[:5],
            "money": {"collected": sum(i.get("paid") or 0 for i in store.find("invoice", scope=scope, limit=10000)), "spent": sum(r["cost"]["usd"] for r in all_)}, "decisions": D, "last run": last and {"day": last["day"], "ended": last["ended"], "counts": last["counts"], "missed": last["missed"]}, "now": cur and cur["status"], "why": cur and cur["why"], "next run": nxt and L.iso(nxt)}


def compare(scope="real"):
    """which source brings what. Fewer than 20 looked at = too few to judge, and it says so."""
    out = {}
    for x in store.find("lead", scope=scope, limit=100000):
        for s in x.get("found") or [x["type"]]:
            o = out.setdefault(s, {"looked at": 0, "qualified": 0, "replied": 0, "calls": 0, "proposals": 0, "won": 0, "collected": 0, "leads": []}); o["looked at"] += 1; o["qualified"] += x["stage"] != "rejected"; o["won"] += x["stage"] == "won"; o["proposals"] += x["stage"] in ("proposal", "won")
            o["replied"] += any(m["way"] == "in" and m["sort"] in ("interested", "question", "scheduling", "referral") for m in store.linked(x["id"], "about", "message")); o["calls"] += len(store.linked(x["id"], "about", "call")); o["collected"] += sum(i.get("paid") or 0 for i in store.linked(x["id"], kind="invoice"))
            if x["stage"] != "rejected": o["leads"].append(x["id"])
    for o in out.values(): o["say"] = "too few to judge" if o["looked at"] < 20 else f"{o['qualified']} of {o['looked at']} were worth a mail"
    return out


# ------------------------------------------------------------------ a copy he can keep, and back again
KINDS = ("profile", "campaign", "company", "contact", "lead", "evidence", "draft", "message", "suppression", "inquiry", "call", "task", "run")
def export(scope="real"):
    f = store.home() / "exports"; f.mkdir(exist_ok=True, mode=0o700); f = f / f"agency-{scope}-{time.strftime('%Y%m%d-%H%M%S')}.json"
    with store.db() as c:
        rows = [dict(r) for r in c.execute(f"SELECT * FROM records WHERE scope IN (?, 'real') AND kind IN ({','.join('?' * len(KINDS))}) AND (scope=? OR kind IN ('profile','campaign'))", (scope, *KINDS, scope)) if r["kind"] != "task" or json.loads(r["data"]).get("room") == "Agency"]; ids = {r["id"] for r in rows}
        doc = {"about": "EDITH's records with their ids, history and links. Private: names and addresses are in it.", "records": rows, "revisions": [dict(r) for r in c.execute("SELECT * FROM revisions") if r["id"] in ids], "links": [dict(r) for r in c.execute("SELECT * FROM links") if r["a"] in ids and r["b"] in ids]}
    f.write_text(json.dumps(doc)); f.chmod(0o600); return f, len(rows)


def restore(file):
    """adds what is missing, with the same ids. What is here already is newer and stays; a business we have under another id keeps ours."""
    doc = json.loads((store.home() / "exports" / file.split("/")[-1]).read_text()); same, n = {}, 0
    with store.db() as c:
        cols = [r[1] for r in c.execute("PRAGMA table_info(records)")]; rev = [r[1] for r in c.execute("PRAGMA table_info(revisions)")]
        for r in doc["records"]:
            if set(r) != set(cols) or r["kind"] not in KINDS: raise ValueError("this file is not an agency copy")
            if c.execute("SELECT 1 FROM records WHERE id=?", (r["id"],)).fetchone(): continue
            if r["key"] is not None and (x := c.execute("SELECT id FROM records WHERE kind=? AND scope=? AND client=? AND key=?", (r["kind"], r["scope"], r["client"], r["key"])).fetchone()): same[r["id"]] = x[0]; continue
            c.execute(f"INSERT INTO records({','.join(cols)}) VALUES({','.join('?' * len(cols))})", [r[k] for k in cols]); c.execute("INSERT INTO words VALUES(?,?)", (r["id"], f"{r['kind']} {store._words(json.loads(r['data']))}")); n += 1
        for h in doc["revisions"]:
            if h["id"] not in same: c.execute(f"INSERT OR IGNORE INTO revisions({','.join(rev)}) VALUES({','.join('?' * len(rev))})", [h[k] for k in rev])
        for l in doc["links"]: c.execute("INSERT OR IGNORE INTO links VALUES(?,?,?,?)", (same.get(l["a"], l["a"]), same.get(l["b"], l["b"]), l["rel"], l["at"]))
        for r in doc["records"]:                                                                       # a restored copy must not reopen a mail to somebody who said stop since
            if r["kind"] == "draft" and r["id"] not in same and (d := store.get(r["id"])).get("step") in mail.STEPS and d["status"] in mail.OPEN: mail.check(d)
    return {"back": n, "already here": len(doc["records"]) - n}


# ------------------------------------------------------------------ the three bad nights, played on this computer with invented businesses
def replay():
    """crash while the post office is silent, a second worker at the same moment, a computer that slept: in an empty throw-away folder, no network -> [{case, ok, saw}]"""
    with tempfile.TemporaryDirectory() as t:
        x = subprocess.run([sys.executable, "-m", "agency.os.run", "replay"], cwd=pathlib.Path(__file__).parents[2], env={**os.environ, "OLYMPUS_HOME": t}, capture_output=True, text=True, timeout=120)
    if x.returncode: raise RuntimeError(store.clean(x.stderr)[-300:])
    return json.loads(x.stdout.splitlines()[-1])


def last_failed(scope="real"): return next(({k: r.get(k) for k in ("day", "status", "why", "counts", "goes")} | {"finished": list(r["steps"]), "left": len(r["todo"] or [])} for r in runs(scope)[::-1] if r["status"] in ("failed", "paused")), None)


def shop(n, **k): return {"id": f"s{n}", "name": f"Sample Roofer {n}", "website": f"https://roofer{n}.example/", "phone10": f"30155501{n:02d}", "town": "Sampletown", "state": "MD", "lat": 39.41, "lon": -77.41, "category": "roofer", "kind": "roofer", "street": "", "zip": "", "email": "", "osm": "", "web": {}, "hours": "", "sources": ["sample list"], "miles": 1.0, "brand": "", "verdict": "", **k}
def saw(url, bad=True, now=None): d = url.split("//")[1].strip("/").removeprefix("www."); return {"url": url, "up": True, "why": "", "checked": L.iso(now), "emails": {f"info@{d}": url}, "phones": [], "title": "Sample", "pages": [url], "no_mail": False, "found": [{"code": "dead_tap", "fact": "The phone number looks like a button, but tapping it does nothing.", "quote": "555-0100", "url": url}] if bad else []}


def _replay():
    if not os.environ.get("OLYMPUS_HOME") or store.find(limit=1): raise SystemExit("The replay needs an empty throw-away folder: use replay(), never the real records.")
    out, clock = [], [time.mktime((2027, 1, 4, 5, 0, 0, 0, 0, -1))]; now = lambda: clock[0]; case = lambda c, ok, s: out.append({"case": c, "ok": bool(ok), "saw": s})
    store.put("profile", {**L.defaults(), "name": "Sample Studio", "your_name": "Sam", "email": "sam@studio.example", "postal_address": "PO Box 0, Sampletown"}, key="agency"); src = {"sample": lambda p: ([shop(n) for n in (1, 2, 3)], "2027-01-04")}; kw = {"scope": "test", "sources": src, "look": lambda u: saw(u, now=now()), "inbox": lambda: []}
    run(clock=now, **kw); lead = L.board("test")[0]; L.add_alive(lead["id"], "https://list.example/1", 40, 4.9, L.iso(now(), True), L.iso(now(), True)); d = mail.write(lead["id"], now=now()); mail.approve([[d["id"], d["stamp"]]], now()); late = mail.Box("late"); d = mail.deliver(d["id"], late, now())
    again = mail.deliver(d["id"], mail.Box(), now()); case("The post office went silent after taking the mail", d["status"] == again["status"] == "unsure" and len(late.all()) == 1, "held for you, not sent again")
    mail.reconcile(mail.Box(), "test", now()); case("After the restart the outbox is read", store.get(d["id"])["status"] == "delivered" and len(late.all()) == 1, "found one copy, marked as delivered")
    clock[0] += 86400; hit = []
    def second(u):
        if not hit:
            try: run(clock=now, **{**kw, "sources": {"sample": lambda p: ([shop(4)], "2027-01-05")}})
            except Busy as e: hit.append(str(e))
        return saw(u, now=now())
    run(clock=now, **{**kw, "look": second, "sources": {"sample": lambda p: ([shop(4)], "2027-01-05")}}); case("A second worker started at the same moment", hit, "it was sent away")
    n = len(runs("test")); clock[0] += 4 * 86400; r = run(clock=now, **kw); case("The computer slept for three days", len(runs("test")) == n + 1 and store.get(r["run"])["missed"] == 3 and len(L.board("test")) == 4, "one run caught up, nothing twice"); return out


if __name__ == "__main__" and sys.argv[1:] == ["replay"]: print(json.dumps(_replay()))
