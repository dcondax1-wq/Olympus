"""X01 point at anything, X05 memory of what I showed you, X06 focused desktop assistance (docs/os/queue/X_BUILDS.md). The Mac is a pretend one; the page's own light and the box in a picture: test_x_point.cjs"""
import json, struct, time, zlib
from unittest import mock
from tests import pretend_mac
from tests.catalog.kit import Case, get, run, say
from core import context, store, tools_point as P
from agency.os import studio


def png(path, back, spot=None, box=(.25, .7, .5, .2), w=80, h=60):
    """a picture with one coloured part"""
    x0, y0, x1, y1 = box[0] * w, box[1] * h, (box[0] + box[2]) * w, (box[1] + box[3]) * h
    rows = b"".join(b"\0" + b"".join(bytes(spot if spot and x0 <= x < x1 and y0 <= y < y1 else back) for x in range(w)) for y in range(h)); c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(rows)) + c(b"IEND", b"")); return path


class Point(Case):
    def setUp(self): super().setUp(); context.given({}); self.addCleanup(context.given, {}); store.meta("folders", [str(self.w["folder"])]); store.meta("project_now", self.w["project"]["id"]); self.g = self.w["folder"] / "Garden site"
    def mark(self, text, app="Garden facts"): context.given({"selection": {"text": text, "app": app}})

    def test_X01_normal(self):
        self.mark("Ring her at (555) 010-1000 or 555-0101"); store.put("contact", {"phone": "555 0101"}, id=self.w["maya"]["id"]); r = self.ok(say("Look at what I marked"), "Ring her at (555) 010-1000 or 555-0101", "38 letters from Garden facts", "You are in Garden site", "I know nobody with the number (555) 010-1000", "open the call history", "prepare a follow-up"); self.assertIn(self.w["maya"]["id"], [x["id"] for x in r["items"]])
        r = self.ok(say("Open the matching call history"), "1 call with Maya Cole", "green booking button", "Send Maya the mobile preview"); self.assertNotIn("Lund", r["say"]); r = self.ok(say("Prepare a follow-up"), "draft", "you send it", "maya@garden.example", "blog later"); d = store.get(r["draft"]["id"]); self.assertEqual(("draft", False, "garden"), (d["status"], d["sent"], d["client"]))
        self.assertEqual([], [a for a in get("approval")]); self.assertNotIn("Ring her", json.dumps(get("note"), default=str), "looking keeps nothing")
    def test_X01_edge(self):
        store.put("contact", {"phone": "555-0101"}, id=self.w["maya2"]["id"]); store.put("call", {"title": "Call with Maya Lund", "text": "She asked about whitening prices.", "at": self.w["call"]["at"]}, client="lund"); self.mark("555-0101"); r = say("Whose number is this"); self.assertEqual("which", r["kind"]); self.assertIn("2 people have the number 555-0101", r["say"]); self.assertEqual(2, len(r["choices"]))
        self.ok(say("Maya Lund"), "Lund Dental"); r = self.ok(say("Open the call history"), "whitening"); self.assertNotIn("green", r["say"])
        context.keep(things=[]); r = say("Open the call history"); self.assertEqual("which", r["kind"], "and also when he goes straight to the calls"); self.ok(say("Maya Cole"), "green booking button")
    def test_X01_other_things(self):
        f = png(self.g / "shot.png", (240, 240, 240), (30, 150, 60)); context.given({"region": {"file": str(f), "box": [.25, .7, .5, .2]}}); r = self.ok(say("What is this"), "the part you marked in shot.png (green)"); self.assertEqual([.25, .7, .5, .2], r["got"]["box"])
        context.given({"files": [str(self.g / "notes.txt")]}); self.ok(say("What is this"), "1 file: notes.txt"); context.given({"files": ["/etc/passwd"]}); r = say("What is this"); self.assertFalse(r["ok"]); self.assertNotIn("root", str(r))
        context.given({}); context.keep(things=[]); self.ok(say("What is this"), "I got Garden site"); store.meta("project_now", None); context.keep(things=[]); r = say("What is this"); self.assertFalse(r["ok"]); self.assertIn("point at nothing yet", r["say"]); r = say("Look at this window"); self.assertRegex(r["say"], "only on your Mac|No other window is open|May I look at the window of")
        mac = pretend_mac.on(self); mac.L[0]["doc"] = f"file://{self.g}/Proposal v2.md"; r = say("Look at this window"); self.assertEqual("which", r["kind"]); self.assertIn("May I look at the window of Pages?", r["say"]); self.assertNotIn("Garden proposal", r["say"]); self.ok(say("yes"), "Garden proposal in Pages", "Proposal v2.md", "It belongs to", "Garden site"); self.assertEqual(["Pages"], store.meta("apps.read"))

    def shown(self):
        """his picture of a page with a green button, pinned while version 1 was the saved one; then version 2 came"""
        store.put("company", {"name": "Garden & Stone", "slug": "garden", "trade": "garden studio", "stage": "client", "title": "Garden & Stone"}, key="garden", client="garden"); studio.facts_put("garden", {"areas": ["Portland"], "phone": "503-555-0142"}, "real", "call:1"); s = studio.create("garden"); f = png(self.g / "page monday.png", (245, 245, 245), (30, 150, 60))
        context.given({"region": {"file": str(f), "box": [.3, .74, .4, .1]}}); r = self.ok(say("Pin this part to the garden project: the booking button"), "Pinned to Garden site", "green", "version 1"); time.sleep(1.1); studio.change("garden", {"areas": ["Portland", "Salem"]}); self.pin = r["pin"]; self.site = s; png(self.g / "page friday.png", (245, 245, 245), (30, 60, 220))
        context.given({"region": {"file": str(self.g / "page friday.png"), "box": [.3, .74, .4, .1]}}); self.ok(say("Pin this: the booking button"), "blue"); return f
    def test_X05_normal(self):
        f = self.shown(); r = self.ok(say("Which version had the green booking button?"), "Version 1 of", "green", "in Garden site"); self.assertEqual(self.pin["id"], r["pin"]["id"]); self.assertEqual((str(f), [.3, .74, .4, .1]), (r["picture"]["path"], r["picture"]["box"])); self.assertEqual((self.site["id"], 1), (r["version"]["site"], r["version"]["rev"])); self.assertIn("Version 2 of", say("Which version had the blue booking button?")["say"])
        r = say("Which version had the red booking button?"); self.assertFalse(r["found"]); self.assertIn("The nearest is", r["say"]); self.mark("We built the reservation form in two days."); self.ok(say("Pin this quote to the garden project")); r = self.ok(say("Show my pinned quotes about reservations"), "in two days"); self.ok(say("What did I pin today"), "2 others fit"); self.assertFalse(say("What did I pin yesterday")["found"])
    def test_X05_edge(self):
        f = self.shown(); say("Which version had the green booking button?"); r = self.ok(say("Remove the pin"), "no search finds it", "page monday.png stays"); self.assertTrue(f.is_file()); self.assertFalse(P.pins("green booking button")[0]); r = say("Which version had the green booking button?"); self.assertFalse(r["found"]); self.assertNotEqual([self.pin["id"]], [x["id"] for x in r["items"]])
        for k in store.find("chat", limit=100): self.assertNotIn(self.pin["id"], json.dumps(k), k)
        for q in ("booking button green", "the booking button"): self.assertNotIn(self.pin["id"], json.dumps([say(f"Find {q}"), store.find("chat", limit=100)], default=str))
        self.assertEqual(1, len(get("pin"))); store.put("pin", {}, id=self.pin["id"]); self.assertEqual(self.pin["id"], P.pins("green booking button")[0][0]["id"], "it can come back")

    def mac(self):
        m = pretend_mac.on(self); m.lights = []; m.C = {"Safari": [dict(role="AXButton", name="Send request", id="send", x=400, y=600, w=120, h=40), dict(role="AXTextField", name="Your email", id="email", x=300, y=400, w=300, h=36), dict(role="AXButton", name="Save", id="saveDraft", x=200, y=600, w=90, h=40)]}
        def parts(app, title="", like=None):
            w = next((w for w in m.L if w["app"] == app and (not title or w["title"] == title)), None); L = [p for p in m.C.get(app, []) if not like or all(p[k] == like[k] for k in ("role", "name", "id"))]; return w and {"window": {k: w[k] for k in ("title", "x", "y", "w", "h")}, "parts": [dict(p) for p in L]}
        m.parts, m.light = parts, lambda b: m.lights.append(b and tuple(b[k] for k in "xywh")); self.addCleanup(P.LIT.clear); return m
    def test_X06_normal(self):
        m = self.mac(); r = say("Highlight the email field in Safari"); self.assertEqual("which", r["kind"]); self.assertIn("press nothing", r["say"]); self.assertEqual([], m.lights); self.ok(say("yes"), "Your email", "Website preview"); self.assertEqual([(300, 400, 300, 36)], m.lights); self.assertEqual("on", P.step()); self.assertEqual(1, len(m.lights))
        self.ok(say("Show me where the save button is in Safari"), "Save"); self.assertEqual((200, 600, 90, 40), m.lights[-1])
        m.L[1].update(x=1500, w=700); m.C["Safari"][2]["x"] = 1700; self.assertEqual("moved", P.step()); self.assertEqual((1700, 600, 90, 40), m.lights[-1], "on the second display, in the smaller window"); self.assertEqual("gone", P.step(time.time() + 11)); self.assertIsNone(m.lights[-1]); self.assertEqual([], m.opened)
    def test_X06_edge(self):
        m = self.mac(); store.meta("apps.parts", ["Safari"])
        def lit(): self.ok(say("Highlight the save button in Safari")); self.assertTrue(P.LIT)
        lit(); m.C["Safari"][2]["y"] = 2000; self.assertEqual("gone", P.step(), "scrolled out of its window"); self.assertIsNone(m.lights[-1]); m.C["Safari"][2]["y"] = 600
        lit(); m.L[1]["min"] = True; self.assertEqual("gone", P.step()); m.L[1]["min"] = False; lit(); w = m.L.pop(1); self.assertEqual("gone", P.step()); self.assertFalse(P.LIT); m.L.insert(1, w)
        r = say("Highlight the delete button in Safari"); self.assertFalse(r["ok"]); self.assertIn("I see: Send request", r["say"]); m.C["Safari"].append(dict(role="AXButton", name="Save", id="", x=700, y=100, w=90, h=40)); m.C["Safari"][2]["id"] = ""; r = say("Highlight the save button in Safari"); self.assertIn("2 fit", r["say"]); self.assertIsNone(m.lights[-1])
        real = m.parts; n = [0]
        def once(app, title="", like=None): n[0] += 1; return real(app, title, like) if not like else None
        m.C["Safari"].pop(); m.parts = once; r = say("Highlight the save button in Safari"); self.assertFalse(r["ok"]); self.assertIn("gone when I looked again", r["say"]); self.assertIsNone(m.lights[-1])


if __name__ == "__main__":
    import unittest; unittest.main()
