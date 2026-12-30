"""Pages that are open. Each says what it looks at: "calendar", "mail", "tasks", "contacts", "money", or one mission. An account is read once for all of them (tick), a page hears only what is new since it
last asked, and one that closed or went silent is forgotten: it holds nothing and hears nothing. Only in memory: after a restart no page is open yet."""
import threading, time
from . import store

OPEN, KEEP, EVERY, MOST = {}, 90, 300, 60                               # seconds without a word until a page counts as gone; how often an account is read while somebody looks; pages at once
_lock = threading.Lock()


def see(view, what="", now=None):
    """a page opens or asks again -> what is new for it. {"open", "items": log lines, "stamp": when the account behind it was last read}"""
    now, view = now or time.time(), str(view)[:60]; tidy(now)
    with _lock:
        v = OPEN.get(view)
        if not v or v["what"] != what:
            if len(OPEN) >= MOST: OPEN.pop(min(OPEN, key=lambda k: OPEN[k]["at"]))
            with store.db() as c: n = c.execute("SELECT IFNULL(MAX(n), 0) FROM log").fetchone()[0]
            v = OPEN[view] = {"what": str(what)[:80], "n": n, "at": now}
        else: v["at"] = now
    return news(view)
def news(view):
    v = OPEN.get(view)
    if not v: return {"open": False, "items": [], "stamp": None}
    L = store.logs(after=v["n"], ref=v["what"] if "_" in v["what"] else None, limit=200); v["n"] = L[-1]["n"] if L else v["n"]; return {"open": True, "items": L, "stamp": stamp(v["what"])}
def close(view): OPEN.pop(str(view)[:60], None); return {"open": False, "left": len(OPEN)}
def tidy(now=None):
    for k in [k for k, v in list(OPEN.items()) if (now or time.time()) - v["at"] > KEEP]: OPEN.pop(k, None)


def _of(part):
    from . import connections as C; return [p["id"] for p in C.TABLE if p.get("part") == part and p.get("read") and C.pulse(p["id"]).get("ok") and not C.paused(p["id"])] if part and "_" not in part else []
def stamp(part):
    from . import connections as C; return max((C.pulse(i).get("ok") or 0 for i in _of(part)), default=None)
def tick(now=None):
    """read what somebody looks at, each account once, however many pages show it"""
    from . import connections as C
    now = now or time.time(); tidy(now); done = []
    for part in {v["what"] for v in list(OPEN.values())}:
        for i in _of(part):
            if now - max(C.pulse(i).get("ok") or 0, C.pulse(i).get("tried") or 0) >= EVERY:
                try: C.sync(i); done.append(i)
                except C.Refused: pass
    return done
