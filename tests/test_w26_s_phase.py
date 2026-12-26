"""Lane s-phase (wave 12-26): candle stamps, the 10-minute build, and the report against its result files. No network. python -X utf8 tests/test_w26_s_phase.py"""
import json, pathlib, sys, unittest
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parent.parent; L = ROOT / "research" / "wave26" / "s-phase"; sys.path.insert(0, str(L)); sys.path.insert(0, str(ROOT))
import build as B  # noqa: E402
et = lambda s: int(pd.Timestamp(s, tz="America/New_York").timestamp()); J = lambda f: json.loads((L / f).read_text(encoding="utf-8"))


class T(unittest.TestCase):
    def test_stamps(self):
        t = pd.Series([et(f"2026-03-18 {x}") for x in ("09:31", "09:32", "09:36", "18:00", "18:01", "18:02", "18:07")]); got = pd.to_datetime(B.stamp(t, 2, 300), unit="s", utc=True).dt.tz_convert("America/New_York").dt.strftime("%H:%M").tolist()
        self.assertEqual(got, ["09:25", "09:30", "09:30", "18:00", "18:00", "18:00", "18:05"])       # nothing lands in the 17:00-18:00 halt

    def test_ten_minute_candle(self):
        d = B.CSV("NQ_5m.csv").set_index("time"); t = et("2024-05-15 10:00"); two = d.loc[[t + 300, t + 600]]; g = B.big(10, 5).set_index("time").loc[t]
        self.assertEqual([g.open, g.high, g.low, g.close], [two.open.iloc[0], two.high.max(), two.low.min(), two.close.iloc[1]])

    def test_report_matches(self):
        R = J("results.json"); rep = (L / "REPORT.md").read_text(encoding="utf-8"); self.assertTrue(R["gate_passed"] and R["benchmark_offset0_same_as_normal"]); self.assertEqual(R["fills"], 20)
        for B_ in R["shift_proof"].values():
            for v in B_.values():
                for k in ("normal", "shift_proof"): self.assertIn(f"${v[k]['month']:,}", rep); self.assertIn(f"${v[k]['dd']:,}", rep)
        for m in ("ATLAS", "EMA", "MD"): self.assertIn(f"{round(100 * R['road2'][m]['2021-25']['kept'])}%", rep)
        self.assertEqual(json.loads((ROOT / "research/wave1226/s-phase.json").read_text())["lane"], "s-phase")


if __name__ == "__main__": unittest.main()
