"""One list of tools for all three agents. A plug-in file core/tools_<name>.py declares its tools with @tool and is found by itself.

level "read"    looks, changes nothing                          runs at once
level "write"   changes something here that can be undone       runs at once, logged
level "ask"     moves files, or leaves this computer            waits for the owner's yes to this exact call (args included), once
Tools that trade, arm a bot, pay, sign or delete for good do not exist here, on purpose."""
import hashlib, importlib, json, pathlib, pkgutil, re, sys, time
from . import store

TOOLS, GROUPS = {}, ("Mac and Olympus", "Planning", "Research", "Projects and coding", "AI collaboration", "Missions and memory", "Agency", "Markets and money", "Documents")
TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


ALSO, WEAK = {}, {"recall", "find_all", "search", "file_search", "remember", "app_open"}      # more ways to say it, for tools of another file; and the tools that swallow any words, so a plan is tried first when an AI is there
def also(name, *patterns): ALSO.setdefault(name, []).extend(re.compile(p, re.I) for p in patterns)


class Refused(Exception):
    """a plain sentence for the owner; kind: bad_input | stopped | not_ready | denied | limit | failed | which (one question back: more = slot + choices, core/context.py)"""
    def __init__(self, say, kind="failed", **more): super().__init__(say); self.kind, self.more = kind, more


def tool(name, say, group, level="read", params=None, ready=None, need=(), hear=()):
    """@tool("focus_start", "Start a focus session", "Planning", "write", {"minutes": {"type": "integer", "minimum": 1, "maximum": 240}}, need=["minutes"])
    def focus_start(ctx, minutes): ...          ctx = {"agent", "mission", "step"}; return a dict with at least "say"
    ready: a function -> True, or a sentence saying what is missing
    hear: how the owner says it, as patterns; named groups become the inputs: hear=[r"focus(?: session)?(?: for)? (?P<minutes>\\d+)"]"""
    if level not in ("read", "write", "ask") or group not in GROUPS: raise ValueError(name)
    def wrap(fn):
        c = fn.__code__; must = [k for k in c.co_varnames[1:c.co_argcount - len(fn.__defaults__ or ())] if k in (params or {})]; old = TOOLS.get(name)
        if old and old["fn"].__module__ != fn.__module__: raise ValueError(f"two tools are called {name}: {old['fn'].__module__} and {fn.__module__}")          # one would silently replace the other
        TOOLS[name] = dict(name=name, say=say, group=group, level=level, params=params or {}, need=list(dict.fromkeys([*need, *must])), ready=ready, fn=fn, hear=[re.compile(h, re.I) for h in hear]); return fn
    return wrap


BROKEN = {}                                              # tool files that could not start on this computer, and why (shown in /api/status)
def load():
    from . import __path__ as here
    for m in pkgutil.iter_modules(here):
        if not m.name.startswith("tools_"): continue
        try: importlib.import_module(f"{__package__}.{m.name}"); BROKEN.pop(m.name, None)
        except Exception as e: BROKEN[m.name] = f"{type(e).__name__}: {e}"        # one part that cannot start here must never stop the rest
    return TOOLS


def check(t, args):
    if not isinstance(args, dict): raise Refused("The input is not a set of named values.", "bad_input")
    if extra := set(args) - set(t["params"]): raise Refused(f"{t['name']} does not know: {', '.join(sorted(extra))}.", "bad_input")
    if miss := [k for k in t["need"] if args.get(k) in (None, "")]: raise Refused(f"{t['name']} still needs: {', '.join(miss)}.", "bad_input")
    for k, v in args.items():
        p = t["params"][k]; ty = p.get("type", "string")
        if v is None: continue
        if not isinstance(v, TYPES[ty]) or (ty in ("integer", "number") and isinstance(v, bool)): raise Refused(f"{k} must be a {ty}.", "bad_input")
        if "enum" in p and v not in p["enum"]: raise Refused(f"{k} is one of: {', '.join(map(str, p['enum']))}.", "bad_input")
        if isinstance(v, str) and len(v) > p.get("maxLength", 20000): raise Refused(f"{k} is too long.", "bad_input")
        if isinstance(v, (int, float)) and not p.get("minimum", v) <= v <= p.get("maximum", v): raise Refused(f"{k} must be between {p.get('minimum')} and {p.get('maximum')}.", "bad_input")


ASKS = {"who": "Who is it about?", "client": "Which client?", "amount": "How much is it?", "when": "When?", "day": "Which day?", "at": "When?", "due": "Until when?", "start": "When does it start?", "what": "What is it about?", "event": "Which appointment?", "goal": "Which goal?", "file": "Which file?", "text": "What should it say?", "title": "What should I call it?", "project": "Which project?", "name": "What is its name?", "minutes": "How many minutes?", "to": "To whom, or to where?", "q": "What should I look for?", "thread": "Which conversation?", "task": "Which task?"}
def lack(t, args):
    """one input is missing: he is asked for it in plain words, and his answer goes in"""
    if miss := [k for k in t["need"] if args.get(k) in (None, "")]:
        k = miss[0]; ty = t["params"][k].get("type", "string"); C = t["params"][k].get("enum"); raise Refused(ASKS.get(k) or f"{t['say']}: which {k.replace('_', ' ').strip()}?", "which", slot=k, args={x: v for x, v in args.items() if v not in (None, "")}, want="time" if k in ("when", "due", "at", "start") else "minutes" if ty in ("integer", "number") else "text", choices=[{"id": c, "kind": "choice", "title": str(c)} for c in C or ()])


def state(t):
    """("ready", "") or ("needs setup", why)"""
    try: r = t["ready"]() if t["ready"] else True
    except Exception as e: r = f"The check failed: {type(e).__name__}."
    return ("ready", "") if r is True else ("needs setup", r or "Not set up yet.")


def listing(q=""):
    w = q.lower().split(); return [{**{k: t[k] for k in ("name", "say", "group", "level", "params", "need")}, "state": s, "why": y} for t in TOOLS.values() if all(x in f"{t['name']} {t['say']} {t['group']}".lower().replace("_", " ") for x in w) for s, y in [state(t)]]


POLITE = re.compile(r"^(?:(?:hey|hi|ok|okay|please|jarvis|friday|edith|can you|could you|would you|will you)\b[ ,.!]*)+", re.I)
_open = {}
def loose(h):
    """the named groups of a pattern that take any words (they hold ".", "\\w" or "[^"): what they swallow does not count, a closed list of words does"""
    if h not in _open:
        L = []
        for m in re.finditer(r"\(\?P<(\w+)>", h.pattern):
            i, d = m.end(), 1
            while d and i < len(h.pattern): c = h.pattern[i]; i += 2 if c == "\\" else 1; d += (c == "(") - (c == ")")
            if re.search(r"(?<!\\)\.|\\[wSD]|\[\^", h.pattern[m.end():i - 1]): L.append(m[1])
        _open[h] = L
    return _open[h]


def match(text, first=False, late=True):
    """the tool a sentence asks for -> (name, args) or None. A pattern that starts the sentence beats one found inside it ("ask gpt whether i need to ..." is a question for GPT);
    then the one that names the most words itself wins: free text it only swallows does not count. first = the sentence has to begin with the command. late = the everyday words too."""
    asked = str(text).rstrip().endswith("?"); best, text = None, POLITE.sub("", text).rstrip(" .!?")
    if x := next((x for f in EARLY if (x := f(text))), None): return (SAID[x[0]], {k: v for k, v in x[1].items() if k in TOOLS[SAID[x[0]]]["params"]}) if asked and x[0] in SAID else x
    for t in TOOLS.values():
        for h in [*t["hear"], *ALSO.get(t["name"], [])]:
            if not (m := h.search(text)) or first and m.start(): continue
            n, args = (m.start() == 0, len(m[0]) - sum(len(m[g] or "") for g in loose(h))), {}
            if not best or n > best[0]:
                for k, v in m.groupdict().items():
                    if v is not None and k == "minutes" and k not in t["params"] and "seconds" in t["params"]: args["seconds"] = int(v) * 60          # a timer that counts seconds
                    if v is not None and k in t["params"]: ty = t["params"][k].get("type", "string"); args[k] = int(v.replace(",", "")) if ty == "integer" else float(v.replace(",", "")) if ty == "number" else v.lower() if v.lower() in t["params"][k].get("enum", ()) else v.strip(" .!?\"'")
                best = (n, t["name"], args)
    if best and best[1] == "task_add" and not best[2].get("due") and IDIOM.fullmatch(best[2].get("title", "")) and not re.match(r"(?:\W|and|also|plus|then|now|ok|please)*(?:add|put|set|make|create|remind|remember|don'?t|do not|new|task|give|send|write)\b", text, re.I): best = None          # "i should call it a day" is talk, not a task (GUARD, 2027-01-02)
    return best[1:] if best else next((x for f in LATE if (x := f(text))), None) if late and not first else None
IDIOM = re.compile(r"(?:call it (?:a )?(?:day|night|quits)|get (?:a (?:life|grip)|going|moving|(?:some |more )*(?:rest|sleep|fresh air|air)|my (?:act|life|head) (?:together|straight)|over (?:it|this|that|her|him|them|myself)|out of (?:here|this|my head)|back (?:to (?:work|it)|on track)|it together|used to (?:it|this|that))|(?:say|admit|agree|confess|hand it to|tell you|ask you|thank you|warn you)\b.*|be (?:honest|alone|fair|real|better|strong|patient|careful|left alone)\b.*|(?:laugh|cry|scream|vent|breathe|relax|chill|rest|smile|move on|give up|hurry|focus|calm down|slow down|wake up|grow up|cool off|lie down|sit down|chill out)(?: (?:now|a bit|a little|more))?|take (?:a (?:break|breather|breath|nap|rest)|it easy|it slow)|catch my breath|let (?:it|this|that|her|him|them) go|make up my mind|clear my head|win the lottery|mind my own business|face it|hit the (?:hay|sack)|figure (?:it|this|that|my life|things) out)", re.I)          # what people say they "need to" do without wanting it on a list
SAID = {}                                               # a tool that writes down what he says -> the one that answers when the same words end in a question mark ("Cedar paid the deposit?")
EARLY = []                                              # the same, asked first: whole sentences that a shorter pattern would misread (core/tools_quick.py)
LATE = []                                               # f(sentence) -> (name, args) or None: how people say things in everyday words, asked only when no tool's own words fit (core/tools_everyday.py)


def half(text, name):
    """does this tool's pattern only touch a corner of the sentence? "which of my tasks could i hand to somebody, and why" is more than "show my tasks" """
    text = POLITE.sub("", text).rstrip(" .!?"); m = max((m for h in [*TOOLS[name]["hear"], *ALSO.get(name, [])] if (m := h.search(text))), key=lambda m: len(m[0]), default=None); return bool(m) and len(re.findall(r"\w+", text[:m.start()] + " " + text[m.end():])) >= max(4, len(re.findall(r"\w+", m[0])))


def whole(text, i):
    """is place i of the sentence a word a tool's own pattern names (not free text it swallows)? Then "find my next call and open the brief" is one command, not two"""
    return any((m := h.fullmatch(text)) and not any(m.start(g) <= i < m.end(g) for g in loose(h) if m[g]) for t in TOOLS.values() for h in [*t["hear"], *ALSO.get(t["name"], [])])


GUARDS, STANDING = [], []                                # core/tools_review.py: who may not touch this input: f(name, args, mission) raises Refused; does a standing yes cover it: f(...) -> bool
def print_of(p): return f"{p}|{hashlib.sha256(p.read_bytes()).hexdigest()[:12]}" if p.is_file() and p.stat().st_size < 80_000_000 else str(p)
def place(args):
    """where the files of an input really lie, and what is in them: a yes covers this file as it is now, not another one under its name"""
    return {v: print_of(pathlib.Path(p).expanduser().resolve()) for x in args.values() for v in (x if isinstance(x, list) else [x]) if isinstance(v, str) and (p := v if re.match(r"(?:/|~|[A-Za-z]:[\\/])", v) else (store.get(v) or {}).get("path") if re.fullmatch(r"(?:file|doc|asset)_\w{6,}", v) else "")}
def stamp(name, args): return hashlib.sha256(json.dumps([name, args], sort_keys=True).encode()).hexdigest()[:24]


def call(name, args=None, agent="jarvis", mission=None, step=None):
    """run a tool for an agent -> {"ok": True, "say", ...} | {"ok": False, "say", "kind"} | {"ok": False, "kind": "waiting", "approval": id}. Never raises."""
    args = args or {}; t0 = time.time(); t = TOOLS.get(name) if isinstance(name, str) else None; more = {}; used = None
    try:
        if store.meta("stop"): raise Refused("Everything is stopped. Release the stop first.", "stopped")
        if not t: raise Refused(f"There is no tool called {name}.", "bad_input")
        if isinstance(args, dict) and not set(args) - set(t["params"]): lack(t, args)
        check(t, args); [g(name, args, mission) for g in GUARDS]; s, why = state(t)
        if s != "ready": raise Refused(why, "not_ready")
        if t["level"] == "ask":
            with store.db():                                            # finding the yes and spending it is one step: two taps at the same moment, or a tap and a spoken yes, cannot both find it
                used = claim(t, name, args, agent, mission, step)
            if isinstance(used, dict): return used
        top = getattr(store._local, "touched", None) is None
        with store.touching() as changed: out = t["fn"]({"agent": agent, "mission": mission, "step": step}, **args) or {}
        out = {"ok": True, "say": "Done.", **out}; used and store.put("approval", {"over": time.time()}, id=used, by=agent)
        store.log(agent, out["say"], ref=mission, tool=name, step=step, ms=round((time.time() - t0) * 1000), **({"undo": changed[:200]} if changed and top and t["level"] != "read" and not out.get("undid") else {})); return out
    except Refused as e: kind, say, more = e.kind, store.clean(str(e)), e.more
    except Exception as e:
        kind, say = "failed", f"{name} failed: {type(e).__name__}: {store.clean(str(e))[:200]}"
        if isinstance(e, (AttributeError, TypeError, KeyError, IndexError)) and (w := sys.modules.get(f"{__package__}.web")) and (u := getattr(w.seen, "last", None)) and u[1] >= t0: store.log(agent, say, ref=mission, level="warn", tool=name, step=step, kind="failed"); kind, say = "no_connection", f"{w.called(u[0])} sent something I cannot read. Try again in a minute."          # a list where a page should be: his sentence gets words, the log keeps the reason
        if used and isinstance(getattr(e, "reason", e), (TimeoutError, ConnectionError)): kind, say = "unsure", f"No answer came back, so I cannot tell whether this went through: {t['say']}. Please look before you ask for it again."
    if used: store.put("approval", {"over": time.time(), "failed": say[:200]}, id=used, by=agent)
    store.log(agent, say, ref=mission, level="warn", tool=name, step=step, kind=kind); return {"ok": False, "kind": kind, "say": say, **more}


def claim(t, name, args, agent, mission, step):
    """the id of his yes, spent now | None (a standing yes covers it) | the answer that it still waits for him"""
    if any(g(name, args, mission) for g in STANDING): return None
    k = f"{mission or ''}:{stamp(name, args)}"; a = store.find("approval", limit=1, asked=k, spent=None)
    if a and a[0]["status"] == "yes" and ((a[0].get("until") or 9e18) < time.time() or a[0].get("place", place(args)) != place(args)): store.put("approval", {"status": "void", "spent": time.time(), "why": "too late, or the file is another one now"}, id=a[0]["id"], by=agent); a = []
    if not a: a = [store.put("approval", {"asked": k, "tool": name, "args": args, "say": t["say"], "status": "waiting", "agent": agent, "mission": mission, "step": step, "place": place(args)}, by=agent)]
    if a[0]["status"] == "no": raise Refused("You said no to this one.", "denied")
    if a[0]["status"] == "waiting": return {"ok": False, "kind": "waiting", "approval": a[0]["id"], "say": f"Waiting for your OK: {t['say']}"}
    store.put("approval", {"spent": time.time(), "over": 0}, id=a[0]["id"], by=agent); return a[0]["id"]            # spent before it runs: a crash can never run it twice on one yes; "over" stays 0 when nobody saw the end


def asked(name, args):
    """he says it again himself after a no: then it is asked again, not refused"""
    for a in store.find("approval", limit=5, asked=f":{stamp(name, args or {})}", status="no", spent=None): store.put("approval", {"spent": time.time()}, id=a["id"], by="owner")


def answer(approval, yes):
    """the owner's own tap; agents have no tool for this"""
    with store.db():
        a = store.get(approval) if isinstance(approval, str) else None
        if not a or a["kind"] != "approval" or a["status"] != "waiting": raise Refused("Nothing is waiting there.", "bad_input")
        return store.put("approval", {"status": "yes" if yes else "no", "answered": time.time()}, id=approval, by="owner")
