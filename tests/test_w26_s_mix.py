"""s-mix: the gap opening-range trades match s-redteam's totals, sizes come out of the bot's own functions unchanged, rules hold on a replay.  python -X utf8 -m tests.test_w26_s_mix"""
import json, os, sys

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "research", "wave26", "s-mix")
sys.path.insert(0, D)
import ibx, mix  # noqa: E401,E402
import numpy as np  # noqa: E402

bad = []


def ok(n, c, got=""):
    print(("ok   " if c else "FAIL ") + n + ("" if c else f"  got {got}"))
    if not c:
        bad.append(n)


X = ibx.trades()
tot = [round(sum(t["usd1"] * min(40, max(1, int(250 / (t["risk"] * 2)))) for t in X if a <= t["day"] <= z)) for a, z in (("2021-10-18", "2025-12-31"), ("2026-01-01", "2026-12-17"))]
ok("gap rule = s-redteam's $13,242 and $6,518", tot == [13242, 6518], tot)
ok("open loss is never better than the result", all(t["mae"] <= t["usd1"] + 1e-9 for t in X))
ok("sizes identical with the settings kept in memory", mix.check_sizes(400)[0])

days = mix.load("2026H1")
seen = []
real = mix.T.Account.book


def spy(self, tr, q):
    seen.append((self.name, tr[0], q)); return real(self, tr, q)


mix.T.Account.book = spy
idx = mix.T.R.block_indices(mix.H, len(days), np.random.default_rng(1), 5)
got = {}
for w in mix.WAYS:
    seen.clear(); mix.path(days, idx, w, False); got[w] = list(seen)
kinds = lambda w: {b for _, b, q in got[w] if q > 0}
ok("whole micros only", all(isinstance(q, int) and q >= 0 for v in got.values() for _, _, q in v))
ok("ATLAS alone has no gap trade, M7 no ATLAS trade", kinds("A0") == {"atlas"} and kinds("M7") == {"ibx"})
ok("M2 never holds more than 1 micro of the gap rule", max(q for _, b, q in got["M2"] if b == "ibx") <= 1)
ok("M6 keeps the two apart by account", all((n in mix.IBX_ON) == (b == "ibx") for n, b, q in got["M6"] if q > 0))
ne = mix.load("2026H1", noedge=True)
r = [e[4][5] for d in ne for e in d if e[3] == "ibx"]
ok("edge taken out = average of zero", abs(np.mean(r)) < 1e-9, np.mean(r))
J = json.load(open(os.path.join(D, "results.json")))
ok("ATLAS alone = x-team's 6-month numbers", all(abs(J["gate"][k] - v) <= 1 for k, v in {"2021-25": 287, "2026H1": 15818, "2026H2": 5564}.items()), J["gate"])
print("FAILED: " + ", ".join(bad) if bad else "test_w26_s_mix: ok")
sys.exit(bool(bad))
