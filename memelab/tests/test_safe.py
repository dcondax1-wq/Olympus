"""python -X utf8 -m memelab.tests.test_safe : the danger sums, the same answer in Python and on the page, unknown never passes, no peeking. No network."""
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import unittest

from memelab.safe import collect, evaluate as E, facts as F, score as S

HERE = os.path.dirname(os.path.abspath(S.__file__))
R = S.rules()
NODE = shutil.which("node")
CLEAN = dict(cannot_sell=False, buys_no_sell=0, sell_tax=0, mint_open=False, freeze_open=False, seize=False, take_back=False, hidden_owner=False, pausable=False, tax_can_change=False,
             closed_source=False, lp_locked_pct=100, liq_usd=1e6, paper_ratio=5, top1_pct=2, top10_pct=12, insiders=0, maker_rugs=False, maker_coins=0, fake_letters=False, famous_name=False,
             copies=0, turnover=1, mirror=False, age_min=1e6)


def js(code, data):
    """Runs a line of module code with `d` = data; it must set `out`."""
    src = "import {score} from %s; import * as F from %s; let t=''; for await (const c of process.stdin) t+=c; const d=JSON.parse(t); let out; %s; process.stdout.write(JSON.stringify(out))" % (
        json.dumps("file://" + os.path.join(HERE, "score.js")), json.dumps("file://" + os.path.join(HERE, "facts.js")), code)
    p = subprocess.run([NODE, "--input-type=module", "-e", src], input=json.dumps(data).encode(), capture_output=True, timeout=40)
    if p.returncode:
        raise AssertionError(p.stderr.decode()[-800:])
    return json.loads(p.stdout.decode())


class Score(unittest.TestCase):
    def test_clean_coin_is_never_called_safe(self):
        s = S.score(CLEAN, R)
        self.assertEqual((s["score"], s["reasons"], s["unchecked"], s["level"]), (0, [], [], "none"))
        self.assertIn("does not mean safe", s["say"])
        for x in R["levels"] + [R["thin"]]:
            self.assertFalse(re.search(r"\bsafe\b", x["say"]) and "not mean safe" not in x["say"])

    def test_unknown_raises_doubt_and_never_passes(self):
        for rule in R["rules"]:
            for gone in (None, "missing"):
                f = dict(CLEAN)
                if gone is None:
                    f[rule["fact"]] = None
                else:
                    del f[rule["fact"]]
                s = S.score(f, R)
                self.assertIn(rule["label"], s["unchecked"])
                self.assertNotIn(rule["label"], s["passed"])
                self.assertEqual(s["score"], R["doubt"].get(rule["fact"], 0))

    def test_nothing_known(self):
        s = S.score({}, R)
        self.assertEqual((s["level"], s["checked"], s["score"], s["flagged"]), ("thin", 0, R["doubt_cap"], False))

    def test_each_flag_adds_its_points(self):
        for rule in R["rules"]:
            t = rule["tiers"][0]
            s = S.score(dict(CLEAN, **{rule["fact"]: t["v"] if t["op"] != "lt" else t["v"] - 1}), R)
            self.assertEqual((s["score"], [x["id"] for x in s["reasons"]]), (t["points"], [rule["id"]]))
            self.assertNotIn("{", s["reasons"][0]["text"])

    def test_cannot_sell_is_the_top_score(self):
        self.assertEqual(S.score(dict(CLEAN, cannot_sell=True), R)["score"], 100)

    def test_same_rules_as_written_down(self):         # version 1 was committed before the outcomes: a changed number needs a new version and a new test
        import hashlib
        core = {k: R[k] for k in ("flag_at", "cap", "doubt_cap", "doubt")} | {"r": [[x["id"], x["fact"], [[t["op"], t["v"], t["points"]] for t in x["tiers"]]] for x in R["rules"]]}
        self.assertEqual((R["version"], hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]), (1, "47fbe4d88ae58cb2"))


class Facts(unittest.TestCase):
    def test_names(self):
        self.assertTrue(F.fake_letters("ՍЅᎠТ"))
        self.assertTrue(F.fake_letters("РEРE"))
        for real in ("Привет", "柴犬", "PEPE", "café", ""):
            self.assertFalse(F.fake_letters(real), real)

    def test_an_empty_answer_is_not_a_pass(self):
        look = {"t": 2000, "liq": None, "buys_h1": 5, "sells_h1": 0, "vol_h1": None, "fdv": None, "symbol": None}
        for chain, raw in (("solana", {"rugcheck": None}), ("bsc", {"goplus": None, "honeypot": None}), ("bsc", {"goplus": {"result": {"0x1": {}}}, "honeypot": {"simulationSuccess": False}})):
            f = F.facts(chain, "0x1", look, raw)
            for k in ("cannot_sell", "mint_open", "freeze_open", "sell_tax", "lp_locked_pct", "top10_pct", "maker_rugs", "liq_usd"):
                self.assertIsNone(f.get(k), k)

    def test_failed_test_sale(self):
        look = {"t": 2000, "liq": 1e4, "buys_h1": 5, "sells_h1": 9, "vol_h1": 1, "fdv": 1, "symbol": "X"}
        f = F.facts("bsc", "0x1", look, {"goplus": None, "honeypot": {"simulationSuccess": True, "honeypotResult": {"isHoneypot": True}, "simulationResult": {"sellTax": 100}}})
        self.assertTrue(S.score(f, R)["flagged"])
        self.assertTrue(f["cannot_sell"])

    def test_curve_reader(self):
        self.assertIsNone(collect.curve_cash("pumpfun", "AAAA"))
        self.assertIsNone(collect.curve_cash("other", "A" * 400))


@unittest.skipUnless(NODE, "node is not installed")
class SameOnThePage(unittest.TestCase):
    def test_score(self):
        rng, many = random.Random(1), [CLEAN, {}]
        for _ in range(1500):
            f = {}
            for rule in R["rules"]:
                t = rule["tiers"]
                f[rule["fact"]] = rng.choice([None, True, False]) if t[0]["op"] == "is" else rng.choice([None, 0, 0.5, 2.5, 1234567.5] + [x["v"] for x in t] + [x["v"] - 0.01 for x in t] + [rng.uniform(0, 200)])
            many.append({k: v for k, v in f.items() if rng.random() > 0.1})
        got = js("out=d.many.map(f=>score(f,d.r))", {"many": many, "r": R})
        for f, g in zip(many, got):
            self.assertEqual(S.score(f, R), g)

    def test_facts_from_real_answers(self):
        with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as f:
            cases = json.load(f)
        self.assertGreaterEqual(len(cases), 15)
        got = js("out=d.map(c=>F.facts(c.chain,c.look,c.raw,c.made,3))", cases)
        for c, g in zip(cases, got):
            mine = F.facts(c["chain"], c["token"], c["look"], c["raw"], c["made"], 3)
            for k in set(mine) | set(g):
                a, b = mine.get(k), g.get(k)
                if isinstance(a, float) or isinstance(b, float):
                    self.assertAlmostEqual(a, b, delta=0.11, msg=k)
                else:
                    self.assertEqual(a, b, k)

    def test_names(self):
        names = ["ՍЅᎠТ", "РEРE", "Привет", "柴犬", "PEPE", "ＰＥＰＥ", "", "a b-c", "𝐃𝐎𝐆𝐄"]
        self.assertEqual(js("out=d.map(n=>[F.fakeLetters(n),F.clean(n)])", names), [[F.fake_letters(n), F.clean(n)] for n in names])

    def test_live_check_with_canned_answers(self):
        with open(os.path.join(HERE, "cases.json"), encoding="utf-8") as f:
            c = next(c for c in json.load(f) if c["chain"] == "bsc")
        code = """const get=async u=>({ok:!u.includes('gopluslabs'),json:async()=>u.includes('dexscreener')?{pairs:[{chainId:'bsc',pairAddress:'0x9',baseToken:{address:d.token,symbol:'<b>x',name:'y'},
          priceUsd:'1',liquidity:{usd:50},txns:{h1:{buys:30,sells:0}},volume:{h1:5},fdv:9,pairCreatedAt:1e12}]}:d.raw.honeypot});
          out={good:await F.checkCoin(d.token,d.r,get),bad:await F.checkCoin('pepe',d.r,get),url:await F.checkCoin('https://x.y/'+d.token,d.r,get),down:await F.checkCoin(d.token,d.r,async()=>{throw 1})}"""
        out = js(code, dict(c, r=R))
        self.assertTrue(out["good"]["ok"] and out["good"]["result"]["flagged"])
        self.assertTrue(out["good"]["empty"] and "empty" in out["good"]["say"])
        self.assertEqual([x["ok"] for x in out["good"]["asked"]], [True, False, bool(c["raw"]["honeypot"].get("simulationSuccess"))])
        self.assertFalse(out["bad"]["ok"] or out["url"]["ok"] or out["down"]["ok"])


class Test1(unittest.TestCase):
    def run_folder(self, d, coins):
        os.makedirs(os.path.join(d, "raw"))
        with open(os.path.join(d, "looks.jsonl"), "w") as lk, open(os.path.join(d, "seen.jsonl"), "w") as sn:
            for i, later in enumerate(coins):
                tok, look = "T%d" % i, {"t": 1000 + i, "found": True, "price": 1.0, "liq": 5e4, "symbol": "S%d" % i}
                sn.write(json.dumps({"chain": "solana", "token": tok, "made": 900, "met": 900, "symbol": "S%d" % i}) + "\n")
                rug = {"token": {"mintAuthority": "x" if i % 2 else None, "freezeAuthority": "x" if i % 2 else None}}
                with open(os.path.join(d, "raw", "solana_%s.json" % tok), "w") as f:
                    json.dump({"chain": "solana", "token": tok, "made": 900, "look": look, "raw": {"rugcheck": rug}}, f)
                for x in [look] + ([dict(look, t=1000 + i + 3700, **later)] if later is not None else []):
                    lk.write(json.dumps(dict(x, chain="solana", token=tok)) + "\n")

    def test_the_count_and_the_pass_mark(self):
        coins = [({"liq": 5} if i % 2 else {"price": 1.2}) for i in range(80)] + [None, None]
        with tempfile.TemporaryDirectory() as d:
            self.run_folder(d, coins)
            rep, rows = E.report(d, 1e6)
            m = rep["hour"]
            self.assertEqual((m["coins"], m["unknown"], m["main"]["flagged"]["died"], m["main"]["unflagged"]["died"]), (82, 2, 40, 0))
            self.assertTrue(m["passed"])
            self.assertEqual(m["unknown_as_dead"]["all"]["died"], 42)

    def test_a_score_that_does_not_separate_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            self.run_folder(d, [{"liq": 5} if i % 4 < 2 else {"price": 1.2} for i in range(80)])
            rep, _ = E.report(d, 1e6)
            self.assertFalse(rep["passed"])
            self.assertIn("did NOT pass", rep["verdict"])
        with tempfile.TemporaryDirectory() as d:
            self.run_folder(d, [{"liq": 5} if i % 2 else {} for i in range(20)])
            self.assertIn("too few coins", E.report(d, 1e6)[0]["verdict"])

    def test_no_peeking(self):                             # the later looks must not change a single score
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            self.run_folder(a, [{"liq": 5}] * 12)
            self.run_folder(b, [{"price": 9.0}] * 12)
            self.assertEqual([(r["score"], r["facts"]) for r in E.load(a)[0]], [(r["score"], r["facts"]) for r in E.load(b)[0]])

    def test_answer_is_never_better_than_the_weaker_half(self):
        def d(passed, a, r):
            return {"passed": passed, "hour": {"auc": {"score": a, "score_range95": r}, "main": {k: {"n": 50, "died": 20} for k in ("flagged", "unflagged")}}}
        self.assertTrue(E.answer(d(True, 0.52, [0.45, 0.6])).startswith("Weak and not proven. The pass mark on the flag was met"))
        self.assertIn("but the ranking by points was not better than a coin toss", E.answer(d(True, 0.52, [0.45, 0.6])))
        self.assertIn("NOT met after one hour", E.answer(d(False, 0.7, [0.6, 0.8])))
        self.assertTrue(E.answer(d(True, None, None)).startswith("Weak"))
        self.assertTrue(E.answer(d(True, 0.7, [0.6, 0.8])).startswith("It passed its test this one evening, not proven"))

    def test_the_single_fact_uses_new_coins_only(self):
        def coin(i, t, dead):
            looks = [{"t": t, "found": True, "price": 1.0, "liq": 5e4}, {"t": t + 1900, "found": True, "price": 1.0, "liq": 5 if dead else 5e4}]
            return {"chain": "solana", "token": "N%d" % i, "t": t, "facts": {"turnover": 30.0 if dead else 1.0}, "score": 10, "looks": looks}
        rows = [coin(i, E.CUT3 + i, i % 2 == 0) for i in range(80)] + [coin(900, E.CUT3 - 5, False), coin(901, E.CUT3 + 5, False)]
        t = E.third(rows, {("solana", "N901")})
        self.assertEqual((t["n"], t["died"], t["auc"], t["passed"]), (80, 40, 1.0, True))
        self.assertFalse(E.third(rows, set(), 900)["passed"])

    def test_money(self):
        def coin(end, state):
            looks = [{"t": t, "found": True, "price": p, "liq": q} for t, p, q in ((0, 1.0, 5e4), (300, 2.0, 5e4), (3700, end, 5e4 if end else 0))]
            return {"chain": "solana", "t": 0, "after": 3600, "state": state, "looks": looks, "facts": {}}
        m = E.money([coin(2.0, "up"), coin(0, "dead"), coin(4.0, "up")], 100)
        self.assertEqual((m["n"], m["made_money"], m["lost_all"]), (3, 1, 1))          # bought at 2.0, the look after the score: a flat price loses the costs
        self.assertTrue(90 < m["median"] < 100 and 40 < m["average_without_best"] < 50)
        self.assertEqual(E.money([dict(coin(9.0, "up"), facts={"cannot_sell": True})], 100)["average"], 0)      # a higher price you cannot sell at is $0
        self.assertEqual(E.money([dict(coin(2.0, "up"), looks=coin(2.0, "up")["looks"][::2])], 100)["n"], 0)

    def test_sums(self):
        self.assertAlmostEqual(E.fisher(8, 2, 1, 5), 0.034965, 5)
        self.assertEqual(E.auc([(9, True), (1, False)]), 1.0)
        self.assertEqual(E.auc([(1, True), (1, False)]), 0.5)
        self.assertEqual(E.wilson(0, 10)[0], 0.0)


if __name__ == "__main__":
    unittest.main()
