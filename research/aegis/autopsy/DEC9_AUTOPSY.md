# Dec 9 ATLAS autopsy: the 03:05 EMA short and the 09:30 MACD short

Lane `autopsy` (PROJECT AEGIS Doc 1), written 2026-12-10 from the cloud. Every claim carries a label:

- **EVIDENCE**: read from a real record.
- **MATH**: arithmetic on evidence.
- **REPLAY**: the bot's own code run on the PC's own bars. This is reproducible with `replay_dec9.py` and test parts h and i.
- **HYPOTHESIS**: a likely reading that is not proven.
- **INSUFFICIENT EVIDENCE**: no record here. The file that would settle it is named.

The evidence comes from four sources:
1. **The PC's datapipe day packs.** These are the PC's own records for the CME days Dec 3-9:
   - `trades.jsonl`: every routed entry and exit;
   - `fills.jsonl`: send / ack / fill times and prices;
   - `bars/MNQ_1m` + `MNQ_5m`;
   - `gaps.json`: why an entry was not routed, plus bot uptime;
   - `thoughts.jsonl`: the bot's narrated decisions.

   The PC had posted them on the data topic at 20:55 ET Dec 9, answering an earlier request. I downloaded them read-only, with size and sha256 checked against the PC's announcement, about 2 h before the 3-hour attachment limit. In the repo, the bars are kept as `pc_pack_mnq_5m_2026-12-03_09.csv` and `pc_pack_mnq_1m_2026-12-09.csv`. The forensic record, with account names replaced by lane names, is `research/aegis/forensics/2026-12-09_cloud.json`.
2. **The PC's signed status posts.** The NinjaTrader account rows give each account's day P&L.
3. **The PC's signed chart posts.** These are the first-seen bars: `pc_bars_mnq_5m_2026-12-09.csv`.
4. **The repo code at the PC's version.** That was HEAD 406c4f3 at 11:15 ET and e0a698908 at 20:55 ET. `git diff` between them, and back to Dec 3, shows **no change in any decision file** (engine/second, account_b, combo25/50k, live, ninjatrader, rapid, tools/second_md, second_ema, retail_standalone, second_model.json, lit*, ninjatrader/*.cs).

## Verdict

| Trade | Classification | Confidence |
|---|---|---|
| EMA 03:05 short | **VALID STRATEGY LOSS** | High. Every entry rule is re-proven on the PC's complete bars, including the 15m/1h trend and the EMA50 pullback. The bot's own log line reads "EMA: 03:05 CISD short: TRADE". |
| MACD 09:30 short | **VALID STRATEGY LOSS** by the code and backtest definition | High. The replay matches to the tick. It was not an unfinished, late or misread bar. |
| The day | **RISK ALLOCATION concern** (a design choice, not a code error) | One EMA decision went to 5 funded/eval accounts (6 micros) plus an unbacked slot. No fleet $ cap per signal exists. |

- **Real money (MATH):** −$1,093.60, computed from each account's fill to its stop. **EVIDENCE:** NinjaTrader's day P&L across the 5 accounts is −$1,093.40, which matches within $0.40, so every stop filled at its price.
- **What the dashboards booked:** −$1,188.55. The bots book the model's exit, not the fill.

Two features of the MACD trade are worth a preregistered test. Neither is a reason to change live rules today:
- It **enters on the 09:30 cash-open bar by construction**: the CISD closed on the 09:25-09:30 premarket candle.
- Its "sweep" ran **4.25 ATR** past the level, which looks more like a trend leg than a stop run.

Zlarior's LIT **rejected the same 09:30 CISD** ("no inducement swing taken first"). ATLAS's MACD member has no such filter.

## 1. Code-level timing audit (EVIDENCE: the code at the PC's version)

| Question | Answer | Where |
|---|---|---|
| How a 5m bar is stamped | **Bar OPEN**, unix seconds UTC. NinjaTrader stamps bars at their close; `OpenUnix()` converts that to UTC and subtracts the bar length. Both writers (chart indicator and no-chart add-on) do this. | `ninjatrader/LE_BarFeed.cs` OpenUnix (l.510), `LE_Feed.cs` |
| Can an unfinished bar be evaluated? | **No**, for three reasons. (1) `Calculate.OnBarClose`: bar k is written only when bar k+1's first tick arrives. (2) `live.clean_bars` drops any bar with `time + 300 > now` and any bar off the 5-minute grid. (3) The ATLAS probe uses `tb = last closed bar + 300` and appends a synthetic flat bar at `tb`, so the strategy sees the open, never the forming bar's high or low. | LE_BarFeed.cs l.121; `engine/live.py` l.273-298; `engine/account_b.py` l.1530-1539 |
| Can a shifted stamp slip through? | **No.** `NinjaTraderBars.recent_bars` refuses a file with weekday bars stamped 17:00-17:59 ET, because CME index futures never trade then. A close-stamped file has those bars, so it is refused and no entry follows. A leaked forming bar would push `tb` into the future, which also means no entry. | `engine/ninjatrader.py` l.3574-3600; test part g |
| When can the MACD member fire at 09:30? | Only when a CISD closes **on the 09:25-09:30 bar**. The probe runs at 09:30:00-09:30:45 (`MAX_AGE_S = 45`; later = "late: not probed"). The kill-zone check uses the **entry** bar's minute: NY = 09:30 ≤ entry < 11:00, London 02:00-05:00. So 09:30 is the **earliest** NY entry, and its signal bar is a premarket candle. | `tools/second_md.py` greedy / in_kz (l.513-527), KZ lon_ny (l.42); account_b MAX_AGE_S (l.100) |
| Can a premarket signal carry into NY? | **No carry.** A candidate enters at the next open or never. A CISD at, say, 09:10 (entry 09:15, outside both zones) **expires**. Only the sweep may be older: up to W = 24 bars (2 h) before the CISD. A 07:35 sweep with a 09:25 CISD is therefore inside the design, and inside the backtest. | `tools/second_md.py` md_cands(W=24) (l.227) |
| What the EMA London member needs | (1) Entry bar 03:00-09:30 ET (`WINS["lon"]`, tested on signal minute + 5), and not a Monday. (2) **15m AND 1h EMA21 vs EMA50 with the trade**, taken from the latest 15m / 1h bar **closed** at or before the 5m signal bar (`live_cut`: a forming HTF bar never counts). (3) The pullback extreme within 0.1 ATR of the 5m EMA50. (4) A confirmed fractal swing taken by under 1.5 ATR. (5) A 5m CISD close. (6) Risk 6-80 pts. (7) At most 1 a day. | `tools/second_ema.py` entry_mask (l.447-470), WINS (l.56); `tools/retail_standalone.py` to5 / live_cut |
| Booked $ | Every ATLAS book (account B, the combo lanes, Rapid, the 50K's ATLAS lane) books the **model's** exit $. Only a hand close is read back from NinjaTrader. | `engine/account_b.py` manage / _close; `engine/live.py` _second_route_tick |

### How the 09:30 MACD signal is classified (the six candidates from Doc 1)

| Possibility | Result | Evidence |
|---|---|---|
| Used an unfinished candle | **Ruled out** | Three code guards. The REPLAY uses only closed bars plus a flat bar at 09:30 and gives the PC's entry 26,589.00 and stop 26,665.50 exactly. |
| Used a delayed / late bar | **Ruled out** | Orders were sent 3.7 s (50K), 5.1 s (ATLAS) and about 15 s (25K #2) after the open; the rule is ≤ 45 s. The bot's uptime samples at 09:27 and 09:31 show running, not blocked, no feed block. |
| Timestamp misread (open vs close) | **Ruled out** | The 17:00 guard refuses close-stamped files. A one-bar shift gives **no** signal: the replay finds none at the 09:25 open and none at the 09:35 open, on both bar sets. |
| Stale premarket signal carried into NY | **Ruled out** as a carry | The CISD closed on the 09:25 bar itself, and the code has no carry. The *sweep* was premarket (07:35), which the design allows. |
| Bar revision after the fact | **Real, no effect** | 24 bars changed later that day, for example the 08:45 low by 11.5 pts and the 09:30 open by 0.25. On the final (pack) bars the replay gives the same trade, entry 26,588.75. |
| Valid signal per the backtest rules | **Yes** | REPLAY from the research code and from `engine.second.run` itself, on both bar sets. |

## 2. The 25-field records

The full machine-readable version is `research/aegis/forensics/2026-12-09_cloud.json`, built by `tools/trade_forensics.py --pack`.

### EMA London short, entry 03:05 ET

| # | Field | Value | Label |
|---|---|---|---|
| 1 | signal time | 03:05:00 ET, the close of the 03:00-03:05 bar. Bot log: "EMA: 03:05 CISD short: signal, enters at the next open" → "TRADE". | EVIDENCE |
| 2 | candle times | swept swing high 02:10 (26,506.25); pullback extreme 02:50; CISD close on the 03:00 bar (26,459.75); entry bar 03:05 (open 26,460.25) | EVIDENCE (PC bars) |
| 3 | contract | MNQ 12-26 | EVIDENCE |
| 4 | strategy version | ema_lon_vix {lon, t15_60, e50, sweep 1, disp 0, nomon}; no decision-file change from Dec 3 to the PC's e0a698908 | EVIDENCE |
| 5 | liquidity level | swing high 26,506.25 (02:10), taken | REPLAY |
| 6 | sweep extreme | 26,518.75 at 02:50 | EVIDENCE |
| 7 | sweep distance | 12.5 pts = 0.43 ATR (limit < 1.5) | REPLAY |
| 8 | ATR | 29.2 pts (5m) | REPLAY |
| 9 | CISD level | 26,479.25 | REPLAY |
| 10 | conditions | All pass on the PC's complete Dec 3-9 bars: 15m trend down ✓, 1h trend down ✓, pullback reached the 5m EMA50 (26,468.33) ✓, swing swept ✓, CISD body 1.56 ATR ✓, Wednesday ✓, risk 59 pts ✓. Independent support: the bot rejected a 03:50 CISD *long* for "t15" (15m trend against it). | REPLAY + EVIDENCE |
| 11 | intended entry | 26,460.00 (open − 1 tick) | EVIDENCE = REPLAY |
| 12 | fill | 50K 26,457.625 (2 micros) · ATLAS 26,452.50 · Rapid 26,455.00 · Rapid #2 26,456.50 · 25K #2 26,458.25 | EVIDENCE |
| 13 | stop | 26,519.00 (1 tick over the extreme) | EVIDENCE |
| 14 | target | 26,325.25 (VIX band, 2.28R) | EVIDENCE |
| 15 | risk per micro | 59 pts = $118 + $1.90 = **$119.90** (model). From the fills: $123.40-$134.90. | MATH |
| 16 | qty | 50K 2, ATLAS 1, Rapid 1, Rapid #2 1, 25K #2 1 = **6 micros on 5 accounts**. Also **3 micros sent to the unbacked Rapid #3 slot**; NinjaTrader never reported a state for them and they never filled. | EVIDENCE |
| 17 | fees / slippage | $1.90 a micro. Entry slippage vs the model: 9.5 / 30 / 20 / 14 / 7 ticks, a **15-tick average a micro** ($7.50 a micro, $45 in all). Stops filled at the stop price (broker P&L matches within $0.40). | EVIDENCE / MATH |
| 18 | MFE | 23 pts = 0.39R from the model entry (low 26,437.00 at 03:27); 15.5-21.25 pts from the real fills | REPLAY (1m) |
| 19 | MAE | 1R: the stop was reached in the **03:57** minute, 52 min in. The +1R breakeven rule was never reached. | EVIDENCE (1m) |
| 20 | exit | STOP. The bots confirmed flat at 04:00:03-04:00:06 (model exit 26,519.25 booked at the 5m close). | EVIDENCE |
| 21 | account loss | Fill to stop: 50K **−$249.30**, ATLAS **−$134.90**, Rapid **−$129.90**, Rapid #2 **−$126.90**, 25K #2 **−$123.40**. Booked: 50K −$240.79, the others −$120.39 each. | MATH (NinjaTrader day rows agree) |
| 22 | fleet loss | Real **−$764.40**; booked −$722.35; planned at the stop $719.40 (model) or $764.40 (fills) | MATH |
| 23 | feed freshness | Signal bar present. 0 missing 1m bars in the hour before. Bot running, not blocked, no feed block at 02:58 / 03:02 / 03:06. | EVIDENCE |
| 24 | order ack latency | Sent 3.2 s (50K), ≈5 s (ATLAS), 6.1 s (Rapid), 6.9 s (Rapid #2), 7.7 s (Rapid #3), 14.8 s (25K #2) after the open. Ack ≤ 0.10 s; fill 0.12-1.36 s after send. | EVIDENCE |
| 25 | live vs backtest | Same signal, entry, stop and CISD as the replay (`engine.second.run` on the pack bars). Backtest fill 26,460.00; live fills 7-30 ticks worse. Booked $ is the model's. | REPLAY / EVIDENCE |

### MACD-at-sweep short, entry 09:30 ET

| # | Field | Value | Label |
|---|---|---|---|
| 1 | signal time | 09:30:00 ET, the close of the 09:25-09:30 bar | EVIDENCE |
| 2 | candle times | sweep 07:35 (a 147-pt spike bar); prior swing high 08:45 (26,657.50); extreme 09:15 (26,665.25); CISD close on the 09:25 bar (26,589.00); entry bar 09:30 (open 26,589.25 first-seen / 26,589.00 final) | EVIDENCE / REPLAY |
| 3 | contract | MNQ 12-26 | EVIDENCE |
| 4 | strategy version | macd_sweep, gen {tf 5, osc line, lv all}, flt {depth 0.5, kz lon_ny, maxpd 1} | EVIDENCE |
| 5 | liquidity level | **Frankfurt high 26,527.25**, taken at 07:35. The LIT bot logged it at 07:35 as "Swept London 03-04 high 26,519.25, Frankfurt high 26,527.25 and equal highs 26,504.5 (3.25 ATR deep)". The replay picks the same level. | EVIDENCE + REPLAY |
| 6 | sweep extreme | 26,665.25 at 09:15 | EVIDENCE |
| 7 | sweep distance | 138 pts = **4.25 ATR** (minimum 0.5, no maximum); LIT measured 4.30 ATR | REPLAY / EVIDENCE |
| 8 | ATR | 37.2 pts at the CISD bar (32.5 at the sweep) | REPLAY |
| 9 | CISD level | 26,602.50 (09:00 open); LIT logged "5m CISD down closed at 26,602.5" | REPLAY + EVIDENCE |
| 10 | conditions | MACD line 36.12 at the 09:15 high vs 38.49 at the 08:45 high: bearish divergence, but **only 6% lower (marginal)**. Entry minute 09:30 in the NY zone ✓. First CISD ✓. First MACD of the day ✓. LIT rejected the same setup: "no inducement swing taken first". | REPLAY + EVIDENCE |
| 11 | intended entry | 26,589.00 | EVIDENCE = REPLAY |
| 12 | fill | 50K **26,610.25** · ATLAS **26,618.00** · 25K #2 **26,606.50**. That is 85 / 116 / 70 ticks **better** than the model: price was already 17-29 pts above the open 4-15 s in. | EVIDENCE |
| 13 | stop | 26,665.50 | EVIDENCE |
| 14 | target | 26,325.25 (VIX band, 3.45R) | EVIDENCE |
| 15 | risk per micro | 76.5 pts = $153 + $1.90 = **$154.90** (model); $96.90-$119.90 from the fills | MATH |
| 16 | qty | 50K 1, ATLAS 1, 25K #2 1 = **3 micros on 3 accounts**. Rapid and Rapid #2 were **not routed: size 0** because MFFU's 30% best-day rule caps a winner at $428, and this target would pay more. 1 micro to the unbacked Rapid #3 slot was never filled and was cancelled at 09:31:02. | EVIDENCE (gaps.json, op notice) |
| 17 | fees / slippage | $1.90 a micro; entries 70-116 ticks in the trades' favour ($35-$58 a micro). Stops filled at the stop price. | EVIDENCE / MATH |
| 18 | MFE | The 09:30 low 26,579.25 = 9.75 pts (0.13R) below the model entry. That low most likely printed before the orders filled, since fills came 4-15 s in at 17-29 pts higher. MFE after the fills is unknown inside the minute and likely near 0. | REPLAY (1m) + HYPOTHESIS |
| 19 | MAE | 1R: the stop was reached **inside the 09:30 minute** (that 1m bar ran 26,579.25 → 26,687.25) | EVIDENCE (1m) |
| 20 | exit | STOP. Flat confirmed 09:35:03-09:35:08 at the bots' 5m check. The 25K #2's stop was still "SUBMITTED", not yet "WORKING", when its fill was logged at 09:30:15. It still filled at its price. | EVIDENCE |
| 21 | account loss | Fill to stop: 50K **−$112.40**, ATLAS **−$96.90**, 25K #2 **−$119.90**. Booked −$155.40 each. | MATH (NinjaTrader day rows agree) |
| 22 | fleet loss | Real **−$329.20**; booked −$466.20; planned at the stop $464.70 | MATH |
| 23 | feed freshness | Signal bar present. 0 missing 1m bars in the hour before. Bot running, not blocked, no feed block at 09:23 / 09:27 / 09:31. | EVIDENCE |
| 24 | order ack latency | Sent 3.7 s (50K), 5.1 s (ATLAS), ≈15 s (25K #2) after the open. Ack ≤ 0.25 s; fill 0.08-0.36 s after send. | EVIDENCE |
| 25 | live vs backtest | Replay identical, and nothing at 09:25 or 09:35. The backtest takes this trade at 26,589.00 for −1R. Live lost less (−0.6R to −0.8R of the model risk) thanks to the fills. The 50K's dashboard "−1.41R" is the model's −$155.40 over its fill risk; its real result was −1.0R on its own fill. | REPLAY / MATH |

## 3. Fleet exposure for one ATLAS signal (Dec 9 numbers)

Every lane sizes on **its own** account's room:
- the 50K: combo50k.atlas_qty, × 0.5 in eval;
- ATLAS funded: funded_qty;
- the Rapid lanes: $250 or 30% of room, then the best-day cap;
- the 25K #2 combo lane.

The only cross-account rules are "no hedging" and "one position per account". **No fleet-wide $ cap per signal exists in the decision path** (EVIDENCE, code read).

| Account | EMA 03:05 | MACD 09:30 | Day (fills to stop) | NinjaTrader day (EVIDENCE) |
|---|---|---|---|---|
| 50K eval (2 + 1 micros) | −$249.30 | −$112.40 | −$361.70 | −$361.64 |
| ATLAS funded | −$134.90 | −$96.90 | −$231.80 | −$231.76 |
| 25K #2 | −$123.40 | −$119.90 | −$243.30 | −$243 |
| Rapid | −$129.90 | not routed (best-day rule) | −$129.90 | −$130 |
| Rapid #2 | −$126.90 | not routed (best-day rule) | −$126.90 | −$127 |
| **Fleet** | **−$764.40** (6 micros) | **−$329.20** (3 micros) | **−$1,093.60** | **−$1,093.40** |
| Booked by the bots | −$722.35 | −$466.20 | −$1,188.55 | — |

Room left after the day (EVIDENCE):
- 50K: $1,485.84 to its floor.
- ATLAS funded: $752.36. One more EMA-sized loss is 16-18% of it.

**The RISK ALLOCATION side.** MATH, then HYPOTHESIS.
- The five accounts are one bet five times. The same signal, contract and stop make their results perfectly correlated.
- A losing streak lands on every account the same day. Four losses at about −$125 per micro is ≈ −$500 per account, against $752 of ATLAS room.
- So evals that look diversified fail **together**, and the owner's real cost is the reset fees: Builder 50K $91.80, 25K $63 / $43.
- Had the Rapid #3 slot been a live account, the EMA signal would have carried 9 micros: ≈ $1,079 at the model stop.
- The best-day rule already trims the Rapid lanes on big targets: it kept them out of the MACD. This rule is per account, not a fleet cap.
- The question is whether a **fleet cap per signal** would keep more evals alive through a bad week. A cap could be split members across accounts, a $ cap per signal, or staggered sizes.

**Proposal to the owner: research only, YES / NO.** Preregister the test on 2021-25 and both 2026 halves, using the existing ATLAS trade lists. Measure accounts alive after 4 weeks, eval pass speed, and $ per month. No live change unless it wins on both halves.

## 4. Other findings

- **EVIDENCE: booked $ ≠ real $.**
  - The dashboards show the model's exits: −$1,188.55 booked vs −$1,093.60 real.
  - EMA real was $42 worse than booked; MACD real was $137 better.
  - The 50K's MACD showed "−1.41R" for a −1.0R real loss.
  - `tools/trade_forensics.py` shows both numbers per account.
- **EVIDENCE: entry fills move either way at the open.**
  - EMA (03:05, quiet London): 7-30 ticks worse, 15 on average. This matches the earlier ATLAS finding of −9 to −21 ticks.
  - MACD (09:30 cash open): 70-116 ticks better, because the market ran up 17-29 pts in the first 4-15 s.
  - Lanes are sent one after another (3 s → 15 s). The 25K #2 is always last, about 15 s after the open.
- **EVIDENCE, for the lead (not a strategy question):**
  - The **unbacked Rapid #3 slot still receives orders**: 3 micros on the EMA, 1 on the MACD. NinjaTrader never acknowledged them, and the bot cancelled them.
  - Its book showed −$155.40 for the void MACD all day. The exit row is marked "void: not placed", but the display booked it.
  - Harmless while that account is dead in NinjaTrader. Worth a look: pause the lane until it is backed. This is a live-routing change, so it is the lead's / owner's call.
- **EVIDENCE: a logging gap.** The bot's thought log has no ATLAS line for the 09:30 MACD trade. It narrates the 03:05 EMA but no ATLAS decision between 05:00 and 18:00. The trade and fill records are complete.
- **HYPOTHESIS to test, not to act on:**
  - MACD entries on the 09:30 cash-open bar (signal on the 09:25 premarket candle) may be worse than other MACD entries.
  - So may "sweeps" deeper than about 2.5 ATR.
  - So may setups that LIT rejects for "no inducement".
  - All three need a preregistered split test (2021-25 + 2026 halves). One trade proves nothing. The tool flags the deep-sweep case on every future trade.

## 5. Next steps

1. **Research (owner yes/no):** preregister, under the strategy-test protocol, on 2021-25 + both 2026 halves:
   - (a) a fleet cap per ATLAS signal;
   - (b) MACD filters: skip the 09:30-bar entry, skip sweeps > 2.5 ATR, require LIT's inducement.

   Report trades/week, PF, net $, $/month, max DD and eval pass speed. No live change without a win on both halves.
2. **Lead:** pause or remove the unbacked Rapid #3 lane until it has a live account. It sends real orders that are never filled, and its book shows phantom losses.
3. **Keep the evidence:** after each session, run `python -X utf8 tools/trade_forensics.py --date <day> --pack logs/datapipe/days` on the PC (read-only, about 10 s). The data topic keeps a pack for only 3 h, and the status topic for 12 h; this autopsy caught the Dec 9 pack about 2 h before it expired.

## Files

| File | What it is |
|---|---|
| `tools/trade_forensics.py` | The PC tool: the 25 fields from the PC's own logs or day packs. Read-only. |
| `tests/test_trade_forensics.py` | 44 checks: fake PC files, fake packs (incl. paper-labelled exits of live entries and fills with no ledger row), the timing audit on the real engine code, and the real Dec 9 replays. |
| `research/aegis/forensics/2026-12-09_cloud.json` | The Dec 9 record (account names → lane names). |
| `research/aegis/forensics/2026-12-03_cloud.json`, `2026-12-04_cloud.json` | Round 2: the Dec 3 and Dec 4 records from the same packs. |
| `research/aegis/autopsy/real_vs_booked.py` + `research/aegis/forensics/real_vs_booked_2026-12-01_09.json` | Round 2: booked vs real, Dec 1-9. |
| `research/aegis/autopsy/run_macd_filters.py`, `macd_filters.json`, `MACD_FILTERS_PREREG.md`, `MACD_FILTERS_RESULTS.md` | Round 2: the three MACD filters. |
| `research/aegis/autopsy/replay_dec9.py` + `replay_dec9.json` | `engine.second.run` probes at 03:00 / 03:05 / 03:10 / 09:25 / 09:30 / 09:35, on the chart-post bars and on the pack bars. |
| `research/aegis/autopsy/pc_pack_mnq_5m_2026-12-03_09.csv`, `pc_pack_mnq_1m_2026-12-09.csv` | The PC's bars from its day packs. |
| `research/aegis/autopsy/pc_bars_mnq_5m_2026-12-09.csv`, `pc_bar_revisions_2026-12-09.csv` | First-seen chart-post bars and the 24 later revisions. |
| `tools/web_public/aegis/data/autopsy.json` | The site card. |

Replay limit: a 2R target in place of the VIX band (no Dec 8 VIX close in the cloud). It never changes entry, time or stop.

## 6. Round 2 (Dec 10): the MACD filters and booked vs real, Dec 1-9

### MACD filters (pre-registered, `MACD_FILTERS_RESULTS.md`): 0 of 3

| Filter | H1 2026 net | H2 2026 net | 2021-25 net | Verdict |
|---|---|---|---|---|
| Base (live MACD, $500 a trade) | +$20,375 (29 trades, PF 3.21) | +$6,148 (23, PF 1.85) | −$9,320 (338, PF 0.94) | – |
| F1 no entry on the 09:30 bar | +$20,375 | +$6,148 | −$4,507 | ALREADY REJECTED: never fires in 2026 |
| F2 no sweep deeper than 2.5 ATR | +$14,717 | +$5,316 | −$9,410 | REJECT |
| F3 require LIT's inducement | +$17,246 | +$7,450 | −$12,959 | REJECT (and it would not have skipped Dec 9) |

### Booked vs real, per day (`real_vs_booked_2026-12-01_09.json`; flag = more than $50 apart)

| Day | Booked by the bots | Real (NinjaTrader, or fill to stop / target) | Booked − real | Flag |
|---|---|---|---|---|
| Dec 1 | +$0.41 | +$1,330 | −$1,329.59 | **YES**: the old code booked 3 hand closes at about $0 (fixed that evening) |
| Dec 2 | +$2,366.70 | +$2,368.20 | −$1.50 | no |
| Dec 3 | −$425.60 | −$423.60 | −$2.00 | no (but the 25K #2 LIT fill has no row in the pack ledger) |
| Dec 4 | +$111.40 | +$108.28 (Rapid and Rapid #2 = their exit rows' NinjaTrader $, not cross-checked) | +$3.12 | no (4 exit rows packed as "paper" for live entries: fixed in engine/datapipe.py) |
| Dec 7, Dec 8 | $0 | $0 | $0 | no trades |
| Dec 9 | −$1,188.55 | −$1,093.40 | −$95.15 | **YES**: booked uses the model's entry, not the fills |

Tool fixes made on the way (tests 44/44):
- `pack_books` now keeps a live entry's exit row whatever mode it is labelled with. Before, the Dec 4 exits for 4 accounts were dropped.
- A stop "moved by hand" no longer gets a fill-to-stop $. Before, ATLAS Dec 4 showed −$132.90; the real figure is −$15.92.
- Broker fills on a lane with no ledger row are listed as `unbooked_fills` (Dec 3: 2 micros on the 25K #2 LIT lane).
- **The PC's day pack (`engine/datapipe.py`, reporting only, no execution):** an exit row with no adapter of its own now takes its entry's mode. On Dec 4 the combo ledgers' hand closes were packed as "paper" for live entries. Tests: `test_datapipe` 37/37, datafeed 50/50, journal_build 15/15.
- **Not explained from the cloud:** why the 25K #2 LIT lane's Dec 3 rows are missing from that day's pack. The bots' export has them, and the pack has the fill.
