"""Voice and multimodal interaction, the part that lives in core/ (J165, J166, J170-J180). The sound, the microphone and the page: test_voice.cjs."""
import datetime as dt, json, pathlib, struct, time, unittest, zlib
from unittest import mock
from core import brain, missions, store, tools, tools_voice as V
from tests.catalog.kit import Case, ai, cal, get, run, say, yes, NOW
ASK = brain.ask                                                               # the real one: the kit puts a stand-in there


def png(w, h, paint=lambda x, y: (240, 240, 240)):
    raw = b"".join(b"\0" + bytes(c for x in range(w) for c in paint(x, y)) for y in range(h)); part = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    return b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(raw)) + part(b"IEND", b"")


class Voice(Case):
    def setUp(self): super().setUp(); store.meta("folders", [str(self.w["folder"])])
    def put(self, name, data, ago=0):
        f = self.w["folder"] / "Garden site" / name; f.write_bytes(data if isinstance(data, bytes) else data.encode()); t = time.time() - ago
        import os; os.utime(f, (t, t)); return f
    def eyes(self, d):
        """what the AI sees in this test; self.seen = what it was given"""
        self.seen = []; p = mock.patch.object(V, "see", lambda q, i: self.seen.append((q, i)) or d); p.start(); self.addCleanup(p.stop)

    # ---- J165 "Actually use Thursday instead."
    def test_J165_normal(self):
        say("Add a task to call the printer by Friday."); r = self.ok(say("Actually use Thursday instead.")); T = [t for t in get("task") if t["title"] == "call the printer"]
        self.assertEqual(1, len(T)); d = dt.date.fromisoformat(T[0]["due"][:10]); self.assertEqual(3, d.weekday()); self.assertIn(f"Thu {d:%b} {d.day}", r["say"])
    def test_J165_edge(self):
        say("Add a task to call the printer by Friday."); say("Mark call the printer as done."); before = get("task"); r = say("Actually use Thursday instead.")
        self.assertIn("already done", r["say"]); self.assertEqual(before, get("task")); r = say("yes"); T = [t for t in get("task") if t["title"] == "call the printer"]
        self.assertEqual({"done", "open"}, {t["status"] for t in T}); self.assertEqual(3, dt.date.fromisoformat(next(t for t in T if t["status"] == "open")["due"][:10]).weekday())
    def test_J165_done_on_the_screen(self):
        say("Add a task to call the printer by Friday."); t = next(t for t in get("task") if t["title"] == "call the printer"); run("task_done", task=t["id"]); r = say("Actually use Thursday instead.")
        self.assertIn("already done", r["say"]); self.assertEqual("done", store.get(t["id"])["status"]); self.assertEqual(1, sum(t["title"] == "call the printer" for t in get("task")))

    # ---- J166 "Spell the client's name correctly."
    def test_J166_normal(self):
        d = store.put("draft", {"title": "Reply to Garden & Stone", "to": "maya@garden.example", "body": "Hi Maia, the page is ready. Best, us", "status": "draft"}, client="garden"); r = self.ok(say("Spell the client's name correctly."), "M-A-Y-A, C-O-L-E")
        self.assertEqual("Hi Maya, the page is ready. Best, us", store.get(d["id"])["body"]); self.assertIn("Maia", r["say"])
        say("How do you spell Maya Cole?"); r = self.ok(say("It's spelled Mayah")); self.assertEqual("Mayah Cole", store.get(self.w["maya"]["id"])["name"]); self.assertIn("Maya Cole", store.get(self.w["maya"]["id"])["aliases"])
    def test_J166_edge(self):
        k = store.put("contact", {"name": "Maia Kohl", "company": "Kohl Bakery", "email": "maia@kohl.example"}, key="maia kohl", client="kohl"); r = say("Spell Maya Cole's name correctly.")
        self.assertFalse(r["ok"]); self.assertIn("Maya Cole (Garden & Stone)", r["say"]); self.assertIn("Maia Kohl (Kohl Bakery)", r["say"]); r = self.ok(say("Kohl Bakery"), "M-A-I-A, K-O-H-L"); self.assertEqual(k["id"], r["contact"])

    # ---- J170 "Keep responses silent in meetings."
    def test_J170_normal(self):
        self.ok(say("Keep responses silent in meetings.")); self.assertNotIn("quiet", say("Show my tasks")); store.put("event", {"start": NOW(minutes=-5)}, id=self.w["meeting"]["id"])
        r = self.ok(say("Show my tasks"), "Send Maya the mobile preview"); self.assertIn("Garden & Stone", r["quiet"]); say("Speak in meetings again"); self.assertNotIn("quiet", say("Show my tasks"))
    def test_J170_edge(self):
        say("Keep responses silent in meetings."); store.put("event", {"start": NOW(minutes=-5)}, id=self.w["meeting"]["id"]); missions.start("Morning report", [missions.step("do", "morning_brief")], "jarvis", source="schedule"); self.work()
        b = get("brief"); self.assertIn("Send Maya the mobile preview", b[0]["text"]); r = missions.tell("Your report is ready."); self.assertTrue(r["held"]); self.assertFalse([l for l in store.logs() if l["level"] == "tell"])
        self.assertFalse(missions.tell("The price feed stopped.", urgent=True)["held"]); store.put("event", {"end": NOW(minutes=-1)}, id=self.w["meeting"]["id"]); self.assertFalse(missions.tell("Your report is ready.")["held"])

    # ---- J171 "Give me a 30-second briefing."
    def test_J171_normal(self):
        r = self.ok(say("Give me a 30-second briefing.")); s = r["say"]; self.assertLess(s.index("Price feed"), s.index("Garden & Stone: website call")); self.assertLess(s.index("website call"), s.index("Send Maya")); self.assertLessEqual(V.seconds(s), 30)
        self.assertIn("Send Maya the mobile preview", store.get(r["brief"])["text"])
    def test_J171_edge(self):
        for i in range(30): store.put("task", {"title": f"Check page {i} of the long list with the printer", "status": "open", "due": NOW(hours=3)}, key=f"t{i}")
        store.put("incident", {"title": "Website is down", "status": "open"}, key="down"); r = say("Give me a 30-second briefing."); self.assertLessEqual(V.seconds(r["say"]), 30); self.assertIn("Website is down", r["say"]); self.assertGreater(r["left_out"], 20)
        self.assertIn(f"{r['left_out']} more things in the full report", r["say"]); self.assertGreater(len(say("Give me a 2-minute briefing.")["items"]), len(r["items"]))

    # ---- J172 "Read the draft before I approve it."
    def test_J172_normal(self):
        d = store.put("draft", {"title": "Reply to Maya", "to": "maya@garden.example", "body": "Hi Maya. The green button is in. It costs $400.", "status": "draft"}, client="garden"); r = self.ok(say("Read the draft before I approve it."))
        self.assertEqual("Hi Maya. The green button is in. It costs $400.", r["say"]); self.assertEqual((d["id"], d["rev"]), (r["draft"], r["version"])); self.ok(say("Approve it."), "Nothing is sent"); self.assertEqual("approved", store.get(d["id"])["status"])
    def test_J172_edge(self):
        d = store.put("draft", {"title": "Reply to Maya", "to": "maya@garden.example", "body": "Hi Maya. It costs $400.", "status": "draft"}, client="garden"); say("Read the draft before I approve it."); store.put("draft", {"body": "Hi Maya. It costs $900."}, id=d["id"], by="edith")
        r = say("Approve it."); self.assertFalse(r["ok"]); self.assertIn("It costs $900.", r["say"]); self.assertEqual("draft", store.get(d["id"])["status"]); say("Read the draft"); self.ok(say("Approve it.")); self.assertEqual("approved", store.get(d["id"])["status"])

    # ---- J173 "Answer in the language I used."
    def test_J173_normal(self):
        self.ok(say("Answer in the language I used.")); self.assertEqual("es", V.language("¿Cuándo es mi reunión con Maya Cole en Garden & Stone?")[0]); self.assertIn("Spanish", V.tongue("¿Cuándo es la reunión con Maya Cole?")); self.assertEqual("", V.tongue("When is the call with Maya Cole?"))
        ai({"say": "La reunión con Maya Cole es mañana a las 2 de la tarde.", "route": "claude", "sources": []}, self); r = say("¿Por qué el cielo es azul y no verde?"); self.assertEqual("es", r["lang"]); self.assertIn("Maya Cole", r["say"])
    def test_J173_asks_the_ai(self):
        got = []; say("Answer in the language I used.")
        with mock.patch.object(brain, "claude", lambda p, *a, **k: got.append(p) or {"say": "Es azul por la luz.", "sources": [], "route": "claude", "model": "x", "cost": None}): r = ASK("¿Por qué el cielo es azul y no verde en la mañana?")
        self.assertIn("Answer in Spanish", got[0]); self.assertIn("Copy every name", got[0]); self.assertEqual("Es azul por la luz.", r["say"])
    def test_J173_edge(self):
        say("Answer in the language I used."); self.assertEqual("en", V.language("What does mañana mean for the Garden & Stone meeting?")[0]); self.assertEqual("es", V.language("Necesito saber cuándo es el follow-up con Garden & Stone para la homepage")[0])
        store.put("contact", {"name": "Della Con", "company": "Para Los"}, key="della"); self.assertEqual("en", V.language("Did Della Con call about Para Los")[0])

    # ---- J174 "Summarize this authorized recording."
    WORDS = [{"at": 0, "to": 6, "who": "Speaker 1", "text": "Thanks for the call. We agreed on two revision rounds."}, {"at": 7, "to": 15, "who": "Speaker 2", "text": "I will send the photos by Friday."}, {"at": 41, "to": 47, "who": "Speaker 2", "text": "[inaudible]", "sure": False},
             {"at": 48, "to": 60, "who": "Speaker 1", "text": "The price is $1,800. Is the blog part of it?"}]
    def ears(self, L): self.heard = []; p = mock.patch.object(V, "listen", lambda b, m: self.heard.append((len(b), m)) or L); p.start(); self.addCleanup(p.stop)
    def test_J174_normal(self):
        self.ears(self.WORDS[:2] + self.WORDS[3:]); self.put("call with maya.m4a", b"sound" * 50); r = say("Summarize this authorized recording."); self.assertEqual([], self.heard); self.assertTrue(r.get("approval")); r = self.ok(yes(r))
        self.assertEqual([(250, "audio/mp4")], self.heard); self.assertIn("We agreed on two revision rounds. (0:00)", r["say"]); self.assertIn("I will send the photos by Friday. (0:07)", r["say"]); self.assertIn("The price is $1,800. (0:48)", r["say"]); self.assertEqual(4, len(get("excerpt")))
        self.put("standup.wav", b"x"); self.put("standup.vtt", "WEBVTT\n\n00:01:05.000 --> 00:01:09.000\n<v Ana Ruiz>I will call the printer.\n"); r = self.ok(say("Summarize the recording standup.wav")); self.assertIn("Ana Ruiz: I will call the printer. (1:05)", r["say"]); self.assertEqual(1, len(self.heard))
    def test_J174_edge(self):
        self.ears([*self.WORDS, {"at": 70, "to": 75, "who": "Speaker 1", "text": "I can pay [inaudible] on Monday."}]); self.put("call.m4a", b"sound"); r = self.ok(yes(say("Summarize this authorized recording."))); self.assertIn("I could not hear 2 parts: 0:41 to 0:47, 1:10 to 1:15", r["say"])
        self.assertIn("I can pay [inaudible] on Monday. (1:10) Part of this could not be heard.", r["say"]); self.assertEqual(2, len(r["holes"]))
    def test_J174_not_set_up(self):
        self.put("call.m4a", b"sound"); r = yes(say("Summarize this authorized recording.")); self.assertFalse(r["ok"]); self.assertIn("transcript", r["say"]); self.assertEqual([], get("transcript"))

    # ---- J175 "Correct this speaker label."
    def test_J175_normal(self):
        self.ears(self.WORDS); self.put("call.m4a", b"sound"); yes(say("Summarize this authorized recording.")); r = say("Correct this speaker label."); self.assertIn("Speaker 1 said", r["say"]); r = say("Speaker 2"); self.assertIn("Who is Speaker 2", r["say"]); r = self.ok(say("Maya Cole"))
        t = get("transcript")[0]; self.assertEqual("Maya Cole", t["lines"][1]["who"]); self.assertEqual("Speaker 1", t["lines"][0]["who"]); self.assertEqual({"Maya Cole", "Speaker 1"}, {e["who"] for e in get("excerpt")}); self.assertEqual("Maya Cole", next(e for e in get("excerpt") if "photos" in e["text"])["who"])
        self.assertTrue([x for x in store.linked(t["id"]) if x["id"] == self.w["maya"]["id"]])
    def test_J175_edge(self):
        self.ears([*self.WORDS[:2], {"at": 80, "who": "Speaker 2?", "text": "I will pay on Monday."}]); self.put("call.m4a", b"sound"); yes(say("Summarize this authorized recording.")); r = self.ok(say("Speaker 2 is Maya Cole")); self.assertIn("1:20", r["say"]); L = get("transcript")[0]["lines"]
        self.assertEqual(["Speaker 1", "Maya Cole", "Speaker 2"], [l["who"] for l in L]); self.assertFalse(L[2]["sure"]); self.ok(say("yes")); self.assertEqual("Maya Cole", get("transcript")[0]["lines"][2]["who"]); self.assertEqual({"Maya Cole", "Speaker 1"}, {e["who"] for e in get("excerpt")})

    # ---- J176 "Explain this chart screenshot."
    CHART = {"title": "Visitors", "x": {"name": "Month", "from": "Jan", "to": "Mar"}, "y": {"name": "Visitors", "unit": None, "scale": True}, "values": [{"label": "Jan", "value": "400", "sure": True, "read": "printed"}, {"label": "Mar", "value": "900", "sure": True, "read": "estimated"}], "shape": "It climbs every month."}
    def test_J176_normal(self):
        self.eyes(self.CHART); self.put("chart.png", png(20, 20)); r = say("Explain this chart screenshot."); self.assertEqual([], self.seen); self.assertIn("chart.png", r["say"]); r = self.ok(yes(r)); self.assertIn("Across: Month, Jan to Mar. Up: Visitors.", r["say"]); self.assertIn("Jan 400; Mar about 900", r["say"])
        self.assertEqual("image/png", self.seen[0][1][0]["mime"]); self.assertEqual(1, len(get("reading")))
    def test_J176_edge(self):
        self.eyes({**self.CHART, "y": {"name": None, "scale": False}}); self.put("chart.png", png(20, 20)); r = self.ok(yes(say("Explain this chart screenshot."))); self.assertIn("no numbers on the scale", r["say"]); self.assertIn("It climbs every month.", r["say"]); self.assertNotRegex(r["say"], r"\d"); self.assertEqual([], r["values"])

    # ---- J177 "Pull the details from this receipt."
    def test_J177_normal(self):
        self.eyes({"fields": [{"name": "shop", "value": "Corner Print", "sure": True, "where": [10, 2, 90, 8]}, {"name": "tax", "value": "$1.20", "sure": True}, {"name": "total", "value": "$13.20", "sure": True, "where": [60, 80, 90, 84]}], "lines": [{"what": "Flyers", "amount": "$12.00", "sure": True}]})
        self.put("receipt.jpg", b"\xff\xd8\xff" + b"0" * 40); r = self.ok(yes(say("Pull the details from this receipt."))); self.assertIn("total $13.20", r["say"]); self.assertEqual([60, 80, 90, 84], next(f for f in r["fields"] if f["name"] == "total")["where"])
        self.ok(say("The shop is Corner Print Shop.")); self.assertEqual("Corner Print Shop", next(f for f in get("reading")[0]["fields"] if f["name"] == "shop")["value"])
    def test_J177_edge(self):
        self.eyes({"fields": [{"name": "tax", "value": "$1.20", "sure": True}, {"name": "total", "value": "$1?.20", "sure": True}], "lines": [{"what": "Flyers", "amount": "$12.00", "sure": True}]}); self.put("receipt.jpg", b"\xff\xd8\xff" + b"0" * 40); r = self.ok(yes(say("Pull the details from this receipt.")))
        self.assertIn("I cannot read 1 place: total ($1?.20)", r["say"]); self.assertIn("add up to $13.20", r["say"]); f = lambda: next(f for f in get("reading")[0]["fields"] if f["name"] == "total"); self.assertFalse(f()["sure"]); self.assertEqual("$1?.20", f()["value"])
    def test_J177_changed_after_yes(self):
        self.eyes({}); f = self.put("receipt.jpg", b"\xff\xd8\xff" + b"0" * 40); r = say("Pull the details from this receipt."); f.write_bytes(b"\xff\xd8\xff" + b"1" * 40); r = yes(r); self.assertFalse(r["ok"]); self.assertEqual([], self.seen)

    # ---- J178 "Turn this sketch into a project outline."
    BOXES = [{"id": "c", "label": "Launch", "sure": True}, {"id": "a", "label": "Photos", "sure": True}, {"id": "b", "label": "Page", "sure": True}]
    def test_J178_normal(self):
        self.eyes({"title": "New site", "boxes": self.BOXES, "arrows": [{"from": "a", "to": "b", "sure": True}, {"from": "b", "to": "c", "sure": True}]}); self.put("sketch.png", png(20, 20)); r = self.ok(yes(say("Turn this sketch into a project outline.")))
        d = store.get(r["draft"]); self.assertEqual(["Photos", "Page", "Launch"], [s["title"] for s in d["steps"]]); self.assertIn("3. Launch (after Page)", d["text"]); self.assertEqual("draft", d["status"])
    def test_J178_edge(self):
        self.eyes({"title": "New site", "boxes": self.BOXES, "arrows": [{"from": "a", "to": "b", "sure": True}, {"from": "a", "to": "c", "sure": False, "why": "it crosses the arrow to Page"}]}); self.put("sketch.png", png(20, 20)); r = self.ok(yes(say("Turn this sketch into a project outline.")))
        self.assertEqual([], next(s for s in r["steps"] if s["title"] == "Launch")["after"]); self.assertIn("1 arrow I could not follow", r["say"]); self.assertIn("Photos to Launch, it crosses the arrow to Page", store.get(r["draft"])["text"])

    # ---- J179 "Compare these mobile screenshots."
    def test_J179_normal(self):
        self.eyes({"changes": [{"part": "Button", "was": "grey", "now": "green"}], "problems": [{"part": "Menu", "what": "cut off on the right", "picture": 2}]}); self.put("home 1.png", png(60, 120), 100); self.put("home 2.png", png(60, 120, lambda x, y: (0, 160, 0) if 60 <= y < 72 else (240,) * 3))
        r = say("Compare these mobile screenshots."); self.assertIn("50 to 60 percent", r["say"]); r = self.ok(yes(r)); self.assertIn("Button, from grey to green", r["say"]); self.assertIn("Menu, cut off on the right (picture 2)", r["say"]); self.assertEqual(2, len(self.seen[0][1]))
    def test_J179_edge(self):
        self.put("home 1.png", png(60, 120, lambda x, y: (y * 2,) * 3), 100); self.put("home 2.png", png(90, 270, lambda x, y: (min(255, y * 4 // 3),) * 3)); r = say("Compare these mobile screenshots."); self.assertIn("not the same size (60 by 120 and 90 by 270)", r["say"]); self.assertIn("50 percent longer", r["say"]); self.assertIn("they look the same", r["say"])
        r = yes(r); self.assertFalse(r["ok"]); self.assertIn("No AI", r["say"])

    # ---- J180 "Use this screenshot and note together."
    def test_J180_normal(self):
        n = store.put("note", {"title": "Booking page", "text": "Maya wants the green button. Price 1800."}, client="garden"); self.eyes({"title": "Booking page", "facts": [{"name": "price", "value": "$1,800", "sure": True}], "todo": ["Make the button green"], "against": []}); f = self.put("booking.png", png(20, 20))
        r = self.ok(yes(say("Use this screenshot and note together."))); b = store.get(r["brief"]); self.assertEqual(["Make the button green"], b["todo"]); self.assertEqual({n["id"], next(x for x in get("file") if x["title"] == "booking.png")["id"]}, {x["id"] for x in store.linked(b["id"]) if x["kind"] in ("note", "file")}); self.assertEqual([], r["against"])
        self.assertIn("Maya wants the green button", self.seen[0][0])
    def test_J180_edge(self):
        store.put("note", {"title": "Booking page", "text": "The price is $1,500 and the button is green."}, client="garden"); self.eyes({"title": "Booking page", "facts": [{"name": "price", "value": "$1,800", "sure": True}], "todo": [], "against": []}); self.put("booking.png", png(20, 20)); r = self.ok(yes(say("Use this screenshot and note together.")))
        self.assertIn("do not agree on the price: the picture says $1,800, your note says $1,500", r["say"]); self.assertEqual("Clear up the price: $1,800 or $1,500?", store.get(r["brief"])["todo"][0])


if __name__ == "__main__": unittest.main()
