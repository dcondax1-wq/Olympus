"""tools/tag_merge.py: conflicts that are only version tags settle on the higher tag; everything else stays for a person."""
from __future__ import annotations
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import tag_merge as T  # noqa: E402

N = [0, 0]


def ok(name, cond):
    N[0 if cond else 1] += 1
    print(("ok   " if cond else "FAIL ") + name)


def c(ours, theirs):
    return "a\n<<<<<<< HEAD\n" + ours + "=======\n" + theirs + ">>>>>>> x\nb\n"


def main():
    t, s, l = T.merge_text(c('<script src="x.js?v=12"></script>\n', '<script src="x.js?v=9"></script>\n'))
    ok("higher number wins, as a number", t == 'a\n<script src="x.js?v=12"></script>\nb\n' and (s, l) == (1, 0))
    t, s, l = T.merge_text(c("'a.js?v=o3','b.js?v=k9'\n", "'a.js?v=o2','b.js?v=k10'\n"))
    ok("tag by tag on one line", t == "a\n'a.js?v=o3','b.js?v=k10'\nb\n" and l == 0)
    J = 'jarvis' + '-v'   # built from two pieces, so bump_versions never rewrites this sample
    t, s, l = T.merge_text(c(f"const CACHE = '{J}178';\n", f"const CACHE = '{J}180';\n"))
    ok("worker cache names", f"{J}180" in t and l == 0)
    t, s, l = T.merge_text(c('<link href="a.css?v=2">\n', '<link href="a.css?v=3">\n<link href="new.css?v=1">\n'))
    ok("one side only added a line: kept, with the higher tag", t == 'a\n<link href="a.css?v=3">\n<link href="new.css?v=1">\nb\n' and l == 0)
    src = c("let x = 1; // ?v=2\n", "let x = 2; // ?v=3\n")
    t, s, l = T.merge_text(src)
    ok("a real difference is not touched", t == src and (s, l) == (0, 1))
    src = c("", "new line\n")
    ok("deleted against changed is not touched", T.merge_text(src)[0] == src)
    t, s, l = T.merge_text(c("one\n", "two\n"), union=True)
    ok("--union keeps both", t == "a\none\ntwo\nb\n" and l == 0)
    diff3 = "<<<<<<< HEAD\nx.js?v=5\n||||||| base\nx.js?v=3\n=======\nx.js?v=4\n>>>>>>> y\n"
    ok("diff3 markers", T.merge_text(diff3)[0] == "x.js?v=5\n")

    with tempfile.TemporaryDirectory() as d:                       # a real merge, end to end
        def g(*a):
            return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, capture_output=True, text=True)
        g("init", "-q", "-b", "m"); p = Path(d, "i.html")
        body = "<a>\n" * 3
        p.write_text(body + 's.js?v=1\n' + body); Path(d, "t.txt").write_text("one\n"); g("add", "-A"); g("commit", "-qm", "0")
        g("checkout", "-qb", "h"); p.write_text(body + 's.js?v=3\n' + body); Path(d, "t.txt").write_text("three\n"); g("commit", "-qam", "h")
        g("checkout", "-q", "m"); p.write_text(body + 's.js?v=2\n' + body); Path(d, "t.txt").write_text("two\n"); g("commit", "-qam", "m")
        g("merge", "h")
        r = subprocess.run([sys.executable, str(Path(T.__file__)), ], cwd=d, capture_output=True, text=True, env={**os.environ})
        ok("a real merge: the tag file is staged, the text file is left", "s.js?v=3" in p.read_text() and r.returncode == 1
           and g("diff", "--name-only", "--diff-filter=U").stdout.split() == ["t.txt"])
    print(f"{N[0]}/{sum(N)}")
    return 1 if N[1] else 0


if __name__ == "__main__":
    sys.exit(main())
