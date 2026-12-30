"""A mistake becomes a test (core/replay.py plays it). It is kept without names: every name, phone, address and web page gets a stand-in, the same one every time, so what was wrong about it stays wrong.
Kept mistakes are played again by themselves when Olympus itself has changed; one that comes back is an alert, never silent."""
import hashlib, pathlib, re, time
from . import missions, replay, store, tools, tools_learn as LE, tools_watch as WA
from .mac import hands
from .tools import Refused, tool

ME = "Missions and memory"; T = {"type": "string"}; n_ = LE.n_; KEPT = pathlib.Path(__file__).resolve().parent / "mistakes"            # the ones that come with Olympus
WORDS = "Alder Birch Clover Dune Ember Fennel Grove Harbor Iris Juniper Kestrel Linden Maple Nettle Orchard Pebble Quarry Rowan Saffron Thistle Umber Violet Willow Yarrow".split()
PLAIN = set("the and of for in on at to a an my your our add show open mail call website site project task note proposal invoice lead leads client company inc llc co ltd corp shop store studio services service group home house green blue red new old monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december jarvis friday edith name phone email address city town state trade status stage contact owner notes title please remind find import csv done waiting failed yes no".split())

try: from agency.bot import BIZ_WORDS; PLAIN |= set(BIZ_WORDS)                 # a trade is no name: "yoga" stays "yoga"
except Exception: pass


class Stand:
    """the same stand-in for the same thing, whatever way it is written: "Cedar & Co." and "CEDAR AND CO LLC" stay one name in two spellings"""
    def __init__(s, known=()): s.w, s.p, s.known = {}, {}, {x.lower() for k in known for x in re.findall(r"[^\W\d_]{3,}", k)}
    def word(s, w):
        k = w.lower()
        if k in PLAIN: return w
        if k not in s.w: s.w[k] = WORDS[len(s.w) % len(WORDS)].lower() + ("" if len(s.w) < len(WORDS) else str(len(s.w) // len(WORDS)))
        r = s.w[k]; return r.upper() if w.isupper() and len(w) > 1 else r.capitalize() if w[0].isupper() else r
    def phone(s, m): k = re.sub(r"\D", "", m)[-10:]; s.p.setdefault(k, f"{len(s.p) + 1:02d}"); n = s.p[k]; return f"(555) 555-01{n}" if "(" in m else f"555-555-01{n}" if re.search(r"[-. ]", m) else f"55555501{n}"
    def text(s, v, all_=False):
        """all_ = a value that is a name as a whole (a cell, a title); else only what is written like a name or is one we know"""
        v = store.clean(v); hold = []; keep = lambda x: hold.append(x) or f"\0{len(hold) - 1}\0"; host = lambda h: ".".join([*(re.sub(r"[^\W\d_]{3,}", lambda m: s.word(m[0]), x) if x != "www" else x for x in h.lower().split(".")[:-1]), "example"])
        v = re.sub(r"([\w.+-]+)@([\w-]+(?:\.[\w-]+)+)", lambda m: keep(re.sub(r"[^\W\d_]{3,}", lambda x: s.word(x[0]), m[1].lower()) + "@" + host(m[2])), v); v = re.sub(r"(https?://)?((?:[\w-]+\.)+(?:com|net|org|io|co|us|biz|info|shop|example|dev))\b(/[^\s,\"]*)?", lambda m: keep((m[1] or "") + host(m[2]) + ("/page" if m[3] and m[3] != "/" else m[3] or "")), v, flags=re.I)
        v = re.sub(r"(?<![\w-])\+?1?[-. ]?\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}(?!\d)", lambda m: keep(s.phone(m[0])), v); v = re.sub(r"\b\d[\d -]{5,}\d\b", lambda m: keep("0" * len(m[0])), v) if not re.fullmatch(r"\d{4}-\d\d-\d\d.*", v) else v
        v = re.sub(r"[^\W\d_]{3,}", lambda m: s.word(m[0]) if all_ or m[0].lower() in s.known or m[0].lower() in s.w or m[0][0].isupper() and m.start() and v[max(0, m.start() - 2):m.start()] not in (". ", "! ", "? ", "") else m[0], v)
        return re.sub(r"\0(\d+)\0", lambda m: hold[int(m[1])], v)
    def any(s, v, all_=False): return {k: s.any(x, k in NAMED) for k, x in v.items()} if isinstance(v, dict) else [s.any(x, all_) for x in v] if isinstance(v, list) else s.text(v, all_) if isinstance(v, str) else v
NAMED = {"name", "company", "contact", "who", "client", "town", "city", "owner"}
def cells(text, S):
    """a list of businesses: every cell its stand-in, the columns and the way things are written stay"""
    L = text.splitlines(); out = L[:1]
    for l in L[1:]: out.append(",".join(S.text(c, True) for c in l.split(",")))
    return "\n".join(out) + "\n"


def steps_of(m):
    """the steps of a mission, or his last single command, that can be played again without his Mac and without going out"""
    S = [s for s in m["steps"] if s["status"] in ("done", "failed") and s["tool"] != "plan_look"] if m["kind"] == "mission" else []; outside = lambda n: (t := tools.TOOLS.get(n)) is None or t["ready"] is hands.ready or t["level"] == "ask"
    return [s for s in S if not outside(s["tool"])], [s["say"] or s["tool"] for s in S if outside(s["tool"])]
def last_mission(what=""):
    if what and missions.ID.fullmatch(what): return store.get(what)
    return next((m for m in store.find("mission", limit=50, scope="real") if any(s["status"] in ("done", "failed") for s in m["steps"])), None)
def case_of(m, wrong=""):
    """(the case, what had to stay out): its records, its files and its steps with stand-ins, and what should come out"""
    use, left = steps_of(m); S = Stand([c.get(k) or "" for c in store.find("contact", limit=2000) for k in ("name", "company")] + [c["name"] for c in store.find("company", limit=2000) if c.get("name")]); refs, R, F = {}, [], {}
    def rec(i):
        r = store.get(i)
        if not r: return i
        if i not in refs: refs[i] = f"r{len(refs) + 1}"; first = next((h["data"] for h in store.history(i)), r); R.append({"ref": refs[i], "kind": r["kind"], "key": refs[i], "client": S.text(r["client"], True) if r["client"] else "", "data": S.any({k: v for k, v in first.items() if k not in ("id", "kind", "rev", "at", "made", "key", "scope", "client", "source", "by", "gone") and not k.endswith("_at")})})
        return "@" + refs[i]
    def arg(v, k=""):
        if isinstance(v, dict): return {k: arg(x, k) for k, x in v.items()}
        if isinstance(v, list): return [arg(x, k) for x in v]
        if not isinstance(v, str): return v
        if missions.ID.fullmatch(v): return rec(v)
        f = store.home() / "import" / pathlib.Path(v).name
        if k in ("file", "path") and f.is_file() and f.stat().st_size < 200000: F[f"import/list{f.suffix}"] = cells(f.read_text(encoding="utf-8-sig"), S) if f.suffix == ".csv" else S.text(f.read_text(encoding="utf-8")); return f"list{f.suffix}"
        return S.text(v, k in NAMED)
    A = [{"tool": s["tool"], "args": arg(s["args"]), "agent": s.get("by") if s.get("by") in ("jarvis", "friday", "edith") else m["agent"]} for s in use]; bad = next((s for s in m["steps"] if s["status"] == "failed"), None); E = []
    if t := re.search(r"\b(?:duplicate|double|twice|two|second)\b.*?\b(lead|contact|task|event|project|invoice|note|company|draft|appointment)s?\b|\b(lead|contact|task|project|invoice|note|company|draft|appointment)s?\b.*?\b(?:twice|double|duplicated?)\b", wrong, re.I): E.append({"kind": {"appointment": "event"}.get((t[1] or t[2]).lower(), (t[1] or t[2]).lower()), "count": 1})
    if bad and bad in use: E.append({"step": use.index(bad), "ok": True})
    return {"title": f"{S.text(wrong) if wrong else (tools.TOOLS.get(bad['tool']) or {}).get('say', bad['tool']) if bad else 'A mistake'}"[:120], "failure": S.text(wrong) or S.text((bad or {}).get("why") or ""), "made": time.strftime("%Y-%m-%d"), "records": R, "files": F, "steps": A, "expect": E or [{"step": i, "ok": True} for i in range(len(A))]}, left


@tool("mistake_keep", "Turn a mistake into a test without names: what went in, what should have come out; played again whenever Olympus changes", ME, "write", {"wrong": T, "mission": T}, hear=[r"^(?:turn|make) (?:this|that|the last) (?:mistake|failed (?:mission|job)|failure|wrong result) into a test(?: (?:because|:) ?(?P<wrong>.+))?$", r"^(?:that|this|it|the last (?:job|mission)) (?P<wrong>(?:made|created|gave|added|wrote) (?:me )?(?:a |two |the )?.*?\b(?:duplicates?|double|twice|two|second)\b.*?),? ?(?:so |and )?(?:please )?(?:make|keep|build|turn) (?:a test (?:of|from|out of) (?:it|that|this)|(?:it|that|this) (?:into|as) a test)$"])
def mistake_keep(ctx, wrong="", mission=""):
    m = last_mission(mission)
    if not m: raise Refused("There is no job on file I could make a test from.", "bad_input")
    C, left = case_of(m, wrong)
    if not C["steps"]: raise Refused(f"Nothing in {m['title']} can be played again without your Mac or without going out" + (f": {', '.join(left[:3])}" if left else "") + ".", "bad_input")
    now = replay.play(C); r = store.put("mistake", {"title": C["title"], "case": C, "last": now, "since": stamp(), "status": "open" if now["ok"] is False else "guard", "of": m["id"]}, key=f"mistake:{hashlib.sha1(repr((C['steps'], C['expect'], C['files'])).encode()).hexdigest()[:12]}", by=ctx["agent"], source=m["id"])
    any(w["type"] == "mistakes" for w in store.find("lookout", limit=2000)) or WA.keep("mistakes", "an old mistake comes back after a change of Olympus", every=3600)
    say = {False: f"It goes wrong today too, as it should until it is repaired: {'; '.join(now.get('wrong') or [])}", True: "Today it comes out right, so from now on it guards that", None: f"I could not play it here: {now.get('why')}"}[now["ok"]]
    return {"say": f"Kept as a test, with stand-ins for every name and number: {n_(len(C['steps']), 'step')}" + (f", {n_(len(C['files']), 'file')}" if C["files"] else "") + f". {say}." + (f" Left out, because they need your Mac or go out: {', '.join(left[:3])}." if left else ""), "test": r, "result": now, "items": [r]}
def stamp():
    """which Olympus this is: changes with every change of its own code"""
    h = hashlib.sha1(); root = pathlib.Path(__file__).resolve().parents[1]; [h.update(f"{f.name}{f.stat().st_size}{int(f.stat().st_mtime)}".encode()) for d in ("core", "agency/os", "friday") for f in sorted((root / d).glob("*.py"))]; return h.hexdigest()[:12]
def shipped():
    import json
    return [{"id": None, "title": c["title"], "case": c, "status": "guard", "last": {"ok": True}} for f in sorted(KEPT.glob("*.json")) if (c := json.loads(f.read_text(encoding="utf-8")))] if KEPT.is_dir() else []
def check(L, root=None):
    out = []
    for r in L:
        got = replay.play(r["case"], root) if root else replay.play(r["case"]); state = "unknown" if got["ok"] is None else "right" if got["ok"] else "back" if r["status"] == "guard" else "still wrong"
        if not root and r["id"]: store.put("mistake", {"last": got, "since": stamp(), "status": "guard" if got["ok"] else r["status"] if got["ok"] is None else "back" if r["status"] in ("guard", "back") else "open"}, id=r["id"], by="jarvis", keep=got["ok"] != (r["last"] or {}).get("ok"))
        out.append({"id": r["id"], "title": r["title"], "state": state, "wrong": got.get("wrong") or [], "why": got.get("why") or ""})
    return out
def came_back(w, now):
    """the lookout: only when Olympus itself changed since the last time, each kept mistake once"""
    s = stamp()
    if w.get("at") == s: return []
    L = [r for r in store.find("mistake", limit=300) if r["status"] in ("guard", "back")]; R = check(L); store.put("lookout", {"at": s}, id=w["id"], keep=False)
    return [{"key": f"{x['id']}:{s}", "say": f"An old mistake is back after the last change of Olympus: {x['title']}. {'; '.join(x['wrong'])}.", "ref": x["id"], "saw": "; ".join(x["wrong"]), "urgent": True} for x in R if x["state"] == "back"]
WA.LOOK["mistakes"] = came_back
@tool("mistakes_run", "Play every kept mistake again: against this Olympus, and against the version before to see that the repair is what helped", ME, "write", {"old": T}, hear=[r"^(?:run|play|try|check) (?:the |my |all )?(?:kept |old )?mistakes?(?: tests?)?(?: again)?(?: (?P<old>against|on|with) (?:the )?(?:old|last|previous) version(?: too)?)?$", r"^(?:is|did|has|have|are) (?:an? |any )?old mistakes? (?:come back|came back|back|returned)$"])
def mistakes_run(ctx, old=""):
    L = [*store.find("mistake", limit=300), *shipped()]
    if not L: raise Refused("No mistake is kept yet. After one, say: turn this mistake into a test.", "bad_input")
    R = check(L[:40]); before = check(L[:40], store.home() / "app.old" if re.match(r"against|on|with", old or "", re.I) else old) if old else []; [x.update(before=b["state"]) for x, b in zip(R, before)]; k = lambda s: [x for x in R if x["state"] == s]
    say = f"{len(k('right'))} of {n_(len(R), 'kept mistake')} come{'s' * (len(R) == 1)} out right." + (f" Back: {'; '.join(x['title'] + ' (' + '; '.join(x['wrong']) + ')' for x in k('back')[:3])}." if k("back") else "") + (f" Not repaired yet: {'; '.join(x['title'] for x in k('still wrong')[:3])}." if k("still wrong") else "") + (f" Not played: {k('unknown')[0]['why']}." if k("unknown") else "")
    if before: h = [x for x, b in zip(R, before) if x["state"] == "right" and b["state"] in ("back", "still wrong")]; no = [b for b in before if b["state"] == "unknown"]; say += f" The version before: {no[0]['why']}." if no and len(no) == len(before) else f" The version before gets {n_(len(h), 'of them wrong', 'of them wrong')}, so the repair is what helped." if h else " The version before gets them right too, so I cannot say the repair is what helped."
    return {"say": say, "tests": R, "items": [r for x in R if x["id"] and x["state"] != "right" and (r := store.get(x["id"]))][:5]}
