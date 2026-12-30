"""The same records on his computer and on his phone. Each side keeps its own core.db; this carries what changed from one to the other, through os/remote.js.

    d = export(since, to)      what changed here after `since` (this side's clock) and did not just come from `to` -> {"who", "now", "upto", "more", "records", "links"}
    take(d)                    -> {"new", "changed", "same", "away", "links", "clash": [...]}
The newest edit wins, field by field what he wrote himself wins over what a program wrote, and nothing is ever deleted here: a thing put away on one side stays where it is on the
other. When he changed the same words on both, the newest counts, the other version stays in the history and a "review" record asks him (core/tools_remote.py, note_review)."""
import json, re, secrets, time
from . import store

KINDS, AGENTS, MOST = ("task", "memory", "decision", "note", "contact", "routine", "project", "call", "draft", "invoice", "payment", "business"), ("owner", "jarvis", "friday", "edith", "import"), 150_000
ID = re.compile(rf"(?:{'|'.join(KINDS)})_[0-9a-f]{{8,40}}")


def me():
    """the name of this home for the other side: a random word, made once"""
    if not store.meta("device"): store.meta("device", secrets.token_hex(6))
    return store.meta("device")


def export(since=0, to=""):
    out, size, upto, since = [], 0, time.time(), float(since or 0); q = ",".join("?" * len(KINDS))
    with store.db() as c:
        rows = c.execute(f"""SELECT r.*, MAX(r.at, IFNULL(a.at, 0)) AS turn FROM records r LEFT JOIN arrived a ON a.id = r.id WHERE r.kind IN ({q}) AND r.scope='real' AND r.gone IS NULL AND MAX(r.at, IFNULL(a.at, 0)) > ?
                             AND NOT (IFNULL(a.who, '') = ? AND ? <> '' AND IFNULL(a.rev, 0) = r.rev) ORDER BY turn, r.id""", (*KINDS, since, to, to)).fetchall(); more = False
        for r in rows:
            d = json.loads(r["data"])
            if d.get("restricted") or len(r["data"]) > MOST or r["kind"] == "payment" and d.get("account") != "told": continue                                      # a private thing stays on the device it is on
            if out and size + len(r["data"]) > MOST and r["turn"] > upto_: more, upto = True, upto_; break
            size += len(r["data"]) + 200; upto_ = r["turn"]; out.append({"id": r["id"], "kind": r["kind"], "key": r["key"], "client": r["client"], "source": r["source"], "by": r["by"], "made": r["made"], "at": r["at"], "mine": json.loads(r["mine"]), "data": store.clean(d)})
        have = {r["id"] for r in out}; links = [[l["a"], l["b"], l["rel"]] for l in c.execute("SELECT * FROM links") if ID.fullmatch(l["a"]) and ID.fullmatch(l["b"]) and (l["a"] in have or l["b"] in have)]
    return {"v": 1, "who": me(), "now": time.time(), "upto": upto, "more": more, "records": out, "links": links}


def _good(x, off, now):
    """one record as it must look, or None. Nothing from the other side is trusted to have the right form"""
    ok = isinstance(x, dict) and x.get("kind") in KINDS and ID.fullmatch(str(x.get("id"))) and str(x["id"]).startswith(x["kind"] + "_") and isinstance(x.get("data"), dict) and all(isinstance(x.get(k), (int, float)) for k in ("made", "at"))
    if not ok or len(json.dumps(x["data"])) > MOST * 2: return None
    d = {k: v for k, v in x["data"].items() if k not in ("id", "kind", "key", "scope", "client", "source", "by", "made", "at", "rev", "gone")}; text = lambda k: str(x.get(k) or "")[:200]
    return {"id": x["id"], "kind": x["kind"], "key": None if x.get("key") is None else str(x["key"])[:400], "client": text("client"), "source": text("source"), "by": x["by"] if x.get("by") in AGENTS else "import", "made": min(x["made"] + off, now), "at": min(x["at"] + off, now), "mine": [k for k in x.get("mine") or [] if isinstance(k, str)], "data": store.clean(d)}


def take(d):
    if not isinstance(d, dict) or d.get("v") != 1 or not isinstance(d.get("records"), list): return {"ok": False, "say": "I cannot read what the other device sent."}
    who, now = re.sub(r"[^0-9a-f]", "", str(d.get("who")))[:12] or "other", time.time(); off = now - float(d.get("now") or now); off = off if abs(off) > 300 else 0          # a clock that is an hour wrong does not make its edits "newest"
    base = (store.meta("sync.with") or {}).get(who, 0); n, ids, clash = {"new": 0, "changed": 0, "same": 0, "away": 0, "bad": 0, "links": 0}, {}, []
    for x in d["records"][:5000]:
        g = _good(x, off, now)
        if not g: n["bad"] += 1; continue
        ids[g["id"]], state, both = store.merge(g, who, base); n[state] += 1
        for field, here, there in both:
            r = store.get(ids[g["id"]]); title = str(r.get("title") or r.get("name") or r.get("text") or r["kind"])[:80]
            clash.append(store.put("review", {"title": f"Two versions: {title}", "of": r["id"], "field": field, "kept": r[field], "other": there if r[field] == here else here, "status": "open"}, key=f"{r['id']}:{field}", client=r["client"], by="import", source=who))
    for l in d.get("links") or []:
        if isinstance(l, list) and len(l) == 3 and all(isinstance(x, str) for x in l):
            a, b = ids.get(l[0], l[0]), ids.get(l[1], l[1])
            if ID.fullmatch(a) and ID.fullmatch(b) and store.get(a) and store.get(b): store.link(a, b, l[2][:40]); n["links"] += 1
    store.meta("sync.with", {**(store.meta("sync.with") or {}), who: now}); return {"ok": True, **n, "clash": [{"id": c["id"], "title": c["title"]} for c in clash]}
