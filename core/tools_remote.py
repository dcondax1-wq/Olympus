"""The phone as remote control: let a phone in, who is in, put it out; and two versions of one thing after a sync. The way itself: core/remote.py and renaissance/os/remote.js."""
import os, re, time
from . import context, missions, remote, store, tools
from .context import one
from .tools import Refused, tool

T = {"type": "string"}; G = "Mac and Olympus"; PAGE = "/renaissance/os/page.html?p=remote"
def here(): return "This only works on the computer itself." if getattr(remote.FAR, "on", False) else "This is done on your Mac or PC: open Olympus there and say \"pair my phone\"." if os.environ.get("OLYMPUS_PHONE") else True
def start(stop):
    import threading
    threading.Thread(target=remote.forever, args=(stop,), daemon=True, name="remote").start()


@tool("remote_pair", "Let your phone steer this computer: shows a code you type on the phone once", G, "write", {}, ready=here, hear=[r"^(?:pair|connect|link|add) (?:my |a |the )?(?:new )?(?:i?phone)(?: (?:with|to) (?:this|the|my) (?:computer|mac|pc))?$", r"^use my i?phone as (?:a |the )?remote(?: control)?$"])
def remote_pair(ctx):
    if ctx["mission"]: raise Refused("Only you can start that, on this computer.", "denied")
    c = remote.code(); return {"say": "The code is on the screen. Type it on your phone, once. It works for ten minutes.", "code": c, "until": time.time() + remote.LIFE, "open": PAGE}          # the code is never in "say": what is said goes into the notes


@tool("remote_status", "Which phones may steer this computer", G, "read", {}, hear=[r"^(?:is|are) (?:my |the )?(?:i?phones?) (?:paired|connected|linked)$", r"^which phones? (?:is|are|can|may) .+$"])
def remote_status(ctx):
    P = [{"id": k, "title": v["name"], "kind": "phone", "seen": v.get("seen"), "since": v["made"]} for k, v in remote.phones().items()]; open_ = remote.PEND.get("until", 0) > time.time()
    return {"say": (f"{len(P)} phone{'s' * (len(P) != 1)} may steer this computer: " + ", ".join(p["title"] + (f", last used {store.nice(__import__('datetime').datetime.fromtimestamp(p['seen']), '%b %d, %I:%M %p')}" if p["seen"] else ", not used yet") for p in P) + "." if P else "No phone may steer this computer.") + (" A code is open right now." if open_ else ""), "phones": P, "open_code": open_}


@tool("remote_off", "Put a phone out: it can no longer steer this computer", G, "write", {"phone": T}, ready=here, hear=[r"^(?:unpair|disconnect|remove|put out) (?:my |the |all )?(?P<phone>i?phones?|.+? phone)$"])
def remote_off(ctx, phone=""):
    phone = re.sub(r"^(?:my|the|all) ", "", phone.lower()); P = remote.phones(); hit = [k for k, v in P.items() if k == phone or phone in ("", "phone", "iphone", "phones", "iphones") or phone in v["name"].lower()]
    if not hit: raise Refused("That phone is not paired.", "bad_input")
    for k in hit: remote.put_out(k)
    remote.PEND.clear(); return {"say": f"{' and '.join(P[k]['name'] for k in hit)} can no longer steer this computer."}


@tool("note_review", "Two versions of one thing after a sync: choose the one that stays", "Missions and memory", "write", {"review": T, "keep": {"type": "string", "enum": ["newest", "other", "both"]}}, hear=[r"^(?:show|review)(?: me)? (?:the )?(?:two|both) versions(?: of (?P<review>.+?))?$", r"^keep (?P<keep>both)(?: versions?)?$", r"^take the (?P<keep>other)(?: one| version)?$", r"^keep the (?P<keep>newest)(?: one| version)?$"])
def note_review(ctx, review="", keep=""):
    L = [r for r in store.find("review", status="open", limit=50)]; r = one("review", review, "review") if review else next(iter(L), None)
    if not r: raise Refused("There are no two versions to choose from.", "bad_input")
    o = store.get(r["of"])
    if not o: store.put("review", {"status": "done"}, id=r["id"]); raise Refused("The thing itself is gone.", "bad_input")
    if not keep: return {"say": f"{missions.name(o)} was changed in two places. Now: \"{str(r['kept'])[:200]}\". The other: \"{str(r['other'])[:200]}\". Keep the newest, take the other, or keep both?", "items": [o, r], "versions": [r["kept"], r["other"]], "ask": {"tool": "note_review", "args": {"review": r["id"]}, "slot": "keep", "choices": [{"id": k, "kind": "choice", "title": t} for k, t in (("newest", "Keep the newest"), ("other", "Take the other"), ("both", "Keep both"))]}}
    if keep != "newest": o = store.put(o["kind"], {r["field"]: r["other"] if keep == "other" else f"{r['kept']}\n\n(The other version)\n{r['other']}"}, id=o["id"], by="owner")
    store.put("review", {"status": "done", "chosen": keep}, id=r["id"], by="owner"); return {"say": {"newest": "The newest stays.", "other": "The other version stands now.", "both": "Both are in it now."}[keep], "record": o}
