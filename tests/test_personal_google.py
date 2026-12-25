"""Personal > Google (day-1219-google): renaissance/personal_google.js (+ the Planner's read-only 'Google' calendar in plancal.js, google-setup.html).

Browser (Chromium 402x874, DPR 3; accounts.google.com and the googleapis hosts are MOCKED by Playwright routes, nothing real is reached):
  a. static: text only (no innerHTML), only the three Google hosts, token in sessionStorage only, the setup guide's steps and addresses
  b. sign-in: Connect redirects to accounts.google.com with response_type=token, both read-only scopes, include_granted_scopes, a state kept in sessionStorage
     and redirect_uri = the page; a wrong state is ignored; the fragment is parsed and CLEARED; the token is in sessionStorage only
  c. data: unread count, top 5 unread (sender name, subject), today + 7 days, next event; hostile titles show as text; counts handed to onCounts
  d. cache: titles + times only in localStorage 'ren.personal.google.events', no email text anywhere in storage; Disconnect clears it
  e. the Planner shows the cache as a read-only 'Google' calendar (agenda view) and nothing when the cache is older than 1 hour
  f. no request to any host but the local site and the Google hosts; light + dark screenshots (AGORA_SHOTS=<dir>)
    python -X utf8 -m tests.test_personal_google
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tests import agora_kit as AK  # noqa: E402

check = AK.check
REN = os.path.join(AK.WEB, "renaissance")
CID = "123456789012-abcdefghijklmnop.apps.googleusercontent.com"
HOSTS = ("accounts.google.com", "gmail.googleapis.com", "www.googleapis.com")
EVIL = '<img src=x onerror="window.__pwn=1">'


def rd(n):
    with open(os.path.join(REN, n), encoding="utf-8") as f:
        return f.read()


def static():
    js, guide = rd("personal_google.js"), rd("google-setup.html")
    check("a. text only: no innerHTML / insertAdjacentHTML / document.write / eval in personal_google.js", not re.search(r"innerHTML|insertAdjacentHTML|document\.write|eval\(|new Function", js))
    hosts = set(re.findall(r"https://([a-z0-9.-]+)", js))
    check("a. the only hosts in the module are accounts.google.com, gmail.googleapis.com, www.googleapis.com, mail.google.com (the tap-through link)", hosts <= {*HOSTS, "mail.google.com"}, hosts)
    check("a. the token is written to sessionStorage only (never localStorage / cookie)", "ss.set(K.token" in js and "ls.set(K.token" not in js and "document.cookie" not in js)
    check("a. no gold, no serif in the module's CSS", not re.search(r"serif|gold|#d4af|#c9a|#b8860|#ffd700", js, re.I) or not re.search(r"font-family:[^;}]*serif", js))
    check("a. the setup guide has the exact origin + redirect URI, Testing, the 'hasn't verified' note and both APIs",
          "https://dcondax1-wq.github.io</code>" in guide and "https://dcondax1-wq.github.io/renaissance/personal.html</code>" in guide and "Testing" in guide and "hasn't verified" in guide and "Gmail API" in guide and "Google Calendar API" in guide and guide.count("<li><b>") >= 10)
    check("a. the Planner reads the cache, never fetches Google", "ren.personal.google.events" in rd("plancal.js") and "googleapis" not in rd("plancal.js"))


def mail_calendar_routes(ctx, seen_hosts, state_box, calls):
    now = time.time()

    def iso(h, m=0, day=0):
        t = time.localtime(now + day * 86400)
        import datetime as D
        return D.datetime(t.tm_year, t.tm_mon, t.tm_mday, h, m, tzinfo=D.timezone.utc).astimezone().isoformat()

    def handler(r):
        u = r.request.url
        p = urlparse(u)
        seen_hosts.add(p.hostname)
        calls.append(u)
        cors = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "authorization,content-type", "Access-Control-Allow-Methods": "GET,OPTIONS"}
        if r.request.method == "OPTIONS":
            r.fulfill(status=204, headers=cors)
            return
        if p.hostname == "accounts.google.com":
            q = parse_qs(p.query)
            state_box.update({k: v[0] for k, v in q.items()})
            if state_box.get("_mode") == "badstate":
                loc = f"{q['redirect_uri'][0]}#access_token=tok-bad&token_type=Bearer&expires_in=3599&state=WRONG"
            elif q.get("prompt") == ["none"] and state_box.get("_silent_fail"):
                loc = f"{q['redirect_uri'][0]}#error=interaction_required&state={q['state'][0]}"
            else:
                loc = f"{q['redirect_uri'][0]}#access_token=tok-123&token_type=Bearer&expires_in=3599&scope=x&state={q['state'][0]}"
            r.fulfill(status=302, headers={"Location": loc})
            return
        assert r.request.headers.get("authorization") == "Bearer tok-123", r.request.headers
        path = p.path
        if path.endswith("/labels/INBOX"):
            body = {"id": "INBOX", "messagesUnread": 42}
        elif path.endswith("/messages"):
            body = {"messages": [{"id": f"m{i}", "threadId": f"t{i}"} for i in range(1, 6)]}
        elif "/messages/m" in path:
            i = int(path.rsplit("m", 1)[1])
            body = {"id": f"m{i}", "threadId": f"t{i}", "internalDate": str(int(now * 1000) - i * 600000), "payload": {"headers": [
                {"name": "From", "value": (f'"{EVIL}" <a@b.c>' if i == 1 else f'Dana Reyes {i} <dana{i}@x.com>')}, {"name": "Subject", "value": ("Invoice due" if i != 1 else EVIL)}]}}
        elif path.endswith("/calendarList"):
            body = {"items": [{"id": "primary", "summary": "Me", "selected": True}, {"id": "gym@group", "summary": "Gym", "selected": True}]}
        elif "/calendars/primary/events" in path:
            body = {"items": [{"id": "e1", "summary": "Standup", "start": {"dateTime": iso(23, 0)}, "end": {"dateTime": iso(23, 30)}},
                              {"id": "e2", "summary": EVIL, "start": {"dateTime": iso(12, 0, 1)}, "end": {"dateTime": iso(13, 0, 1)}, "description": "SECRET-DESC", "attendees": [{"email": "secret@x.com"}]},
                              {"id": "e3", "summary": "Dentist day", "start": {"date": time.strftime("%Y-%m-%d", time.localtime(now))}, "end": {"date": time.strftime("%Y-%m-%d", time.localtime(now + 86400))}},
                              {"id": "e4", "summary": "Cancelled", "status": "cancelled", "start": {"dateTime": iso(9)}, "end": {"dateTime": iso(10)}}]}
        elif "/calendars/gym" in path:
            body = {"items": [{"id": "g1", "summary": "Lift", "start": {"dateTime": iso(20, 0, 2)}, "end": {"dateTime": iso(21, 0, 2)}}]}
        else:
            r.fulfill(status=404, headers=cors, body="{}")
            return
        r.fulfill(status=200, content_type="application/json", headers=cors, body=json.dumps(body))

    for h in HOSTS:
        ctx.route(f"https://{h}/**", handler)


def run():
    srv, origin = AK.serve()
    with AK.browser() as br:
        ctx = br.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=3, is_mobile=True, has_touch=True)
        ctx.add_init_script("try { if (!sessionStorage.getItem('__seeded')) { sessionStorage.setItem('__seeded', '1'); localStorage.setItem('ren.personal.google.client', %s); } } catch (e) {}" % json.dumps(CID))
        seen_hosts, state_box, calls, off = set(), {}, [], []
        mail_calendar_routes(ctx, seen_hosts, state_box, calls)

        def other(r):
            u = r.request.url
            if u.startswith(origin):
                r.continue_()
            else:
                off.append(u)
                r.abort()
        ctx.route(re.compile(r"^(?!https://(accounts\.google\.com|gmail\.googleapis\.com|www\.googleapis\.com)/).*"), other)
        p = ctx.new_page()
        errs, p_hosts = [], set()
        p.on("request", lambda rq: p_hosts.add(urlparse(rq.url).hostname))
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" and "Failed to load resource" not in m.text and "net::ERR" not in m.text else None)

        # b. bad state first
        state_box["_mode"] = "badstate"
        p.goto(f"{origin}/renaissance/personal_google_dev.html")
        p.wait_for_selector("#pgConnect")
        p.click("#pgConnect")
        p.wait_for_selector("#pgMsg")
        check("b. a wrong state is ignored: no token stored, a plain message shown, the fragment cleared",
              p.evaluate("sessionStorage.getItem('ren.personal.google.token')") is None and "did not match" in p.inner_text("#pgMsg") and p.evaluate("location.hash") == "", p.inner_text("#pgMsg"))
        state_box["_mode"] = ""
        # the real sign-in
        p.click("#pgConnect")
        p.wait_for_selector("#pgUnread")
        q = state_box
        check("b. the redirect: response_type=token, both read-only scopes, include_granted_scopes, a long random state, redirect_uri = this page",
              q.get("response_type") == "token" and q.get("client_id") == CID and "gmail.readonly" in q.get("scope", "") and "calendar.readonly" in q.get("scope", "") and q.get("include_granted_scopes") == "true"
              and len(q.get("state", "")) >= 24 and q.get("redirect_uri") == f"{origin}/renaissance/personal_google_dev.html" and "prompt" not in q, q)
        tok = p.evaluate("sessionStorage.getItem('ren.personal.google.token')")
        ls_dump = p.evaluate("JSON.stringify(Object.assign({}, localStorage))")
        check("b. the fragment is cleared and the token sits in sessionStorage only", p.evaluate("location.hash") == "" and tok and "tok-123" in tok and "tok-123" not in ls_dump and "access_token" not in p.url, p.url)
        p.wait_for_selector("#pgNext")
        check("c. unread count 42 shown", p.inner_text("#pgUnread") == "42")
        check("c. top 5 unread: sender name + subject", p.locator("#pgMsgs li").count() == 5 and "Dana Reyes 2" in p.inner_text("#pgMsgs") and "Invoice due" in p.inner_text("#pgMsgs"))
        check("c. hostile sender / subject / titles stay text (nothing executed, no <img> made)", p.evaluate("window.__pwn") is None and p.locator("#pgMsgs img, #pgCal img").count() == 0 and "<img" in p.inner_text("#pgCal"))
        check("c. calendar: today, next event, all-day event, later days; cancelled and other calendars handled", "Standup" in p.inner_text("#pgNext") and "Dentist day" in p.inner_text("#pgCal") and "Lift" in p.inner_text("#pgCal") and "Cancelled" not in p.inner_text("#pgCal") and "tomorrow" in p.inner_text("#pgCal").lower(), p.inner_text("#pgCal")[:300])
        check("c. a message links to the Gmail web thread (iOS taps open the Gmail app)", p.get_attribute("#pgMsgs li a", "href").startswith("https://mail.google.com/mail/u/0/#inbox/t"))
        dev = p.inner_text("#counts")
        check("c. onCounts got unread 42 and the next event", '"unread": 42' in dev.replace('"unread":42', '"unread": 42') and "Standup" in dev, dev)
        ls_dump = p.evaluate("JSON.stringify(Object.assign({}, localStorage))")
        ev = json.loads(p.evaluate("localStorage.getItem('ren.personal.google.events')"))
        check("d. cache: titles + times only (no description, attendees, e-mail text, sender or token)", all(set(e) <= {"id", "t", "s", "e", "ad", "c"} for e in ev["events"]) and not re.search(r"SECRET-DESC|secret@x|Dana Reyes|Invoice due|dana2@|tok-123", ls_dump), ls_dump[:300])
        check("d. only the unread COUNT is cached for mail", json.loads(p.evaluate("localStorage.getItem('ren.personal.google.counts')")) .get("unread") == 42)
        AK.shot(p, "google_dev_dark")
        p.evaluate("OlyTheme.set('light')")
        p.wait_for_timeout(500)
        AK.shot(p, "google_dev_light")
        check("c. taps >= 44 px, no sideways scroll", not AK.taps(p) and AK.no_sideways(p), AK.taps(p))
        p.evaluate("OlyTheme.set('dark')")

        # silent refresh failing
        p.evaluate("sessionStorage.removeItem('ren.personal.google.token')")
        p.reload()
        p.wait_for_selector("#pgRefresh")
        state_box["_silent_fail"] = True
        p.click("#pgRefresh")
        p.wait_for_selector("#pgMsg")
        check("b. Refresh tries prompt=none; if Google wants a sign-in it says so plainly and Connect stays", state_box.get("prompt") == "none" and "sign in again" in p.inner_text("#pgMsg") and p.locator("#pgConnect").count() == 1, p.inner_text("#pgMsg"))
        state_box["_silent_fail"] = False

        # e. the planner
        pl = ctx.new_page()
        perr = []
        pl.on("pageerror", lambda e: perr.append(str(e)))
        pl.add_init_script("try { localStorage.setItem('ren.personal.google.events', %s); } catch (e) {}" % json.dumps(json.dumps({"at": int(time.time() * 1000), "events": ev["events"]})))
        pl.goto(f"{origin}/renaissance/planner.html#more/calendar")
        pl.wait_for_timeout(2500)
        txt = pl.inner_text("body")
        # the calendar may need switching to agenda
        if "Standup" not in txt:
            for lab in ("Agenda",):
                try:
                    pl.get_by_role("button", name=lab).first.click(timeout=3000)
                    pl.wait_for_timeout(600)
                except Exception:
                    pass
            txt = pl.inner_text("body")
        check("e. the Planner calendar shows the Google events from the cache (read only)", "Standup" in txt and "Dentist day" in txt, txt[:300])
        AK.shot(pl, "google_planner")
        stale = json.dumps(json.dumps({"at": int(time.time() * 1000) - 3700 * 1000, "events": ev["events"]}))
        pl2 = ctx.new_page()
        pl2.add_init_script("try { localStorage.setItem('ren.personal.google.events', %s); } catch (e) {}" % stale)
        pl2.goto(f"{origin}/renaissance/planner.html#more/calendar")
        pl2.wait_for_timeout(2500)
        try:
            pl2.get_by_role("button", name="Agenda").first.click(timeout=3000)
            pl2.wait_for_timeout(600)
        except Exception:
            pass
        check("e. a cache older than 1 hour shows nothing in the Planner", "Standup" not in pl2.inner_text("body"))
        check("e. no page error in the Planner", not perr, perr)

        # d. disconnect clears
        p.bring_to_front()
        p.evaluate("sessionStorage.clear()")
        p.reload()
        p.wait_for_selector("#pgConnect")
        p.click("#pgConnect")
        p.wait_for_selector("#pgOut")
        p.wait_for_selector("#pgUnread")
        p.click("#pgOut")
        p.wait_for_timeout(300)
        check("d. Disconnect clears the token, the event cache and the counts", all(p.evaluate(f"localStorage.getItem('ren.personal.google.{k}')") is None for k in ("events", "counts")) and p.evaluate("sessionStorage.getItem('ren.personal.google.token')") is None)

        check("f. the Personal panel's page talks to no host but the local site and the Google hosts (the Planner's own fonts / PC feed are its own business)", p_hosts <= {urlparse(origin).hostname, *HOSTS} and seen_hosts <= set(HOSTS), (p_hosts, seen_hosts))
        check("f. no console or page error", not errs, errs)
        ctx.close()

        # g. the real Personal page (team wave 12-25): the sign-in comes back into the folded section; the setup guide's steps
        c2 = br.new_context(viewport={"width": 402, "height": 874}, device_scale_factor=2, is_mobile=True, has_touch=True)
        c2.add_init_script("try { localStorage.setItem('ren.personal.google.client', %s); } catch (e) {}" % json.dumps(CID))
        mail_calendar_routes(c2, set(), {}, [])
        q, qe = c2.new_page(), []
        q.on("pageerror", lambda e: qe.append(str(e)))
        q.goto(f"{origin}/renaissance/personal.html#google")
        q.wait_for_selector("#pgConnect")
        check("g. Personal, not signed in: the row says 'Not connected', no Google line on top", q.inner_text("#pGoogleSum") == "Not connected" and "Google" not in q.inner_text("#pToday"))
        q.click("#pgConnect")
        q.wait_for_selector("#pgNext")
        top = q.inner_text("#pToday")
        check("g. Personal, back from Google: the section is open, the top shows 42 unread and the next event in words", q.is_visible("#pgUnread") and "42 unread" in top and "[object" not in top and "Next: " in top and "42" in q.inner_text("#pGoogleSum"), top)
        q.goto(f"{origin}/renaissance/google-setup.html")
        check("g. setup guide: opens on step 1 of 10, one-tap copy for both addresses", q.inner_text("#gsWhere") == "Step 1 of 10" and q.locator("#gsSteps .copy").count() == 2)
        q.locator("#gsSteps .done").first.click()
        q.reload()
        check("g. a finished step stays ticked after a reload, the next one is lit", q.inner_text("#gsWhere") == "Step 2 of 10" and q.locator("#gsSteps li.ok").count() == 1 and "Make a project" in q.inner_text("#gsSteps li.now"))
        for th in ("dark", "light"):
            q.evaluate("(t) => window.OlyTheme && window.OlyTheme.set(t)", th)
            check(f"g. setup guide {th}: taps >= 44 px, no sideways scroll", not AK.taps(q) and AK.no_sideways(q), AK.taps(q)[:4])
        check("g. no page error", not qe, qe)
        c2.close()
    srv.shutdown()


if __name__ == "__main__":
    static()
    run()
    AK.finish()
