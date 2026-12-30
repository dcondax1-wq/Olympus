"""python3 -m unittest tests.test_core_accounts   (connections, calendar, mail, contacts, social drafts, money)
Everything here is a SAMPLE: invented people, .example addresses, 555-01xx phones, and a pretend Google on this computer. No real account is touched."""
import base64, datetime as dt, hashlib, http.server, io, json, os, pathlib, shutil, subprocess, tempfile, threading, time, unittest, urllib.parse, urllib.request
from unittest import mock
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(); os.environ["TZ"] = "America/New_York"; time.tzset() if hasattr(time, "tzset") else None
from core import adapters, connections as C, store, tools, tools_accounts as T
from core.adapters import Refused, apple, files, google, vault

UTC, SAFE = dt.UTC, {}
MAY, YEAR = dt.datetime(2027, 1, 1, tzinfo=UTC), dt.datetime(2028, 1, 1, tzinfo=UTC)
day = lambda n, h=10: (dt.datetime.now(UTC) + dt.timedelta(n)).replace(hour=h, minute=0, second=0, microsecond=0)
iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")


class Fake(http.server.BaseHTTPRequestHandler):
    """a pretend Google: S.answers[path] = list of (code, body) used one after the other; the last one stays"""
    def log_message(self, *a): pass
    def do_GET(self): self.go()
    def do_POST(self): self.go(dict(urllib.parse.parse_qsl(self.rfile.read(int(self.headers["Content-Length"])).decode())))
    def go(self, form=None):
        u = urllib.parse.urlsplit(self.path); q = dict(urllib.parse.parse_qsl(u.query)); S = self.server; S.hits.append((u.path, form or q, self.headers.get("Authorization")))
        a = S.answers.get(u.path); a = a(form or q) if callable(a) else (a.pop(0) if len(a) > 1 else a[0]) if a else (404, {"error": "none"})
        self.send_response(a[0]); [self.send_header(k, v) for k, v in (a[2] if len(a) > 2 else {}).items()]; self.end_headers(); self.wfile.write(json.dumps(a[1]).encode())


class Base(unittest.TestCase):
    def setUp(self):
        os.environ["OLYMPUS_HOME"] = self.home = tempfile.mkdtemp(); SAFE.clear(); google.LOGIN.clear(); google._short.clear(); tools.load()
        self.dl = pathlib.Path(tempfile.mkdtemp()); (self.dl / "Downloads").mkdir()
        for p in (mock.patch.object(vault, "put", lambda n, v: SAFE.__setitem__(n, json.loads(json.dumps(v)))), mock.patch.object(vault, "get", lambda n: SAFE.get(n)), mock.patch.object(vault, "drop", lambda n: SAFE.pop(n, None)), mock.patch.object(vault, "usable", lambda: True),
                  mock.patch.object(pathlib.Path, "home", lambda: self.dl), mock.patch.object(adapters, "WAITS", (0, 0, 0))): p.start(); self.addCleanup(p.stop)
        self.g = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Fake); self.g.answers, self.g.hits = {}, []; threading.Thread(target=self.g.serve_forever, args=(.01,), daemon=True).start(); self.addCleanup(self.g.server_close); self.addCleanup(self.g.shutdown)
        at = f"http://127.0.0.1:{self.g.server_port}"; p = mock.patch.dict(google.U, {k: f"{at}/{k}" for k in google.U}); p.start(); self.addCleanup(p.stop)
    def run_(self, name, **a): r = tools.call(name, a); self.assertTrue(r["ok"], r); return r
    def no(self, name, **a): r = tools.call(name, a); self.assertFalse(r["ok"], r); return r
    def signed(self, who="personal", parts=tuple(google.SCOPES)):
        SAFE[f"client:{who}"] = {"id": f"{who}.apps.googleusercontent.com", "secret": "s"}; SAFE[f"google:{who}"] = {"refresh": f"1//refresh-{who}", "parts": list(parts), "mail": f"{who}@me.example"}; A = self.g.answers
        A["/token"] = [(200, {"access_token": "ya29.short", "expires_in": 3600})]; A["/mail/profile"] = lambda q: (200, {"emailAddress": f"{who}@me.example", "historyId": "7"}); A["/calendar/users/me/calendarList"] = [(200, {"items": [{"id": "main", "summary": "Main", "primary": True}]})]; A["/revoke"] = [(200, {})]
        A["/mail/messages"] = [(200, {})]; A["/mail/history"] = [(200, {})]; A["/calendar/calendars/main/events"] = [(200, {"items": [], "nextSyncToken": "s1"})]
    def gev(self, id="e1", uid=None, start=None, **m): s = start or day(2); return {"id": id, "iCalUID": uid or f"{id}@google.com", "summary": "Call", "start": {"dateTime": iso(s)}, "end": {"dateTime": iso(s + dt.timedelta(hours=1))}, "status": "confirmed", "updated": iso(day(-1)), **m}
    def aev(self, uid="e1@google.com", start=None, **m): s = (start or day(2)).timestamp(); return {"uid": uid, "id": "L1", "title": "Call", "place": "", "start": s, "end": s + 3600, "day": False, "tz": "America/New_York", "origin": 0, "status": 0, "free": False, "updated": day(-3).timestamp(), "cal": "c1", "calendar": "Main", "kind": 1, "account": "Google", **m}
    def mac(self, *ev):
        with mock.patch.object(apple.sys, "platform", "darwin"), mock.patch.object(apple, "_run", lambda *a: {"events": list(ev)}): C.sync("apple-calendar")
    def events(self): return [e for e in store.find("event") if e["status"] != "cancelled"]


class Calendar(Base):
    def ics(self, body, name="x.ics"): return files.calendar(io.BytesIO(("BEGIN:VCALENDAR\r\n" + body.strip().replace("\n", "\r\n") + "\r\nEND:VCALENDAR").encode()), name, MAY, YEAR)
    def one(self, rule, start="20270302T100000", more=""): it, odd = self.ics(f"BEGIN:VEVENT\nUID:a\nDTSTART;TZID=America/New_York:{start}\nDURATION:PT1H\nRRULE:{rule}\n{more}SUMMARY:x\nEND:VEVENT"); return [e["start"] for _, e in it], odd

    @unittest.skipUnless(hasattr(time, "tzset"), "Windows cannot change its zone for one test")
    def test_repeats_keep_their_wall_clock_over_the_time_change(self):
        got, _ = self.one("FREQ=WEEKLY;COUNT=3", "20270305T100000"); self.assertEqual(["2027-03-05T10:00:00-05:00", "2027-03-12T10:00:00-05:00", "2027-03-19T10:00:00-04:00"], got)
        it, _ = self.ics("BEGIN:VEVENT\nUID:a\nDTSTART:20270312T100000\nDURATION:PT1H\nRRULE:FREQ=WEEKLY;COUNT=2\nEND:VEVENT"); self.assertEqual(["2027-03-12T10:00:00-05:00", "2027-03-19T10:00:00-04:00"], [e["start"] for _, e in it])
    def test_repeat_rules(self):
        d = lambda *a, **k: [x[5:10] for x in self.one(*a, **k)[0]]
        self.assertEqual(["01-26", "02-23", "03-30"], d("FREQ=MONTHLY;BYDAY=-1TU;COUNT=3", "20270126T100000")); self.assertEqual(["01-31", "03-31", "05-31"], d("FREQ=MONTHLY;COUNT=3", "20270131T100000")); self.assertEqual(["01-04", "01-06", "01-18", "01-20"], d("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE;COUNT=4", "20270104T100000"))
        self.assertEqual(["01-29", "02-26"], d("FREQ=MONTHLY;BYDAY=MO,TU,WE,TH,FR;BYSETPOS=-1;UNTIL=20270301T000000Z", "20270129T100000")); self.assertEqual(["11-25"], d("FREQ=YEARLY;BYMONTH=11;BYDAY=4TH", "20261126T100000")); self.assertEqual(["01-01", "01-03"], d("FREQ=DAILY;COUNT=3", "20270101T100000", more="EXDATE;TZID=America/New_York:20270102T100000\n"))
        got, odd = self.one("FREQ=HOURLY"); self.assertEqual((1, 1), (len(got), len(odd)))                       # what it cannot read it says
    def test_sample_file_moved_cancelled_all_day(self):
        it, odd = files.calendar(io.BytesIO((T.SAMPLES / "calendar.ics").read_bytes()), "calendar.ics", MAY, YEAR); e = {(x["title"], x["start"]): x for _, x in it}; self.assertEqual(([], 5), (odd, len(e)))
        m = next(x for x in e.values() if "moved" in x["title"]); self.assertEqual(("2027-03-16T11:00:00-07:00", "2027-03-16T10:00:00-04:00"), (m["start"], m["origin"])); f = next(x for x in e.values() if "fair" in x["title"]); self.assertEqual(("2027-01-10", "2027-01-12", False, "SAMPLE trade fair, two days"), (f["start"], f["end"], f["busy"], f["title"]))
    def test_one_event_from_apple_and_google(self):
        self.signed(); A = self.g.answers; p = "/calendar/calendars/main/events"; A[p] = [(200, {"items": [self.gev()], "nextSyncToken": "s1"})]
        C.sync("google-calendar:personal"); self.mac(self.aev()); ev = self.events(); self.assertEqual(1, len(ev)); self.assertEqual(["Apple Calendar", "Google Calendar (personal)"], self.run_("agenda_show", days=7)["events"][0]["from"]); self.assertEqual(1, C.pulse("apple-calendar")["kept"])
        A[p] = [(200, {"items": [self.gev(start=day(3), summary="Moved", updated=iso(day(0)))], "nextSyncToken": "s2"})]; C.sync("google-calendar:personal"); self.mac(self.aev()); now = self.events()                        # the Mac still shows the old time
        self.assertEqual((ev[0]["id"], "Moved", iso(day(3))), (now[0]["id"], now[0]["title"], now[0]["start"])); self.assertEqual(1, len(now)); self.assertEqual("s1", [q for u, q, _ in self.g.hits if u == p][-1]["syncToken"])
        A[p] = [(200, {"items": [{"id": "e1", "status": "cancelled"}], "nextSyncToken": "s3"})]; C.sync("google-calendar:personal"); self.assertEqual([], self.events()); self.mac(self.aev()); self.assertEqual([], self.events()); self.assertEqual(1, len(store.find("event")))
    def test_a_series_across_zones_and_a_moved_date(self):
        self.signed(); a, b = dt.datetime(2027, 3, 12, 15, tzinfo=UTC), dt.datetime(2027, 3, 19, 14, tzinfo=UTC); s = lambda n, o, st, **m: self.gev(f"r_{n}", "r@google.com", st, recurringEventId="r", originalStartTime={"dateTime": o}, **m)
        items = [s(1, "2027-03-12T10:00:00-05:00", a), s(2, "2027-03-19T07:00:00-07:00", b + dt.timedelta(hours=3))]                      # the second one was moved by three hours
        C.save("google-calendar:personal", [google.event(e, {"id": "main", "summary": "Main"}) for e in items]); C.save("apple-calendar", [apple.event(self.aev("r@google.com", a, origin=a.timestamp())), apple.event(self.aev("r@google.com/RID=836229600", b + dt.timedelta(hours=3), origin=b.timestamp()))])
        self.assertEqual(2, len(self.events())); self.assertTrue(all(len(e["seen"]) == 2 for e in self.events()))
    def test_all_day_and_what_vanishes_on_the_mac(self):
        t = dt.datetime.combine(dt.date.today() + dt.timedelta(3), dt.time()).timestamp(); self.mac(self.aev("h@x", id="L2", start=dt.datetime.fromtimestamp(t, UTC), end=t + 86399, day=True), self.aev()); e = next(e for e in self.events() if e["day"]); self.assertEqual((dt.date.today() + dt.timedelta(3)).isoformat(), e["start"]); self.assertEqual((dt.date.today() + dt.timedelta(4)).isoformat(), e["end"])
        self.mac(self.aev()); self.assertEqual(["Call"], [e["title"] for e in self.events()]); self.assertEqual(1, len(self.events()))
    def test_free_times_and_clashes(self):
        self.assertIn("not read a calendar", self.no("free_find", minutes=30)["say"]); a = dt.datetime.combine(dt.date.today() + dt.timedelta(1), dt.time(12)).astimezone()
        self.mac(self.aev("a", a), self.aev("b", a + dt.timedelta(minutes=30), id="L2", title="Other"), self.aev("c", a + dt.timedelta(hours=3), id="L3", free=True)); f = [x for x in self.run_("free_find", minutes=60, days=2, weekend=True)["free"] if x["start"][:10] == a.date().isoformat()]
        self.assertEqual([("09:00", "12:00"), ("13:30", "18:00")], [(x["start"][11:16], x["end"][11:16]) for x in f]); self.assertEqual(1, len(self.run_("clash_find")["clashes"])); r = self.run_("event_plan", title="Focus; deep", start=a.isoformat(), minutes=60); self.assertEqual(["Call", "Other"], r["clash"])
        back, _ = files.calendar(io.BytesIO(r["files"][0]["text"].encode()), "event.ics", dt.datetime.now(UTC), YEAR); self.assertEqual(("Focus; deep", a.timestamp()), (back[0][1]["title"], C.epoch(back[0][1]["start"])))
    def test_a_calendar_left_out(self):
        self.mac(self.aev()); self.run_("calendar_hide", connection="apple-calendar", calendar="c1", hide=True); self.assertEqual([], self.events()); self.mac(self.aev()); self.assertEqual([], self.events()); self.run_("calendar_hide", connection="apple-calendar", calendar="c1", hide=False); self.mac(self.aev()); self.assertEqual(1, len(self.events()))


class Google(Base):
    def browser(self, scope=None, email="personal@me.example", code="c0de", bad_state=False):
        seen = {}
        def open_(url):
            q = seen["q"] = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query))
            def token(f): seen["f"] = f; return 200, {"access_token": "ya29.first-key", "refresh_token": "1//long-lived-key", "expires_in": 3600, "scope": q["scope"] if scope is None else scope}
            self.g.answers |= {"/token": token, "/mail/profile": [(200, {"emailAddress": email, "historyId": "7"})]}
            def come_back():
                if bad_state:
                    try: urllib.request.urlopen(f"{q['redirect_uri']}/?code=evil&state=wrong", timeout=5)
                    except urllib.error.HTTPError as e: seen["evil"] = e.code
                urllib.request.urlopen(f"{q['redirect_uri']}/?{'code=' + code if code else 'error=access_denied'}&state={q['state']}", timeout=5).read()
            threading.Thread(target=come_back, daemon=True).start()
        return mock.patch.object(google.webbrowser, "open", open_), seen
    def login(self, who="personal", **k):
        p, seen = self.browser(**k)
        with p: r = self.run_("google_open", who=who); self.until(lambda: google.LOGIN[who]["state"] != "waiting"); return r, seen
    def until(self, f):
        for _ in range(200):
            if f(): return
            time.sleep(.03)
        self.fail("took too long")

    def test_sign_in_from_the_downloaded_file(self):
        self.assertIn("free Google client", self.no("google_open", who="personal")["say"]); self.signed(); SAFE.clear()
        (self.dl / "Downloads/client_secret_1.json").write_text(json.dumps({"installed": {"client_id": "abc.apps.googleusercontent.com", "client_secret": "GOCSPX-sample"}})); _, seen = self.login(bad_state=True); self.assertEqual(("ok", 404), (google.LOGIN["personal"]["state"], seen["evil"]))
        self.assertEqual(seen["q"]["code_challenge"], base64.urlsafe_b64encode(hashlib.sha256(seen["f"]["code_verifier"].encode()).digest()).rstrip(b"=").decode()); self.assertTrue(seen["q"]["redirect_uri"].startswith("http://127.0.0.1:")); self.assertTrue(all(s.endswith("readonly") for s in seen["q"]["scope"].split()))
        self.until(lambda: C.state("gmail:personal")[0] == "verified" and C.state("google-calendar:personal")[0] == "verified"); self.assertEqual("personal@me.example", C.pulse("gmail:personal")["account"]); self.assertEqual("needs sign-in", C.state("gmail:agency")[0]); self.until(lambda: not C._busy and C.pulse("google-contacts:personal").get("trouble"))
        raw = b"".join(p.read_bytes() for p in pathlib.Path(self.home).rglob("*") if p.is_file()); self.assertFalse([k for k in (b"ya29", b"1//long", b"GOCSPX") if k in raw])                  # no key in any file, log included
    def test_said_no_ticked_half_and_the_wrong_account(self):
        SAFE["client:personal"] = SAFE["client:agency"] = {"id": "x", "secret": "s"}; self.login(code=""); self.assertIn("did not give access", google.LOGIN["personal"]["say"]); self.assertNotIn("google:personal", SAFE)
        self.signed(); SAFE.pop("google:personal"); self.login(scope=" ".join(google.SCOPES["mail"])); self.assertEqual("needs sign-in", C.state("drive:personal")[0]); self.assertIn("not ticked", C.state("drive:personal")[1]); self.until(lambda: C.state("gmail:personal")[0] == "verified")
        self.login("agency"); self.assertIn("already use on the other side", google.LOGIN["agency"]["say"]); self.assertNotIn("google:agency", SAFE)
    def test_revoked_pauses_only_itself(self):
        self.signed(); C.sync("gmail:personal"); last = C.pulse("gmail:personal")["ok"]; self.mac(self.aev()); google._short.clear(); self.g.answers["/token"] = [(400, {"error": "invalid_grant"})]
        r = self.no("connection_sync", connection="gmail:personal"); self.assertIn("ended the sign-in", r["say"]); self.assertEqual("expired", C.state("gmail:personal")[0]); p = C.pulse("gmail:personal"); self.assertEqual((last, None), (p["ok"], p["next"]))
        ran = []
        with mock.patch.object(C, "sync", ran.append): C.sync_due(time.time() + 3600)
        self.assertIn("apple-calendar", ran); self.assertIn("weather", ran); self.assertFalse([i for i in ran if "personal" in i or "agency" in i]); self.assertEqual(1, len(self.run_("agenda_show", days=7)["events"]))
    def test_turned_off_one_by_one(self):
        self.signed(); C.sync("google-calendar:personal"); self.run_("connection_stop", connection="gmail:personal"); self.assertEqual("disconnected", C.state("gmail:personal")[0]); self.assertIn("turned off", self.no("connection_sync", connection="gmail:personal")["say"]); C.sync("google-calendar:personal"); self.assertIn("google:personal", SAFE)
        for p in ("google-calendar", "drive"): self.run_("connection_stop", connection=f"{p}:personal")
        self.assertIn("told to end", self.run_("connection_stop", connection="google-contacts:personal")["say"]); self.assertNotIn("google:personal", SAFE); self.assertEqual("1//refresh-personal", next(f for u, f, _ in self.g.hits if u == "/revoke")["token"]); self.run_("connection_resume", connection="gmail:personal"); self.assertEqual("needs sign-in", C.state("gmail:personal")[0])
    def test_busy_expired_key_old_bookmark_and_api_off(self):
        self.signed(); A = self.g.answers; p = "/calendar/calendars/main/events"; good = (200, {"items": [self.gev()], "nextSyncToken": "s1"}); A[p] = [(429, {}, {"Retry-After": "0"}), (503, {}), good]; C.sync("google-calendar:personal"); self.assertEqual(1, len(self.events()))
        A[p] = [(401, {}), good]; C.sync("google-calendar:personal"); self.assertEqual(2, sum(u == "/token" for u, _, _ in self.g.hits)); A[p] = [(410, {}), (200, {"items": [self.gev("e2")], "nextSyncToken": "s9"})]; C.sync("google-calendar:personal"); self.assertEqual(["e2@google.com"], [e["uid"] for e in self.events()]); self.assertEqual("s9", C.pulse("google-calendar:personal")["since"]["cals"]["main"])
        A[p] = [(403, {"error": {"details": [{"reason": "SERVICE_DISABLED"}]}})]; self.assertIn("Turn on the Google Calendar API", self.no("connection_sync", connection="google-calendar:personal")["say"]); self.assertEqual(1, len(self.events()))
    def test_stopped_in_the_middle_and_run_again(self):
        self.signed(); p = "/calendar/calendars/main/events"; self.g.answers[p] = [(200, {"items": [self.gev("e1")], "nextPageToken": "2"}), (500, {}), (500, {}), (500, {}), (500, {}), (200, {"items": [self.gev("e1")], "nextPageToken": "2"}), (200, {"items": [self.gev("e2")], "nextSyncToken": "s1"})]
        self.no("connection_sync", connection="google-calendar:personal"); self.assertEqual((1, None, "error"), (len(self.events()), C.pulse("google-calendar:personal").get("since"), C.state("google-calendar:personal")[0])); self.run_("connection_sync", connection="google-calendar:personal"); self.assertEqual(2, len(self.events())); self.assertEqual(2, len(store.find("event")))
    def test_a_key_never_follows_a_redirect(self):
        self.signed(); self.g.answers["/mail/profile"] = [(302, {}, {"Location": f"http://127.0.0.1:{self.g.server_port}/thief"})]; self.no("connection_check", connection="gmail:personal"); self.assertFalse([u for u, _, _ in self.g.hits if u == "/thief"])
    def test_drive_and_contacts(self):
        self.signed(); A = self.g.answers; f = {"id": "d1", "name": "Offer", "mimeType": "application/vnd.google-apps.document", "webViewLink": "https://docs.example/d1"}; A |= {"/drive/changes/startPageToken": [(200, {"startPageToken": "5"})], "/drive/files": [(200, {"files": [f]})], "/drive/changes": [(200, {"changes": [{"fileId": "d1", "removed": True}], "newStartPageToken": "6"})]}
        C.sync("drive:personal"); self.assertEqual(["Offer"], [x["title"] for x in store.find("file")]); C.sync("drive:personal"); self.assertEqual([], store.find("file")); self.assertEqual("6", C.pulse("drive:personal")["since"])
        A["/contacts/people/me/connections"] = lambda q: (400, {"error": {"details": [{"reason": "EXPIRED_SYNC_TOKEN"}]}}) if "syncToken" in q else (200, {"connections": [{"resourceName": "people/1", "names": [{"displayName": "Sam Sample"}], "emailAddresses": [{"value": "Sam@oakbakery.example"}]}], "nextSyncToken": "c1"}); C.sync("google-contacts:personal"); C.sync("google-contacts:personal"); self.assertEqual(1, len(store.find("contact")))


class Mail(Base):
    def put(self, name, text): (self.dl / "Downloads" / name).write_bytes(text if isinstance(text, bytes) else text.encode()); return name
    def eml(self, mid="<m1@oak.example>", frm="Sam Sample <sam@oakbakery.example>", to="me@agency.example", text="Could you send a quote?", refs="", at="Tue, 29 Dec 2026 15:04:00 -0500", subject="New website", more=""): return f"Message-ID: {mid}\nDate: {at}\nFrom: {frm}\nTo: {to}\nSubject: {subject}\n{f'References: {refs}' + chr(10) if refs else ''}{more}\n{text}\n"
    def all(self, *k): return [len(store.find(x)) for x in k]

    def test_a_client_request_twice_is_one_of_everything(self):
        p = store.put("project", {"title": "Oak site", "email": "sam@oakbakery.example"}, client="Oak Bakery"); shutil.copy(T.SAMPLES / "client-request.eml", self.dl / "Downloads/r.eml")
        for n in (1, 0): self.assertEqual(n, self.run_("export_read", file="r.eml", who="agency")["got"]["mail"]); t = store.find("thread")[0]; self.run_("reply_write", thread=t["id"])
        self.assertEqual([1, 1, 1, 1, 1], self.all("thread", "contact", "task", "draft", "file")); self.assertEqual({"project", "contact", "file", "task", "draft"}, {r["kind"] for r in store.linked(t["id"])}); self.assertIn(p["id"], [r["id"] for r in store.linked(t["id"])]); self.assertEqual("Oak Bakery", store.find("draft")[0]["for"]); self.assertEqual("limited", C.state("gmail:agency")[0]); self.assertIn("Gmail (agency)", [n for t in C.to_do() if t["connect"] for n in t["opens"]])
        k = store.find("task")[0]; self.assertEqual(("Agency", "open"), (k["room"], k["status"])); store.put("task", {"status": "done"}, id=k["id"], by="owner"); self.run_("export_read", file="r.eml", who="agency"); self.assertEqual("done", store.find("task")[0]["status"]); self.assertEqual(1, self.all("task")[0])
        d = store.find("draft")[0]; store.put("draft", {"body": "My own words"}, id=d["id"], by="owner"); r = self.run_("reply_write", thread=t["id"], text="other"); self.assertEqual("My own words", r["body"]); self.assertIn("your words stay", r["say"])
    def test_the_export_and_the_live_mailbox_meet(self):
        self.put("a.mbox", "From x\n" + self.eml() + "\nFrom y\n" + self.eml("<ad@shop.example>", "Shop <no-reply@shop.example>", more="List-Unsubscribe: <x>\n", text="Sale? >From now", subject="Sale")); self.run_("export_read", file="a.mbox", who="personal"); self.assertEqual([2, 1, 1], self.all("thread", "contact", "task"))
        self.signed(); h = lambda **k: {"headers": [{"name": n.replace("_", "-"), "value": v} for n, v in k.items()]}; A = self.g.answers; A["/mail/messages"] = lambda q: (200, {"messages": [{"id": "g1"}] if "inbox" in q["q"] else [{"id": "g2"}]}); ms = str(int(dt.datetime(2026, 12, 29, 20, 4, tzinfo=UTC).timestamp() * 1000))
        A["/mail/messages/g1"] = [(200, {"id": "g1", "threadId": "t9", "internalDate": ms, "snippet": "Could you send a quote?", "labelIds": ["INBOX"], "payload": h(From="Sam Sample <sam@oakbakery.example>", To="me@x.example", Subject="New website", Message_ID="<m1@oak.example>")})]
        A["/mail/messages/g2"] = [(200, {"id": "g2", "threadId": "t9", "internalDate": str(int(ms) + 9000), "snippet": "Here it is", "labelIds": ["SENT"], "payload": h(From="personal@me.example", To="sam@oakbakery.example", Subject="Re: New website", Message_ID="<m2@me.example>", References="<m1@oak.example>")})]
        C.sync("gmail:personal"); self.assertEqual([2, 1, 1], self.all("thread", "contact", "task")); t = next(t for t in store.find("thread") if t["title"] == "New website"); self.assertEqual(("waiting for them", 2, "done"), (t["state"], len(t["msgs"]), store.find("task")[0]["status"])); self.assertIn("t9", t["link"])
        self.put("b.eml", self.eml("<m3@oak.example>", refs="<m1@oak.example> <m2@me.example>", at="Wed, 30 Dec 2026 09:00:00 -0500", text="Can you call me?")); self.run_("export_read", file="b.eml"); self.assertEqual(1, len(store.find("task", status="open"))); self.assertEqual(3, len(store.get(t["id"])["msgs"]))
    def test_a_late_message_joins_two_halves_and_mailboxes_stay_apart(self):
        for i, (m, r) in enumerate((("<a@x>", ""), ("<c@x>", "<b@x>"), ("<b@x>", "<a@x>"))): self.put(f"{i}.eml", self.eml(m, refs=r)); self.run_("export_read", file=f"{i}.eml")
        self.assertEqual([1, 1], self.all("thread", "contact")); self.assertEqual(1, len(store.find("task", status="open"))); self.assertEqual(3, len(store.find("thread")[0]["msgs"])); self.run_("export_read", file="0.eml", who="agency"); self.assertEqual([2, 2], self.all("thread", "contact")); self.assertEqual({"personal", "agency"}, {c["book"] for c in store.find("contact")})
    def test_leave_me_alone_is_kept(self):
        self.put("a.eml", self.eml()); self.put("b.eml", self.eml("<m2@oak.example>", refs="<m1@oak.example>", at="Wed, 30 Dec 2026 09:00:00 -0500", text="Please remove me from your list.")); self.run_("export_read", file="a.eml"); self.run_("export_read", file="b.eml"); t = store.find("thread")[0]
        self.assertEqual(("leave alone", True, "done"), (t["state"], store.find("contact")[0]["optout"], store.find("task")[0]["status"])); self.assertIn("not to be contacted", self.no("reply_write", thread=t["id"])["say"])
    def test_files_only_from_downloads(self):
        for f in ("../secret.eml", "/etc/passwd", "nothing.ics"): self.no("export_read", file=f)
        (self.dl / "secret.eml").write_text(self.eml()); (self.dl / "Downloads/link.eml").symlink_to(self.dl / "secret.eml"); self.no("export_read", file="link.eml"); self.assertEqual([], self.run_("export_list")["files"]); self.assertEqual([], [t for t in tools.TOOLS if t in ("mail_send", "post_send", "event_invite")])
    def test_same_person_by_mail_or_phone_with_name(self):
        shutil.copy(T.SAMPLES / "contacts.vcf", self.dl / "Downloads/c.vcf"); self.assertEqual(2, self.run_("export_read", file="c.vcf")["got"]["contacts"]); self.assertEqual(0, self.run_("export_read", file="c.vcf")["got"]["contacts"]); C.person({"name": "kim sample", "phones": ["212-555-0143"], "emails": ["kim@x.example"]}, "personal", "real"); self.assertEqual(2, self.all("contact")[0])
        C.person({"name": "Someone Else", "phones": ["212-555-0143"]}, "personal", "real"); self.assertEqual(3, self.all("contact")[0]); self.assertEqual("phone", self.run_("contact_compare")["pairs"][0]["same"])


class Social(Base):
    def test_a_draft_never_reaches_the_wrong_account(self):
        add = lambda **k: self.run_("social_add", **k)["account"]; mine = add(platform="x", handle="me", use="business"); oak = add(platform="instagram", handle="@Oak", use="client", client="Oak"); elm = add(platform="instagram", handle="@Elm", use="client", client="Elm"); self.assertIn("someone else", self.no("social_add", platform="instagram", handle="oak", use="client", client="Elm")["say"])
        self.assertIn("different owners", self.no("post_write", accounts=[oak, elm], text="Hi", campaign="Spring")["say"]); self.assertIn("280", self.no("post_write", accounts=[mine], text="a" * 281, campaign="Spring")["say"]); self.run_("post_write", accounts=[mine], text="a" * 250 + " https://long.example/" + "b" * 90, campaign="Spring")
        for t in ("One", "Two"): self.run_("post_write", accounts=[oak], text=t, campaign="Spring", when="2027-01-04T09:00")
        self.run_("post_write", accounts=[elm], text="=Elm only", campaign="Spring"); self.assertEqual([("Two", "planned", "Oak")], [(p["text"], p["status"], store.get(p["id"])["client"]) for p in self.run_("post_list", client="Oak")["posts"]])
        r = self.run_("post_export", client="Oak"); body = "".join(f["text"] for f in r["files"]); self.assertIn("POST AS: Instagram @Oak", body); self.assertNotIn("Elm", body); self.assertEqual(3, len(list(pathlib.Path(r["folder"]).iterdir()))); self.assertIn("'=Elm only", self.run_("post_export", client="Elm")["files"][0]["text"])
        store.put("account", {"handle": "@other"}, id=oak, by="owner"); self.assertIn("changed since", self.no("post_export", client="Oak")["say"]); self.assertEqual("exported", self.run_("post_list", client="Elm")["posts"][0]["status"])


class Rest(Base):
    def test_money(self):
        f = self.dl / "Downloads/p.csv"; shutil.copy(T.SAMPLES / "payments.csv", f); self.assertIn("Which account", self.no("export_read", file="p.csv")["say"]); r = lambda a="Checking": self.run_("export_read", file="p.csv", account=a)["got"]["money"]; self.assertEqual((4, 0), (r(), r("checking "))); self.assertEqual(4, r("Card"))
        f.write_text("Date,Description,Amount,Status\n12/31/2026,SAMPLE software,-20.00,Settled\n"); self.assertEqual(1, r()); self.assertEqual(8, len(store.find("payment"))); s = self.run_("payments_sum", month="2026-12")["sums"]["USD"]; self.assertEqual((240000, -1800 - 2000, -2000), (s["in"], s["out"], s["pending"]))
        g = lambda t: files.money(io.BytesIO(t.encode()), "x")[0]; self.assertEqual([("2026-12-31", -1250), ("2026-12-02", 300)], [(m["date"], m["cents"]) for _, m in g("Bank of Sample\n\nPosted Date;Debit;Credit;Memo\n31/12/2026;12,50;;a\n02/12/2026;;3;b".replace("12,50", "12.50"))]); self.assertRaises(Refused, g, "a,b\n1,2")
    def test_samples_stay_apart(self):
        r = self.run_("samples_try"); self.assertEqual(0, r["second"]); self.assertEqual([], [x for k in ("event", "thread", "task", "payment", "contact", "file") for x in store.find(k, scope="real")]); self.assertTrue(store.find("event", scope="sample")); rows = {x["id"]: x for x in self.run_("connection_list")["rows"]}; self.assertEqual(("sample", "tested"), (rows["gmail:agency"]["state"], rows["gmail:agency"]["live"])); self.assertEqual("available", rows["money"]["state"] if rows["money"]["live"] == "off" else "available")
    @unittest.skipIf(os.name == "nt", "Apple only")
    def test_mac_reminders_notes_and_permission(self):
        rows = [{"id": "r1", "title": "Buy film", "due": 0, "updated": 1, "list": "Home"}, {"id": "r2", "title": "Call", "due": 0, "updated": 1, "list": "Home"}]
        with mock.patch.object(apple.sys, "platform", "darwin"):
            with mock.patch.object(apple, "_run", lambda *a: {"rows": rows}): C.sync("reminders"); C.sync("reminders"); self.assertEqual(2, len(store.find("task", status="open"))); rows.pop(); C.sync("reminders"); self.assertEqual(["Buy film"], [t["title"] for t in store.find("task", status="open")]); C.sync("notes"); self.assertNotIn("text", store.find("note")[0])
            with mock.patch.object(apple.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "execution error: Not authorized to send Apple events to Reminders. (-1743)")): self.assertIn("System Settings", self.no("connection_sync", connection="reminders")["say"]); self.assertEqual("expired", C.state("reminders")[0]); self.assertEqual(1, len(store.find("task", status="open")))
    def test_stop_switch_and_unknown_names(self):
        self.no("connection_check", connection="nope"); self.assertIn("Which one", self.no("connection_stop", connection="gmail")["say"]); self.assertIn("Gmail (agency) is off", self.run_("connection_stop", connection="my agency gmail")["say"]); store.meta("stop", True); self.assertEqual("stopped", self.no("connection_sync")["kind"]); store.meta("stop", None); self.assertEqual("available", C.state("weather")[0])
    def test_his_words_find_the_tool_and_reading_goes_on_by_itself(self):
        for say, want in (("What's on my calendar tomorrow?", ("agenda_show", {"day": "tomorrow"})), ("when am I free for 45 minutes", ("free_find", {"minutes": 45})), ("show my connections", ("connection_list", {})), ("connect my agency google", ("google_open", {"who": "agency"})), ("disconnect my gmail personal", ("connection_stop", {"connection": "my gmail personal"})), ("sync apple calendar", ("connection_sync", {"connection": "apple calendar"})), ("search my mail for the oak quote", ("mail_find", {"words": "the oak quote"}))): self.assertEqual(want, tools.match(say))
        self.assertEqual([], store.find("schedule", asked="connection_sync:hour")); self.mac(self.aev()); self.mac(self.aev()); s = store.find("schedule", asked="connection_sync:hour"); self.assertEqual(1, len(s)); self.assertEqual(1, len(self.run_("agenda_show", day="tomorrow", days=3)["events"]))
    def test_a_sign_in_alone_is_not_proof(self):
        self.signed(); self.assertEqual("authorized", C.state("gmail:personal")[0]); C.check("gmail:personal"); self.assertEqual("verified", C.state("gmail:personal")[0]); C.pulse("gmail:personal", ok=time.time() - 3 * 86400); self.assertEqual("authorized", C.state("gmail:personal")[0])
        todo = self.run_("connection_list")["todo"]; self.assertEqual("Say Allow on your Mac", todo[0]["title"]); self.assertEqual(4, len(next(t for t in todo if "agency" in t["title"])["opens"])); self.assertEqual(sorted((t["unlock"] for t in todo), reverse=True), [t["unlock"] for t in todo])
    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_mac_scripts_are_valid(self):
        for s in (apple.CALENDAR, apple.REMINDERS, apple.NOTES, apple.CONTACTS): self.assertEqual("", subprocess.run(["node", "-e", "new Function(require('fs').readFileSync(0,'utf8'))"], input=s, capture_output=True, text=True).stderr)
    def test_the_mac_safe_place_never_shows_the_key(self):
        seen = []
        with mock.patch.object(subprocess, "run", lambda a, **k: seen.append((a, k.get("input"))) or subprocess.CompletedProcess(a, 0, "", "")): vault._mac('add-generic-password -X 00')
        self.assertEqual((["/usr/bin/security", "-i"], "add-generic-password -X 00\n"), seen[0])


if __name__ == "__main__": unittest.main()
