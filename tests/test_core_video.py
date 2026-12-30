"""YouTube -> Obsidian (core/tools_video.py, core/video_notes.py) against a stand-in for Google and YouTube. Made-up videos only, no internet, about ten seconds.
python -X utf8 -m unittest tests.test_core_video"""
import datetime as dt, functools, http.server, json, os, pathlib, re, shutil, subprocess, tempfile, threading, time, unittest, urllib.parse
from unittest import mock
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp()
from core import store, tools, tools_video as V, video_notes as N
from core.adapters import vault
ROOT = pathlib.Path(__file__).resolve().parent.parent; W = "https://www.youtube.com/watch?v="; KEY = "AQ.stand-in-key-000000000000"; T0 = dt.datetime(2026, 12, 30, 18, tzinfo=dt.timezone.utc).timestamp()
vid = lambda n: f"vid{n:08d}"
G = {}


def said(v, **k): return {"length": "20:00", "subject": "Pricing", "summary": f"About {v}.", "points": [{"at": "01:05", "kind": "rule", "text": f"Ask $500 first, says {v}."}, {"at": "1:02:03", "kind": "number", "text": "Call 40 shops a day."}], "unproven": [{"at": "02:00", "text": "He earns $40K a month."}], "use": ["Try the opener on ten shops."], "tags": ["pricing", "cold calling"], **k}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, x, kind="application/json"): b = x.encode() if isinstance(x, str) else json.dumps(x).encode(); self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def err(self, code, say): self.out(code, {"error": {"code": code, "message": say}})
    def google(self):
        assert KEY not in self.path
        if G.get("verify"): self.err(403, "Project 1 must be verified before it can use the Gemini API Free tier. Verify the project at https://aistudio.google.com/verify?project=1, or set up billing"); return False
        if self.headers.get("x-goog-api-key") != KEY: self.err(400, "API key not valid. Please pass a valid API key."); return False
        return True
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if not self.google(): return
        G["posts"].append(b); m = b["model"]
        if e := G["post"].get(m): return self.err(*e)
        if G.get("no_schema") and "response_format" in b: return self.err(400, "Unknown field response_format")
        i = f"job/{len(G['jobs'])}"; G["jobs"][i] = b; self.out(200, {"id": i, "status": "in_progress"})
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); G["gets"].append(self.path)
        if u.path == "/oembed":
            v = q["url"][-11:]
            if v in G["gone"]: return self.err(404, "x")
            if v in G["closed"]: return self.err(401, "x")
            return self.out(200, {"title": f"Title: {v}?", "author_name": f"Channel {v[-1]}"})
        if u.path == "/feeds/videos.xml":
            if "nothere" in u.query: return self.err(404, "x")
            return self.out(200, '<feed xmlns="http://www.w3.org/2005/Atom" xmlns:yt="http://www.youtube.com/xml/schemas/2015"><title>Shop Talk</title>' + "".join(f"<entry><yt:videoId>{vid(n)}</yt:videoId><title>Talk {n}</title><author><name>Shop Talk</name></author></entry>" for n in range(700, 715)) + "</feed>", "text/xml")
        if not self.google(): return
        if u.path.startswith("/data/"): return self.err(403, "Requests to this API are blocked for this key") if not G.get("data") else self.out(200, {"items": [{"id": {"videoId": vid(800)}, "snippet": {"title": "Found", "channelTitle": "C"}}]})
        if u.path == "/models": return self.out(200, {"models": []})
        b = G["jobs"].get(urllib.parse.unquote(u.path.split("/interactions/")[1])) if "/interactions/" in u.path else None
        if not b: return self.err(404, "not found")
        if G["running"]: return self.out(200, {"status": "in_progress"})
        p = b["input"][0]
        if p["type"] == "text": a = {"agree": [{"text": "Ask for money first.", "videos": [1, 2]}, {"text": "Only one says so.", "videos": [1, 99]}], "differ": [], "test": ["Ask ten shops."]}
        else:
            v = p["uri"][-11:]
            if e := G["fail"].get((v, b["model"])) or G["fail"].get(v): return self.out(200, {"status": "failed", "errors": [{"code": "x", "message": e}]})
            a = G["say"].get(v) or said(v)
        self.out(200, {"status": "completed", "steps": [{"type": "thought", "summary": [{"type": "text", "text": "{no"}]}, {"type": "processing_call", "id": "c"}, {"type": "model_output", "content": [{"type": "text", "text": "```json\n" + (a if isinstance(a, str) else json.dumps(a)) + "\n```"}]}]})


class Video(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=c.s.serve_forever, daemon=True).start(); u = f"http://127.0.0.1:{c.s.server_port}"; c.safe = {}
        c.P = [mock.patch.object(V, "GOOGLE", u), mock.patch.object(V, "YT", u), mock.patch.object(V, "DATA", u + "/data"), mock.patch.object(vault, "usable", lambda: True), mock.patch.object(vault, "get", c.safe.get), mock.patch.object(vault, "put", c.safe.__setitem__), mock.patch.object(vault, "drop", lambda n: c.safe.pop(n, None)), mock.patch.dict(os.environ, {"no_proxy": "127.0.0.1"})]
        [p.start() for p in c.P]; tools.load()
    @classmethod
    def tearDownClass(c): [p.stop() for p in c.P]; c.s.shutdown(); c.s.server_close()
    def setUp(self):
        G.clear(); G.update(posts=[], gets=[], jobs={}, post={}, fail={}, say={}, gone=set(), closed=set(), running=False)
        os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp(); self.root = pathlib.Path(tempfile.mkdtemp()); os.environ["OLY_VAULT"] = str(self.root); self.safe["gemini"] = {"key": KEY}; V._key[:] = [0, None]; self.now = T0
    def tearDown(self): shutil.rmtree(self.root, True); shutil.rmtree(os.environ["OLYMPUS_HOME"], True)
    def run_all(self, most=60, step=61):
        for _ in range(most):
            V.turn(self.now); self.now += step
            if not V.rows("waiting") and not V.rows("watching") and not store.find("videosum", status="watching"): V.turn(self.now); return
    def notes(self): return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*.md"))
    def go(self, tool, **a):
        with mock.patch.object(V, "tell", functools.partial(self.tell, self.now)): return tools.call(tool, a)
    tell = staticmethod(V.tell)

    def test_links_in_every_form_and_no_doubles(self):
        a = "dQw4w9WgXcQ"; forms = [f"https://www.youtube.com/watch?v={a}", f"youtu.be/{a}?t=5", f"https://m.youtube.com/watch?app=desktop&v={a}&list=PLabcdefghijkl", f"https://youtube.com/shorts/{a}?x=1", f"https://www.youtube.com/live/{a}", f"https://www.youtube-nocookie.com/embed/{a}", f"https://music.youtube.com/watch?v={a}&si=q"]
        for f in forms: self.assertEqual([a], V.VIDEO.findall(f), f)
        self.assertEqual([], V.VIDEO.findall(f"https://youtube.example/watch?v={a} https://www.youtube.com/watch?v={a}x"))
        r = self.go("video_add", links=" ".join(forms) + f"\n{W}{vid(1)}, {W}{vid(2)};{W}{vid(3)}"); self.assertEqual((4, 0, 0), (r["new"], r["had"], r["gone"]), r); self.assertEqual((0, 4), (lambda r: (r["new"], r["had"]))(self.go("video_add", links=" ".join(forms) + f" {W}{vid(1)} {W}{vid(2)} {W}{vid(3)}")))
        G["gone"] = {vid(4)}; G["closed"] = {vid(5)}; r = self.go("video_add", links=f"{W}{vid(4)} {W}{vid(5)}"); self.assertEqual((1, 1), (r["new"], r["gone"])); self.assertFalse(self.go("video_add", links="https://example.com")["ok"])
    def test_a_video_becomes_a_note(self):
        self.go("video_add", links=W + vid(1), subject="Web agency"); self.run_all(); p = f"Videos/Web agency/Title {vid(1)}.md"; self.assertIn(p, self.notes()); t = (self.root / p).read_text("utf-8")
        for x in (f'olympus_video: "{vid(1)}"', W + vid(1), "Channel 1", "20:00", f"[1:05](https://youtu.be/{vid(1)}?t=65) **Rule:** Ask $500 first", "?t=3723)", "Claimed without proof", "He earns $40K", "Try the opener", "[[Videos/Videos Home|Videos Home]]", "tags: [video, pricing, cold-calling]", "not proof"): self.assertIn(x, t)
        self.assertIn(f"[[{p[:-3]}|Title: {vid(1)}?]]", (self.root / "Videos/Videos Home.md").read_text("utf-8")); self.assertFalse(list(self.root.rglob("*.tmp")))
        b = G["posts"][0]; self.assertEqual(("gemini-helium", True, "low"), (b["model"], b["background"], b["generation_config"]["thinking_level"])); self.assertEqual({"type": "video", "uri": W + vid(1), "processing": "auto"}, b["input"][0]); self.assertEqual("text", b["input"][1]["type"]); self.assertEqual("application/json", b["response_format"]["mime_type"]); self.assertLess(set(b), {"model", "input", "background", "generation_config", "response_format", "x"})
        self.assertAlmostEqual(20 / 60, self.go("video_left")["hours"]["used"], 1)
    def test_a_restart_in_the_middle_asks_google_only_once(self):
        G["running"] = True; self.go("video_add", links=W + vid(1)); V.turn(self.now); self.assertEqual(1, len(V.rows("watching"))); store._local.path = None          # as after a new start: only the file is left
        G["running"] = False; self.now += 100; self.run_all(); self.assertEqual(1, len([b for b in G["posts"] if b["input"][0]["type"] == "video"])); self.assertEqual("done", V.rows()[0]["status"])
        self.go("video_add", links=W + vid(2)); G["running"] = True; V.turn(self.now); G["jobs"].clear(); G["running"] = False; self.now += 100; self.run_all(); self.assertEqual({"done"}, {v["status"] for v in V.rows()})          # Google forgot it: once more
    def test_a_lost_line_changes_nothing(self):
        self.go("video_add", links=W + vid(1)); before = V.rows()[0]
        with mock.patch.object(V, "GOOGLE", "http://127.0.0.1:9"): self.assertEqual(60, V.turn(self.now)); self.assertEqual(before, V.rows()[0])
        self.run_all(); self.assertEqual("done", V.rows()[0]["status"])
    def test_eight_hours_a_day_then_on_after_midnight_in_california(self):
        self.go("video_add", links=" ".join(W + vid(n) for n in range(1, 13))); G["say"] = {vid(n): said(vid(n), length="1:00:00") for n in range(1, 13)}
        for _ in range(12): V.turn(self.now); self.now += 61
        n = len(V.rows("done")); self.assertEqual(8, n); s = self.go("video_left"); self.assertEqual(("full", 0), (s["state"], s["hours"]["left"])); self.assertIn("free limit", s["say"]); posts = len(G["posts"]); V.turn(self.now); self.assertLessEqual(len(G["posts"]) - posts, 1)
        r = V.reset(self.now); self.assertEqual("2026-12-31 00:01", V.pacific(r).strftime("%Y-%m-%d %H:%M")); self.now = r; self.run_all(); self.assertEqual(12, len(V.rows("done")))
        for t, h in (("2026-07-01 12:00", 5), ("2026-03-08 09:59", 1), ("2026-03-08 10:00", 3), ("2026-11-01 08:59", 1), ("2026-11-01 09:00", 1), ("2026-12-30 08:00", 0)): self.assertEqual(h, V.pacific(dt.datetime.fromisoformat(t).replace(tzinfo=dt.timezone.utc).timestamp()).hour, t)
    def test_limits_of_one_model_and_of_a_minute(self):
        G["post"] = {"gemini-helium": (429, "Quota exceeded GenerateRequestsPerDayPerProjectPerModel-FreeTier")}; self.go("video_add", links=W + vid(1)); self.run_all(); self.assertEqual("gemini-4-hydrogen", V.rows()[0]["model"]); self.assertGreater(store.meta("video.rest")["gemini-helium"], self.now + 3600)
        G["post"] = {m: (429, "RESOURCE_EXHAUSTED: try again in a minute") for m in V.book()["models"]}; self.go("video_add", links=W + vid(2)); [V.turn(self.now) for _ in range(5)]; n = len(G["posts"]); [V.turn(self.now + 5) for _ in range(5)]; self.assertEqual(n, len(G["posts"])); self.assertEqual(0, V.rows("waiting")[0]["tries"])
        G["post"] = {}; self.now += 70; self.run_all(); self.assertEqual(2, len(V.rows("done")))
        V.limited("You have exceeded the 8 hours of YouTube video per day", "gemini-helium", self.now); self.assertTrue(V.full(self.now)); self.assertFalse(V.full(V.reset(self.now)))
        G["fail"][vid(3)] = "RESOURCE_EXHAUSTED per minute"; self.go("video_add", links=W + vid(3)); self.now = V.reset(self.now); V.turn(self.now); self.now += 30; V.turn(self.now); self.assertEqual(0, next(v for v in V.rows() if v["vid"] == vid(3))["tries"])
    def test_what_google_cannot_watch(self):
        G["fail"] = {vid(1): "video is private", (vid(2), "gemini-helium"): "INVALID_ARGUMENT"}; self.go("video_add", links=f"{W}{vid(1)} {W}{vid(2)}"); self.run_all(200, 600); S = {v["vid"]: v for v in V.rows()}
        self.assertEqual(("failed", "done"), (S[vid(1)]["status"], S[vid(2)]["status"])); self.assertIn("could not watch", S[vid(1)]["why"]); self.assertEqual("gemini-4-hydrogen", S[vid(2)]["model"]); self.assertLessEqual(len([b for b in G["posts"] if vid(1) in json.dumps(b)]), V.TRIES)
        G["fail"] = {}; self.go("video_retry"); self.run_all(); self.assertEqual(2, len(V.rows("done")))
        G["no_schema"] = True; self.go("video_add", links=W + vid(3)); self.run_all(); self.assertEqual(3, len(V.rows("done"))); G["say"][vid(4)] = "not json"; self.go("video_add", links=W + vid(4)); self.run_all(200, 600); self.assertEqual("failed", V.rows("failed")[0]["status"])
    def test_the_key(self):
        self.safe.clear(); V._key[:] = [0, None]; self.assertIn("free Google key", self.go("video_add", links=W + vid(1))["say"]); V.turn(self.now); self.assertEqual([], G["posts"])
        self.assertIn("not right", self.go("video_key", key="WRONG-KEY-000000000000000")["say"]); self.assertEqual({}, self.safe); self.assertEqual("denied", tools.call("video_key", {"key": KEY}, mission="m")["kind"]); r = self.go("video_key", key=f" {KEY[:9]}\n{KEY[9:]} "); self.assertTrue(r["ok"], r); self.assertEqual({"key": KEY}, self.safe["gemini"]); self.run_all(); self.assertEqual("done", V.rows()[0]["status"])
        G["verify"] = True; self.go("video_add", links=W + vid(2)); V.turn(self.now); s = self.go("video_left"); self.assertEqual("hold", s["state"]); self.assertIn("aistudio.google.com/verify?project=1 ", s["say"]); G["verify"] = False; self.go("video_go"); self.run_all(); self.assertEqual(2, len(V.rows("done")))
        for f in [*pathlib.Path(os.environ["OLYMPUS_HOME"]).rglob("*"), *self.root.rglob("*")]:
            if f.is_file(): self.assertNotIn(KEY.encode(), f.read_bytes(), f)
        self.go("video_key_forget"); self.assertEqual({}, self.safe)
    def test_no_vault_yet_and_a_note_of_his_own(self):
        os.environ["OLY_VAULT"] = str(self.root / "later"); self.go("video_add", links=W + vid(1), subject="Web agency"); self.run_all(); s = self.go("video_left"); self.assertEqual((1, False), (s["unwritten"], s["vault"])); self.assertIn("wait for an Obsidian vault", s["say"])
        (self.root / "later/Videos/Web agency").mkdir(parents=True); mine = self.root / f"later/Videos/Web agency/Title {vid(1)}.md"; mine.write_text("my own words"); home = self.root / "later/Videos/Videos Home.md"; home.write_text("mine too"); V.turn(self.now)
        self.assertEqual(("my own words", "mine too"), (mine.read_text(), home.read_text())); self.assertEqual(f"Videos/Web agency/Title {vid(1)} ({vid(1)}).md", V.rows()[0]["note"]); self.assertTrue((home.parent / "Videos Home (2).md").exists())
        f = self.root / "later" / V.rows()[0]["note"]; f.write_text(f.read_text("utf-8") + "\nhis remark\n", "utf-8"); v = V.rows()[0]; h, b = N.text(v); N.write(self.root / "later", N.path(v), b + "\nnew", h, v["vid"]); t = f.read_text("utf-8"); self.assertTrue("his remark" in t and "\nnew\n" in t and t.count(N.A) == 1)
        with mock.patch.object(N, "write", side_effect=PermissionError()): self.go("video_add", links=W + vid(2)); [V.turn(self.now + 61 * n) for n in range(4)]; self.assertIn("cannot be written", self.go("video_left")["folder_say"])
        V.turn(self.now + 400); self.assertEqual("", self.go("video_left")["folder_say"])
    def test_another_device_already_wrote_it(self):
        v = {"vid": vid(1), "title": "T", "channel": "C", "subject": "S", "day": "2026-12-30", "model": "m", "a": N.answer(said("x"))}; h, b = N.text(v); N.write(self.root, N.path(v), b, h, vid(1)); r = self.go("video_add", links=W + vid(1)); self.assertEqual((0, 1), (r["new"], r["had"]))
    def test_a_note_that_came_through_the_phones_door_counts(self):
        v = {"vid": vid(1), "title": "From the phone", "channel": "C", "subject": "Pricing", "day": "2026-12-30", "model": "m", "a": N.answer(said("x"))}; h, b = N.text(v); f = self.root / N.path(v); f.parent.mkdir(parents=True)
        f.write_text('---\nmade-by: "olympus_journal"\n---\n' + h.replace("---", "%%") + f"\n{N.A}\n{b}\n{N.Z}\n", "utf-8"); self.assertEqual("From the phone", N.seen(self.root)[vid(1)]["title"]); self.go("video_add", links=W + vid(1)); self.run_all(); self.assertEqual([], G["posts"])
    def test_a_strangers_words_stay_words(self):
        bad = "<img src=x onerror=1> ```dataviewjs\nx``` [[Claude/MONEY]] ![](http://evil.example/a.png) #tag %% olympus:end %% token=abcdefgh12345678 card 4111 1111 1111 1111 AQ.abcdefghijklmnopqrstuvwxyz"; G["say"][vid(1)] = said("x", summary=bad, subject="../../Inbox/CON", points=[{"at": "zz](http://evil", "kind": "<b>", "text": bad}, "x", {"at": 5}], use=[bad, {}], tags=["a b", "../x", "1", 5, None], unproven="no")
        self.go("video_add", links=W + vid(1)); self.run_all(); p = V.rows()[0]["note"]; t = (self.root / p).read_text("utf-8").split(N.A)[1]; self.assertRegex(p, r"^Videos/[^/.]+/"); self.assertEqual({"Videos"}, {x.name for x in self.root.iterdir()})
        for x in ("<img", "```", "[[Claude", "![", "http://evil", "#tag", "abcdefgh1234", "4111", "AQ.abc"): self.assertNotIn(x, t, x)
        self.assertEqual(1, t.count(N.Z)); self.assertEqual("CON video", N.name("CON")); self.assertEqual("What is it a b c", N.name('What is it? a/b:c.')); self.assertIn("1,234,567,890,123", N.plain("made 1,234,567,890,123 views")); self.assertIn("2021 2022 2023 2024 2026", N.plain("years 2021 2022 2023 2024 2026"))
    def test_what_they_agree_on(self):
        self.go("video_add", links=" ".join(W + vid(n) for n in (1, 2, 3)), subject="Pricing"); self.run_all(); p = self.root / "Videos/Pricing/Pricing - what the videos agree on.md"; t = p.read_text("utf-8"); self.assertIn("Ask for money first.", t); self.assertNotIn("Only one says so", t); self.assertIn("[[Videos/Pricing/Title", t); self.assertIn("Ask ten shops.", t)
        n = len([b for b in G["posts"] if b["input"][0]["type"] == "text"]); [V.turn(self.now + 100 * k) for k in range(5)]; self.assertEqual((1, 1), (n, len([b for b in G["posts"] if b["input"][0]["type"] == "text"]))); self.assertIn("what the videos agree on", (self.root / "Videos/Videos Home.md").read_text("utf-8"))
        r = self.go("video_said", about="calling shops"); self.assertIn("40 shops", r["say"]); self.assertIn("t=3723", r["rows"][0]["url"]); self.assertIn("not proof", r["say"]); self.assertIn("None of the 3", self.go("video_said", about="astronomy")["say"])
    def test_lists_and_finding(self):
        r = self.go("video_list", link="https://www.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaa"); self.assertEqual(15, r["new"], r); self.assertIn("newest 15", r["say"]); self.assertEqual("Shop Talk", V.rows()[0]["channel"]); self.assertIn("Copy channel ID", self.go("video_add", links="https://www.youtube.com/@someone")["say"]); self.assertFalse(self.go("video_list", link="https://www.youtube.com/playlist?list=PLnotherenothere")["ok"])
        r = self.go("video_find", about="cold calling websites", count=3); self.assertTrue(r["ok"] and r["new"] == 3 and "my own list" in r["say"], r); store.meta("video.data.no", None); G["data"] = True; self.assertIn("YouTube's search", self.go("video_find", about="glass blowing", count=2)["say"]); self.assertNotIn(KEY, json.dumps(G["gets"]))
    def test_the_first_list_is_ready(self):
        L = V.book()["videos"]; self.assertTrue(60 <= len(L) <= 100, len(L)); self.assertEqual(len(L), len({v["id"] for v in L})); self.assertFalse({v["id"] for v in L} & {v["id"] for v in V.book("videos.json")["videos"]}); self.assertTrue(all(re.fullmatch(V.ID, v["id"]) and v["title"] and v["channel"] and v["subject"] for v in L))
        r = self.go("video_first"); self.assertEqual(len(L), r["new"]); self.assertEqual([], [g for g in G["gets"] if "oembed" in g]); self.go("video_add", links=W + vid(1)); self.assertEqual(vid(1), V.order(V.rows("waiting"))[0]["vid"]); self.assertEqual(34, self.go("video_first", which="lit")["new"])
    def test_stop_pause_and_taking_out(self):
        self.go("video_add", links=f"{W}{vid(1)} {W}{vid(2)}"); store.meta("stop", True); V.turn(self.now); self.assertEqual([], G["posts"]); store.meta("stop", None); self.go("video_pause", on=True); V.turn(self.now); self.assertEqual([], G["posts"]); self.go("video_drop", id=V.rows()[0]["id"]); self.go("video_go"); self.run_all(); self.assertEqual(["done"], [v["status"] for v in V.rows()])
        s = self.go("video_screen"); self.assertEqual(("idle", 1), (s["state"], len(s["done_rows"])))
    def test_said_in_words(self):
        for s, want in {f"watch these videos: {W}{vid(1)}": "video_add", "watch this playlist https://www.youtube.com/playlist?list=PLabcdefghijkl": "video_list", "find videos about roofing websites and watch them": "video_find", "watch videos about YouTube SEO": "video_find", "how many videos left": "video_left", "What did the videos say about pricing?": "video_said", "pause the videos": "video_pause", "go on with the videos": "video_go", "watch the first list": "video_first"}.items(): self.assertEqual(want, (tools.match(s) or [None])[0], s)
        self.assertEqual({"about": "pricing"}, tools.match("What did the videos say about pricing?")[1])
    @unittest.skipUnless(shutil.which("node"), "no node here")
    def test_the_phone_writes_the_same_note(self):
        a = said("x", summary="Plain <b> [x](http://a.b) #1 token=abcdefgh12345678 4111 1111 1111 1111", points=[{"at": "1:05", "kind": "step", "text": "Do | it *now* `x`"}, {"at": "", "kind": "odd", "text": "No time"}], tags=["Cold Calling", "x", "x", "12"]); v = {"vid": vid(1), "title": 'A "title": [x] / #2?', "channel": "C & D", "subject": "Web: agency", "day": "2026-12-30", "model": "m"}
        js = f"import({json.dumps((ROOT / 'tools/web_public/videos/notes.js').as_uri())}).then(m=>{{const v={json.dumps(v)};v.a=m.answer({json.dumps(a)});console.log(JSON.stringify([m.path(v),m.note(v),m.ids({json.dumps(f'{W}{vid(1)} youtu.be/{vid(2)} x {W}{vid(1)}')}),['7/1/2026 12:00','12/30/2026 07:59'].map(t=>m.day(Date.parse(t+' UTC')))]))}})"
        r = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=30); self.assertEqual("", r.stderr); p, n, ids, days = json.loads(r.stdout); v["a"] = N.answer(a); h, b = N.text(v)
        self.assertEqual(N.path(v), p); self.assertEqual(f"{h}\n{N.A}\n{b}\n{N.Z}\n", n); self.assertEqual([vid(1), vid(2)], ids); self.assertEqual(["2026-07-01", "2026-12-29"], days)


if __name__ == "__main__": unittest.main()
