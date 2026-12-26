"""s-cap: s-prop's money table again with the fills the bot really gets. s-prop charged 1 tick; s-fillcost measured about 4 to 8 ticks more an entry
($2.00 to $3.85 a micro). Same account model, 20,000 one-year paths. Needs numba.
    python -X utf8 research/wave26/s-cap/prop_fills.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "s-prop"))
import sim as S  # noqa: E402

out = []
for plan, bot in (("B50", "both"), ("B25", "atlas")):
    t, s = S.load_both(1, 1) if bot == "both" else S.load()
    L, n = S.pools(t, s)
    for slip in (0.0, 2.0, 3.85, 5.0):
        D = S.pack(t, s, "2021-10-18", "2026-12-22", slip=slip)
        for lev in ("O", "M10", "M25"):
            lv = (D,) + tuple(L[lev][1:])
            a = S.summ(S.go(plan, lv, S.paths(lv, n, N=20000)))
            out.append({"plan": plan, "trades": bot, "extra_usd_a_micro": slip, "market": {"O": "2021-25", "M10": "+10% 2026", "M25": "+25% 2026"}[lev],
                        **{k: round(float(a[k]), 2) for k in ("back_per_fee", "usd_month", "losing_pct", "first_pay_pct")}})
            print(out[-1], flush=True)
json.dump(out, open(os.path.join(HERE, "prop_fills.json"), "w"), indent=1)
