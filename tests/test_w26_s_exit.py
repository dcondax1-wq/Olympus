"""s-exit (wave 12-26): the exit rules do what the PREREG says. python -X utf8 -m tests.test_w26_s_exit  (about 15 s, no network)"""
import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "research", "wave26", "s-exit")
sys.path.insert(0, D)
import exits as X  # noqa: E402

BAD = []


def ok(name, cond, got=""):
    print(("ok   " if cond else "FAIL ") + name, "" if cond else got)
    if not cond:
        BAD.append(name)


class Fake:
    """one day of 5m bars from 09:00, entry at bar 20 (long, 100, stop 90)"""
    def __init__(self, bars, start=540, pool=()):
        pre = [(100, 101, 99, 100)] * 20
        b = pre + bars
        n = len(b)
        self.t = [i * 300 for i in range(n)]
        self.mod = [start - 100 + i * 5 for i in range(n)]
        self.end = [n] * n
        self.five = {1: tuple([float(x[j]) for x in b] for j in range(4))}
        self.atr5 = [2.0] * n
        self.atr1h = [4.0] * n
        self.one = None
        self._p = list(pool)

    def pools(self, k, dr, E):
        return [p for p in self._p if p > E]


def go(vid, bars, mem="SR", tgt=130.0, q=4, start=540, pool=()):
    return X.sim(Fake(bars, start, pool), mem, X.V[vid], 20, 1, 100.0, 90.0, tgt, q, 2.0, False)


def usd(pts_micros, q=4):
    return pts_micros * 2 - 1.90 * q


def main():
    up = (100, 111, 99, 110)
    ok("stop is 1 tick worse", abs(go("TODAY", [(100, 101, 89, 95)] * 2)[0] - usd(4 * -10.25)) < 1e-6)
    ok("stop before goal in one bar", go("TODAY", [(100, 140, 89, 95)] * 2)[2] == "STOP")
    r = go("P2", [up, (110, 111, 89, 95), (95, 95, 95, 95)])
    ok("half off at +1R, the rest keeps the sweep stop", abs(r[0] - usd(2 * 10 + 2 * -10.25)) < 1e-6, r)
    r = go("P3", [up, (110, 111, 89, 95), (95, 95, 95, 95)])
    ok("P3 moves the rest to entry + 1.25", abs(r[0] - usd(2 * 10 + 2 * 1.0)) < 1e-6, r)
    ok("1 micro cannot be split", go("P2", [up, (110, 111, 89, 95), (95,) * 4], q=1)[0] == go("TODAY", [up, (110, 111, 89, 95), (95,) * 4], q=1)[0])
    r = go("V2", [up, (110, 111, 98, 99), (99,) * 4])
    ok("trail = best price - 3 hourly ranges, from the NEXT bar", r[2] == "TRAIL" and abs(r[0] - usd(4 * -1.25)) < 1e-6, r)
    ok("V2 never widens the sweep stop", go("V2", [(100, 101, 89.9, 95)] * 2)[0] == go("TODAY", [(100, 101, 89.9, 95)] * 2)[0])
    r = go("O1", [(100, 106, 99, 104), (103, 104, 102, 103), (103,) * 4], pool=(105.0,))
    ok("opposite sweep: out at the next open", r[2] == "SWEEP" and abs(r[0] - usd(4 * 2.75)) < 1e-6, r)
    r = go("O1", [(100, 106, 99, 106), (106, 108, 105.5, 107), (107, 108, 106, 107), (107, 107, 104, 104), (104,) * 4], pool=(105.0,))
    ok("three closes beyond the pool = a break, not a sweep", r[2] == "FLAT", r)
    r = go("N1", [(100, 101, 99, 100)] * 30, start=540)
    ok("09:25 clock", r[2] == "CLOCK" and r[1] == (20 + 5) * 300 + 300, r)
    r = go("D4", [(100, 116, 99, 114)] * 3, start=720 + 5)
    ok("half the goal after noon", r[2] == "TARGET", r)
    ok("same bars, today's goal not reached", go("TODAY", [(100, 116, 99, 114)] * 3, start=725)[2] == "FLAT")

    c = X.check()
    ok("TODAY = the live route to the cent", c["off_by_half_point"] == 0 and c["max_off_pts"] == 0 and c["book"] == [19000, 21326, 4884, 5000], c)
    import second_look as S
    ent = X.N.load_entries("NQ_1.0")[-60:]
    d = S.frame()
    L, at = S.levels(d), dict(zip(d.time, d.index))
    for rule in ("P2", "V2", "O1", "D1"):
        a = X.run_set(X._w(), ent, rule, one=())
        ok(f"second simulator agrees: {rule}", all(abs(x["usd250"] - S.trade(d, L, t, rule, at)) < .01 for x, t in zip(a, ent)))
    r = json.load(open(os.path.join(D, "results.json")))
    v = r["variants"]
    ok("29 tries, all reported", r["tries"] == 29 and len(v) == 30)
    ok("no pass is claimed", not any(x.get("pass") for x in v.values()))
    ok("gain = net minus today", all(abs(x["periods"][i]["net"] - v["TODAY"]["periods"][i]["net"] - x["gain"][i]) <= 1 for x in v.values() for i in range(4)))
    print("FAILED: " + ", ".join(BAD) if BAD else "all good")
    return 1 if BAD else 0


if __name__ == "__main__":
    sys.exit(main())
