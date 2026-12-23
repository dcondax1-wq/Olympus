"""prints RESULT tables from results.json"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(HERE, "results.json")))
S = r["strategies"]
NM = {"EMA-T": "EMA today", "EMA-A": "EMA native A", "EMA-B": "EMA native B", "MD-T": "MACD today", "MD-A": "MACD native A",
      "MD-B": "MACD native B", "SR-T": "S/R today", "SR-A": "S/R native A", "SR-B": "S/R native B", "TEMPLATE": "BOOK today",
      "NATIVE-A": "BOOK native A", "NATIVE-B": "BOOK native B", "BEST-MIX": "BOOK best-mix (=B)"}
print("| arm | period | trades/wk | PF | net $ | $/month | max DD $ | win % |")
print("|---|---|---|---|---|---|---|---|")
for k, s in S.items():
    for p in s["periods"]:
        print(f"| {NM[k]} | {p['name']} | {p['per_week']} | {p['pf']} | {p['net']:,.0f} | {p['usd_month']:,.0f} | {p['max_dd']:,.0f} | {p['win_pct']} |")
print()
print("| arm | CG-1 failed | placebo side / time p | DSR | ES net $ | neighbours 21-25 $ | best month | live rule (beat today 21-25 / H1 / Jul-Oct) |")
print("|---|---|---|---|---|---|---|---|")
for k, s in S.items():
    c = s["cg1"]
    lr = s["live_rule"]["better_2125_H1_JulOct"]
    print(f"| {NM[k]} | {', '.join(s['cg1_failed']) or 'PASS'} | {s['placebo_p_side']} / {s['placebo_p_time']} | {c['sharpe']['why'].split(' (')[0].replace('DSR(n=1) ','')} | {s['es']['net_all']:,.0f} | "
          f"{' / '.join(f'{n['net_2021_25']:,.0f}' for n in s['neighbours'])} | {c['month_share']['why']} | "
          f"{'-' if k.endswith('-T') or k=='TEMPLATE' else ('YES' if all(lr) else 'NO ' + '/'.join('y' if x else 'n' for x in lr))} |")
print()
print("| arm | B50 pass % (all / 2026) | B50 days | B25 pass % | R25 pass % | funded 25K 1st payout % (all / 2026) | blown before payout F25 (all / 2026) | owner $/mo F25 (all / 2026) |")
print("|---|---|---|---|---|---|---|---|")
for k, s in S.items():
    a, b = s["mffu"]["ALL"], s["mffu"]["2026"]
    f = lambda x: f"{100*x:.0f}%"
    print(f"| {NM[k]} | {f(a['B50']['p_pass'])} / {f(b['B50']['p_pass'])} | {a['B50']['pass_days_med']} / {b['B50']['pass_days_med']} | "
          f"{f(a['B25']['p_pass'])} / {f(b['B25']['p_pass'])} | {f(a['R25']['p_pass'])} / {f(b['R25']['p_pass'])} | "
          f"{f(a['F25']['p_first_payout'])} / {f(b['F25']['p_first_payout'])} | {f(a['F25']['p_blown_first'])} / {f(b['F25']['p_blown_first'])} | "
          f"{a['F25']['owner_usd_month']:,.0f} / {b['F25']['owner_usd_month']:,.0f} |")
print()
print("best-mix pick (H1):", r["best_mix_pick_h1"], " ES template replication share off:", r["es_template_replication_share_off"])
