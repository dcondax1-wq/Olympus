"""The first sentence of the morning: one short, true sentence out of his own day, when he opens JARVIS between 4 and noon. GET hello -> {say, sub, items}.
What comes first: an appointment within three hours, what waits for his yes or his answer, a job that did not work overnight, what is late or due today, his first appointment, what was finished
while he was away. Two of them fit into the sentence, the others stand under it. Nothing there: say is "" and the page stays as it is, a greeting without news is never made up."""
import datetime as dt, time
from . import aloud, connections as C, missions, store, tools, when as clock

hour = lambda: dt.datetime.now().hour
at_ = lambda t: store.nice(dt.datetime.fromtimestamp(t), "%I:%M %p").replace(":00 ", " ")
def short(t, n=64): return aloud.cut(aloud.plain(str(t)).split("\n")[0].rstrip(" ."), n).rstrip(".")
def many(n, one, more): return f"one {one}" if n == 1 else f"{n} {more}"


def facts(now):
    """[(what is said, the same in few words, the records)] in the order that matters to him"""
    from . import tools_accounts as A, tools_org as O
    out, I = [], O.inbox(); add = lambda long, small, R: out.append((long, small, [r["id"] for r in R])); day = dt.datetime.fromtimestamp(now).astimezone()
    E = [e for e in A.between(day, day.replace(hour=23, minute=59, second=59)) if not e.get("day") and e["at"] > now - 60]; soon = E[:1] if E and E[0]["at"] < now + 3 * 3600 else []
    if soon: e = E[0]; m = max(1, round((e["at"] - now) / 60)); add(f"{short(e['title'])} is at {at_(e['at'])}, in {clock.length(m)}", f"{short(e['title'], 40)} is at {at_(e['at'])}", soon)
    asks = [i for i in I if i["kind"] == "approval"]; held = {str(store.get(i["id"]).get("mission")) for i in asks}; asks += [m for m in store.find("mission", scope="real", status="waiting", limit=50) if m["id"] not in held]
    if asks: n = len(asks); add(f"{many(n, 'thing waits', 'things wait')} for your answer: {short(asks[0]['title'])}" if n == 1 else f"{n} things wait for your answer", f"{many(n, 'thing waits', 'things wait')} for your answer", asks)
    seen = max((c["made"] for c in store.find("chat", limit=300) if c["made"] < now - 3 * 3600), default=0); lo = max(now - 16 * 3600, seen); M = [m for m in store.find("mission", scope="real", limit=300) if (m.get("ended") or 0) > lo]
    bad = list({m["title"]: m for m in M if m["status"] == "failed"}.values()); did = lambda m: any(s["status"] == "done" and (tools.TOOLS.get(s["tool"]) or {}).get("level") in ("write", "ask") for s in m["steps"]); good = list({m["title"]: m for m in M if m["status"] in ("done", "partly") and did(m)}.values())
    if bad: n = len(bad); add(f"{many(n, 'job', 'jobs')} did not work since you were here" + (f": {short(bad[0]['title'])}" if n == 1 else ""), f"{many(n, 'job', 'jobs')} did not work", bad)
    T = [i for i in I if i["kind"] in ("task", "bill", "invoice", "followup") and i["today"] and i["due"]]
    for L, one, more in (([i for i in T if i["late"]], "thing is late", "things are late"), ([i for i in T if not i["late"]], "thing is due today", "things are due today")):
        if L: add(f"{many(len(L), one, more)}: {'' if len(L) == 1 else 'first '}{short(L[0]['title'])}", many(len(L), one, more), L)
    if E and not soon: e = E[0]; add(f"your first appointment is at {at_(e['at'])}: {short(e['title'])}", f"your first appointment is at {at_(e['at'])}", E[:1])
    if good: n = len(good); add(f"while you were away I finished {many(n, 'job', 'jobs')}" + (f": {short(good[0]['title'])}" if n == 1 else ""), f"I finished {many(n, 'job', 'jobs')} while you were away", good)
    return out


def first(q=None):
    if not 4 <= hour() < 12: return {"say": "", "sub": "", "items": []}
    F = facts(time.time())
    if not F: return {"say": "", "sub": "", "items": []}
    say, rest = F[0][0], F[1:]
    if rest: more = rest[0][1] if ": " in say or len(say) + len(rest[0][0]) > 130 else rest[0][0]; say, rest = f"{say}, and {more}", rest[1:]
    up = lambda s: s[:1].upper() + s[1:]; return {"say": up(say) + ".", "sub": " ".join(up(f[1]) + "." for f in rest[:3]), "items": [i for f in F for i in f[2]][:12], "day": dt.date.today().isoformat()}
