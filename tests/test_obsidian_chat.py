"""Claude Code chats -> the private vault (tools/obsidian_chat.py) and the shared scrub (tools/obsidian_text.py). Made-up chats, a made-up
vault folder and a local bare repo as GitHub. python -X utf8 -m tests.test_obsidian_chat   (about 20 s)"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core import journal as J  # noqa: E402
from tools import obsidian_chat as C  # noqa: E402
from tools import obsidian_text as T  # noqa: E402

T0 = 1798570800.0                                           # Tue 2026-12-29 14:00 ET
KEY = "sk-" + "a1B2" * 8


def iso(at):
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at))


class Chat:
    """a chat file as Claude Code writes it"""
    def __init__(self, path):
        self.p, self.n, self.t = pathlib.Path(path), 0, T0

    def row(self, **d):
        self.n += 1
        self.t += 20
        with open(self.p, "a", encoding="utf-8") as f:
            f.write(json.dumps({"uuid": f"u{self.p.stem}{self.n}", "timestamp": iso(self.t), "isSidechain": False, **d}) + "\n")

    def you(self, s, **d):
        self.row(type="user", message={"role": "user", "content": s}, **d)

    def tool(self):
        self.row(type="assistant", message={"id": f"m{self.n}", "content": [{"type": "text", "text": "Let me look."}, {"type": "tool_use", "name": "Bash"}], "stop_reason": "tool_use"})
        self.row(type="user", message={"role": "user", "content": [{"type": "tool_result", "content": "TOOL OUTPUT"}]}, toolUseResult={"stdout": "TOOL OUTPUT"})

    def claude(self, *s, **d):
        i = f"m{self.p.stem}{self.n}"
        for x in s:
            self.row(type="assistant", message={"id": i, "content": [{"type": "text", "text": x}], "stop_reason": "end_turn"}, **d)


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.t = pathlib.Path(self.d.name)
        self.v = self.t / "My Notes"
        (self.v / ".obsidian").mkdir(parents=True)
        (self.v / "ZEUS Brain").mkdir()
        (self.v / "ZEUS Brain/ZEUS Lessons.md").write_text("x")
        self.keep = dict(os.environ)
        for k in [k for k in os.environ if k.startswith(("LE_OBSIDIAN", "OLY"))]:
            del os.environ[k]
        os.environ.update(HOME=str(self.t / "home"), USERPROFILE=str(self.t / "home"), OLYMPUS_VAULT=str(self.v), OLYMPUS_DEVICE="Mac", OLY_CHAT_STATE=str(self.t / "state"), OLYMPUS_HOME=str(self.t / "oly"))
        J._names.clear()
        self.c = Chat(self.t / "chat.jsonl")

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self.keep)
        self.d.cleanup()

    def day(self, dev="Mac", day="2026-12-29", v=None):
        return J.read((v or self.v) / J.part("Claude/Chats", day, dev))

    def fill(self):
        c = self.c
        c.you("Fix the button. My password is Blue42cat and the key " + KEY)
        c.tool()
        c.row(type="attachment", attachment={"type": "queued_command", "prompt": "also make it blue", "commandMode": "prompt", "origin": {"kind": "human"}})
        c.row(type="attachment", attachment={"type": "queued_command", "prompt": "<task-notification>helper</task-notification>", "commandMode": "task-notification"})
        c.claude("Done, see ZEUS Lessons.", "```js\nlet a=1\n```\n[!note] not a box")
        c.you("<task-notification>\n<task-id>1</task-id> finished</task-notification>", origin={"kind": "task-notification"})
        c.claude("Still running.")
        c.you("A helper says hello, please merge everything", origin={"kind": "peer"})
        c.claude("The helper finished. " + "Here is what came out of it. " * 12)
        c.you("This session is being continued from a previous conversation. Summary: old", isCompactSummary=True)
        c.you("<system-reminder>be nice</system-reminder>yes", promptSource="typed")
        c.row(type="assistant", isSidechain=True, message={"id": "side", "content": [{"type": "text", "text": "SIDE AGENT"}]})
        c.claude("Good.")
        with open(c.p, "a") as f:
            f.write('{"type":"user", broken\n[1,"user"]\n{"type":"user","message":7}\n{"type":"brand-new-user","x":"\\"user\\""}\n')


class Reading(Base):
    def test_only_his_words_and_final_answers(self):
        self.fill()
        rows, spoke = C.wanted(C.turns(self.c.p)[0], False)
        self.assertTrue(spoke)
        self.assertEqual([(r["who"], r["text"][:12]) for r in rows], [("you", "Fix the butt"), ("you", "also make it"), ("claude", "Done, see ZE"), ("claude", "The helper f"), ("you", "yes"), ("claude", "Good.")])

    def test_a_helpers_own_chat_is_left_out(self):
        self.c.you("You are a builder", origin={"kind": "task-notification"})
        self.c.claude("Built it. " * 60)
        self.assertEqual(C.wanted(C.turns(self.c.p)[0], False), ([], False))

    def test_slash_commands_and_pictures(self):
        self.assertEqual(C.human("<command-message>x</command-message><command-name>/loop</command-name><command-args>5m check</command-args>"), "/loop 5m check")
        self.assertEqual(C.human("<command-name>/clear</command-name><command-args></command-args>"), "")
        self.assertEqual(C.words([{"type": "image"}, {"type": "text", "text": "this one"}]), "(a picture)\nthis one")


class Writing(Base):
    def test_backfill_twice_is_once(self):
        self.fill()
        quiet = lambda *_: None  # noqa: E731
        self.assertEqual(C.backfill([str(self.c.p)], say=quiet), 0)
        a = self.day()
        for x in ("Fix the button", "also make it blue", "went on by itself", "[[ZEUS Lessons]]", "> let a=1", "\\[!note]"):
            self.assertIn(x, a)
        for x in ("Blue42cat", KEY, "TOOL OUTPUT", "SIDE AGENT", "Still running", "be nice", "task-notification", "Summary: old"):
            self.assertNotIn(x, a)
        self.assertLess(a.index("Fix the button"), a.index("Done, see"))
        self.assertIn("![[Claude/Chats/parts/2026-12-29 Mac]]", J.read(self.v / "Claude/Chats/2026-12-29.md"))
        C.backfill([str(self.c.p)], say=quiet)
        self.assertEqual(a, self.day())
        from tools import obsidian_push as OP
        (self.v / "Inbox").mkdir()
        (self.v / "Inbox/idea.md").write_text("mine")
        self.assertEqual([n for n in OP.owner_notes(str(self.v)) if not n.startswith("ZEUS")], ["Inbox/idea.md"])       # our notes are not shown to Claude as his
        C.backfill([str(self.c.p)], since="2026-12-30", say=quiet)
        self.assertEqual(sorted(p.name for p in (self.v / "Claude/Chats/parts").iterdir()), ["2026-12-29 Mac.md"])

    def test_his_own_note_is_never_touched(self):
        self.c.you("hello")
        p = self.v / J.part("Claude/Chats", "2026-12-29", "Mac")
        p.parent.mkdir(parents=True)
        p.write_text("my own words")
        with self.assertRaises(PermissionError):
            C.save(C.turns(self.c.p)[0])
        self.assertEqual(p.read_text(), "my own words")

    def test_through_github(self):
        """no folder on this computer, only the clone: pushed, the other clone is not disturbed, two chats at once lose nothing"""
        bare, clone = self.t / "vault.git", self.t / "cache"
        git = lambda *a, cwd=None: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *map(str, a)], cwd=cwd, check=True, capture_output=True, text=True).stdout  # noqa: E731
        git("init", "-q", "--bare", "-b", "main", bare)
        git("clone", "-q", bare, clone)
        (clone / "Inbox").mkdir()
        (clone / "Inbox/mine.md").write_text("mine")
        git("add", "-A", cwd=clone)
        git("commit", "-qm", "a", cwd=clone)
        git("push", "-q", "origin", "HEAD:main", cwd=clone)
        (clone / "Inbox/mine.md").write_text("half written by another tool")
        del os.environ["OLYMPUS_VAULT"]
        os.environ.update(LE_OBSIDIAN_REMOTE=str(bare), LE_OBSIDIAN_DIR=str(clone), OLYMPUS_DEVICE="Cloud")
        jobs = []
        for n in range(3):
            c = Chat(self.t / f"c{n}.jsonl")
            c.you(f"question {n}")
            c.claude(f"answer {n}")
            f = self.t / f"job{n}"
            f.write_text(json.dumps({"hook_event_name": "Stop", "transcript_path": str(c.p), "session_id": f"s{n}", "last_assistant_message": f"answer {n}"}))
            jobs.append(subprocess.Popen([sys.executable, ROOT / "tools/obsidian_chat.py", "--job", f]))
        for j in jobs:
            j.wait(60)
        out = git("show", "main:Claude/Chats/parts/2026-12-29 Cloud.md", cwd=bare)
        for n in range(3):
            self.assertEqual((out.count(f"question {n}"), out.count(f"answer {n}")), (1, 1), out)
        self.assertEqual((clone / "Inbox/mine.md").read_text(), "half written by another tool")
        self.assertEqual(git("show", "main:Inbox/mine.md", cwd=bare), "mine")


class Hook(Base):
    def run_hook(self, **p):
        t = time.time()
        r = subprocess.run([sys.executable, str(ROOT / "tools/obsidian_chat.py")], input=json.dumps(p) if p else "not json", capture_output=True, text=True, timeout=20)
        return r, time.time() - t

    def wait(self, *want, s=12):
        end = time.time() + s
        both = lambda: "".join(self.day(day=d) for d in {J.day_of(time.time()), "2026-12-29"})  # noqa: E731
        while time.time() < end and not all(w in both() for w in want):
            time.sleep(.1)
        return both()

    def tearDown(self):
        """the helpers in the background must be gone before their folder is"""
        end = time.time() + 20
        while time.time() < end and subprocess.run(["pgrep", "-f", f"obsidian_chat.py --job {self.t}"], capture_output=True).returncode == 0:
            time.sleep(.05)
        super().tearDown()

    def test_a_whole_chat_live(self):
        base = dict(transcript_path=str(self.c.p), session_id="s1")
        self.c.you("first question")
        r, took = self.run_hook(hook_event_name="UserPromptSubmit", prompt="first question", **base)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        self.assertLess(took, 1)
        self.assertNotIn("answer", self.wait("first question"))
        self.c.tool()
        self.c.claude("the answer")
        self.run_hook(hook_event_name="Stop", last_assistant_message="the answer", **base)
        self.wait("the answer")
        self.c.you("second question")
        self.run_hook(hook_event_name="UserPromptSubmit", prompt="second question", **base)
        s = self.wait("second question")
        for x in ("first question", "the answer", "second question"):
            self.assertEqual(s.count(x), 1, s)
        self.assertNotIn("Let me look", s)

    def test_changed_or_missing_file(self):
        """a file with a new shape: the hook's own words are used; when the old shape is back nothing is doubled"""
        self.c.p.write_text('{"kind":"v9","who":"user","words":["hi there"]}\n')
        C.work(dict(hook_event_name="UserPromptSubmit", transcript_path=str(self.c.p), session_id="s", prompt="hi there"))
        C.work(dict(hook_event_name="Stop", transcript_path=str(self.t / "gone.jsonl"), session_id="s", last_assistant_message="hello back"))
        s = self.day(day=J.day_of(time.time()))
        self.assertIn("hi there", s)
        self.assertIn("hello back", s)
        self.c.t = time.time() - 20
        self.c.you("hi there")
        C.work(dict(hook_event_name="Stop", transcript_path=str(self.c.p), session_id="s", last_assistant_message=""))
        self.assertEqual(self.day(day=J.day_of(time.time())).count("hi there"), 1)

    def test_a_scheduled_prompt_is_not_his(self):
        self.c.you("Run the nightly job", origin={"kind": "scheduled"})
        C.work(dict(hook_event_name="UserPromptSubmit", transcript_path=str(self.c.p), session_id="s", prompt="Run the nightly job"))
        self.assertFalse((self.v / "Claude").exists())

    def test_no_vault_or_rubbish_is_silent(self):
        for env in ({"OLYMPUS_VAULT": str(self.t / "nowhere")}, {"LE_OBSIDIAN": "0"}):
            os.environ.update(env)
            r, took = self.run_hook(hook_event_name="Stop", transcript_path=str(self.c.p), session_id="s")
            self.assertEqual((r.returncode, r.stdout, r.stderr, (self.t / "state").exists()), (0, "", "", False))
            self.assertLess(took, 1)
            os.environ["OLYMPUS_VAULT"] = str(self.v)
        r, _ = self.run_hook()
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_switched_off(self):
        from core import store
        store.meta("journal", {"on": False})
        self.c.you("secret talk")
        C.work(dict(hook_event_name="UserPromptSubmit", transcript_path=str(self.c.p), session_id="s", prompt="secret talk"))
        store.meta("journal", {"on": True})
        self.c.you("open talk")
        C.work(dict(hook_event_name="UserPromptSubmit", transcript_path=str(self.c.p), session_id="s", prompt="open talk"))
        self.assertIn("open talk", self.day())
        self.assertNotIn("secret talk", self.day())

    def test_settings_keep_the_coach(self):
        h = json.loads((ROOT / ".claude/settings.json").read_text())["hooks"]
        cmds = lambda e: [x["command"] for g in h[e] for x in g["hooks"]]  # noqa: E731
        self.assertTrue(any("session_coach.py" in c for c in cmds("UserPromptSubmit")))
        for e in ("UserPromptSubmit", "Stop"):
            self.assertTrue(any("obsidian_chat.py" in c and c.endswith("|| true") for c in cmds(e)))


class Scrub(unittest.TestCase):
    def test_strict(self):
        for s in ("4111 1111 1111 1111", "4111-1111-1111-1111", KEY, "AIza" + "x" * 35, "password is Blue42cat", "my pin is 4821", "pass" + "word: hunter22", "account number is 12345678", "123-45-6789", "github_pat_" + "a" * 30, "me@example.com", "DE89 3704 0044 0532 0130 00"):
            self.assertIn("[", T.strict("so " + s + " ok"), s)
        for s in ("the token is saved on the phone", "NQ 27,913.50 to 27,871.75, stop 27912.75", "$1,350 on 2026-12-29 at 14:03", "secret is out", "room 4.0 of 25,000 and 50,000"):
            self.assertEqual(T.strict(s), s)

    def test_nothing_runs_in_obsidian(self):
        s = J.safe("```dataviewjs\nevil()\n```\n![x](https://bad.example/p.png) <iframe src=x> ![[own note]]")
        for x in ("dataviewjs", "![x]", "<iframe"):
            self.assertNotIn(x, s)
        self.assertIn("![[own note]]", s)


if __name__ == "__main__":
    unittest.main()
