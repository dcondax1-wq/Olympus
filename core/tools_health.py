"""How sure JARVIS is about each source (X24): confirmed, stale, disconnected, unavailable or only a sample, each with the time of the last real reading and what can still be checked without it.
"Confirmed" needs proof of his own: a reading that JARVIS did himself (connections._work writes it down), not older than two days, and a sign-in that still stands. A page, a file or a made-up sample that says "live" is never enough."""
import pathlib, re, time
from . import connections as C, store, tools, tools_accounts as A, tools_flag as F
from .tools import tool

T = {"type": "string"}; n_, join = A._n, F.join
NAME = {"confirmed": "Confirmed", "stale": "Stale", "disconnected": "Disconnected", "unavailable": "Not answering", "sample": "Only a sample, not live"}
KIND = {"calendar": ("event", "appointment"), "mail": ("thread", "conversation"), "contacts": ("contact", "contact"), "reminders": ("task", "reminder"), "notes": ("note", "note"), "drive": ("file", "file")}
FAKE = re.compile(r"@(?:[\w-]+\.)*(?:example|test|invalid|localhost)(?:\.\w+)?$", re.I)
def proof(d):
    """the reading of our own behind the "ok" time: written down by the connector itself within two minutes of it"""
    return any(x.get("ok") and abs(x["at"] - (d.get("ok") or 0)) < 120 for x in d.get("runs") or [])
def left(p, id):
    """what of this source can still be looked at here: {"n", "word", "say"}"""
    k = KIND.get(p.get("part") or "")
    if not k: return ""
    n = sum(1 for r in store.find(k[0], scope="real", limit=100000) if id in str(r.get("source")) or any(s.startswith(id) for s in (r.get("seen") or {}) if isinstance(r.get("seen"), dict)) or r.get("box") and id == f"gmail:{r['box']}"); return f"{n_(n, k[1])} from the last reading {'is' if n == 1 else 'are'} still here to look at." if n else ""
def sources():
    """[{"name", "level", "why", "at", "sure", "still", "id"}]; a service he never used is one line of its own in unused()"""
    out = []
    for r in C.rows():
        d, p, s = C.pulse(r["id"]), C.provider(r["id"]), r["state"]; at = d.get("ok") or 0; file = d.get("file"); used = d.get("tried") or at or file or d.get("account") or s in ("disconnected", "sample", "expired")
        if not used or r["can"]["social"]: continue
        if s == "sample" or (d.get("trouble") or {}).get("kind") == "sample" or FAKE.search(str(d.get("account") or "")): lv, why = "sample", "It answered with made-up data, not with your own."
        elif s == "disconnected": lv, why = "disconnected", "You turned it off."
        elif s in ("expired", "needs sign-in"): lv, why = "disconnected", r["why"] or "The sign-in has ended."
        elif C.limit(p): lv, why = "unavailable", C.limit(p)["say"]
        elif s == "error" or d.get("trouble"): lv, why = "unavailable", (d.get("trouble") or {}).get("say") or r["why"]
        elif at and not proof(d): lv, why = "stale", "Something says it is live, but I have no reading of my own behind it."
        elif at and time.time() - at < C.FRESH: lv, why = "confirmed", d.get("missing") or ""
        elif at: lv, why = "stale", "The last real reading is over two days old."
        else: lv, why = "stale", r["why"] or "Not read yet."
        out.append({"id": r["id"], "name": r["name"], "level": lv, "why": why, "at": at or (file or {}).get("at") or 0, "sure": "" if lv != "confirmed" else "high" if time.time() - at < 3600 else "good", "still": left(p, r["id"]), "step": r["step"] if lv in ("disconnected", "unavailable") else ""})
    return out + feeds()
def feeds():
    out, view = [], tools.TOOLS["feed_view"]["fn"]
    for sc in ("real", "sample"):
        try: L = view({"agent": "friday"}, scope=sc)["feeds"]
        except Exception: L = []                                             # no trading journal on this computer: then there is no feed to speak of
        for f in L:
            live = f["state"] == "fresh"; lv = "sample" if sc == "sample" or re.search(r"sample|fixture|replay|demo", f["source"], re.I) else "confirmed" if live else "unavailable" if f["state"] == "cut" else "stale"
            out.append({"id": f"feed:{sc}:{f['feed']}:{f['source']}", "name": f"Price of {f['feed']} ({f['source']})", "level": lv, "why": "Made-up prices for trying things out." if lv == "sample" else "" if live else "The connection was cut." if f["state"] == "cut" else "The market is closed; this is the last price." if f["state"] == "market closed" else "No new price came in.", "at": f["at"], "sure": "high" if lv == "confirmed" else "", "still": "", "step": ""})
    return out
def here():
    """what stands on this computer and is looked at now, whatever the internet does -> [{"name", "why"}]"""
    n = {k: len(store.find(k, scope="real", limit=100000)) for k in ("task", "note", "project")}; L = [{"name": "Your tasks, notes and projects", "level": "confirmed", "why": f"{n_(n['task'], 'task')}, {n_(n['note'], 'note')}, {n_(n['project'], 'project')} opened just now.", "at": time.time()}]
    for f in store.meta("folders") or []: ok = pathlib.Path(f).is_dir(); L.append({"name": f"The folder {pathlib.Path(f).name}", "level": "confirmed" if ok else "unavailable", "why": "Opened just now." if ok else "It is not there any more.", "at": time.time() if ok else 0})
    return L
def told(x): return f"{x['name']}{': read ' + C.ago(x['at']) if x['at'] else ''}" + (f". {x['why'].rstrip('.')}" if x["why"] else "")


@tool("health_report", "How sure is each source: confirmed, stale, disconnected or not answering, with the time of the last real reading", "Mac and Olympus", "read", {"what": T}, hear=[
    r"^(?:(?:give|show|read|make)(?: me)? )?(?:a |the |my |your )?(?:system |source |service |status )?health report(?: (?:with|and|of|for) .+)?$", r"^how (?:sure|certain|confident) are you (?:about|of|in) (?:your|my|the|these) (?:sources|data|numbers|services|facts)$", r"^how (?:healthy|fresh|reliable) are (?:my|your|the) (?:sources|services|connections|data)$",
    r"^which (?:of (?:my|your|the) )(?:sources|services|accounts|connections) are (?:really |still |not )?(?:live|fresh|confirmed|stale|old|down|disconnected|working)$", r"^what can you still (?:verify|check|confirm|trust)(?: .+)?$",
    r"^(?:is|are) (?:my |the )?(?P<what>(?:(?:google|apple|personal|agency) )?(?:calendar|mail|e-?mails?|gmail|drive|contacts|reminders|notes|prices?|price feed|feeds?))(?: data| connection)? (?:really |still |actually )?(?:live|fresh|up to date|current|confirmed)$"])
def health_report(ctx, what=""):
    L, H = sources(), here(); G = {k: [x for x in L if x["level"] == k] for k in NAME}
    if what:
        q = re.sub(r"^e-?mails?$|^mail$", "gmail", what.lower().strip()); q = re.sub(r"^(?:price ?)?feeds?$|^prices?$", "price", q); W = q.split(); X = [x for x in L if all(w in f"{x['name']} {x['id']}".lower() for w in W)]
        if not X: return {"say": f"No. Your {what} is not connected, so nothing I say about it can be live." + (" Say: show my connections, for the one step." if q != "price" else ""), "live": False, "sources": []}
        good = [x for x in X if x["level"] == "confirmed"]; return {"say": ("Yes. " if len(good) == len(X) else "Partly. " if good else "No. ") + " ".join(f"{NAME[x['level']]}: {told(x)}." for x in X) + (f" {X[0]['still']}" if not good and X[0]["still"] else ""), "live": len(good) == len(X), "sources": X}
    never = [r["name"] for r in C.rows() if r["id"] not in {x["id"] for x in L} and not r["can"]["social"]]; bad = [x for k in ("unavailable", "disconnected", "stale", "sample") for x in G[k]]
    say = (f"{n_(len(G['confirmed']), 'source')} confirmed" + (f": {join([x['name'] + ', ' + C.ago(x['at']) for x in G['confirmed'][:4]])}. " if G["confirmed"] else ". ")) + "".join(f"{NAME[k]}: {'; '.join(told(x) for x in G[k][:3])}. " for k in ("stale", "disconnected", "unavailable", "sample") if G[k])
    say += "On this computer I can still check " + join([x["name"][0].lower() + x["name"][1:] for x in H if x["level"] == "confirmed"]) + "." + (f" {next((x['still'] for x in bad if x['still']), '')}" if any(x["still"] for x in bad) else "") + (f" Never connected: {len(never)}." if never else "")
    return {"say": re.sub(r"\.\.+", ".", say).strip(), "groups": [{"level": k, "name": NAME[k], "sources": G[k]} for k in NAME if G[k]], "here": H, "never": never, "counts": {k: len(v) for k, v in G.items()}}
