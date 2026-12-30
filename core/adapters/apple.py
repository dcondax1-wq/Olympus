"""Apple Calendar, Reminders, Notes and Contacts on the owner's Mac through four fixed scripts (osascript). Reading only: nothing here can add, change or delete.
Notes are read by title, never their text. The first read makes macOS ask once per app; the answer lives in System Settings, Privacy & Security."""
import datetime as dt, json, subprocess, sys, time
from . import Refused, Revoked, clip

CALENDAR = r"""ObjC.import('EventKit');
function run(a) {
  let s = $.EKEventStore.alloc.init, st = Number($.EKEventStore.authorizationStatusForEntityType(0));
  if (st === 0) {
    try { if (s.respondsToSelector('requestFullAccessToEventsWithCompletion:')) s.requestFullAccessToEventsWithCompletion(function () {}); else s.requestAccessToEntityTypeCompletion(0, function () {}); } catch (e) {}
    for (let i = 0; i < 80 && st === 0; i++) { $.NSRunLoop.currentRunLoop.runUntilDate($.NSDate.dateWithTimeIntervalSinceNow(0.5)); st = Number($.EKEventStore.authorizationStatusForEntityType(0)); }
    s = $.EKEventStore.alloc.init;
  }
  if (st !== 3) return JSON.stringify({ denied: st });
  const v = (x) => (x === undefined || x.isNil() ? '' : ObjC.unwrap(x)), t = (d) => (d === undefined || d.isNil() ? 0 : d.timeIntervalSince1970);
  const day = (n) => $.NSDate.dateWithTimeIntervalSince1970(Number(n)), found = s.eventsMatchingPredicate(s.predicateForEventsWithStartDateEndDateCalendars(day(a[0]), day(a[1]), $()));
  const out = []; for (let i = 0; i < Number(found.count) && i < Number(a[2]); i++) {
    const e = found.objectAtIndex(i), c = e.calendar;
    out.push({ uid: v(e.calendarItemExternalIdentifier), id: v(e.calendarItemIdentifier), title: v(e.title), place: v(e.location), start: t(e.startDate), end: t(e.endDate), day: !!e.allDay, tz: e.timeZone.isNil() ? '' : v(e.timeZone.name),
      origin: e.hasRecurrenceRules || e.isDetached ? t(e.occurrenceDate) : 0, status: Number(e.status), free: Number(e.availability) === 1, updated: t(e.lastModifiedDate), cal: v(c.calendarIdentifier), calendar: v(c.title), kind: Number(c.type), account: v(c.source.title) });
  }
  return JSON.stringify({ events: out });
}"""
REMINDERS = r"""function run() { const out = []; for (const l of Application('Reminders').lists()) { const q = l.reminders.whose({ completed: false }), n = q.name(), i = q.id(), d = q.dueDate(), m = q.modificationDate(), t = l.name();
  n.forEach((x, k) => out.push({ id: i[k], title: x, due: d[k] ? d[k].getTime() / 1000 : 0, updated: m[k] ? m[k].getTime() / 1000 : 0, list: t })); } return JSON.stringify({ rows: out }); }"""
NOTES = r"""function run() { const q = Application('Notes').notes, n = q.name(), i = q.id(), m = q.modificationDate(); return JSON.stringify({ rows: n.map((x, k) => ({ id: i[k], title: x, updated: m[k] ? m[k].getTime() / 1000 : 0 })) }); }"""
CONTACTS = r"""function run() { const q = Application('Contacts').people, n = q.name(), i = q.id(), o = q.organization(), e = q.emails.value(), p = q.phones.value(); return JSON.stringify({ rows: n.map((x, k) => ({ id: i[k], name: x, company: o[k] || '', emails: e[k] || [], phones: p[k] || [] })) }); }"""
PLACE = {"calendar": "Calendars", "reminders": "Automation, Reminders", "notes": "Automation, Notes", "contacts": "Automation, Contacts"}
MOST = 4000


def ready(conn): return True if sys.platform == "darwin" else "This one works on your Mac: start Olympus there."


def _run(part, script, *args):
    ask = f"Open System Settings, Privacy & Security, {PLACE[part]}, and switch it on for the app that started Olympus (Terminal)."
    try: r = subprocess.run(["/usr/bin/osascript", "-l", "JavaScript", "-e", script, *map(str, args)], capture_output=True, text=True, timeout=150)
    except subprocess.TimeoutExpired: raise Refused(f"{PLACE[part].split(', ')[-1]} did not answer. If your Mac is asking for permission, press Allow, then try again.") from None
    if "-1743" in r.stderr or "ot authori" in r.stderr: raise Revoked(ask)
    if r.returncode: raise Refused(f"{PLACE[part].split(', ')[-1]} gave an error: {clip(r.stderr, 160)}")
    d = json.loads(r.stdout or "{}")
    if "denied" in d: raise Revoked(ask)
    return d


def check(conn):
    now = time.time(); d = _run(conn["part"], *((CALENDAR, now, now + 86400, 5) if conn["part"] == "calendar" else ({"reminders": REMINDERS, "notes": NOTES, "contacts": CONTACTS}[conn["part"]],)))
    return {"account": "This Mac", "missing": "", "saw": len(d.get("events", d.get("rows", [])))}


def _iso(t): return dt.datetime.fromtimestamp(t).astimezone().isoformat(timespec="seconds") if t else ""
def _day(t): return dt.datetime.fromtimestamp(t).date()


def event(e):
    uid = e["uid"].split("/RID=")[0] or e["id"]                    # a moved occurrence carries its old time after /RID=
    s, t = (_day(e["start"]).isoformat(), (_day(max(e["start"], e["end"] - 1)) + dt.timedelta(1)).isoformat()) if e["day"] else (_iso(e["start"]), _iso(e["end"]))
    return "event", {"uid": uid, "ref": f"{e['id']}|{e['origin']}", "cal": e["cal"], "calendar": clip(f"{e['calendar']} ({e['account']})", 80), "title": clip(e["title"]) or "(no title)", "start": s, "end": t, "tz": e["tz"], "origin": (_day(e["origin"]).isoformat() if e["day"] else _iso(e["origin"])) if e["origin"] else "",
        "status": "cancelled" if e["status"] == 3 else "confirmed", "busy": not e["free"], "place": clip(e["place"]), "link": "", "updated": e["updated"]}


def read(conn, since):
    """a Mac gives the whole picture each time, so what is no longer there is gone"""
    part, now = conn["part"], time.time()
    if part == "calendar":
        lo, hi = now - 30 * 86400, now + 180 * 86400; rows = _run(part, CALENDAR, lo, hi, MOST)["events"]; full = len(rows) >= MOST
        yield {"items": [event(e) for e in rows if e["kind"] != 4 and e["cal"] not in conn.get("skip", [])], "whole": None if full else {"lo": lo, "hi": hi}, "next": now}; return            # 4 = birthdays
    rows = _run(part, {"reminders": REMINDERS, "notes": NOTES, "contacts": CONTACTS}[part])["rows"]
    if part == "contacts": yield {"items": [("contact", {"ref": r["id"], "name": clip(r["name"], 120), "emails": [clip(x, 200).lower() for x in r["emails"]], "phones": [clip(x, 40) for x in r["phones"]], "company": clip(r["company"], 120)}) for r in rows], "next": now}
    if part == "notes": yield {"items": [("note", {"ref": r["id"], "title": clip(r["title"]), "changed": _iso(r["updated"])}) for r in rows], "whole": {}, "next": now}
    if part == "reminders": yield {"items": [("task", {"ref": r["id"], "title": clip(r["title"]), "due": _iso(r["due"]), "room": "Personal", "list": clip(r["list"], 60)}) for r in rows], "whole": {}, "next": now}
