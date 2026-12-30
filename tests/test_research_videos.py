"""tools/research_videos.py on small made-up notes: no network, no vault. python -m unittest tests.test_research_videos"""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from tools import research_videos as R

Q = "how does a tiny bakery get its first local customers"


def note(title, channel, words=None, parts=None, rank=1):
    t = ["---", f'title: "{title}"', f'channel: "{channel}"', "link: https://www.youtube.com/watch?v=abcdefghijk", f"rank: {rank}", "---",
         f"# {title}", ""]
    if parts:
        t += ["## The parts that say most", *(f"- about minute 1: …{p}…" for p in parts), ""]
    if words:
        t += ["> [!note]- All the words", f"> {words}", ""]
    return "\n".join(t + ["## Related", "- [[Somewhere]]"])


GOOD = "To get your first local customers as a tiny bakery you should hand out free samples at the market every single week. "


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.vault = os.path.join(self.tmp.name, "vault")
        self.out = os.path.join(self.tmp.name, "out")
        d = os.path.join(self.vault, "Video library", "Bread")
        os.makedirs(d)
        for name, text in (("one", note("One", "Ann", words=GOOD + "Unrelated chatter about the weather. " * 200, rank=1)),
                           ("two", note("Two", "Bob", parts=["local customers come to a bakery that gives free samples at the market every week"], rank=2)),
                           ("three", note("Three", "Ann", words=GOOD, rank=3)),
                           ("off", note("Off", "Cid", words="How to repaint a boat hull before winter arrives. " * 20, rank=4))):
            with open(os.path.join(d, name + ".md"), "w", encoding="utf-8") as f:
                f.write(text)

    def tearDown(self):
        self.tmp.cleanup()

    def run_pack(self, **k):
        return R.pack(Q, "Bread", self.out, self.vault, **k)

    def answers(self, L, name="answer01.json"):
        with open(os.path.join(self.out, name), "w", encoding="utf-8") as f:
            f.write("```json\n" + json.dumps(L) + "\n```")

    def test_pack(self):
        r = self.run_pack()
        self.assertEqual((r["total"], r["read"], r["skipped"], r["full"], r["batches"]), (4, 3, 1, 2, 1))
        with open(os.path.join(self.out, "batch01.txt"), encoding="utf-8") as f:
            t = f.read()
        self.assertIn("=== V1 | One | channel: Ann |", t)
        self.assertIn("free samples", t)
        self.assertNotIn("boat hull", t)
        first = t.split("=== V1 ")[1].split("=== V2 ")[0]
        self.assertLessEqual(len(first.split()), R.PER_VIDEO + 30)

    def test_most_and_batches(self):
        self.assertEqual(self.run_pack(most=2)["left_out_by_most"], 1)
        old, R.PER_BATCH = R.PER_BATCH, 10
        try:
            self.assertEqual(self.run_pack()["batches"], 3)
        finally:
            R.PER_BATCH = old

    def test_refuses_repo_and_unknown_subject(self):
        with self.assertRaises(SystemExit):
            R.pack(Q, "Bread", os.path.join(R.ROOT, "x"), self.vault)
        with self.assertRaises(SystemExit):
            R.pack(Q, "Nothing", self.out, self.vault)

    def test_tally_counts_channels_and_writes_page(self):
        self.run_pack()
        self.answers([{"claim": "Hand out free samples at the market", "kind": "do", "videos": ["V1", "V3", "V99"]},
                      {"claim": "Samples cost $5 a week", "kind": "number", "videos": ["V2"]},
                      {"claim": "Do not buy ads first [[x]]", "kind": "avoid", "videos": ["V2"]},
                      {"claim": "Invented", "kind": "do", "videos": ["V99"]}])
        self.answers([{"claim": "Hand out free samples at market", "kind": "do", "videos": ["V2"]},
                      {"claim": "Give tastings to neighbours", "kind": "do", "videos": ["V1"]}], "answer02.json")
        with redirect_stdout(io.StringIO()) as o:
            R.main(["tally", self.out, "--list", "--vault", self.vault])
        self.assertIn("2ch  Hand out free samples", o.getvalue())      # V1 and V3 are one channel
        self.assertNotIn("Invented", o.getvalue())
        to = "Video library/Bread (all read).md"
        with redirect_stdout(io.StringIO()):
            R.main(["tally", self.out, "--title", "Bread", "--to", to, "--vault", self.vault])
        with open(os.path.join(self.vault, to), encoding="utf-8") as f:
            t = f.read()
        for x in ("**3 videos read**", "not proof", "## Do these first", "## What more than one channel says", "## Numbers",
                  "## Where they disagree", "## What we can use", "[[Video library/Bread/one|One]]", "**2 channels**"):
            self.assertIn(x, t)
        self.assertNotIn("[[x]]", t)

    def test_same_json_joins_and_drops(self):
        self.run_pack()
        self.answers([{"claim": "Alpha thing", "kind": "do", "videos": ["V1"]}, {"claim": "Beta other", "kind": "do", "videos": ["V2"]},
                      {"claim": "Gamma wrong", "kind": "do", "videos": ["V3"]}])
        with open(os.path.join(self.out, "same.json"), "w", encoding="utf-8") as f:
            json.dump({"join": [[1, 2]], "drop": [3], "word": {"1": "Both"}}, f)
        L = R.tally(self.out, "t", "", self.vault)["claims"]
        self.assertEqual([(o["claim"], sorted(o["videos"])) for o in L], [("Both", ["V1", "V2"])])

    def test_never_overwrites_a_note_of_his(self):
        self.run_pack()
        self.answers([{"claim": "Alpha thing", "kind": "do", "videos": ["V1"]}])
        p = os.path.join(self.vault, "mine.md")
        with open(p, "w", encoding="utf-8") as f:
            f.write("my words")
        for to in ("mine.md", "../out.md"):
            with self.assertRaises(SystemExit):
                R.tally(self.out, "t", to, self.vault)


if __name__ == "__main__":
    unittest.main()
