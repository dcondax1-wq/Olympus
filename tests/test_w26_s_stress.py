"""s-stress (wave 12-26): the week replay still gives the reported numbers, and a brake only acts on closed trades. No network, a few seconds."""
import json, os, sys, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LANE = os.path.join(ROOT, "research", "wave26", "s-stress")
sys.path.insert(0, LANE)
import stress as S


class Stress(unittest.TestCase):
    def test_replay_now(self):
        rows = S.replay("A")[1]; res = json.load(open(os.path.join(LANE, "results.json"), encoding="utf-8"))
        self.assertEqual(len(rows), res["n_weeks"]); self.assertEqual(round(sum(r[1] for r in rows)), res["rules"]["A"]["all"])
        bad = {w["week_of"] for w in res["weeks"]}; self.assertEqual(sum(r[2] for r in rows if r[0] in bad), 20)

    def test_brake_uses_closed_trades_only(self):
        for ix in list(S.weeks().values())[:120]:
            al = S.allowed("W3", ix); lost = 0
            for i, o in zip(ix, al):
                for tr, (go, _) in zip(S.D[i], o):
                    self.assertEqual(go, lost < 3)
                    if go: lost += tr[2] < 0


if __name__ == "__main__":
    unittest.main()
