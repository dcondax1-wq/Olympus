"""RESULT.md + the phone page (tools/web_public/research/litautopsy/index.html) from stats.json, tags.json, charts_index.json.

    python research/lit/autopsy/report.py
"""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import autopsy as A  # noqa: E402

WEB = os.path.join(ROOT, "tools", "web_public", "research", "litautopsy")
SETS = [("streak", "Losing streak Oct 17 - Dec 18 (13 setups, 4 traded live)"),
        ("h1_winners", "2026 Jan-Jun winners (all 18 with +0.5R or more)"),
        ("h1_losers", "2026 Jan-Jun losers (20 at random)"),
        ("y2021_25", "2021-25 (20 at random, 5m)")]

st = json.load(open(os.path.join(HERE, "stats.json")))
D = json.load(open(os.path.join(HERE, "tags.json")))
IDX = json.load(open(os.path.join(HERE, "charts_index.json")))
B = {r["key"]: r for r in st["bin"]}
N = {r["key"]: r for r in st["num"]}
R = D["recs"]
S = [r for r in R if r["day"] >= A.FRESH]
P = [r for r in R if "2026-01-01" <= r["day"] < A.FRESH]


def c(row, k):
    a, n = row[k]
    return f"{a}/{n} ({100 * a / n:.0f}%)" if n else "-"


def pct(k, G):
    return sum(1 for r in G if k(r))


vix19 = (pct(lambda r: r["tags"]["vix"] >= 19, S), pct(lambda r: r["tags"]["vix"] >= 19, P))
p_vix = A.binom_two_sided(vix19[0], len(S), vix19[1] / len(P))
tda = lambda r: bool(r["tags"].get("trend_day")) and not r["tags"].get("day_with_trade")  # noqa: E731
tda_n = (pct(tda, S), pct(tda, P))
p_tda = A.binom_two_sided(tda_n[0], len(S), tda_n[1] / len(P))
import numpy as np  # noqa: E402
q2 = float(np.quantile([r["tags"]["disp_atr"] for r in P], 2 / 3))
dis = (pct(lambda r: r["tags"]["disp_atr"] >= q2, S), pct(lambda r: r["tags"]["disp_atr"] >= q2, P))
p_dis = A.binom_two_sided(dis[0], len(S), dis[1] / len(P))
live = [r for r in S if r.get("live")]
live_usd = sum(r["live"]["usd"] for r in live)
micro = sum((r["exit_price"] - r["entry"]) * r["dir"] * 2 - 1.4 for r in S)

TOP = f"""# LIT chart autopsy (2026-12-21, paper research, no tuning)

**In plain words**
1. The streak is 13 LIT setups Oct 26 - Dec 18: 0 real winners (9 losses, 4 breakeven / tiny). Live it cost ${-live_usd:,.0f} on 4 trades (-$437, -$129, -$426 on 2 accounts, +$0); the replay is -${-micro:,.0f} per micro.
2. It was NOT trading against the trend: 8 of 13 were WITH the 4H trend (2026 normal: 54%), and 11 of 13 bought discount / sold premium (2026 winners: 72% with the 4H, losers 45%). Trend and premium/discount are not what broke.
3. What IS different: the market. VIX was 19+ on 10 of 13 setups (2026 normal 22%, p=0.00003), and 10 of 13 days were one-way trend days (normal 38%), 6 of them straight against us.
4. Fast stop-outs: in 5 of 13 price came straight back through the sweep low/high within 30 min (normal 14%, p=0.03), i.e. a second sweep took our stop (it sits 1 tick past it).
5. Three of those (10-28, 12-01, 12-03) then ran 4-8R our way after stopping us out: right idea, the first sweep just was not the real one.
6. Wider stops, re-entry after a re-sweep, VIX and trend filters were all tested before and lost money (see the table): this autopsy does not give a new rule.
7. Honest read: LIT's 2026 edge needs calm, two-sided days; in fast trending weeks it behaves like its flat 2021-25 self (PF 1.0). Keep it paused until VIX/trend calm down or the 1-minute 2021-25 test says otherwise.
"""

PAT = [
    ("Sweep extreme retaken within 30 min (stop hunted twice)", f"{c(B['ext_retaken_30m'], 'streak')}", c(B['ext_retaken_30m'], 'y2026_pre'),
     c(B['ext_retaken_30m'], 'y2126'), f"{B['ext_retaken_30m']['p_streak_vs_2026']:.3f}",
     f"winners with it: 0/{B['ext_retaken_30m']['h1_win'][1]} 2026 H1, 0/{B['ext_retaken_30m']['y2126_win'][1]} 2021-25",
     "Real LIT idea (the true sweep came later) but seen only after entry, and close to automatic for a loser (the stop is 1 tick past the extreme). Already tested: re-sweep re-entry PF ~0, 50% wider stop saves 0-9% of stop-outs, wider stop cap rejected 11-27."),
    ("VIX 19 or higher at the setup", f"{vix19[0]}/13 ({100 * vix19[0] / 13:.0f}%)", f"{vix19[1]}/120 ({100 * vix19[1] / 120:.0f}%)",
     f"{pct(lambda r: r['tags']['vix'] >= 19, [r for r in R if r['day'] < '2026-01-01'])}/511", f"{p_vix:.5f}",
     "2026 VIX 19-25 trades still +0.42R avg; 2021-25 VIX 19-25 = -0.12R (worst bucket)",
     "Regime, not a filter: 40 VIX/GEX/etc. filters tested 12-21, 0 passed (no third of VIX lost money in Jan-Jun). Agrees: explains the streak, cannot be traded on."),
    ("Trend day AGAINST the trade (day closes in the far 20%)", f"{tda_n[0]}/13", f"{tda_n[1]}/120 ({100 * tda_n[1] / 120:.0f}%)", "151/511 (30%)", f"{p_tda:.3f}",
     f"all trend days: {c(B['trend_day'], 'streak')} vs {c(B['trend_day'], 'y2026_pre')} (p={B['trend_day']['p_streak_vs_2026']:.3f})",
     "Hindsight (known at the close). Sweep-and-reverse needs two-sided days; same reason as 'regime brain' rejected 12-02 (next-day regime not predictable)."),
    ("Big displacement candle (top third of 2026, >= " + f"{q2:.2f} ATR)", f"{dis[0]}/13", f"{dis[1]}/120 (33%)", "-", f"{p_dis:.3f}",
     "2026 top third avg +0.39R vs ~+1.0R for the rest; 2021-25: no difference",
     "Probably noise (flips in 2021-25); a fast market makes big candles. Not tested as a rule; do not build one from 13 trades."),
    ("Target reached before the stop by 16:00 (ignoring BE / cut)", c(B['tgt_before_stop_nomgmt'], 'streak'), c(B['tgt_before_stop_nomgmt'], 'y2026_pre'),
     c(B['tgt_before_stop_nomgmt'], 'y2126'), f"{B['tgt_before_stop_nomgmt']['p_streak_vs_2026']:.3f}",
     f"best move by 16:00 median {N['mfe_R_16']['streak']}R vs {N['mfe_R_16']['y2026_pre']}R in 2026 (perm p={N['mfe_R_16']['p_streak_perm']})",
     "Outcome, not a cause: the 5-8R VIX-band target never came; breakeven is not what cost us (2 BEs ran 5R later but never to the 6-8R target)."),
    ("WITH the 4H trend (EMA20 > EMA50)", c(B['with_4h'], 'streak'), c(B['with_4h'], 'y2026_pre'), c(B['with_4h'], 'y2126'), f"{B['with_4h']['p_streak_vs_2026']:.2f}",
     f"H1 winners {c(B['with_4h'], 'h1_win')} vs losers {c(B['with_4h'], 'h1_loss')} (p={B['with_4h']['p_h1_win_vs_loss']:.2f}); 2026 avg R with {B['with_4h']['2026_meanR_yes_no'][0]} / against {B['with_4h']['2026_meanR_yes_no'][1]}",
     "NOT the streak's problem (only 3 of 9 losers were against the 4H). Agrees with 12-11: a trend filter would also cut 12 of 31 2026 winners."),
    ("WITH the daily trend", c(B['with_daily'], 'streak'), c(B['with_daily'], 'y2026_pre'), c(B['with_daily'], 'y2126'), f"{B['with_daily']['p_streak_vs_2026']:.2f}",
     f"2021-25 winners {c(B['with_daily'], 'y2126_win')} vs losers {c(B['with_daily'], 'y2126_loss')} (p={B['with_daily']['p_2125_win_vs_loss']:.2f})", "Same as the 4H: no difference in the streak."),
    ("Long in discount / short in premium (prior-day range)", c(B['pd_right_side'], 'streak'), c(B['pd_right_side'], 'y2026_pre'), c(B['pd_right_side'], 'y2126'),
     f"{B['pd_right_side']['p_streak_vs_2026']:.2f}", f"2026 avg R right side {B['pd_right_side']['2026_meanR_yes_no'][0]} vs wrong side {B['pd_right_side']['2026_meanR_yes_no'][1]}",
     "The bot already sat on the right side; premium/discount does not separate winners (2026 'wrong side' trades did better)."),
    ("Swept an Asia high/low", c(B['swept_asia'], 'streak'), c(B['swept_asia'], 'y2026_pre'), c(B['swept_asia'], 'y2126'), f"{B['swept_asia']['p_streak_vs_2026']:.2f}",
     f"2021-25 winners {c(B['swept_asia'], 'y2126_win')} vs losers {c(B['swept_asia'], 'y2126_loss')} (p={B['swept_asia']['p_2125_win_vs_loss']:.3f}); in 2026 Asia sweeps did better", "Flips between eras: noise."),
    ("With the overnight move (vs 18:00 open)", c(B['with_overnight'], 'streak'), c(B['with_overnight'], 'y2026_pre'), c(B['with_overnight'], 'y2126'), f"{B['with_overnight']['p_streak_vs_2026']:.2f}", "", "No difference."),
    ("CPI / FOMC / NFP day", c(B['news_day'], 'streak'), c(B['news_day'], 'y2026_pre'), c(B['news_day'], 'y2126'), f"{B['news_day']['p_streak_vs_2026']:.2f}", "", "No difference."),
    ("Stop size (median pts / 5m ATR)", f"{N['stop_pts']['streak']} / {N['stop_atr5']['streak']}", f"{N['stop_pts']['y2026_pre']} / {N['stop_atr5']['y2026_pre']}",
     f"{N['stop_pts']['y2126']} / {N['stop_atr5']['y2126']}", f"pts {N['stop_pts']['p_streak_perm']} / ATR {N['stop_atr5']['p_streak_perm']}",
     f"H1 winners {N['stop_pts']['h1_win']} pts", "Bigger in points only because NQ moves more; the same in ATR. Stops were not too tight."),
    ("Target distance (median R) / first opposing pool (R)", f"{N['target_R']['streak']} / {N['first_liq_R']['streak']}", f"{N['target_R']['y2026_pre']} / {N['first_liq_R']['y2026_pre']}",
     f"{N['target_R']['y2126']} / {N['first_liq_R']['y2126']}", f"{N['target_R']['p_streak_perm']} / {N['first_liq_R']['p_streak_perm']}", "",
     "Same as 2026: the target always sits past 1-2 pools (first one ~0.5R away). 'Next-liquidity targets' were rejected 12-11 (they cut the 5-8R days)."),
]


def md_table():
    out = ["| Fact | Streak | 2026 Jan-Oct 16 | 2021-25 | p (streak vs 2026) | Winners vs losers | Real LIT principle or noise? |",
           "|---|---:|---:|---:|---:|---|---|"]
    for row in PAT:
        out.append("| " + " | ".join(x.replace("|", "/") for x in row) + " |")
    return "\n".join(out)


def tod_line():
    t = st["tod"]
    return "; ".join(f"{k}: " + ", ".join(f"{a} {b}" for a, b in sorted(v.items())) for k, v in t.items() if k in ("streak", "y2026_pre", "y2126"))


def main():
    lines = [TOP, "## Patterns (counts, two-sided binomial p vs the 2026 Jan - Oct 16 rate; permutation p for medians)", "",
             "Sets: streak = every LIT setup Oct 17 - Dec 18 (13, the replay of the live settings on the repo's 1m/5m bars; the 4 live",
             "fills 10-28, 11-16, 12-03, 12-15 are the same setups). Comparison = all 120 trades 2026 Jan 2 - Oct 16, the 18 Jan-Jun winners",
             "(+0.5R or more; there are only 18), 33 Jan-Jun losers (-0.25R or worse) and all 511 trades 2021-25. About 30 facts were compared, so",
             "1-2 of them will show p < 0.05 by luck: only the VIX line (p=0.00003) survives that; the rest are hints.", "",
             md_table(), "",
             "Time of day (setups): " + tod_line(), "",
             "Hindsight facts (trend day, retaken extreme, target reached) are only known after the entry: they describe what went wrong,",
             "they cannot be a filter. Before-entry facts (trend, premium/discount, sweep type, news, time, stop, target) show no difference.",
             "", "**Already tested and agreeing:** trend filters (12-11, 0 of 12 pass: cut $9-31k of Jan-Jun), market-condition filters incl. VIX",
             "(12-21, 0 of 40), LIT wider stop cap (11-27), re-sweep re-entry (PF ~0), slump pause rules (12-15, 0 of 3: they fire after the damage).",
             "This autopsy agrees with all of them; it adds the WHY: the streak sat in a high-VIX, one-way tape where the first sweep was not the",
             "real one.", "", "## Charts (one line per setup)", ""]
    for s, title in SETS:
        lines.append(f"### {title}")
        for i in IDX:
            if i["set"] == s:
                lines.append(f"- [{i['day'][5:]} {i['hm']}]({i['file']}) {i['caption'].split(' ', 2)[2]}")
        lines.append("")
    lines += ["Code: `python research/lit/autopsy/autopsy.py tag` (tags.json, stats.json), `charts.py` (charts), `report.py` (this file +",
              "the phone page `tools/web_public/research/litautopsy/index.html`). Engine untouched; LIT run = tools/refresh_backtests._lit_rows."]
    open(os.path.join(HERE, "RESULT.md"), "w").write("\n".join(lines) + "\n")
    page()
    print("RESULT.md + page written;", len(IDX), "charts")


def page():
    esc = html.escape
    cards = []
    for s, title in SETS:
        items = [i for i in IDX if i["set"] == s]
        cards.append(f'<h2 id="{s}">{esc(title)}</h2>')
        for i in items:
            ch = "".join(f'<span class="chip {"g" if g is True else "b" if g is False else ""}">{esc(t)}</span>' for t, g in i["chips"])
            lv = ' <span class="live">LIVE</span>' if i.get("live") else ""
            cards.append(f'<article class="card" data-set="{s}"><div class="cap">{esc(i["caption"])}{lv}</div>'
                         f'<a href="{esc(i["web"])}"><img loading="lazy" src="{esc(i["web"])}" alt="{esc(i["caption"])}" width="1200" height="800"></a>'
                         f'<div class="chips">{ch}</div></article>')
    rows = "".join(f"<tr><td>{esc(p[0])}</td><td>{esc(p[1])}</td><td>{esc(p[2])}</td><td>{esc(p[4])}</td></tr>" for p in PAT[:8])
    top = "".join(f"<li>{esc(x[3:])}</li>" for x in TOP.split("\n") if x[:2].strip().rstrip(".").isdigit())
    nav = "".join(f'<button data-f="{s}">{esc(t.split(" (")[0])}</button>' for s, t in SETS)
    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<script src="../../renaissance/theme.js?v=2"></script><!-- the light / dark switch (owner 2026-12-17: every page), before the CSS: no flash -->
<title>LIT chart autopsy</title>
<style>
:root{{--bg:#07090c;--card:#0f141a;--line:#1f2a36;--fg:#e6edf3;--mute:#8b9bab;--ice:#7cc8ff;--good:#163a2c;--bad:#3d1a1d;--chip:#1a2430;--navbg:rgba(7,9,12,.94);--thm-ink:#7cc8ff;--thm-line:#1f2a36;--thm-bg:#0f141a}}
:root[data-theme="light"]:not([data-oc]){{--bg:#f6f8fa;--card:#ffffff;--line:#d5dde5;--fg:#0d1720;--mute:#55636f;--ice:#0a6fb8;--good:#dff5e8;--bad:#fbe3e5;--chip:#eef3f7;--navbg:rgba(246,248,250,.94);--thm-ink:#0a6fb8;--thm-line:#d5dde5;--thm-bg:#ffffff}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}}
header{{padding:18px 16px 6px;max-width:980px;margin:auto}}h1{{font-size:22px;margin:0 0 6px;color:var(--ice)}}
h2{{font-size:17px;margin:26px 0 10px;color:var(--ice)}}main{{max-width:980px;margin:auto;padding:0 16px 60px}}
.note{{color:var(--mute);font-size:13px}}ol{{padding-left:20px}}li{{margin:4px 0}}
nav.flt{{position:sticky;top:0;z-index:2;background:var(--navbg);backdrop-filter:blur(6px);padding:8px 16px;display:flex;gap:8px;overflow-x:auto;border-bottom:1px solid var(--line)}}
nav.flt button{{flex:0 0 auto;background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:999px;padding:8px 14px;font-size:14px;min-height:40px}}
nav.flt button.on{{border-color:var(--ice);color:var(--ice)}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:14px;margin:0 0 16px;overflow:hidden}}
.cap{{padding:12px 14px;font-weight:600}}.card img{{width:100%;height:auto;display:block;background:#0b0f14}}
.chips{{display:flex;flex-wrap:wrap;gap:6px;padding:10px 12px 14px}}.chip{{font-size:12.5px;border:1px solid var(--line);border-radius:999px;padding:3px 10px;background:var(--chip)}}
.chip.g{{background:var(--good)}}.chip.b{{background:var(--bad)}}.live{{font-size:11px;border:1px solid var(--ice);color:var(--ice);border-radius:6px;padding:1px 6px;margin-left:6px}}
table{{width:100%;border-collapse:collapse;font-size:13px;margin:8px 0}}td,th{{border-bottom:1px solid var(--line);padding:6px 4px;text-align:left;vertical-align:top}}
.wrap{{overflow-x:auto}}
</style>
<script src="../../olympus/gate-nav.js?v=g29" defer></script><!-- the way home + the Renaissance frame (research/ is a current app since 12-22) -->
</head><body>
<header><h1>LIT chart autopsy</h1><div class="note">Paper research 2026-12-21. Replay of the live LIT settings on the repo's NQ bars; $ at 1 micro unless marked live. Tap a chart to zoom.</div>
<ol>{top}</ol>
<div class="wrap"><table><tr><th>Fact</th><th>Streak</th><th>2026 normal</th><th>p</th></tr>{rows}</table></div></header>
<nav class="flt">{nav}<button data-f="all" class="on">All</button></nav>
<main>{''.join(cards)}</main>
<script>
document.querySelectorAll('nav.flt button').forEach(function(b){{b.onclick=function(){{
var f=b.dataset.f;document.querySelectorAll('nav.flt button').forEach(function(x){{x.classList.toggle('on',x===b)}});
document.querySelectorAll('.card').forEach(function(c){{c.style.display=(f==='all'||c.dataset.set===f)?'':'none'}});
document.querySelectorAll('main h2').forEach(function(h){{h.style.display=(f==='all'||h.id===f)?'':'none'}});window.scrollTo(0,0);}}}});
</script></body></html>
"""
    os.makedirs(WEB, exist_ok=True)
    open(os.path.join(WEB, "index.html"), "w").write(doc)


if __name__ == "__main__":
    main()
