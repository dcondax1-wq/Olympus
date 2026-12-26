"""k-bias lane: the study's own rules, no network, no harvested data needed.  python tests/test_w26_k-bias.py"""
import calendar, json, os, random, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(ROOT, "research", "kalshi26", "k-bias"); sys.path.insert(0, D)
import common, study  # noqa: E402


def main():
    H = 3600; o = calendar.timegm((2026, 10, 6, 12, 0, 0))
    m = dict(e="KXTRUMPMENTION-26OCT07", ot=o, ct=o + 30 * H, early=True, k="say: politics")
    T = common.dec_times(m)
    assert T["1 h after it opened"] == o + H and T["1 day after it opened"] == o + 24 * H and "7 days after it opened" not in T
    assert T["8 AM NY on the day in its name"] == calendar.timegm((2026, 10, 7, 12, 0, 0)), "8 AM summer time = 12:00 UTC"
    assert common.tdate("X-26DEC01") == calendar.timegm((2026, 12, 1, 13, 0, 0)) and common.tdate("KXRT-AVE") is None
    assert not any("fixed end" in k for k in T), "a market that may close early has no known end"
    k = {str(o): [.30, .30, .33, .33, 5], str(o + H): [.31, .40, .35, .44, 5], str(o + 2 * H): [.42, .5, .47, .55, 5]}
    q = study.quote(k, o + H + 60); assert q[:4] == (.40, .44, .42, .47), q            # quote of the finished hour, then the next hour's open
    assert study.quote(k, o - 1) is None and study.quote({str(o): [.3, .3, .4, .4, 1]}, o + 9) is None      # nothing before, spread too wide
    assert study.norm("Spy / Spying") == study.norm("spying/spy")
    rng = random.Random(1); R = []
    for e in range(60):
        for j in range(4):
            w = rng.random() < .5; R.append(dict(t=f"{e}-{j}", e=str(e), day=str(e // 2), at=e, p=.5, fee=.0175, won=int(w), pnl=w - .5175, side="yes", mid=.49, k="x", T="t", gap=None))
    s = study.stat(R); assert abs(s["t"]) < 3 and s["events"] == 60 and s["lo"] < s["per1"] < s["hi"]
    one = [dict(r, won=int(int(r["e"]) % 2), pnl=int(r["e"]) % 2 - .5175) for r in R]      # whole events win or lose together: the error must grow
    assert study.se(one, "e") > 1.6 * study.se(R, "e")
    if os.path.exists(f"{D}/bets.json"):
        B = json.load(open(f"{D}/bets.json"))["rows"]; assert 0 < len(B) <= 1500
        for b in B: assert .03 <= b["price"] < .9701 and b["side"] in ("YES", "NO") and b["result"] in (0, 1) and abs(b["fee"] - .07 * b["price"] * (1 - b["price"])) < 2e-4
    print("k-bias ok")


if __name__ == "__main__": main()
