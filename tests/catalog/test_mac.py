"""Mac workspace: J121-J140 of the catalog, on a pretend Mac (tests/pretend_mac.py). What a real Mac answers was not seen here: docs/os/queue/needs.json says how he tries it."""
import datetime as dt, time
from unittest import mock
from tests import pretend_mac
from tests.catalog.kit import Case, ai, get, run, say, yes
from core import context, missions, store, tools_mac, tools_small as small


class Mac(Case):
    def setUp(self): super().setUp(); self.mac = pretend_mac.on(self)
    def later(self, s): t = time.time() + s; p = mock.patch("time.time", lambda: t); p.start(); self.addCleanup(p.stop)

    def test_J131_normal(self):
        store.put("project", {"title": "Agency", "status": "active", "alias": "agency"}); r = self.ok(say("Start a 45-minute agency sprint"), "45 minutes", "First: Send Maya the mobile preview"); f = tools_mac.focus(); self.assertEqual((45, "Agency sprint"), (f["minutes"], f["title"])); self.assertIn(self.w["task"]["id"], [x["id"] for x in store.linked(f["id"])])
    def test_J131_edge(self):
        say("Start a 20 minute research sprint"); r = say("Start a 45-minute agency sprint"); self.assertFalse(r["ok"]); self.assertIn("Research sprint is still running", r["say"]); self.assertEqual("Research sprint", tools_mac.focus()["title"])
        self.ok(say("yes")); self.assertEqual("Agency sprint", tools_mac.focus()["title"]); self.assertEqual(1, len(get("event", what="focus", status="running")))
    def test_J132_normal(self): say("Start a 45-minute agency sprint"); a = tools_mac.focus()["ends"]; self.ok(say("Add five minutes to this session"), "50 minutes left"); f = tools_mac.focus(); self.assertAlmostEqual(300, f["ends"] - a, delta=1); self.assertEqual(50, f["minutes"])
    def test_J132_edge(self):
        say("Start a 45-minute agency sprint"); id = tools_mac.focus()["id"]; self.later(45 * 60 + 5); r = say("Add five minutes to this session"); self.assertFalse(r["ok"]); self.assertIn("ended at", r["say"]); self.assertEqual("done", store.get(id)["status"]); self.ok(say("yes")); f = tools_mac.focus(); self.assertNotEqual(id, f["id"]); self.assertEqual(5, f["minutes"])
    def test_J133_normal(self):
        store.meta("project_now", self.w["project"]["id"]); say("Start a 45-minute agency sprint"); self.ok(say("Pause while I take a call"), "paused with 45 minutes left"); self.assertIsNone(tools_mac.focus()); self.assertEqual(self.w["project"]["id"], small.held()["project"]); store.meta("project_now", None)
        self.ok(say("I'm back from the call"), "goes on"); self.assertEqual(self.w["project"]["id"], context.project()["id"]); self.assertAlmostEqual(2700, tools_mac.focus()["ends"] - time.time(), delta=2)
    def test_J133_edge(self): say("Start a 45-minute agency sprint"); say("Pause while I take a call"); self.later(4 * 3600); self.boot(); missions.tick(); self.assertAlmostEqual(2700, small.held()["left"], delta=2); self.ok(say("Resume the session"), "45 minutes"); self.assertAlmostEqual(2700, tools_mac.focus()["ends"] - time.time(), delta=2)
    def test_J134_normal(self): self.ok(say("Pause my current music"), "Paused: Blue Hour"); self.assertEqual("paused", self.mac.play[0]["state"]); self.ok(say("Play the music again")); self.assertEqual("playing", self.mac.play[0]["state"])
    def test_J134_edge(self): self.mac.play.clear(); r = say("Pause my current music"); self.assertFalse(r["ok"]); self.assertIn("No music app is open", r["say"]); self.assertEqual([], self.mac.opened)
    def test_J135_normal(self): self.ok(say("What am I listening to"), "Blue Hour by The Invented Band", "Evening", "Spotify")
    def test_J135_edge(self):
        for t in ("Unknown Title", "", "Connecting…", "Track 01"): self.mac.play[0]["track"] = {"title": t, "artist": "Unknown Artist", "album": ""}; r = self.ok(say("What am I listening to"), "no real title"); self.assertFalse(r["known"])
    def test_J136_normal(self): say("Start a 45-minute agency sprint"); r = self.ok(say("Can I finish this session on battery"), "62 percent", "3 hours and 10 minutes", "Enough for the 45 minutes"); self.mac.batt["left"] = 40; self.assertIn("plug it in", say("Can I finish this session on battery")["say"]); self.mac.batt["left"] = None; r = say("Can I finish this session on battery"); self.assertIn("no estimate", r["say"]); self.assertIsNone(r["enough"])
    def test_J136_edge(self): self.mac.batt = {"percent": 41, "charging": True, "left": None}; say("Start a 45-minute agency sprint"); self.ok(say("Can I finish this session on battery"), "41 percent, charging", "plugged in")

    # ---- R06: small commands at once, without an AI
    def test_small_commands_need_no_ai(self):
        def boom(q): raise AssertionError("asked an AI: " + q)
        ai(boom, self); self.ok(say("What time is it?"), dt.datetime.now().strftime("%A")); self.assertIn("London", say("What time is it in London?")["say"]); r = self.ok(say("Set a timer for 5 minutes"), "5 minutes"); self.assertAlmostEqual(300, r["ends"] - time.time(), delta=1); self.ok(say("How long is left on the timer?"), "left"); self.ok(say("Stop the timer"), "stopped"); self.assertEqual([], small.timers())
        self.ok(say("Volume to 30"), "30 percent"); self.assertEqual(30, self.mac.vol["level"]); self.ok(say("Turn it up"), "42"); self.ok(say("Mute"), "off"); self.assertTrue(self.mac.vol["muted"]); self.ok(say("Stop the music"), "Paused"); self.ok(say("Jarvis, thank you")); self.ok(say("Good evening")); self.ok(say("Never mind")); self.ok(say("What can you do?"), "Remind me tomorrow")
    def test_a_timer_rings_once_also_after_a_restart(self):
        say("Set an egg timer for 5 minutes"); self.assertEqual("egg", small.timers()[0]["title"]); self.later(301); small.ring(); small.ring(); L = [l["what"] for l in store.logs(limit=50) if l["level"] == "tell"]; self.assertEqual(["egg is over: 5 minutes."], L); self.assertEqual([], small.timers())
        say("Set a timer for 1 minute and 30 seconds"); self.later(900); self.boot(); missions.tick(); self.assertIn("I was not running then", [l["what"] for l in store.logs(limit=50) if l["level"] == "tell"][-1])
    def test_how_long_words_are(self):
        for t, s in (("an hour and a half", 5400), ("half an hour", 1800), ("2 minutes 30 seconds", 150), ("twenty minutes", 1200), ("1.5 hours", 5400), ("a minute", 60), ("ten", 0)): self.assertEqual(s, small.secs(t), t)


class Desk(Case):
    def setUp(self): super().setUp(); context.given({}); store.meta("folders", [str(self.w["folder"])]); self.mac = pretend_mac.on(self); self.at = lambda t: next((w["x"], w["y"], w["w"], w["h"]) for w in self.mac.L if w["title"].startswith(t)); self.win = lambda t: next(w for w in self.mac.L if w["title"].startswith(t))
    def file(self, name, text="x", **k): p = self.w["folder"] / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(text) if isinstance(text, bytes) else p.write_text(text); from core import search; search.index(True); return next(r for r in store.find("file", limit=500) if r.get("path") == str(p))

    def test_J121_normal(self):
        self.mac.L = [w for w in self.mac.L if w["app"] != "Pages"]; self.mac.P = self.mac.P[1:]; r = say("Open my writing app"); self.assertEqual("which", r["kind"]); self.assertIn("Pages or TextEdit", r["say"]); self.assertEqual([], self.mac.opened); self.ok(say("Pages"), "Opening Pages"); self.assertTrue(next(w for w in self.mac.L if w["app"] == "Pages")["front"])
        self.mac.opened.clear(); self.ok(say("Open my writing app"), "Pages"); self.assertEqual(1, len(self.mac.opened))                     # it remembers
    def test_J121_edge(self): store.meta("apps.mine", {"writing": "Notes"}); n = len(self.mac.L); self.ok(say("Open my writing app"), "Notes was open already"); self.assertEqual(n, len(self.mac.L)); self.assertTrue(self.win("Call notes")["front"]); self.assertFalse(self.win("Call notes")["min"])
    def test_J122_normal(self): self.file("Garden site/quote.docx", b"PK\x03\x04"); say("find quote"); r = self.ok(say("Which editors can open this file"), "TextEdit and Pages", "Pages opens it when you click"); self.assertNotIn("Old Editor", r["say"])
    def test_J122_edge(self):
        r = self.file("Garden site/README", "plain words"); context.keep(things=[{"id": r["id"], "kind": "file", "title": "README"}]); self.ok(say("Which editors can open this file"), "no ending", "plain text", "TextEdit"); r = self.file("Garden site/blob", b"\0\1\2"); context.keep(things=[{"id": r["id"], "kind": "file", "title": "blob"}]); a = self.ok(say("Which editors can open this file"), "not plain text"); self.assertEqual([], a["items"])
    def test_J123_normal(self): self.win("Garden proposal")["front"] = False; self.ok(say("Bring the client proposal forward"), "Garden proposal is in front"); self.assertTrue(self.win("Garden proposal")["front"])
    def test_J123_edge(self):
        self.mac.L[0]["front"] = False; self.mac.L[0]["doc"] = "file:///Users/x/Work/Garden/p.pages"; self.mac.L.append({**self.mac.L[0], "x": 700, "doc": "file:///Users/x/Work/Lund/p.pages"}); r = say("Bring the client proposal forward"); self.assertEqual("which", r["kind"]); self.assertIn("from Lund", r["say"]); self.assertFalse(any(w["front"] for w in self.mac.L if w["title"] == "Garden proposal"))
        self.ok(say("the second one")); self.assertEqual([False, True], [w["front"] for w in self.mac.L if w["title"] == "Garden proposal"])
    def test_J124_normal(self):
        self.mac.L.pop(); r = self.ok(say("Group these windows for a client call"), "side by side", "kept as client call"); self.assertEqual((0, 25, 720, 850), self.at("Garden")); self.assertEqual((720, 25, 720, 850), self.at("Website"))
        self.win("Garden").update(x=5, y=5, w=300, h=300); self.ok(say("Group these windows for a client call"), "where you keep them"); self.assertEqual((0, 25, 720, 850), self.at("Garden"))
    def test_J124_edge(self): self.ok(say("Group these windows for a client call"), "Call notes was put down, so I brought it up"); self.assertFalse(self.win("Call notes")["min"]); self.assertEqual((720, 450, 720, 425), self.at("Call notes"))
    def test_J125_normal(self): self.ok(say("Move the preview to my second display"), "on Studio Display"); x, y, w, h = self.at("Website"); self.assertTrue(1440 <= x and x + w <= 4000 and 0 <= y and y + h <= 1400); self.win("Website").update(w=5000, h=3000); say("Move the preview to my second display"); self.assertEqual((1440, 0, 2560, 1400), self.at("Website"))
    def test_J125_edge(self):
        was = self.at("Website"); D = self.mac.D; self.mac.D = D[:1]; r = say("Move the preview to my second display"); self.assertFalse(r["ok"]); self.assertIn("No second display is connected", r["say"]); self.assertEqual(was, self.at("Website"))
        n = iter([D, D[:1], D[:1]]); self.mac.displays = lambda: next(n); self.ok(say("Move the preview to my second display"), "unplugged just now"); self.assertLess(self.at("Website")[0], 1440)
    def test_J126_normal(self): was = [dict(w) for w in self.mac.L]; say("Group these windows for a client call"); self.boot(); self.ok(say("Put my workspace back as it was"), "3 windows back"); self.assertEqual([{k: w[k] for k in "xywh"} for w in was if not w["min"]], [{k: w[k] for k in "xywh"} for w in self.mac.L[:2]]); self.assertTrue(self.win("Call notes")["min"])
    def test_J126_edge(self): say("Group these windows for a client call"); self.mac.L = [w for w in self.mac.L if w["app"] != "Pages"]; r = self.ok(say("Put my workspace back as it was"), "Not open any more", "Pages"); self.assertEqual((0, 30, 1000, 800), self.at("Website")); self.assertEqual([], self.mac.opened)
    def test_J127_normal(self):
        seen = []; from core import brain
        with mock.patch.object(brain, "ask", lambda q, agent="jarvis", context=None: seen.append((q, context)) or {"say": "It means: pay half first.", "route": "claude", "sources": []}):
            context.given({"selection": {"text": "50% at the start", "app": "Preview"}}); self.ok(say("Explain this highlighted paragraph"), "pay half first"); self.assertEqual("50% at the start", seen[-1][1]["data"]); context.given({})
            self.mac.mark = {"app": "Notes", "text": "Two revision rounds"}; r = say("Explain this highlighted paragraph"); self.assertIn("May I read what you mark in Notes", r["say"]); self.assertEqual(1, len(seen)); self.ok(say("yes")); self.assertEqual("Two revision rounds", seen[-1][1]["data"]); self.ok(say("Summarize the marked text")); self.assertEqual(3, len(seen))
    def test_J127_edge(self):
        ai(lambda q: self.fail("asked an AI"), self); r = say("Explain this highlighted paragraph"); self.assertFalse(r["ok"]); self.assertIn("Nothing is marked", r["say"])
    def png(self, n="Screenshot layout.png"):
        from tests.catalog.test_files import png as make
        return self.file(n, make(40, 30))
    def look_(self, d):
        from core import tools_voice; seen = []; p = mock.patch.object(tools_voice, "see", lambda prompt, images: seen.append((prompt, images)) or d); p.start(); self.addCleanup(p.stop); return seen
    def test_J128_normal(self):
        f = self.png(); seen = self.look_({"seen": "A menu page", "problems": [{"part": "Order button", "what": "is cut off at the right edge", "where": [70, 80, 100, 95], "fix": "make the row wrap", "sure": True}], "private": []}); r = say("What is wrong with this layout"); self.assertEqual("waiting", r["kind"]); self.assertIn("Screenshot layout.png", r["say"]); self.assertEqual([], seen)
        r = self.ok(yes(r), "Order button is cut off at the right edge", "make the row wrap", "bottom right"); self.assertEqual(1, len(seen[0][1])); self.assertEqual([70, 80, 100, 95], r["problems"][0]["where"])
    def test_J128_edge(self):
        self.png(); self.look_({"seen": "A client list with maya@garden.example and 555-0101", "problems": [{"part": "Row for maya@garden.example", "what": "the text overlaps card 4111 1111 1111 1111", "where": None, "sure": True}], "private": ["an email address", "a card number"]}); r = say("What is wrong with this layout"); self.assertIn("goes to Claude", r["say"]); r = self.ok(yes(r), "shows private things: an email address, a card number"); t = str(r) + str(get("reading")); self.assertNotIn("maya@garden", t); self.assertNotIn("4111", t); self.assertNotIn("555-0101", t); self.assertIn("overlaps", r["say"])
    def test_J129_normal(self):
        self.mac.paste = {"text": "Notes from today:\n- call the printer\n- [x] send the logo\n1. book the photographer\nThe weather was nice. We need to update the menu page.\n"}; r = self.ok(say("Make a checklist from what I pasted"), "3 things", "Call the printer", "Update the menu page"); self.assertNotIn("send the logo", r["say"].lower()); n = len(get("task")); self.assertFalse([1 for k in ("note", "draft", "memory") for x in get(k) if "photographer" in str(x)])
        self.ok(say("yes"), "3 tasks added"); self.assertEqual(n + 3, len(get("task")))
    def test_J129_edge(self): self.mac.paste = {"image": b"\x89PNG"}; r = say("Make a checklist from what I pasted"); self.assertFalse(r["ok"]); self.assertIn("picture, not text", r["say"]); self.mac.paste = {}; self.assertIn("Nothing is pasted", say("Make a checklist from what I pasted")["say"])
    def test_J130_normal(self): g = self.w["folder"] / "Garden site"; a = self.file("Garden site/photo.png", b"\x89PNG"); context.given({"files": [str(g / "Proposal v1.md"), a["id"]]}); r = self.ok(say("What can you do with these files"), "Proposal v1.md (text)", "photo.png (picture)", "read a receipt"); self.assertEqual(2, len(r["items"]))
    def test_J130_edge(self): g = self.w["folder"] / "Garden site"; context.given({"files": [str(g), str(g / "notes.txt"), "/etc/passwd"]}); r = self.ok(say("What can you do with these files"), "Garden site (folder)", "notes.txt (text)", "outside your approved folders"); self.assertEqual(["folder", "text"], [x["kind"] for x in r["items"]]); self.assertNotIn("passwd", r["say"])
    def test_J138_normal(self): f = self.file("Garden site/budget.csv", "a,b\n1,2\n"); t = self.w["task"]; store.link(f["id"], t["id"], "in"); context.keep(things=[{"id": t["id"], "kind": "task", "title": t["title"]}]); self.ok(say("Open the relevant spreadsheet"), "budget.csv", "Send Maya the mobile preview"); self.assertTrue(self.mac.opened[0][0].endswith("budget.csv"))
    def test_J138_edge(self):
        f = self.file("Garden site/budget.csv", "a,b\n1,2\n"); t = self.w["task"]; store.link(f["id"], t["id"], "in"); context.keep(things=[{"id": t["id"], "kind": "task", "title": t["title"]}]); p = self.w["folder"] / "Garden site/budget.csv"; p.rename(p.with_name("budget 2027.csv")); self.ok(say("Open the relevant spreadsheet"), "new name now: budget 2027.csv"); self.assertTrue(self.mac.opened[0][0].endswith("budget 2027.csv")); p.with_name("budget 2027.csv").unlink(); context.keep(things=[{"id": t["id"], "kind": "task", "title": t["title"]}]); self.assertFalse(say("Open the relevant spreadsheet")["ok"])
    def test_J139_normal(self):
        a = store.put("project", {"title": "Agency", "status": "active"}); b = store.put("project", {"title": "Research", "status": "active", "folder": str(self.w["folder"])}); store.meta("project_now", a["id"]); self.ok(say("Switch from agency to research"), "Agency is put away", "Research is here"); self.assertEqual(b["id"], context.project()["id"]); self.assertTrue(all(w["min"] for w in self.mac.L if w["app"] != "Finder"))
        self.ok(say("Switch to agency"), "windows back"); self.assertEqual(a["id"], context.project()["id"]); self.assertFalse(self.win("Garden proposal")["min"]); self.assertTrue(self.win("Call notes")["min"])
    def test_J139_edge(self): self.win("Garden proposal")["title"] = "Garden proposal — Edited"; r = self.ok(say("Switch from agency to research"), "changes you did not save", "Garden proposal"); self.assertEqual(["Garden proposal"], r["unsaved"]); self.assertFalse(self.win("Garden proposal")["min"]); self.assertEqual(3, len(self.mac.L)); self.assertTrue(self.win("Website")["min"])
    def test_J140_normal(self):
        from core.tools import Refused
        self.mac.batt = None
        def no(): raise Refused("macOS does not let me touch other windows yet.", "not_ready")
        self.mac.windows = no; r = self.ok(say("Which desktop features are available"), "8 of 10 work", "macOS does not let me touch other windows", "this Mac has none"); self.assertFalse(r["items"][0]["works"])
    def test_J140_edge(self): self.mac.on = False; r = self.ok(say("Which desktop features are available"), "no made-up ones"); self.assertFalse(any(x["works"] for x in r["items"])); self.assertNotIn("62", r["say"])

    # ---- J521, J522, J528-J531, J534-J536
    def test_J521_normal(self):
        store.meta("project_now", self.w["project"]["id"]); d = self.w["folder"] / "Garden site/Proposal v2.md"; self.mac.L[0].update(title="Proposal v2.md", doc=f"file://{d}"); say("Save this workspace as the agency session"); self.mac.L = self.mac.L[1:2]; store.meta("project_now", None); self.boot()
        r = self.ok(say("Restore my agency session"), "opened Proposal v2.md"); self.assertIn((str(d), ""), self.mac.opened)
        say("Save this workspace as garden"); self.mac.opened.clear(); self.mac.L = [w for w in self.mac.L if w["app"] != "Finder"]; store.meta("project_now", None); self.ok(say("Open my garden workspace"), "Garden site"); self.assertEqual([str(d.parent)], [o[0] for o in self.mac.opened]); self.assertEqual(self.w["project"]["id"], context.project()["id"])
    def test_J521_edge(self): d = self.w["folder"] / "Garden site/Proposal v2.md"; self.mac.L[0].update(title="Proposal v2.md", doc=f"file://{d}"); say("Save this workspace as garden"); self.mac.L.append(dict(app="Finder", title="Garden site", x=0, y=30, w=600, h=400, min=False, doc="", front=False)); n = len(self.mac.L); self.ok(say("Open my garden workspace")); self.assertEqual([], self.mac.opened); self.assertEqual(n, len(self.mac.L))
    def test_J522_normal(self): self.ok(say("Put Pages and Notes on the left display and Safari on the second display"), "Built-in", "Studio Display"); self.assertEqual((0, 25, 720, 850), self.at("Garden")); self.assertEqual((1440, 0, 2560, 1400), self.at("Website")); self.assertFalse(self.win("Call notes")["min"])
    def test_J522_edge(self): self.mac.D.pop(); self.ok(say("Put Pages and Notes on the left display and Safari on the second display"), "not connected", "went to Built-in"); self.assertLess(self.at("Website")[0], 1440)
    def test_J528_normal(self): self.mac.S = [dict(name="Dropbox", path="/Applications/Dropbox.app", kind="app", maker="Dropbox, Inc.", on=True), dict(name="com.vendor.update", path="/Library/x/updater", kind="helper", maker="Vendor GmbH", on=False)]; self.ok(say("Check my login items"), "keeps your files in step with the cloud", "from Dropbox, Inc.; runs now", "looks for updates", "not running now")
    def test_J528_edge(self): self.mac.S = [dict(name="hlprd", path="/Library/hlprd", kind="helper", maker="", on=True)]; r = self.ok(say("Check my login items"), "I do not know what it is for", "nobody signed it", "I change nothing"); self.assertTrue(r["items"][0]["odd"])
    def test_J529_normal(self): self.mac.alive = False; self.mac.P[1].update(cpu=99.0, mb=2100); self.mac.R = [("Safari_2026.hang", time.time() - 300, "Event: hang")]; r = self.ok(say("Why is the website preview not responding"), "process 401", "2,100 MB", "does not answer", "Safari_2026.hang", "I do not close programs"); self.assertFalse(r["answers"])
    def test_J529_edge(self): self.mac.P = []; self.mac.R = [("Safari_2026.ips", time.time() - 60, "")]; r = self.ok(say("Why is the website preview not responding"), "not running any more", "nothing to stop", "Safari_2026.ips"); self.assertFalse(r["running"])
    def test_J530_normal(self): r = self.ok(say("What is draining my battery"), "Safari (31), Pages (4)", "of this moment"); self.assertTrue(r["measured"])
    def test_J530_edge(self): self.mac.E = []; r = self.ok(say("What is draining my battery"), "no energy numbers", "only a hint"); self.assertFalse(r["measured"])
    def test_J531_normal(self): self.mac.B = {"name": "Safe disk", "online": True, "at": time.time() - 7200, "running": False}; r = self.ok(say("When was my last backup"), "Safe disk"); self.assertTrue(r["fresh"]); self.mac.B.update(at=time.time() - 12 * 86400, running=True); r = self.ok(say("When was my last backup"), "12 days ago", "does not count until it is finished"); self.assertFalse(r["fresh"])
    def test_J531_edge(self): self.mac.B = {"name": "Safe disk", "online": False, "at": time.time() - 86400 * 3, "running": False}; r = self.ok(say("When was my last backup"), "not connected now", "cannot check"); self.assertFalse(r["fresh"]); self.mac.B = None; self.assertIn("No Time Machine", say("When was my last backup")["say"])
    def test_J534_normal(self): r = self.ok(say("Make a shortcut ctrl alt P that opens the planner and starts focus"), "alt ctrl p"); self.assertEqual("alt+ctrl+p", r["keys"]); self.assertEqual(["room_open", "focus_start"], [s["tool"] for s in r["routine"]["steps"]]); self.ok(say("Run open the planner and start focus")); self.work(); self.assertTrue(tools_mac.focus())
    def test_J534_edge(self):
        say("Make a shortcut ctrl alt P that opens the planner and starts focus"); r = say("Make a shortcut ctrl alt P that shows my tasks"); self.assertFalse(r["ok"]); self.assertIn("already starts", r["say"]); self.assertEqual(1, len([r for r in get("routine") if r.get("keys")])); self.assertIn("already quits an app", say("Make a shortcut cmd Q that shows my tasks")["say"])
    def test_J535_normal(self): self.ok(say("Switch the sound to my headphones"), "AirPods Pro"); self.assertEqual([False, True], [o["on"] for o in self.mac.out])
    def test_J535_edge(self): self.mac.out.pop(); r = say("Switch the sound to my headphones"); self.assertFalse(r["ok"]); self.assertIn("No headphones connected", r["say"]); self.assertTrue(self.mac.out[0]["on"])
    def test_J536_normal(self): self.mac.cuts = {"Olympus quiet on"}; self.ok(say("Get ready for screen sharing with only the website preview"), "Only Website preview is open to see", "alerts are off"); self.assertTrue(self.win("Garden")["min"]); self.assertFalse(self.win("Website")["min"]); self.assertTrue(missions.tell("Mail came", now=time.time())["held"]); self.ok(say("Done sharing"), "back in place"); self.assertFalse(self.win("Garden")["min"]); self.assertFalse(missions.quiet())
    def test_J536_edge(self): r = say("Get ready for screen sharing"); self.assertIn("Which windows may they see", r["say"]); self.ok(say("the website preview"), "click the clock and choose Do Not Disturb"); self.win("Call notes")["min"] = False; missions.tick(); self.assertTrue(self.win("Call notes")["min"]); self.assertFalse(self.win("Website")["min"])
