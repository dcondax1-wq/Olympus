"""Everything in one file -> results.json (picks, luck, families with the number of versions, money at $55 and $500)."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import *
J = lambda f: json.load(open(f"{HERE}/{f}.json")); t, k, l, b, bm, s, e, i, go, ca, dr = (J(f) for f in "trades k8hist luck before before_months scan entry index sizing_goes_on sizing_cautious drift".split())
FLAT = {"today's stops": "flat 4.5% | today", "evidence line": "flat 4.5% | evidence line", "evidence line, re-set every 2 weeks": "flat 4.5% | evidence line, re-set every 2 weeks", "evidence line + half-money floor, re-set every 2 weeks": "flat 4.5% | evidence line + floor at half the start, re-set"}
money = {}
for B in (55, 500):
    for lab, key in FLAT.items():
        g, c = go[f"${B} | {key}"], ca[f"${B} | {key}"]; pick = lambda x: {a: x[a] for a in ("mean_month", "middle_month", "bad_1in20_month", "down_after_3m", "switched_off", "worst_fall_middle", "worst_fall_1in20", "bets_a_day")}
        money[f"${B}, {lab}"] = {"new days repeat (53.7c, 65.8%)": pick(g["NEW repeats"]), "goes on (52.1c, 64.2%)": pick(g["honest"]), "cautious (52.1c, 57.2%)": pick(c["honest"]), "no edge": pick(g["no edge"])}
versions = {"K8 itself, windows searched by the friend": "182 gold / silver quarter hours (six picked, three live)", "W more windows, reasoned": len(s["W1"]) + len(s["W2"]), "W turned sign after auctions": 4, "W3 machine that picks windows": len(s["W3"]), "M last move -> next move": len(s["M"]), "C price inside the quarter hour": len(s["C"]),
            "N1 S&P quarter hours (screened on NQ futures 2021-25)": 26, "N2 afternoon S&P / Nasdaq rules": 9, "P price caps": 5, "P wait for a dip": 8, "D daily and hourly ladders": 8, "S size and stop pairs, per bankroll": 30}
versions["betting rules in all, S not counted"] = sum(v for a, v in versions.items() if isinstance(v, int) and a[0] != "S")
json.dump(dict(lane="kalshi", first_day=FIND[0], last_day=NEW[1], K8=dict(all=k["live 3 all"], found_on=k["live 3 FIND"], new_days=k["live 3 NEW"], profit_factor={a: t[a]["PF"] for a in ("ALL", "FIND", "NEW")}, worst_drop_usd_at_2_50_a_bet=t["worst_drop_usd"], by_month={a: v for a, v in t.items() if a[:4] == "2026"}),
               luck=dict(before_mar_jul=b, before_by_month=bm, best_of_all_clocks=l["luck bar ALL"], new_bar=l["luck bar NEW"], shrink=l["shrink all clocks"], drift=dr), families=dict(W1=s["W1"], W2=s["W2"], W3=s["W3"], M=s["M"], C=s["C"], N=i, P_and_D=e), versions=versions, money=money), open(HERE + "/results.json", "w"), indent=1)
print(json.dumps(versions, indent=1))
for a, v in money.items(): print(f"{a:62s}", " | ".join(f"{x['mean_month']:7.1f} mid {x['middle_month']:7.1f} off {x['switched_off']:.2f} down {x['down_after_3m']:.2f} 1in20 {x['bad_1in20_month']:6.1f}" for x in v.values()), v["cautious (52.1c, 57.2%)"]["bets_a_day"])
