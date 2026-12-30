"""python3 -m unittest tests.test_core_mac   (the bridge to the computer: stats, folders, focus, projects, screen, claps, installer)"""
import array, json, math, os, pathlib, random, re, shutil, socket, struct, subprocess, sys, tempfile, threading, time, unittest, urllib.request
from unittest import mock
os.environ["OLYMPUS_HOME"] = tempfile.mkdtemp()
from core import store, tools, tools_mac as m
from core.mac import clap, ears, fetch, keep
tools.load(); ROOT = pathlib.Path(__file__).resolve().parent.parent


def yes(name, args):
    """the owner's tap on exactly this call"""
    r = tools.call(name, args); tools.answer(r["approval"], True); return tools.call(name, args)


class Base(unittest.TestCase):
    def setUp(self):
        self.h = pathlib.Path(tempfile.mkdtemp()).resolve(); e = mock.patch.dict(os.environ, {"HOME": str(self.h), "USERPROFILE": str(self.h), "OLYMPUS_HOME": str(self.h / ".olympus")}); e.start(); self.addCleanup(e.stop); self.addCleanup(shutil.rmtree, self.h, True)
        self.told = []; n = mock.patch.object(m, "notify", lambda *a: self.told.append(a)); n.start(); self.addCleanup(n.stop)
        self.w = self.h / "Work"; self.w.mkdir()
    def open(self): self.assertTrue(yes("folder_approve", {"folder": "Work"})["ok"])


class Stats(Base):
    def test_real_numbers_and_cheap(self):
        s = m.stats(); self.assertTrue(all(0 <= s[k] <= 100 for k in ("cpu", "ram", "disk"))); self.assertTrue(s["name"] and s["up"] > 0); time.sleep(1.1); t = time.process_time(); m.stats(); self.assertLess(time.process_time() - t, .05)
    def test_mac_output_is_read_right(self):
        vm = "Mach Virtual Memory Statistics: (page size of 16384 bytes)\nPages free:      1000.\nPages wired down:       200000.\nPages purgeable:      10000.\nAnonymous pages:       300000.\nPages occupied by compressor:       50000.\n\"Translation faults\":      99.\n"
        out = {"vm_stat": vm, "sysctl": "17179869184\n", "pmset": "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1)\t87%; discharging; 5:10 remaining present: true\n"}
        with mock.patch.multiple(m, MAC=True, _kept={}, run=lambda c, *a, **k: next(v for n, v in out.items() if c[0].endswith(n))): self.assertEqual((540000 * 16384, 17179869184), m.memory()); self.assertEqual((87, False), m.battery())
    def test_unreadable_is_none_not_a_guess(self):
        with mock.patch.object(m, "memory", side_effect=TypeError): self.assertIsNone(m.stats()["ram"])


class Folders(Base):
    def test_nothing_before_the_yes_and_nothing_after_the_revoke(self):
        (self.w / "a.txt").write_text("hello"); f = {"path": str(self.w / "a.txt")}; self.assertFalse(tools.call("file_read", f)["ok"]); self.assertEqual("waiting", tools.call("folder_approve", {"folder": "Work"})["kind"]); self.assertFalse(tools.call("file_read", f)["ok"])
        self.open(); self.assertEqual("hello", tools.call("file_read", f)["text"]); self.assertEqual("hello", tools.call("file_read", {"path": "a.txt"})["text"]); tools.call("folder_revoke", {"folder": "Work"}); self.assertFalse(tools.call("file_read", f)["ok"])
    def test_no_way_out_of_the_folder(self):
        self.open(); (self.h / "out.txt").write_text("private"); (self.h / "Workshop").mkdir(); (self.h / "Workshop/x.txt").write_text("private"); (self.w / "link.txt").symlink_to(self.h / "out.txt"); (self.w / "dir").symlink_to(self.h); (self.w / "loop").symlink_to(self.w / "loop")
        for p in ("../out.txt", "link.txt", "dir/out.txt", "loop", str(self.h / "out.txt"), str(self.h / "Workshop/x.txt"), "/etc/passwd", "~/out.txt", "a\0b", "missing.txt"): self.assertFalse(tools.call("file_read", {"path": p})["ok"], p)
        self.assertEqual([], tools.call("file_search", {"words": "private"})["items"]); self.assertFalse(tools.call("doc_create", {"name": "x", "text": "x", "folder": "dir"})["ok"]); self.assertFalse(tools.call("doc_create", {"name": "x", "text": "x", "folder": ".."})["ok"])
    def test_never_keys_or_passwords(self):
        bad = [".env", ".env.local", "prod.env", ".ssh/id_rsa", ".SSH/config", ".git/config", "credentials.json", "aws credentials.txt", "my-passwords.txt", "id_ed25519", "server.pem", "login.keychain-db", "Login Data", "cookies.sqlite", "Chrome/x.txt", "Library/x.txt", "key4.db", "token.json"]
        for b in bad: p = self.w / b; p.parent.mkdir(exist_ok=True); p.write_text("needle")
        (self.w / "tokens.css").write_text("needle"); self.open()
        for b in bad: self.assertEqual("denied", tools.call("file_read", {"path": b})["kind"], b)
        self.assertEqual(["tokens.css"], [i["name"] for i in tools.call("file_search", {"words": "needle"})["items"]])
        (self.w / "n.md").write_text("api_key=abcdefgh12345"); self.assertNotIn("abcdefgh", tools.call("file_read", {"path": "n.md"})["text"])
    def test_folders_that_are_never_approved(self):
        for d in (".ssh", "Library/Keychains", ".olympus/x"): (self.h / d).mkdir(parents=True, exist_ok=True)
        (self.h / "nice").symlink_to(self.h / ".ssh")
        for d in ("~", "/", str(self.h.parent), ".ssh", "nice", "Library", "Library/Keychains", ".olympus", "/etc", "nowhere"): self.assertFalse(yes("folder_approve", {"folder": d})["ok"], d)
        self.assertEqual([], m.roots())
    def test_an_approved_folder_swapped_for_a_link_is_closed(self):
        self.open(); (self.h / "other").mkdir(); (self.h / "other/a.txt").write_text("x"); self.w.rmdir(); self.w.symlink_to(self.h / "other"); self.assertFalse(tools.call("file_read", {"path": "a.txt"})["ok"]); self.assertEqual([], tools.call("file_search", {"words": "x"})["items"])
    def test_document_never_overwrites_and_twice_is_once(self):
        self.open(); a = tools.call("doc_create", {"name": "../../Plan: Q1", "text": "one"}); b = tools.call("doc_create", {"name": "../../Plan: Q1", "text": "one"}); c = tools.call("doc_create", {"name": "../../Plan: Q1", "text": "two"})
        self.assertEqual((a["path"], self.w), (b["path"], pathlib.Path(a["path"]).parent)); self.assertNotEqual(a["path"], c["path"]); self.assertEqual(2, len(list(self.w.iterdir()))); self.assertEqual("one", pathlib.Path(a["path"]).read_text())
    def test_not_text_and_a_pipe_do_not_hang(self):
        self.open(); (self.w / "p.pdf").write_bytes(b"%PDF"); (self.w / "b.txt").write_bytes(b"\0\1"); hasattr(os, "mkfifo") and os.mkfifo(self.w / "f.txt"); [self.assertFalse(tools.call("file_read", {"path": p})["ok"]) for p in ("p.pdf", "b.txt", "f.txt")]


class Focus(Base):
    def test_start_twice_is_one_and_stop(self):
        a = tools.call("focus_start", {"minutes": 25}); b = tools.call("focus_start", {"minutes": 25}, "edith"); self.assertEqual(a["focus"]["id"], b["focus"]["id"]); self.assertFalse(tools.call("focus_start", {"minutes": 50})["ok"]); self.assertEqual("Focus: 25 minutes left.", tools.call("focus_status")["say"])
        self.assertIn("Stopped", tools.call("focus_stop")["say"]); self.assertIn("No focus", tools.call("focus_stop")["say"]); self.assertEqual([], self.told)
    def test_survives_a_restart_and_tells_once(self):
        run = lambda code: subprocess.run([sys.executable, "-c", "from core import tools, tools_mac as m; m.notify=lambda *a: print('TOLD'); " + code + "; import time; time.sleep(.1)"], cwd=ROOT, capture_output=True, text=True).stdout
        run("tools.call('focus_start', {'minutes': 5, 'title': 'Letters'})"); self.assertEqual("Letters: 5 minutes left.", run("print(m.focus_status({})['say'])").strip())
        r = m.focus(); store.put("event", {"ends": time.time() - 1}, id=r["id"]); T = [threading.Thread(target=m.focus) for _ in range(8)]; [t.start() for t in T]; [t.join() for t in T]; time.sleep(.1); self.assertEqual([("Focus done", "Letters: 5 minutes.")], self.told); self.assertEqual("", run("m.focus()")); self.assertEqual("done", store.get(r["id"])["status"])
    def test_the_thread_ends_it(self):
        r = tools.call("focus_start", {"minutes": 1})["focus"]; store.put("event", {"ends": time.time() + .5}, id=r["id"]); s = threading.Event(); t = m.start(s); time.sleep(2.4); s.set(); t.join(3); self.assertEqual(1, len(self.told))


class AppsAndProjects(Base):
    def test_apps_only_from_the_list(self):
        self.assertEqual("Music", m.pick("music", ["Music", "Musicbox"], "app")); self.assertEqual("Google Chrome", m.pick("chrome", ["Google Chrome", "Notes"], "app"))
        for w in ("nope", "../../bin/sh", "note"): self.assertRaises(tools.Refused, m.pick, w, ["Notes", "Notebook"], "app")
        for w in ("START_BOT", "LE_START", "Uninstall X", "Trading Bot"): self.assertTrue(m.BOTS.search(w), w)
        self.assertFalse(m.BOTS.search("NinjaTrader 8") or m.BOTS.search("Alarm") or m.BOTS.search("Robotics Notes"))
        if not m.OS: self.assertEqual("not_ready", tools.call("app_open", {"app": "Notes"})["kind"])
    def test_words_reach_the_tools(self):
        for s, n in {"open trading": "room_open", "open Spotify": "app_open", "focus for 25 minutes": "focus_start", "stop focus": "focus_stop", "how long is focus left": "focus_status", "find files about cedar": "file_search", "open the Cedar project": "project_open", "approve my Documents folder": "folder_approve", "how is my mac": "computer_stats"}.items(): self.assertEqual(n, (tools.match(s) or [None])[0], s)
        for s in ("focus for 25 minutes on the proposal", "focus on the proposal for 25 minutes", "start a 25 minute focus on the proposal"): self.assertEqual(("focus_start", {"minutes": 25, "title": "the proposal"}), tools.match(s))
    def test_a_check_runs_only_after_the_yes_and_without_keys(self):
        self.open(); (self.w / "tests").mkdir(); (self.w / "tests/test_a.py").write_text("import os,unittest\nclass A(unittest.TestCase):\n  def test_a(self): self.assertNotIn('MY_API_KEY', os.environ)\n"); tools.call("project_save", {"title": "Cedar", "folder": str(self.w)}); a = {"project": "Cedar", "check": "python tests"}
        with mock.patch.dict(os.environ, {"MY_API_KEY": "x"}):
            self.assertEqual("denied", tools.call("check_run", a)["kind"]); self.assertTrue(yes("check_allow", a)["ok"]); r = tools.call("check_run", a); self.assertTrue(r["ok"] and r["passed"], r)
        self.assertEqual("bad_input", tools.call("check_run", {"project": "Cedar", "check": "rm -rf ."})["kind"]); (self.w / "b").mkdir(); tools.call("project_save", {"title": "Cedar", "folder": str(self.w / "b")}); self.assertEqual("denied", tools.call("check_run", a)["kind"])
        tools.call("project_save", {"title": "Cedar", "folder": str(self.h)}); self.assertEqual("denied", yes("check_allow", {**a, "check": "git status"})["kind"])



# --- claps: made-up sounds here; the numbers on real recordings are in docs/os/MAC.md --------------------------------------------------------------------------
R = random.Random(7)
def room(sec, level=.001): return [R.gauss(0, level) for _ in range(int(sec * 16000))]
def put(x, at, y): i = int(at * 16000); x[i:i + len(y)] = [a + b for a, b in zip(x[i:i + len(y)], y)]; return x
def burst(freq, sec, loud, q=.9):
    """a short ringing noise around freq that dies away: clap about 1800 Hz, a door 120 Hz, a key 5000 Hz"""
    w = 2 * math.pi * freq / 16000; a = b = 0; y = []
    for i in range(int(sec * 5 * 16000)): a, b = R.gauss(0, 1) + 2 * q * math.cos(w) * a - q * q * b, a; y.append(a * math.exp(-i / sec / 16000))
    top = max(map(abs, y)); return [loud * v / top for v in y]
def hum(sec, f, loud): return [loud * math.sin(math.pi * i / sec / 16000) * sum(math.sin(2 * math.pi * f * k * i / 16000) / k for k in range(1, 12)) for i in range(int(sec * 16000))]
def raw(x): return array.array("h", [max(-32768, min(32767, int(v * 32767))) for v in x]).tobytes()
def heard(x, size=3200): e = clap.Ears(); b = raw(x); return sum(e.feed(b[i:i + size]) for i in range(0, len(b), size))
def two(gap, loud=.4, level=.001, other=1): return put(put(room(4.5, level), 1.5, burst(1800, .02, loud)), 1.5 + gap, burst(1800, .02, loud * other))


class Claps(Base):
    def test_two_claps_near_far_and_in_noise(self):
        for g in (.2, .35, .5, .75):
            for l, n in ((.15, .0003), (.15, .001), (.5, .0003), (.5, .001), (.5, .004), (.9, .001), (.9, .004)): self.assertEqual(1, heard(two(g, l, n)), (g, l, n))          # soft claps in a loud room may be missed: clap again
        self.assertEqual(1, heard(two(.4), 777))                                                     # pieces of any size
    def test_not_one_not_three_not_too_far(self):
        one = put(room(4), 1.5, burst(1800, .02, .5)); self.assertEqual(0, heard(one)); self.assertEqual(0, heard(two(1.2))); self.assertEqual(0, heard(two(.06))); self.assertEqual(0, heard(two(.4, other=.1)))
        x = room(8)
        for i in range(12): put(x, 1.5 + i * .4, burst(1800, .02, .5))
        self.assertEqual(0, heard(x))
    def test_door_typing_speech_and_music_do_not_wake(self):
        door = put(put(room(4), 1.5, burst(120, .05, .9)), 1.95, burst(120, .05, .9)); self.assertEqual(0, heard(door)); keys, talk, beat = room(20), room(20), room(20); t = 1.2
        while t < 18: put(keys, t, burst(5000, .004, R.uniform(.02, .2))); t += R.uniform(.07, .3)
        t = 1.2
        while t < 18: put(talk, t, hum(R.uniform(.12, .4), R.uniform(90, 240), R.uniform(.1, .4))); put(talk, t, burst(4000, .02, .05)); t += R.uniform(.25, .8)
        for i in range(36): put(beat, 1 + i * .5, burst(80 if i % 2 else 1800, .05, .6)); put(beat, 1 + i * .5, hum(.5, 220, .1))
        self.assertEqual([0, 0, 0], [heard(keys), heard(talk), heard(beat)])
    def test_light_enough_and_keeps_no_sound(self):
        e = clap.Ears(); b = raw(room(10)); t = time.process_time(); e.feed(b); self.assertLess(time.process_time() - t, .5); self.assertLess(len(e.rest), 320); self.assertTrue(all("d" not in s for s in e.seen))
    def test_off_until_yes_and_the_stop_closes_it(self):
        opened = []
        def sound(stop):
            opened.append(1)
            while not stop.wait(.01): yield b"\0\0" * 1600
        def gone(): return not ears._thread or not ears._thread.is_alive()
        with mock.patch.multiple(m, OS="mac", MAC=True), mock.patch.multiple(ears, mac_sound=sound, build=lambda: None, ready=lambda: True):
            ears.tend(); self.assertTrue(gone()); self.assertEqual("waiting", tools.call("claps_on")["kind"]); ears.tend(); self.assertTrue(gone())
            self.assertTrue(yes("claps_on", {})["ok"]); time.sleep(.1); self.assertTrue(tools.call("claps_status")["open"]); store.meta("stop", True); ears.tend(); self.assertTrue(gone()); store.meta("stop", None); ears.tend(); self.assertFalse(gone())
            tools.call("claps_off"); self.assertTrue(gone()); self.assertEqual("The microphone is closed.", tools.call("claps_status")["say"]); self.assertEqual(2, len(opened))
    def test_two_claps_wake_him_once(self):
        b, n, e = raw(two(.4) + two(.4)), [], threading.Event()
        with mock.patch.object(ears, "wake", lambda: n.append(1)): ears.listen(lambda s: (b[i:i + 3200] for i in range(0, len(b), 3200)), e); time.sleep(.05)
        self.assertEqual([1], n)
    def test_the_private_line_to_the_mac_helper(self):
        def msg(k, b=b""): return struct.pack("<I", len(b) + 1) + k + b
        def talk(*M): 
            c = socket.create_connection(s.getsockname()); [c.sendall(x) for x in M]; c.close()
        with socket.create_server(("127.0.0.1", 0)) as s:
            s.settimeout(3); got, stop = [], threading.Event(); T = threading.Thread(target=lambda: (talk(msg(b"K", b"wrong"), msg(b"A", b"xx")), talk(msg(b"K", b"key"), msg(b"A", b"abcd"), msg(b"Q")))); T.start()
            with self.assertRaises(ears.Off):
                for p in ears.pieces(s, "key", stop): got.append(p)
            T.join(); self.assertEqual([b"abcd"], got)


class Wake(Base):
    def test_the_packet_on_a_real_socket(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s: s.bind(("127.0.0.1", 0)); s.settimeout(2); ears.packet(ears.address("1a:2b:3c:4d:5e:6f"), s.getsockname(), 1); self.assertEqual(b"\xff" * 6 + bytes.fromhex("1a2b3c4d5e6f") * 16, s.recv(500))
    def test_address(self):
        for a in ("1A-2B-3C-4D-5E-6F", "1a2b3c4d5e6f", " 1a 2b 3c 4d 5e 6f "): self.assertEqual("1A-2B-3C-4D-5E-6F", ears.address(a))
        for a in ("", "1A-2B", "00:00:00:00:00:00", "1A-2B-3C-4D-5E-6F-70", "zz-2B-3C-4D-5E-6F"): self.assertRaises(tools.Refused, ears.address, a)
        self.assertEqual("not_ready", tools.call("pc_wake")["kind"]); self.assertEqual("pc_save", tools.match("my PC address is 1A-2B-3C-4D-5E-6F")[0]); self.assertTrue(tools.call("pc_save", {"address": "1A-2B-3C-4D-5E-6F"})["ok"])
    def test_words(self):
        for s, n in {"wake up jarvis": "jarvis_wake", "wake my PC": "pc_wake", "listen for two claps": "claps_on", "turn off the clap listener": "claps_off", "are you listening": "claps_status"}.items(): self.assertEqual(n, (tools.match(s) or [None])[0], s)
        self.assertNotEqual("claps_off", (tools.match("turn off the lights") or [None])[0])


class Screen(Base):
    def test_only_when_he_asks_and_gone_after_two_minutes(self):
        def shot(cmd, *a, **k): pathlib.Path(cmd[-1]).write_bytes(b"jpg"); return ""
        with mock.patch.multiple(m, MAC=True, OS="mac", run=shot), mock.patch.multiple(ears, build=lambda: None, ready=lambda: True):
            self.assertEqual("denied", tools.call("screen_look", mission="m1")["kind"]); a, b = tools.call("screen_look"), tools.call("screen_look", {"save": True}); p, q = pathlib.Path(a["path"]), pathlib.Path(b["path"])
            self.assertEqual((0o666 if os.name == "nt" else 0o600, self.h / ".olympus/screen"), (p.stat().st_mode & 0o777, p.parent)); ears.tidy(); self.assertTrue(p.exists()); [os.utime(x, (1, 1)) for x in (p, q)]; ears.tidy(); self.assertEqual((False, True), (p.exists(), q.exists()))
    def test_no_permission_is_said_in_plain_words(self):
        with mock.patch.multiple(m, MAC=True, OS="mac", run=lambda c, *a, **k: pathlib.Path(c[-1] + ".why").write_text("permission") and ""), mock.patch.multiple(ears, build=lambda: None, ready=lambda: True): r = tools.call("screen_look"); self.assertEqual("not_ready", r["kind"]); self.assertIn("Screen & System Audio Recording", r["say"])


@unittest.skipUnless(sys.platform == "linux", "a real Mac runs the real line: .github/workflows/mac-core-test.yml")
class Install(Base):
    """the real script on this Linux, with stand-ins for the Mac's own commands and a local copy of GitHub"""
    def test_new_twice_broken_and_removed(self):
        import http.server
        files = {str(f.relative_to(ROOT)): f.read_bytes() for d in fetch.FOLDERS if (ROOT / d).is_dir() for f in (ROOT / d).rglob("*") if f.is_file() and "__pycache__" not in f.parts and ".venv" not in f.parts}; files.update({p: (ROOT / p).read_bytes() for p in fetch.ALSO if p != "trading_off.json"}); bad = set()          # one is missing: no harm
        class Git(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                p = self.path.split("?")[0]; c, b = 200, b""
                if "/commits/" in p: b = json.dumps({"sha": "a" * 40}).encode()
                elif "/git/trees/" in p: d = p.split(":", 1)[1] + "/"; b = json.dumps({"tree": [{"path": k[len(d):], "type": "blob", "mode": "100644", "sha": fetch.blob(v)} for k, v in files.items() if k.startswith(d)]}).encode()
                else: k = p.split("/", 4)[4]; c, b = (200, b"broken" if k in bad else files[k]) if k in files else (404, b"")
                self.send_response(c); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Git); threading.Thread(target=s.serve_forever, daemon=True).start(); self.addCleanup(s.shutdown); u = f"http://127.0.0.1:{s.server_address[1]}"
        fake, log = self.h / "fake", self.h / "log"; fake.mkdir(); port = socket.create_server(("127.0.0.1", 0)); n = port.getsockname()[1]; port.close()
        def cmd(name, text): (fake / name).write_text("#!/bin/bash\n" + text); (fake / name).chmod(0o755)
        cmd("uname", "echo Darwin"); cmd("open", f'echo "open $*" >> {log}'); cmd("xcode-select", "exit 1")
        cmd("uv", f'echo "uv $*" >> {log}; case "$1" in venv) d="${{@: -1}}"; mkdir -p "$d/bin"; printf \'#!/bin/bash\\nexec {sys.executable} "$@"\\n\' > "$d/bin/python"; chmod 755 "$d/bin/python";; esac')
        cmd("launchctl", f"""echo "launchctl $*" >> {log}; P={self.h}/pid
case "$1" in
  bootstrap) {sys.executable} - "$3" <<'E'
import plistlib, subprocess, sys
p = plistlib.load(open(sys.argv[1], "rb")); f = open(p["StandardOutPath"], "ab"); q = subprocess.Popen(p["ProgramArguments"], cwd=p["WorkingDirectory"], stdout=f, stderr=f, stdin=subprocess.DEVNULL, start_new_session=True); open("{self.h}/pid", "w").write(str(q.pid))
E
  ;;
  bootout) [ -f $P ] && kill $(cat $P) && rm $P;; print) [ -f $P ];;
esac""")
        self.addCleanup(lambda: (self.h / "pid").exists() and os.kill(int((self.h / "pid").read_text()), 9))
        sh = self.h / "olympus.sh"; sh.write_text((ROOT / "docs/mac/olympus.sh").read_text().replace(":4870", f":{n}")); env = {**os.environ, "HOME": str(self.h), "PATH": f"{fake}:/usr/bin:/bin", "OLY_RAW": u, "OLY_API": u, "OLYMPUS_PORT": str(n), "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}; env.pop("OLYMPUS_HOME")
        run = lambda *a: subprocess.run(["/bin/bash", str(sh), *a], env=env, capture_output=True, text=True, timeout=90); o = self.h / ".olympus"
        r = run(); self.assertEqual(0, r.returncode, r.stdout + r.stderr); self.assertIn("OLYMPUS IS ON", r.stdout); self.assertEqual((3, 0), (r.stdout.count("   works: "), r.stdout.count("DOES NOT")), r.stdout); self.assertIn(f"open http://127.0.0.1:{n}", log.read_text()); self.assertTrue((o / "core.db").is_file())
        f = subprocess.run([str(o / "py/bin/python"), "-W", "ignore", "-c", "from core import tools; tools.load(); print([tools.call(n)['ok'] for n in ('friday_check', 'friday_brief', 'friday_incidents')], tools.BROKEN)"], cwd=o / "app", env=env | {"OLYMPUS_HOME": str(self.h / "f")}, capture_output=True, text=True); self.assertEqual("[True, True, True] {}", f.stdout.strip(), f.stderr)
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f"http://127.0.0.1:{n}/api/status") as x: self.assertEqual({}, json.load(x)["broken"])
        self.assertIn("Tools ready", subprocess.run([str(o / "bin/olympus"), "status"], env=env, capture_output=True, text=True).stdout)
        v = (o / "app/core/store.py").stat().st_ino; r = run(); self.assertEqual(0, r.returncode, r.stdout + r.stderr); self.assertEqual(1, log.read_text().count("uv venv")); self.assertNotEqual(v, (o / "app/core/store.py").stat().st_ino)
        files["core/store.py"] += b"#"; bad.add("core/store.py"); r = run(); self.assertEqual(1, r.returncode); self.assertIn("damaged", r.stdout); self.assertTrue((o / "app/core/store.py").is_file()); self.assertFalse((o / "app.new").exists())
        r = run("remove"); self.assertEqual(0, r.returncode); self.assertTrue((o / "core.db").is_file()); self.assertFalse((o / "app").exists() or (o / "py").exists() or (self.h / "Library/LaunchAgents/io.github.dcondax1-wq.olympus.plist").exists())
    def test_every_file_the_core_reads_comes_along(self):
        for f in [f for d in fetch.FOLDERS for f in (ROOT / d).rglob("*.py") if ".venv" not in f.parts]:
            for p in re.findall(r"""/ ["']((?:agency|research|docs|tools)/[\w./-]+\.\w+)["']""", f.read_text("utf-8")): self.assertTrue(p in fetch.ALSO or p.startswith(tuple(d + "/" for d in fetch.FOLDERS)), f"{f.name} reads {p}: add it to ALSO in core/mac/fetch.py")
    def test_windows_keeper_starts_it_again(self):
        n = []
        with mock.patch.object(keep, "HOME", self.h), mock.patch.object(keep.subprocess, "run", lambda c, **k: n.append(c)): keep.main(3, 0)
        self.assertEqual([[sys.executable, "-m", "core"]] * 3, n)


if __name__ == "__main__": unittest.main()
