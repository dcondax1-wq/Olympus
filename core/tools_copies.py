"""A saved copy of everything Olympus knows, and bringing it back (python -m core export FILE, too).
What comes back: every record, draft, history and link that is not here any more. What changed here since the copy stays as it is now. Nothing from an old copy runs by itself: work that was
open then comes back paused with its question, a yes given then does not count now, and what was already done outside stays done."""
import datetime as dt, json, pathlib, time
from . import missions, store, tools
from .tools import Refused, tool

ME, T, TABLES = "Missions and memory", {"type": "string", "maxLength": 300}, ("records", "revisions", "links", "log", "meta")
n_ = lambda n, one, many=None: f"{n} {one if n == 1 else many or one + 's'}"
folder = lambda: store.home() / "Copies"
NOT_BACK = ("stop", "hold", "spent:", "copy")            # switches and counters of that day: they are about then, not about now


def save(path=None):
    if path is None: folder().mkdir(exist_ok=True); path = store.free(folder() / f"Olympus {dt.datetime.now():%Y-%m-%d %H%M}.json")
    with store.db() as c: d = {"olympus": 1, "made": time.time(), **{t: [dict(r) for r in c.execute(f"SELECT * FROM {t}")] for t in TABLES}}
    p = pathlib.Path(path); open(p, "x" if not p.exists() or p.stat().st_size else "w", encoding="utf-8").write(json.dumps(d)); p.chmod(0o600); return p, d


def read(path):
    """a copy that is whole, or a plain reason why not: nothing is written before this has passed"""
    try: d = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError: raise Refused("That copy is not there any more.", "bad_input") from None
    except (ValueError, UnicodeError): raise Refused(f"{pathlib.Path(path).name} is damaged: I cannot read it. Nothing was changed.", "bad_input") from None
    if not isinstance(d, dict) or not all(isinstance(d.get(t), list) for t in TABLES) or not all(isinstance(r, dict) and r.get("id") and r.get("kind") and isinstance(r.get("data"), str) for r in d["records"]): raise Refused(f"{pathlib.Path(path).name} is not a copy of Olympus. Nothing was changed.", "bad_input")
    return {**d, "made": d.get("made") or max((r["at"] for r in d["records"]), default=0)}


def settle(r, day):
    """a record from the copy, made safe for today -> (record, the open step's words or None)"""
    d = json.loads(r["data"]); now = time.time()
    if r["kind"] == "schedule": d["last"] = max(now, d.get("last") or 0)                                    # set times that went by since then do not ring now
    elif r["kind"] == "approval" and not d.get("spent"): d.update(status="void", spent=now, why=f"from the copy of {day}")
    elif r["kind"] == "event" and d.get("status") == "running": d["status"] = "over"                        # a timer of that day
    elif r["kind"] == "mission" and d.get("status") in missions.OPEN + ("paused",):
        t = lambda s: (tools.TOOLS.get(s["tool"]) or {}).get("level"); words = lambda s: s.get("say") or (tools.TOOLS.get(s["tool"]) or {}).get("say") or s["tool"]
        for s in d["steps"]:
            if s["status"] == "running": s.update(run=None, **missions.unknown(words(s)) if t(s) in ("ask", "write") else {"status": "todo"})
            elif s["status"] == "waiting" and s.get("approval"): s.update(status="todo", approval=None, why="")
        d.update(status="paused", why=f"From the copy of {day}. Look at it first, then say go on.", copied=day); left = [words(s) for s in d["steps"] if s["status"] in ("todo", "waiting")]
        return {**r, "data": json.dumps(d)}, f"{d['title']}: {left[0] if left else 'nothing left to do'}"
    else: return r, None
    return {**r, "data": json.dumps(d)}, None


def bring(path):
    d = read(path); day = store.nice(dt.datetime.fromtimestamp(d["made"]), "%b %d, %I:%M %p"); before, _ = save(); new, same, kept, open_ = 0, 0, [], []
    with store.db() as c:
        cols = {t: [x[1] for x in c.execute(f"PRAGMA table_info({t})")] for t in TABLES}
        def add(t, r, how="INSERT OR IGNORE"): k = [x for x in cols[t] if x in r]; return c.execute(f"{how} INTO {t}({','.join(k)}) VALUES({','.join('?' * len(k))})", [r[x] for x in k]).rowcount
        for r in d["records"]:
            here = c.execute("SELECT id, data, rev, gone FROM records WHERE id=?", (r["id"],)).fetchone() or (r.get("key") is not None and c.execute("SELECT id, data, rev, gone FROM records WHERE kind=? AND scope=? AND client=? AND key=?", (r["kind"], r["scope"], r["client"], r["key"])).fetchone())
            if here: same += here["data"] == r["data"]; here["data"] == r["data"] or kept.append(r); continue
            r, left = settle(r, day)
            if not add("records", r): continue
            new += 1; left and open_.append({"id": r["id"], "what": left})
            if r.get("gone") is None: store._list(c, r["id"], r["kind"], json.loads(r["data"]));
        for t in ("revisions", "links"): [add(t, r) for r in d[t]]
        have = {(r["at"], r["what"]) for r in c.execute("SELECT at, what FROM log")}; [add("log", {k: v for k, v in r.items() if k != "n"}) for r in d["log"] if (r["at"], r["what"]) not in have]
        [add("meta", r) for r in d["meta"] if not r["k"].startswith(NOT_BACK)]
        store.log("jarvis", f"The copy of {day} was brought back: {n_(new, 'record')}.")
    return {"day": day, "new": new, "same": same, "kept": len(kept), "open": open_, "before": str(before)}


@tool("copy_save", "Save a copy of everything Olympus knows, on this computer", ME, "write", {}, hear=[r"^(?:make|save|take) (?:me )?(?:a |another )?(?:full )?(?:backup|copy) of (?:everything|olympus|jarvis|all (?:my |the )?records)$", r"^back ?up (?:olympus|jarvis|everything(?: you know)?|all (?:my |the )?records)$"])
def copy_save(ctx):
    p, d = save(); live = sum(r["gone"] is None for r in d["records"]); return {"say": f"Saved: {n_(live, 'record')} with their history, in {p.name}. It is private and stays on this computer; put it on a USB drive if you want it safe from a broken disk.", "path": str(p), "records": live}


@tool("copy_back", "Bring back a saved copy of Olympus: what is missing returns, open work comes back paused", ME, "ask", {"copy": T},
      hear=[r"^(?:restore|bring back|load) (?:olympus|jarvis|everything|my records|(?:the|my) (?:last |latest |newest )?(?:backup|saved copy|copy of (?:olympus|everything)))(?: from (?:the |my )?(?P<copy>.+))?$"])
def copy_back(ctx, copy=""):
    L = sorted(folder().glob("*.json"), key=lambda p: p.stat().st_mtime) if folder().is_dir() else []; copy = "" if copy.lower() in ("backup", "last backup", "latest backup", "last copy", "saved copy") else copy
    p = pathlib.Path(copy).expanduser() if copy[:1] in ("/", "~") else next((x for x in reversed(L) if copy.lower() in x.name.lower()), None)
    if not p: raise Refused(f"I have no saved copy called {copy}." if copy and L else "There is no saved copy yet. Say: back up everything.", "bad_input")
    r = bring(p); O = r["open"]
    return {"say": f"The copy of {r['day']} is back: {n_(r['new'], 'record')} returned, {n_(r['same'], 'was', 'were')} the same." + (f" {n_(r['kept'], 'record')} changed after the copy; I kept them as they are now." if r["kept"] else "")
            + (f" {n_(len(O), 'job')} from then {'was' if len(O) == 1 else 'were'} not finished and {'is' if len(O) == 1 else 'are'} paused. Check first whether it was done in the meantime: " + "; ".join(x["what"] for x in O[:4]) + "." if O else " Nothing was left open.") + " Nothing ran again by itself.",
            "items": [m for x in O if (m := store.get(x["id"]))], "open_jobs": O, "before": r["before"], "returned": r["new"], "kept": r["kept"]}
