"""Wave 12-26, lane q-speed: the causes of slow pages found that night must not come back. No browser, no network, under 5 s.

    python -X utf8 tests/test_w26_q_speed.py
"""
import collections
import json
import os
import re
import unittest

WEB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "web_public")


def read(p):
    with open(os.path.join(WEB, p), encoding="utf-8") as fh:
        return fh.read()


def pages():
    s = read("renaissance/rooms.js")
    rooms = json.JSONDecoder().raw_decode(s[s.index("/*ROOMS*/") + 9:])[0]
    out = ["renaissance/home.html"] + [os.path.normpath("renaissance/" + x["href"].split("#")[0]) for a in rooms for x in a["items"]]
    return list(dict.fromkeys(p + "/index.html" if os.path.isdir(os.path.join(WEB, p)) else p for p in out))


def refs(path):
    """what a page / script loads by itself: script and style tags, imports (also the ones made later)"""
    t = re.sub(r"<!--.*?-->", "", read(path), flags=re.S)
    out = []
    if path.endswith(".html"):
        out += re.findall(r'<script[^>]+src="([^"]+)"', t) + re.findall(r'<link[^>]+href="([^"]+\.css[^"]*)"', t)
    t = re.sub(r"^\s*(/?\*|//).*$", "", t, flags=re.M)          # a usage line in a comment is not a load
    return out + re.findall(r"""(?:from\s*|import\s*\(?\s*)['"](\.[^'"]+)['"]""", t)


class Speed(unittest.TestCase):
    def test_no_script_runs_twice(self):
        """one file under two addresses (x.js and x.js?v=3) = two copies running, each asking the network again"""
        bad = []
        for p in pages():
            seen, todo, done = collections.defaultdict(set), [p], set()
            while todo:
                f = todo.pop()
                if f in done or not os.path.exists(os.path.join(WEB, f)) or not f.endswith((".html", ".js", ".mjs")):
                    continue
                done.add(f)
                for u in refs(f):
                    if u.startswith(("http", "data:")):
                        continue
                    b, _, q = u.partition("?")
                    t = os.path.normpath(os.path.join(os.path.dirname(f), b))
                    seen[t].add(q)
                    todo.append(t)
            bad += [f"{p}: {t} as {sorted(q)}" for t, q in seen.items() if len(q) > 1]
        self.assertEqual(bad, [])

    def test_clock_formatters_are_built_once(self):
        """building an Intl formatter costs 0.1 to 1 ms on a phone; built per call it froze Data, JARVIS and the NQ desk"""
        for f in ("renaissance/intel/core.js", "renaissance/intel/hubs/ops-kit.js", "renaissance/intel/hubs/automation.js", "renaissance/ren-live.js",
                  "renaissance/plancore.js", "renaissance/jarvis-screens.js", "renaissance/home8.js", "jarvis/now.js", "nq/marketday.js", "nq/storycore.js",
                  "nq/portscore.js"):
            for line in read(f).splitlines():
                for m in re.finditer(r"new Intl\.DateTimeFormat", line):
                    before = line[:m.start()]
                    self.assertRegex(before, r"(\|\| |FMT = |FMT\[k\] = |^const \w+ = )$", f"{f}: {line.strip()[:120]}")

    def test_hero_films_wait_for_the_page(self):
        s = read("renaissance/hs.js")
        self.assertIn("addEventListener('load', film", s)
        self.assertIn("saveData", s)

    def test_jarvis_book_is_read_in_slices(self):
        s = read("jarvis/meaning.js")
        self.assertGreaterEqual(s.count("await breath()"), 4)


if __name__ == "__main__":
    unittest.main()
