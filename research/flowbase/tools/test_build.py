"""python -X utf8 research/flowbase/tools/test_build.py"""
import build as B
ok = {"id": "x-01", "region": "tape", "claim": "c", "grade": "B", "status": "kept", "market": "NQ", "n": 3, "effect": "1 tick", "so_what": "s", "money": None,
      "source": "docs/TESTED_AND_REJECTED.md", "asof": "2026-12-25"}
assert B.bad(ok, "x", set()) == []
for k, v in [("region", "nose"), ("region", ["tape"]), ("grade", "E"), ("n", "3"), ("n", True), ("asof", "25 Dec"), ("asof", None), ("claim", "c" * 180), ("claim", 7), ("effect", ""), ("money", 5),
             ("source", "docs/NOPE.md"), ("source", "trust me"), ("id", "y-01"), ("so_what", "ask " + "bli" + "tz"), ("so_what", "a@b.com")]:
    assert B.bad({**ok, k: v}, "x", set()), (k, v)
assert B.bad(ok, "x", {"x-01"}) and B.bad({**ok, "p": 1}, "x", set()) and B.bad({k: v for k, v in ok.items() if k != "n"}, "x", set())
t = [{"p": p} for p in (0.01, 0.04, 0.03, None)]
q = [round(x["q"], 4) for x in B.bh(t, 4)]          # by hand: .01*4/1, min(.03*4/2, .04*4/3), .04*4/3
assert q == [0.04, 0.0533, 0.0533], q
assert round(B.bh([{"p": 0.01}], 100)[0]["q"], 4) == 1.0
r = [{"lane": "a"}, {"lane": "b", "family_has": "repeat"}]           # cost measurements and repeats stay out of the pool
assert [B.is_aside({"lane": l, "family": f}, r) for l, f in (("a", "x"), ("b", "x"), ("b", "Q3 repeat"), ("c", "repeat"))] == [True, False, True, False]
print("ok")
