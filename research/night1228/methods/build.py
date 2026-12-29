"""Everything the report quotes, in one file. python -X utf8 build.py -> results.json"""
import json, os
import core as K
J = lambda n: json.load(open(os.path.join(K.HERE, n + ".json")))
std, known, ten, att, aud, fam, ex, mx, chk, sm, pg = (J(n) for n in ("standard", "known", "ten", "attack", "mill_audit", "family", "exits", "mill_exits", "check", "sims_meta", "paper_gate")); fair, freal, past, hq = (J(n) for n in ("fair", "fair_real", "past", "hqlead"))
nb = sum(len(r["neighbours"]) for r in ten); g1, g7 = len(att["R1"]["grid"]), len(att["R7"]["grid"])
count = dict(known_rules=len(known), ten_fixed_rules=len(ten), neighbours=nb, grid_R1=g1, grid_R7=g7, clock_R7=len(att["R7"]["clock"]), books_with_noise_area=2, old_ideas_on_real_prices=6, old_rule_marked_down_by_the_broken_coin_flip=1)
count["rule_versions_total"] = sum(count.values()); count["same_setting_shown_twice"] = 7 + 7 + 1                       # grids and clock repeat the fixed rule and its neighbours
count["exit_study_runs"] = 5 * len(ten); count["mill_trigger_exit_runs"] = 2 * (len(mx) - 1); count["standards_compared_on_made_up_data"] = 192
def slim(r): return {k: v for k, v in r.items() if k not in ("day",)}
pick = {}
for r in ten:
    if r["id"] in ("R1", "R7"): a = att[r["id"]]; pick[r["id"]] = dict(name=r["name"], verdict=r["verdict"], table=r["tab"], t=r["std"]["t"], **{k: a[k] for k in ("years", "losing_months", "long_short", "without_best", "with_noise")}, p_after_ten=att["best_of_ten"][r["id"]][1], late=r["late"], worst_fills=r["worst"], es=r["es"], eval=r["eval_all"], eval_no_edge=r["eval_noedge"])
json.dump(dict(lane="methods", data_to=K.days("NQ").days[-1], costs="1 MNQ: 4 ticks in, 2 on a stop, 1 at the close, $1.90; worst fills 8 / 4", versions=count, picks=pick,
               noise_area=known[0], noise_area_eval=att["noise_alone_eval"], ten=[slim(r) for r in ten], best_of_ten=att["best_of_ten"], known=known, standard=dict(final=std["final"], rates=std["final_table"], tries=std["tries"], forward=std["forward"], usd_month=std["usd_month"], alone=std["alone"]),
               mill=dict(audit=aud, families=fam, meta=sm), exits=ex["total"], exits_unpicked=mx["_groups"], paper_log_gate=pg, coin_flip_tests=dict(fake_markets=fair, real_bars=freal), past_verdicts=past, old_lead_rescored=hq, crosscheck=chk), open(os.path.join(K.HERE, "results.json"), "w"), indent=1, default=float)
print(json.dumps(count))
