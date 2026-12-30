"""The owner's 700 JARVIS tasks (docs/os/queue/catalog.json) as tests. One file per section: tests/catalog/test_<section>.py

    from tests.catalog.kit import Case, say, run, get, seed
    class Missions(Case):
        def test_J064_normal(self): ...          # the catalog's own input, through the real door (say = what he types or speaks)
        def test_J064_edge(self): ...            # the catalog's own hard case

Every test starts with a fresh ~/.olympus of its own holding one small invented world (seed): two clients called Maya, a project, two proposal versions, a meeting,
tasks, a trading alert, a promise from a call. No network, no AI: a test that needs an AI answer passes one in with `ai(...)` and is about what JARVIS does with it.
The ledger (python3 tools/jarvis_ledger.py) is written from these results and nothing else: normal + edge pass = "proven"; nobody ticks a box by hand."""
import contextlib, datetime as dt, json, os, pathlib, tempfile, time, unittest
from unittest import mock

if not hasattr(time, "tzset"):          # Windows cannot change its zone for one test
    def _no():
        import sys
        if f"{os.sep}core{os.sep}" not in sys._getframe(1).f_code.co_filename: raise unittest.SkipTest("Windows cannot change its zone for one test")          # the engine itself may ask: it changes nothing there
    time.tzset = _no
ROOT = pathlib.Path(__file__).resolve().parents[2]
CATALOG = {r["id"]: r for r in json.loads((ROOT / "docs/os/queue/catalog.json").read_text(encoding="utf-8"))}
NOW = lambda **k: (dt.datetime.now().astimezone() + dt.timedelta(**k)).isoformat(timespec="minutes")


def _ev(title, start, end, cal="Work", source="apple-calendar", **m):
    e = {"title": title, "start": start, "end": end, "tz": "", "status": "confirmed", "busy": True, "place": "", "link": "", **m}
    return {**e, "uid": title, "origin": "", "day": len(start) == 10, "seen": {f"{source}/{cal}": {**e, "ref": title, "calendar": cal, "updated": 1, "file": False, "read": time.time()}}}
def cal(title, start, minutes=30, source="apple-calendar", cal="Work", uid=None, origin="", updated=1, status="confirmed", **m):
    """one appointment as a calendar really delivers it, through the real import. start = datetime (or "2027-01-08" = all day)"""
    from core import connections as C, store
    day = isinstance(start, str); a = start if day else start.isoformat(); b = start if day else (start + dt.timedelta(minutes=minutes)).isoformat(); uid = uid or f"{title}|{a}|{source}"
    if day: b = (dt.date.fromisoformat(start) + dt.timedelta(1)).isoformat()
    C.pulse(source, read=time.time(), calendars={**C.pulse(source).get("calendars", {}), cal: cal})
    C.save(source, [("event", {"uid": uid, "origin": origin, "ref": uid + origin, "cal": cal, "calendar": cal, "title": title, "start": a, "end": b, "tz": "", "status": status, "busy": True, "place": "", "link": "", "updated": updated, **m})]); return next(e for e in store.find("event", limit=1000) if e.get("uid") == uid and e.get("origin") == origin)
def mail(subject, *msgs, box="agency", me="me@agency.example", thread=None):
    """one conversation through the real import. msgs = (who, text, hours ago[, {"files": [...], "bulk": True}]); who = "me" or an address, "Maya Cole <maya@garden.example>" too"""
    import email.utils as eu
    from core import connections as C, store
    t = thread or subject; out = []
    for i, (who, text, ago, *m) in enumerate(msgs):
        n, a = ("", me) if who == "me" else eu.parseaddr(who); out.append(("mail", {"mid": f"<{t}-{i}@x>", "refs": [f"<{t}-0@x>"] if i else [], "gm": "", "at": time.time() - ago * 3600, "from": (n, a), "to": [("", me)] if who != "me" else [eu.parseaddr(next((x[0] for x in msgs if x[0] != "me"), "x@x.example"))], "subject": subject, "text": text, "bulk": False, "mine": who == "me", "files": [], **(m[0] if m else {})}))
    C.pulse(f"gmail:{box}", read=time.time(), account=me); C.save(f"gmail:{box}", out, me=[me]); return next(x for x in store.find("thread", limit=1000) if f"<{t}-0@x>" in x["ids"])


def world():
    """the invented world, as records and as files in one approved folder"""
    from core import connections, store
    P = store.put; w = {}
    folder = store.home() / "Work"; g = folder / "Garden site"; g.mkdir(parents=True, exist_ok=True); w["folder"] = folder
    (g / "Proposal v1.md").write_text("# Proposal for Garden & Stone\nScope: 4 pages.\nPrice: $1,500.\nPayment: 50% at the start, 50% at launch.\nRevisions: one round.\n", encoding="utf-8")
    (g / "Proposal v2.md").write_text("# Proposal for Garden & Stone\nScope: 5 pages, with a booking page.\nPrice: $1,800.\nPayment: 50% at the start, 50% at launch.\nRevisions: two rounds.\n", encoding="utf-8")
    (g / "notes.txt").write_text("Call with Maya: she wants a green booking button and Beaverton added to the service area.\n", encoding="utf-8"); os.utime(g / "Proposal v1.md", (time.time() - 5 * 86400,) * 2)
    w["project"] = P("project", {"title": "Garden site", "alias": "garden", "status": "active", "folder": str(g)}, key="garden site", client="garden")
    w["maya"] = P("contact", {"name": "Maya Cole", "company": "Garden & Stone", "email": "maya@garden.example", "phone": "555-0101"}, key="maya cole", client="garden")
    w["maya2"] = P("contact", {"name": "Maya Lund", "company": "Lund Dental", "email": "maya@lund.example", "phone": "555-0102"}, key="maya lund", client="lund")
    connections.pulse("apple-calendar", read=time.time(), calendars={"Work": "Work", "Home": "Home"})
    w["meeting"] = P("event", {**_ev("Garden & Stone: website call", NOW(hours=2), NOW(hours=2, minutes=30)), "with": ["Maya Cole"], "calendar": "Work"}, key="garden-call", client="garden"); w["busy"] = P("event", {**_ev("Dentist", NOW(hours=5), NOW(hours=6), "Home"), "calendar": "Home"}, key="dentist")
    w["call"] = P("call", {"title": "Call with Maya Cole", "text": "She wants a green booking button. I promised the mobile preview by tomorrow. She might add a blog later, maybe $400.", "at": NOW(days=-1)}, key="call garden 1", client="garden", source="call:1")
    w["task"] = P("task", {"title": "Send Maya the mobile preview", "status": "open", "due": NOW(days=1), "why": "Promised on the call", "room": "agency"}, key="send maya the mobile preview", client="garden", source="call:1")
    w["task2"] = P("task", {"title": "Pay the hosting bill", "status": "open", "due": "", "why": "", "room": "money"}, key="pay the hosting bill")
    w["alert"] = P("incident", {"title": "Price feed is 14 minutes old", "status": "open", "severity": "warn", "bots": ["Paper bot A", "Paper bot B"], "feed": "NQ 1-minute"}, key="feed old", by="friday")
    w["decision"] = P("decision", {"title": "Two revision rounds for Garden & Stone", "why": "She asked for it on the call", "at": NOW(days=-1)}, key="garden revisions", client="garden", source="call:1")
    return w


class Case(unittest.TestCase):
    """a fresh computer for every test; self.w = the invented world; self.boot() = the computer was switched off and on again"""
    def setUp(self):
        d = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(d.cleanup); self.home = pathlib.Path(d.name).resolve()                    # on a Mac the temp folder is a shortcut (/var -> /private/var)
        p = mock.patch.dict(os.environ, {"OLYMPUS_HOME": str(self.home), "OLYMPUS_TEST": "1"}); p.start(); self.addCleanup(p.stop)
        import socket
        def no(*a, **k): raise OSError("no network in this test")
        for t in ("create_connection",): q = mock.patch.object(socket, t, no); q.start(); self.addCleanup(q.stop)
        from core import tools; tools.load(); self.w = world(); ai(None, self)
    def boot(self):
        from core import missions; return missions.recover()
    def work(self, n=200):
        """run the missions' queue here and now, without the clock"""
        from core import missions; i = 0
        while i < n and missions.work(): i += 1
        return i
    def ok(self, r, *words):
        self.assertTrue(r.get("ok"), r); [self.assertIn(w.lower(), json.dumps(r, default=str, ensure_ascii=False).lower() + str(r.get("say")).lower()) for w in words]; return r


def ai(answer, case=None):
    """what the AI says in this test: a text, a dict (brain.ask's whole answer), a function(question) or None = no AI connected"""
    from core import brain
    def ask(q, agent="jarvis", context=None): a = answer(q) if callable(answer) else answer; return {"say": "No AI could answer that one.", "route": "none", "sources": []} if a is None else a if isinstance(a, dict) else {"say": a, "route": "claude", "sources": []}
    p = mock.patch.object(brain, "ask", ask); p.start(); (case.addCleanup if case else lambda f: None)(p.stop); return p
def say(text, agent="jarvis"):
    """the front door: what he types or speaks"""
    from core import aloud, server; r = server.say(agent, text); w = aloud.wrong(r)
    if w: raise AssertionError(f"\"{text}\": not fit to be said aloud, {w}: {r['say']}")
    return r
def whole(r):
    """the whole answer: what stands on the screen when he hears only the short words"""
    return r.get("detail") or r["say"]
def run(tool, agent="jarvis", **args):
    from core import tools; return tools.call(tool, args, agent)
def yes(r, ok=True):
    """his tap on Yes (or No) for what is waiting"""
    from core import server; return server.approve(r["approval"], ok)
def get(kind, q=None, **k):
    from core import store; return store.find(kind, q, **k)
