"""PERSONAL (renaissance/personal.html + personal.js + personal.css; owner 2026-12-19: "one card for personal: my work schedules or my
calendar, which can go into planner as well, my main stuff, my Gmail, passwords, think of more stuff to add"). Home's 7th wallet card.

    python -X utf8 -m tests.test_personal            static + browser (~1 min; flock -w 2400 /tmp/olympus_browser.lock ...)
    python -X utf8 -m tests.test_personal --static   static only (< 1 s)
    PERSONAL_SHOTS=<dir> ...                          also saves screenshots (402x874 DPR 3 dark + light, 1600x900)

a. static (PRIVACY: a public site): no outside address anywhere in the page, its CSS or JS except the deep-link tiles (DEFAULT_TILES);
   no fetch / XHR / beacon / socket; no innerHTML / insertAdjacentHTML / document.write; storage only 'ren.personal.*' + the planner's
   own keys; PBKDF2 >= 200k iterations -> AES-GCM with random salt + iv; passwords never stored (only the passcode lock fields);
   Home: wallet.js has the 'personal' card (i-personal icon in home.html), rooms.js has the Personal room; the Google slot is optional.
b. browser 402x874: 0 errors, no off-origin request; a one-day shift tomorrow 9-5 -> next-shift text right + in the planner's storage
   (cal 'work', id 'pws...'), the planner's own event and tasks untouched, ren.planner.backup taken first, plancore's normState keeps it;
   edit -> the planner event follows; remove -> gone, his event stays; a note with markup stays text; backup download -> erase ->
   restore round trip; passcode: data encrypted (no plain key, no readable text), reload = lock screen, wrong passcode refused, right one
   opens; a locked backup restores only with its passcode; taps >= 44 px, no sideways scroll, dark + light; 1600x900 no sideways scroll.
"""
from __future__ import annotations

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from tests import agora_kit as AK  # noqa: E402

WEB = AK.WEB
REN = os.path.join(WEB, "renaissance")
check = AK.check


def rd(rel):
    with open(os.path.join(REN, rel), encoding="utf-8") as f:
        return f.read()


def static():
    html, js, css = rd("personal.html"), rd("personal.js"), rd("personal.css")
    check("a. personal.html: theme.js first, personal.css + personal.js (module), the light/dark slot, the Google slot #pGoogle",
          html.index("theme.js") < html.index("stylesheet") and 'href="personal.css?v=' in html and 'type="module" src="personal.js?v=' in html
          and "data-theme-slot" in html and 'id="pGoogle"' in html)
    urls_html = [u for u in re.findall(r"https?://[a-z0-9][^\s\"'<>)]*", html, re.I) if u != "http://www.w3.org/2000/svg"]   # the SVG namespace is a name, not a request
    check("a. personal.html: no outside address (no fonts, no scripts, no links off the site)", not urls_html, urls_html[:4])
    check("a. personal.css: no outside address, no url()", not re.search(r"https?://|url\(", css))
    tiles = re.search(r"const DEFAULT_TILES = \[(.*?)\];", js, re.S)
    rest = js.replace(tiles.group(0), "") if tiles else js
    js_urls = [u for u in re.findall(r"https?://[a-z0-9][^\s'\"`]*", re.sub(r"/\*.*?\*/", "", rest, flags=re.S)) if u != "http://www.w3.org/2000/svg"]
    check("a. personal.js: the only outside addresses are the deep-link tiles (Gmail, Google Calendar, prop firm)", tiles and not js_urls, js_urls[:4])
    bad = [w for w in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "fetch(", "XMLHttpRequest", "sendBeacon", "WebSocket", "EventSource", "eval(", "new Function")
           if w in re.sub(r"/\*.*?\*/", "", js, flags=re.S)]
    check("a. personal.js: no markup from values (no innerHTML ...) and no network call of any kind", not bad, bad)
    keys = set(re.findall(r"'(ren\.[\w.]+)'", js))
    check("a. storage keys: only ren.personal.* + the planner's own (v2, tasks, backup)",
          keys and all(k.startswith("ren.personal.") or k in ("ren.planner.v2", "ren.planner.tasks", "ren.planner.backup") for k in keys), sorted(keys))
    it = re.search(r"ITER = (\d+)", js)
    check("a. the lock: PBKDF2 SHA-256 >= 200k iterations -> AES-GCM 256, random salt (16) + iv (12), key kept in memory only",
          it and int(it.group(1)) >= 200000 and "'PBKDF2'" in js and "AES-GCM" in js and "getRandomValues(new Uint8Array(16))" in js
          and "getRandomValues(new Uint8Array(12))" in js and "SHA-256" in js)
    qk = re.sub(r"/\*.*?\*/", "", rd("personal_quick.js"), flags=re.S)
    check("a. personal_quick.js: pure (no storage, no page, no network, no address)", not re.search(r"localStorage|sessionStorage|document|window|fetch|https?:", qk))
    pw_inputs = re.findall(r'<input[^>]*type="password"[^>]*>', html)
    check("a. no password store: the only password fields are the passcode lock (unlock, set twice, a locked backup)", len(pw_inputs) == 4, len(pw_inputs))
    syms = set(re.findall(r'<symbol id="pi-([a-z]+)"', html))
    check("a. Quick launch icons: inline SVG symbols in personal.html (mail, gcal, cal, key, chart, bank, phone, chat, link), no letter monograms",
          {"mail", "gcal", "cal", "key", "chart", "bank", "phone", "chat", "link"} <= syms and "toUpperCase()" not in js and "iconOf(" in js, sorted(syms))
    check("a. the forgotten-passcode warning is said plainly", "If you forget the passcode, your personal data is gone" in html)
    check("a. passwords stay in the iPhone Passwords app (the reason in one line, with iCloud for Windows)", "Passwords</b> app" in html and "iCloud for Windows" in html)
    check("a. the Google slot: import('./personal_google.js?v=1') -> mount(el, { onCounts }), a placeholder when it is missing",
          "import('./personal_google.js?v=1')" in js and "m.mount(el, { onCounts" in js and "googlePlaceholder(el)" in js and "Connect Gmail + Calendar" in js)
    check("a. planner sync: backup first, only 'pws' events touched, an unreadable planner save left alone",
          "PLAN_BACKUP" in js and "MARK = 'pws'" in js and "startsWith(MARK)" in js and "could not be read, so it was left alone" in js)
    check("a. the glass: his numbers are drawn live over a picture that holds none (still + loop + light, own files, under 0.3 / 3.5 MB)", all(x in js for x in ("hs-personal-full.webp", "hs-personal-light.webp", "hs-personal-full.mp4"))
          and all(os.path.getsize(os.path.join(REN, "assets", n)) < m for n, m in (("hs-personal-full.webp", 250e3), ("hs-personal-light.webp", 300e3), ("hs-personal-full.mp4", 3.5e6))))
    w, home, rooms = rd("wallet.js"), rd("home.html"), rd("rooms.js")
    check("a. Home: the 7th card 'personal' (wallet.js IDS + META -> personal.html, i-personal icon in home.html, seven cards in the description)",
          "'agency', 'personal']" in w and "personal: { name: 'Personal', icon: 'i-personal', href: 'personal.html' }" in w
          and 'id="i-personal"' in home and "seven cards" in home)
    check("a. rooms.js: the Personal room, opening on personal.html", '"id": "personal", "name": "Personal"' in rooms and '"href": "personal.html"' in rooms)


SET_PLANNER = {"ren.planner.v2": json.dumps({"kind": "olympus-planner", "v": 2, "events": [
    {"id": "eMine1", "title": "Dentist", "cal": "appointments", "day": "2030-01-05", "start": "10:00", "end": "11:00", "repeat": "none"}], "updated": 1}),
    "ren.planner.tasks": json.dumps([{"id": "t1", "text": "Call the bank", "done": False}])}

ADD_SHIFT = """async () => {
  const d = new Date(); d.setDate(d.getDate() + 1); const p = (n) => String(n).padStart(2, '0');
  const ds = d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate());
  document.querySelector('[data-open="fShift"]').click();
  const f = document.getElementById('fShift'); f.querySelector('input[value=once]').click();
  f.elements.date.value = ds; f.elements.start.value = '09:00'; f.elements.end.value = '17:00'; f.elements.place.value = 'Main St';
  f.querySelector('button[type=submit]').click();
  await new Promise((r) => setTimeout(r, 200));
  return { ds, want: new Date(d.getFullYear(), d.getMonth(), d.getDate(), 9, 0).getTime() };
}"""
OPEN = "(id) => { const b = document.querySelector('#' + id + ' .p-ft'); if (b.getAttribute('aria-expanded') !== 'true') b.click(); }"   # a folded section
QUICK = [   # (words, today, want) -> kind, the fields that matter (None = something is asked for)
    ("Work Mon to Fri 9-5", "", "shift", {"kind": "weekly", "days": [1, 2, 3, 4, 5], "start": "09:00", "end": "17:00"}),
    ("work fri 6pm-2am at Store", "", "shift", {"kind": "once", "date": "2026-12-25", "start": "18:00", "end": "02:00", "place": "Store"}),
    ("work mon, wed and fri 7a-3p", "", "shift", {"kind": "weekly", "days": [1, 3, 5], "start": "07:00", "end": "15:00"}),
    ("work jan 5 9-5pm", "", "shift", {"date": "2027-01-05", "start": "09:00", "end": "17:00"}),
    ("9-5", "", "shift", {"date": "2026-12-26"}),   # today's 9 to 5 is over at 18:00
    ("work friday", "shift", "shift", None),
    ("Rent 1450 the 1st", "", "bill", {"name": "Rent", "amount": 1450, "due": "2027-01-01", "every": "month", "cat": "Housing"}),
    ("Netflix 15.49 the 12th autopay", "", "bill", {"amount": 15.49, "due": "2027-01-12", "autopay": True}),
    ("car repair 300 friday", "", "bill", {"every": "once", "due": "2026-12-25"}),
    ("rent 1450", "", "bill", None),
    ("car insurance $120 due 28", "", "bill", {"name": "Car insurance", "amount": 120, "due": "2026-12-28", "every": "month"}),
    ("car insurance $120 due the 28th", "", "bill", {"name": "Car insurance", "due": "2026-12-28"}),
    ("phone 45 on 28", "", "bill", {"name": "Phone", "amount": 45, "due": "2026-12-28"}), ("phone 45 on the 3", "", "bill", {"due": "2027-01-03"}),
    ("phone due 45", "", "bill", None), ("dinner for the 5 cousins", "", "note", {}), ("work fri 9-5 on 5th ave", "", "shift", {"start": "09:00"}),
    ("Passport Jun 3", "", "date", {"name": "Passport", "date": "2027-06-03", "kind": "Passport", "yearly": False}),
    ("mom's 21st birthday mar 4", "", "date", {"name": "Mom's 21st birthday", "date": "2027-03-04", "yearly": True}),
    ("feb 30 thing", "", "date", None),
    ("Return the ladder", "", "note", {"text": "Return the ladder"}), ("call 555 0100", "", "note", {"text": "call 555 0100"}),
]
PLAN = "() => JSON.parse(localStorage.getItem('ren.planner.v2'))"


def browser():
    srv, origin = AK.serve()
    shots = os.environ.get("PERSONAL_SHOTS")
    url = f"{origin}/renaissance/personal.html"
    try:
        with AK.browser() as br:
            ctx, p, errs, seen, off = AK.page(br, origin, w=402, h=874, storage=SET_PLANNER)
            p.on("dialog", lambda d: d.accept())
            p.goto(url, wait_until="load")
            p.wait_for_function("window.PERSONAL && window.PERSONAL.ready()", timeout=20000)
            p.wait_for_timeout(400)
            for a in ("work", "bills", "dates"):
                p.evaluate(OPEN, a)
            check("b. an empty phone invites: one line, three things to try, no list of nothing; every section below is one folded row", p.is_visible("#pTry") and p.locator("#pTry [data-try]").count() == 3 and "1450" not in p.inner_text("#pTry") and p.is_hidden("#pUp") and "Nothing on your week yet." in p.inner_text("#pNext")
                  and p.is_hidden("#notesB") and p.evaluate("() => [...document.querySelectorAll('#pWeek .p-day')].every((b) => +b.dataset.level === 0)"))
            tried = p.evaluate("() => [...document.querySelectorAll('#pTry [data-try]')].map((b) => { b.click(); return document.getElementById('pQSay').textContent.split(':')[0]; })")
            check("b. a try line goes into the box and is read as what it says; nothing is saved by the tap", tried == ["Shift", "Bill", "Date"] and p.evaluate("() => { const d = window.PERSONAL.data(); return d.shifts.length + d.bills.length + d.dates.length; }") == 0, tried)
            p.fill("#pQ", "")
            check("b. 402x874: the page opens with 0 errors, the app shown (no lock), the Google placeholder or slot, empty states that say what to add",
                  not errs and p.is_visible("#pApp") and p.is_hidden("#pLock") and p.locator("#pGoogle").inner_text().strip() != ""
                  and "Add shift" in p.inner_text("#work") and "No bills yet" in p.inner_text("#bills"), errs[:3])
            ic = p.evaluate("() => [...document.querySelectorAll('#pTiles .p-mono')].map((m) => [m.dataset.icon, m.textContent.trim(), !!m.querySelector('svg use[href^=\"#pi-\"]')])")
            check("b. Quick launch: line icons, never letters (Gmail envelope, Google Calendar + Calendar told apart, Passwords key, Prop firm chart, Bank)",
                  [x[0] for x in ic] == ["mail", "gcal", "cal", "key", "chart", "bank"] and all(not x[1] and x[2] for x in ic), ic)
            got = p.evaluate("async (qs) => { const m = await import('./personal_quick.js'); return qs.map((q) => m.parseQuick(q[0], '2026-12-25', q[1], '18:00')); }", [q[:2] for q in QUICK])
            wrong = [(q[0], g) for q, g in zip(QUICK, got) if g["kind"] != q[2] or (("need" not in g) if q[3] is None else any((g.get("rec") or {}).get(k) != v for k, v in q[3].items()))]
            check(f"b. quick add reads {len(QUICK)} short lines right (or asks for what is missing)", not wrong, wrong[:3])
            check("b. nothing saved yet: no made-up line", p.evaluate("() => document.getElementById('pToday').textContent") == "" and "Google" not in p.inner_text("#pNext"))
            p.click("#pTilesEdit")
            p.click(".p-addt")
            p.fill("#fTile input[name=label]", "Mom")
            p.select_option("#fTile select[name=kind]", "tel")
            p.fill("#fTile input[name=url]", "555 0100")
            p.click("#fTile button[type=submit]")
            p.click("#pTilesEdit")
            p.wait_for_timeout(150)
            mom = p.evaluate("() => { const a = [...document.querySelectorAll('#pTiles .p-launch')].find((x) => x.textContent.includes('Mom')); return a && [a.getAttribute('href'), a.querySelector('.p-mono').dataset.icon]; }")
            check("b. a phone favourite tile: tel: link with the phone icon", mom == ["tel:5550100", "phone"], mom)
            r = p.evaluate(ADD_SHIFT)
            ns = p.evaluate("() => window.PERSONAL.nextShift()")
            big = p.inner_text("#pShiftBig")
            check("b. a one-day shift tomorrow 9:00-5:00: next shift = tomorrow 9:00 AM, 'Next shift in ...' + 'tomorrow 9:00 AM to 5:00 PM · Main St'",
                  ns and ns["s"] == r["want"] and big.startswith("Next shift in ") and "tomorrow 9:00 AM to 5:00 PM · Main St" in big, (ns, big))
            top = p.inner_text("#pNext")
            check("b. the hero says it: 'Work starts in', the countdown, 'Tomorrow 9:00 AM ...'; tomorrow's column holds 8 of 12 h of light (0.667) and says '8 h'", "Work starts in" in top and re.search(r"\d+ (h|m|d)\b", top) and "Tomorrow 9:00 AM" in top
                  and p.locator("#pWeek .p-day").nth(1).get_attribute("data-level") == "0.667" and "8 h" in p.locator("#pWeek .p-day").nth(1).inner_text() and p.is_hidden("#pTry"), top)
            st = p.evaluate(PLAN)
            mine = [e for e in st["events"] if str(e["id"]).startswith("pws")]
            check("b. the shift is in the planner's storage: one 'work' event, tomorrow, 09:00-17:00, 'Work · Main St'; his Dentist event kept",
                  len(mine) == 1 and mine[0]["cal"] == "work" and mine[0]["day"] == r["ds"] and mine[0]["start"] == "09:00" and mine[0]["end"] == "17:00"
                  and mine[0]["title"] == "Work · Main St" and any(e["id"] == "eMine1" and e["title"] == "Dentist" for e in st["events"]), st["events"])
            bk = p.evaluate("() => JSON.parse(localStorage.getItem('ren.planner.backup'))")
            check("b. the planner's backup was taken first (its export shape, the old plan inside, tasks kept)",
                  bk and bk["kind"] == "olympus-planner" and [e["id"] for e in bk["state"]["events"]] == ["eMine1"] and bk["tasks"][0]["text"] == "Call the bank", bk and bk.get("kind"))
            check("b. the planner's tasks untouched", p.evaluate("() => localStorage.getItem('ren.planner.tasks')") == SET_PLANNER["ren.planner.tasks"])
            kept = p.evaluate("async () => { const C = await import('./plancore.js'); const s = C.normState(JSON.parse(localStorage.getItem('ren.planner.v2'))); "
                              "return s.events.filter((e) => e.cal === 'work' && e.id.startsWith('pws')).map((e) => [e.day, e.start, e.end, e.title]); }")
            check("b. the planner's own reader (plancore normState) keeps the shift as a Work event", kept == [[r["ds"], "09:00", "17:00", "Work · Main St"]], kept)
            # edit -> the planner follows
            p.click("#pShifts .p-mini:not(.p-x)")
            p.fill("#fShift input[name=start]", "10:00")
            p.click("#fShift button[type=submit]")
            p.wait_for_timeout(200)
            mine = [e for e in p.evaluate(PLAN)["events"] if str(e["id"]).startswith("pws")]
            check("b. edit the shift to 10:00: the planner event follows (still one)", len(mine) == 1 and mine[0]["start"] == "10:00", mine)
            p.click("#pShifts .p-x")
            p.wait_for_timeout(200)
            ev = p.evaluate(PLAN)["events"]
            check("b. remove the shift: its planner event is gone, his Dentist event stays", [e["id"] for e in ev] == ["eMine1"], ev)
            # quick add: one tap on the field, a few words, read back, Add; Undo; a tap on the row edits it
            p.click("#pQ")
            p.click('[data-want="bill"]')
            check("b. + Bill puts the cursor in the field", p.evaluate("() => document.activeElement.id") == "pQ")
            p.keyboard.type("Gym 45")
            p.keyboard.press("Enter")
            check("b. a bill without a day is not saved: it asks for the day", "day it is due" in p.inner_text("#pQSay") and p.evaluate("() => window.PERSONAL.data().bills.length") == 0)
            p.keyboard.type(" the 31st")
            check("b. read back before saving", "Bill: Gym $45" in p.inner_text("#pQSay") and "every month" in p.inner_text("#pQSay"), p.inner_text("#pQSay"))
            p.keyboard.press("Enter")
            check("b. saved, and the hero counts down to it", "Gym" in p.inner_text("#pNext") and p.evaluate("() => window.PERSONAL.data().bills[0].dom") == 31, p.inner_text("#pNext"))
            p.click("#pToastU")
            check("b. Undo takes it back", p.evaluate("() => window.PERSONAL.data().bills.length") == 0)
            soon = p.evaluate("() => { const d = new Date(); d.setDate(d.getDate() + 2); return (d.getMonth() + 1) + '/' + d.getDate() + '/' + d.getFullYear(); }")
            for words in (f"Dentist {soon}", f"Work {soon} 9-5", f"Phone 45 {soon}"):
                p.fill("#pQ", words)
                p.press("#pQ", "Enter")
            toast = p.inner_text("#pToast")
            check("b. the message after saving says where it went", "Saved in Bills: Phone $45" in toast, toast)
            n0 = p.evaluate("() => window.PERSONAL.data().bills.length")
            p.fill("#pQ", "netflix 15.99")
            check("b. only the day is missing: Today / 1st / 15th / Pick a day appear, in place of Shift / Bill / Date", p.is_visible("#pDay") and p.is_hidden("#pWant") and "day it is due" in p.inner_text("#pQSay"))
            p.click('#pDay [data-day-put="the 15th"]')
            one = p.inner_text("#pQSay")
            p.fill("#pQ", "netflix 15.99")
            p.click('#pDay [data-day-put="today"]')
            two = p.inner_text("#pQSay")
            p.fill("#pQ", "netflix 15.99")
            p.focus("#pDayPick")
            p.fill("#pDayPick", "2031-05-09")
            p.fill("#pDayPick", "2031-05-20")
            three = p.input_value("#pQ")
            p.press("#pQ", "Enter")
            check("b. a tapped day goes in after his words, a changed pick replaces the last one, and it saves", "Netflix $15.99" in one and " 15 " in one + " " and "every month" in two and three == "netflix 15.99 5/20/2031" and p.evaluate("() => window.PERSONAL.data().bills.slice(-1)[0].due") == "2031-05-20" and p.is_hidden("#pDay"), (one, two, three))
            p.click("#pToastU")
            check("b. ... Undo takes it back", p.evaluate("() => window.PERSONAL.data().bills.length") == n0)
            day = p.locator("#pWeek .p-day").nth(2)
            day.click()
            wl = p.inner_text("#pWeekLine")
            check("b. the week: 7 columns, 8 h of work = 0.667 full with '8 h' under it, a bill + a date = two thin layers on it; a tap reads the day out in the hero, a second tap goes back",
                  p.locator("#pWeek .p-day").count() == 7 and day.get_attribute("data-level") == "0.667" and day.get_attribute("data-layers") == "2" and "8 h" in day.inner_text()
                  and all(x in wl for x in ("Work 9:00 AM to 5:00 PM", "Phone $45", "Dentist")) and p.is_hidden("#pNext"), (wl, day.get_attribute("data-level")))
            day.click()
            check("b. ... back to the next thing", p.is_visible("#pNext") and p.is_hidden("#pWeekLine"))
            b0, b2 = p.locator("#pWeek .p-day").nth(0).bounding_box(), day.bounding_box()
            p.mouse.move(b0["x"] + 20, b0["y"] + 90)
            p.mouse.down()
            p.mouse.move(b2["x"] + 20, b2["y"] + 90, steps=6)
            slid = p.inner_text("#pWeekLine")
            p.mouse.up()
            p.wait_for_timeout(60)
            check("b. a finger slid along the glass reads each day it is on, and the day stays when it lifts", "Dentist" in slid and "Dentist" in p.inner_text("#pWeekLine"), slid)
            day.click()
            up = p.inner_text("#pToday")
            check("b. Coming up: what follows the hero, in time order, the total on the right", "Phone" in up and "Dentist" in up and "$45 due" in p.inner_text("#pWeekSum"), (up, p.inner_text("#pWeekSum")))
            due0 = p.evaluate("() => window.PERSONAL.data().bills[0].due")
            p.fill("#pQ", "paid phone")
            read = p.inner_text("#pQSay")
            p.press("#pQ", "Enter")
            moved = p.evaluate("() => window.PERSONAL.data().bills[0].due")
            p.click("#pToastU")
            check("b. 'paid phone' ticks that bill off (next month's date), Undo takes it back; no note is made", "Paid: Phone $45" in read and moved > due0 and p.evaluate("() => { const d = window.PERSONAL.data(); return [d.bills[0].due, d.notes.length]; }") == [due0, 0], (read, moved))
            p.fill("#pQ", "spare key is in the kitchen drawer")
            p.press("#pQ", "Enter")
            check("b. 'spare key is in the kitchen drawer' files itself under Where things are", p.evaluate("() => window.PERSONAL.data().spots.map((s) => [s.what, s.where])") == [["Spare key", "In the kitchen drawer"]])
            p.click("#pToastU")
            for a in ("work", "bills", "dates"):
                p.evaluate(OPEN, a)
            p.click("#pBills .p-tap")
            p.fill("#fBill input[name=amount]", "50")
            p.click("#fBill button[type=submit]")
            p.click("#pDates .p-tap")
            p.fill("#fDate input[name=name]", "Dentist visit")
            p.click("#fDate button[type=submit]")
            p.reload(wait_until="load")
            p.wait_for_function("window.PERSONAL && window.PERSONAL.ready()")
            d = p.evaluate("() => window.PERSONAL.data()")
            for a in ("work", "bills", "dates"):
                p.evaluate(OPEN, a)
            check("b. edit a bill and a date, reload: the changes are kept, nothing doubled", [b["amount"] for b in d["bills"]] == [50] and [x["name"] for x in d["dates"]] == ["Dentist visit"] and len(d["shifts"]) == 1, d)
            p.click("#pBills .p-x")
            p.click("#pDates .p-x")
            p.click("#pShifts .p-x")
            check("b. delete all three: gone from the page and the Planner", p.evaluate("() => { const d = window.PERSONAL.data(); return d.bills.length + d.dates.length + d.shifts.length; }") == 0 and [e["id"] for e in p.evaluate(PLAN)["events"]] == ["eMine1"])
            jan = p.evaluate("""() => { const o = { kind: 'olympus-personal-backup', v: 1, locked: false, data: { kind: 'olympus-personal', v: 1, bills: [{ id: 'b9', name: 'Loan', amount: 9, due: '2026-01-31', every: 'month' }] } }; const keep = window.PERSONAL.data();
              return window.PERSONAL.importBackup(o).then(() => { const b = window.PERSONAL.data().bills[0]; return window.PERSONAL.importBackup({ ...o, data: keep }).then(() => b.dom); }); }""")
            check("b. an old bill (saved before 'dom') opens and remembers it is due on the 31st", jan == 31, jan)
            for a in ("notes", "backup"):
                p.evaluate(OPEN, a)
            # a note with markup stays text
            p.fill("#fNote textarea", "<img src=x onerror=\"window.__pw=1\"><b>bold</b>")
            p.click("#fNote button[type=submit]")
            p.wait_for_timeout(300)
            check("b. a note with markup is shown as text (no element made, nothing run)",
                  p.evaluate("() => !document.querySelector('#pNotes img, #pNotes b') && window.__pw === undefined && document.getElementById('pNotes').textContent.includes('<img src=x')"))
            # a bill, then backup -> erase -> restore
            p.click('[data-open="fBill"]')
            p.fill("#fBill input[name=name]", "Rent")
            p.fill("#fBill input[name=amount]", "1450")
            p.evaluate("() => { const d = new Date(); d.setDate(d.getDate() + 3); const q = (n) => String(n).padStart(2, '0'); document.querySelector('#fBill input[name=due]').value = d.getFullYear() + '-' + q(d.getMonth() + 1) + '-' + q(d.getDate()); }")
            p.click("#fBill button[type=submit]")
            p.wait_for_timeout(200)
            check("b. a bill due in 3 days: 'Next 7 days' = $1,450, it leads the list", "$1,450" in p.inner_text("#pBillKpi") and "Rent" in p.inner_text("#pBills"))
            home = p.evaluate("() => JSON.parse(localStorage.getItem('ren.personal.home'))")
            check("b. Home's summary: 1 bill this week, $1,450, no names", home and home["bills7"] == 1 and home["sum7"] == 1450 and "Rent" not in json.dumps(home), home)
            with p.expect_download() as dl:
                p.click("#pBackup")
            path = dl.value.path()
            bj = json.load(open(path, encoding="utf-8"))
            check("b. Download backup: a JSON file with the data (plain while the lock is off)", bj["kind"] == "olympus-personal-backup" and not bj["locked"] and bj["data"]["bills"][0]["name"] == "Rent")
            p.evaluate("() => { localStorage.removeItem('ren.personal.v1'); }")
            p.reload(wait_until="load")
            p.wait_for_function("window.PERSONAL && window.PERSONAL.ready()")
            check("b. erased: no bills", p.evaluate("() => window.PERSONAL.data().bills.length") == 0)
            p.evaluate(OPEN, "backup")
            p.set_input_files("#pRestore", path)
            p.wait_for_timeout(600)
            d = p.evaluate("() => window.PERSONAL.data()")
            check("b. Restore that file: the bill and the note are back", d["bills"][0]["name"] == "Rent" and d["notes"] and "bold" in d["notes"][0]["text"], d["bills"])
            # passcode
            p.fill("#fPass input[name=pw]", "pass-1234")
            p.fill("#fPass input[name=pw2]", "pass-1234")
            p.click("#fPass button[type=submit]")
            p.wait_for_function("() => !!localStorage.getItem('ren.personal.lock')", timeout=20000)
            p.wait_for_timeout(300)
            lk = p.evaluate("() => ({ plain: localStorage.getItem('ren.personal.v1'), rec: JSON.parse(localStorage.getItem('ren.personal.lock')), home: JSON.parse(localStorage.getItem('ren.personal.home')) })")
            raw = json.dumps(lk["rec"])
            check("b. lock on: no plain copy, an AES-GCM record (salt, iv, >= 200k iterations), no readable text inside, Home's summary without amounts",
                  lk["plain"] is None and lk["rec"]["iter"] >= 200000 and lk["rec"]["salt"] and lk["rec"]["iv"] and "Rent" not in raw and "1450" not in raw
                  and lk["home"]["locked"] and lk["home"]["sum7"] is None, raw[:120])
            with p.expect_download() as dl2:
                p.click("#pBackup")
            path2 = dl2.value.path()
            bj2 = json.load(open(path2, encoding="utf-8"))
            check("b. a backup with the lock on is encrypted too", bj2["locked"] and "Rent" not in json.dumps(bj2))
            # Lock now, with an Undo still on the screen: nothing of his may stay in the page or be written back unencrypted
            p.fill("#pQ", "Secret thing the 9th")
            p.press("#pQ", "Enter")
            p.evaluate("() => { document.querySelector('#fBill input[name=name]').value = 'Rent draft'; document.getElementById('pLockNow').click(); }")
            p.wait_for_selector("#pLock:not([hidden])")
            p.evaluate("() => document.getElementById('pToastU').click()")
            p.wait_for_timeout(200)
            leak = p.evaluate("() => ({ dom: document.body.textContent, f: document.querySelector('#fBill input[name=name]').value, plain: localStorage.getItem('ren.personal.v1'), prev: localStorage.getItem('ren.personal.prev') || '' })")
            check("b. Lock now: his words are gone from the page itself (not only hidden), Undo cannot bring them back, no plain copy on the device (the pre-restore copy is encrypted too)",
                  "Rent" not in leak["dom"] and "Secret" not in leak["dom"] and not leak["f"] and leak["plain"] is None and "-lock" in leak["prev"], {k: v[:80] if v else v for k, v in leak.items() if k != "dom"})
            p.reload(wait_until="load")
            p.wait_for_function("window.PERSONAL && window.PERSONAL.ready()")
            check("b. reload: the lock screen, nothing of his data on the page", p.is_visible("#pLock") and p.is_hidden("#pApp") and "Rent" not in p.inner_text("body"))
            p.fill("#pUnlockPw", "wrong-one")
            p.click("#pUnlock button[type=submit]")
            p.wait_for_function("() => document.getElementById('pUnlockErr').textContent.length > 0", timeout=20000)
            check("b. a wrong passcode is refused", p.is_visible("#pLock") and "Wrong passcode" in p.inner_text("#pUnlockErr"))
            p.fill("#pUnlockPw", "pass-1234")
            p.click("#pUnlock button[type=submit]")
            p.wait_for_function("() => !document.getElementById('pApp').hidden", timeout=20000)
            check("b. the right passcode opens it: the bill is back", "Rent" in p.inner_text("#pNext") and p.locator("#pBills .p-item").count() == 1)
            # erase, then restore the locked backup with its passcode
            p.evaluate("() => { localStorage.removeItem('ren.personal.lock'); localStorage.removeItem('ren.personal.v1'); }")
            p.reload(wait_until="load")
            p.wait_for_function("window.PERSONAL && window.PERSONAL.ready()")
            p.evaluate(OPEN, "backup")
            p.set_input_files("#pRestore", path2)
            p.wait_for_selector("#fRestorePw:not([hidden])", timeout=5000)
            p.fill("#fRestorePw input[name=pw]", "nope-nope")
            p.click("#fRestorePw button[type=submit]")
            p.wait_for_function("() => document.querySelector('#fRestorePw .p-err').textContent.length > 0", timeout=20000)
            refused = p.evaluate("() => window.PERSONAL.data().bills.length") == 0
            p.fill("#fRestorePw input[name=pw]", "pass-1234")
            p.click("#fRestorePw button[type=submit]")
            p.wait_for_function("() => window.PERSONAL.data().bills.length === 1", timeout=20000)
            check("b. a locked backup: refused with a wrong passcode, restored with the right one", refused)
            for a in ("work", "bills", "dates", "notes", "spots", "google", "security", "backup"):
                p.evaluate(OPEN, a)
            p.goto(url + "?x=1#security", wait_until="load")
            p.wait_for_function("window.PERSONAL && window.PERSONAL.ready()")
            check("b. a link to #security opens that section", p.is_visible("#securityB") and p.is_hidden("#backupB"))
            for a in ("work", "bills", "dates", "notes", "spots", "google", "backup"):
                p.evaluate(OPEN, a)
            small = p.evaluate("() => [...document.querySelectorAll('#main *')].filter((e) => e.offsetParent && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 13 && !e.closest('.oe')).map((e) => e.className + ' ' + e.textContent.slice(0, 20))")
            check("b. no text under 13 px, every section open", not small, small[:5])
            for theme in ("dark", "light"):
                p.evaluate("(t) => window.OlyTheme && window.OlyTheme.set(t)", theme)
                p.wait_for_timeout(250)
                taps = AK.taps(p)
                check(f"b. {theme}: every tap target >= 44 px, no sideways scroll", not taps and AK.no_sideways(p), taps[:6])
            check("b. no request ever left the site", not off, off[:4])
            check("b. 0 page errors through it all", not errs, errs[:3])
            ctx.close()
            # an overdue bill stays in today's column until it is paid
            c3 = br.new_context(viewport={"width": 402, "height": 874})
            c3.add_init_script("(() => { if (localStorage.getItem('ren.personal.v1')) return; const d = new Date(); d.setDate(d.getDate() - 2); const p = (n) => String(n).padStart(2, '0'); localStorage.setItem('ren.personal.v1', JSON.stringify({ kind: 'olympus-personal', v: 1, shifts: [], dates: [], notes: [], spots: [], bills: [{ id: 'b9', name: 'Water', amount: 30, due: d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()), every: 'once', cat: 'Other' }], updated: 1 })); })()")
            q = c3.new_page()
            q.goto(url, wait_until="load")
            q.wait_for_function("window.PERSONAL && window.PERSONAL.ready()", timeout=20000)
            q.wait_for_timeout(400)
            td = q.locator("#pWeek .p-day").nth(0)
            was = (td.get_attribute("data-layers"), td.inner_text(), td.get_attribute("aria-label"), q.inner_text("#pNext"))
            q.click("#pNext [data-paid]")
            q.wait_for_timeout(100)
            check("b. an overdue one-off bill stays lit in today's column ('$30', read out as overdue) until 'Paid' is tapped", was[0] == "1" and "$30" in was[1] and "Water $30 overdue" in was[2] and "Water was due" in was[3] and td.get_attribute("data-layers") == "0", was)
            p7 = "(n) => { const d = new Date(); d.setDate(d.getDate() + n); return (d.getMonth() + 1) + '/' + d.getDate() + '/' + d.getFullYear(); }"
            sums = []
            for n in (7, 6):
                q.fill("#pQ", f"Rent 1450 {q.evaluate(p7, n)}")
                q.press("#pQ", "Enter")
                q.wait_for_timeout(100)
                sums.append((q.inner_text("#pBillsSum"), q.locator("#pWeek .p-day").nth(6).get_attribute("data-layers"), q.evaluate("() => JSON.parse(localStorage.getItem('ren.personal.home')).bills7")))
                q.click("#pToastU")
            check("b. 'this week' is the glass's seven days: a bill 7 days out is in neither, 6 days out in both", "this week" not in sums[0][0] and sums[0][1:] == ("0", 0) and "$1,450 this week" in sums[1][0] and sums[1][1:] == ("1", 1), sums)
            q.fill("#pQ", "gym")
            q.press("#pQ", "Enter")
            check("b. a note says so: 'Saved in Notes: gym'", "Saved in Notes: gym" in q.inner_text("#pToast") and q.is_hidden("#pTry"), q.inner_text("#pToast"))
            c3.close()
            # screenshots (owner's eyes) + the PC width
            for w, h, dpr, theme in ((402, 874, 3, "dark"), (402, 874, 3, "light"), (1600, 900, 1, "dark"), (1600, 900, 1, "light")):
                c2 = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr)
                c2.add_init_script("try { localStorage.setItem('ren.theme', '%s'); localStorage.setItem('ren.personal.v1', %s); } catch (e) {}" % (theme, json.dumps(json.dumps(bj["data"]))))
                q = c2.new_page()
                q.goto(url, wait_until="load")
                q.wait_for_timeout(500)
                if w == 1600:
                    check(f"b. 1600x900 {theme}: no sideways scroll, the seven days stand on their columns", AK.no_sideways(q) and q.evaluate("() => { const v = document.getElementById('pView').getBoundingClientRect(), b = [...document.querySelectorAll('#pWeek .p-day')].map((x) => x.getBoundingClientRect()); return b.length === 7 && b[0].left >= v.left && b[6].right <= v.right; }"))
                if shots:
                    os.makedirs(shots, exist_ok=True)
                    q.screenshot(path=os.path.join(shots, f"personal_{w}_{theme}.png"), full_page=(w != 1600))
                c2.close()
    finally:
        srv.shutdown()


if __name__ == "__main__":
    static()
    if "--static" not in sys.argv:
        browser()
    AK.finish()
