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
            check("b. 402x874: the page opens with 0 errors, the app shown (no lock), the Google placeholder or slot, empty states that say what to add",
                  not errs and p.is_visible("#pApp") and p.is_hidden("#pLock") and p.locator("#pGoogle").inner_text().strip() != ""
                  and "Add shift" in p.inner_text("#work") and "No bills yet" in p.inner_text("#bills"), errs[:3])
            ic = p.evaluate("() => [...document.querySelectorAll('#pTiles .p-mono')].map((m) => [m.dataset.icon, m.textContent.trim(), !!m.querySelector('svg use[href^=\"#pi-\"]')])")
            check("b. Quick launch: line icons, never letters (Gmail envelope, Google Calendar + Calendar told apart, Passwords key, Prop firm chart, Bank)",
                  [x[0] for x in ic] == ["mail", "gcal", "cal", "key", "chart", "bank"] and all(not x[1] and x[2] for x in ic), ic)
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
            check("b. the Today strip shows the shift", "work" in p.inner_text("#pToday").lower() and "tomorrow 9:00 AM" in p.inner_text("#pToday"))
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
            check("b. the right passcode opens it: the bill is back", "Rent" in p.inner_text("#pBills"))
            # erase, then restore the locked backup with its passcode
            p.evaluate("() => { localStorage.removeItem('ren.personal.lock'); localStorage.removeItem('ren.personal.v1'); }")
            p.reload(wait_until="load")
            p.wait_for_function("window.PERSONAL && window.PERSONAL.ready()")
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
            for theme in ("dark", "light"):
                p.evaluate("(t) => window.OlyTheme && window.OlyTheme.set(t)", theme)
                p.wait_for_timeout(250)
                taps = AK.taps(p)
                check(f"b. {theme}: every tap target >= 44 px, no sideways scroll", not taps and AK.no_sideways(p), taps[:6])
            check("b. no request ever left the site", not off, off[:4])
            check("b. 0 page errors through it all", not errs, errs[:3])
            ctx.close()
            # screenshots (owner's eyes) + the PC width
            for w, h, dpr, theme in ((402, 874, 3, "dark"), (402, 874, 3, "light"), (1600, 900, 1, "dark"), (1600, 900, 1, "light")):
                c2 = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr)
                c2.add_init_script("try { localStorage.setItem('ren.theme', '%s'); localStorage.setItem('ren.personal.v1', %s); } catch (e) {}" % (theme, json.dumps(json.dumps(bj["data"]))))
                q = c2.new_page()
                q.goto(url, wait_until="load")
                q.wait_for_timeout(500)
                if w == 1600:
                    check(f"b. 1600x900 {theme}: no sideways scroll, two columns", AK.no_sideways(q) and q.evaluate("() => getComputedStyle(document.getElementById('pApp')).columnCount") == "2")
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
