# Flow base: the biggest order flow study we have done (brief, Fri 2026-12-25)

Owner, Fri 12-25 ~14:15 ET: "can you do a huge research base for order flow. Learn data, learn more how to trade as a AI? I want our
biggest research yet. Also I have a few ideas we can add. Visual things like a giant brain for example that looks like a person. Give me
data ideas."

You are one lane. Read CLAUDE.md first (its hard rules win), then this file, then your line in the table. Make the calls yourself, list
them in the report. Never message the owner; report to the captain.

## What this is for
Money: the first prop payout. A finding counts when it (a) gives an edge that survives costs on NQ, (b) saves money on fills, stops or size,
(c) stops us from testing or trading something that cannot work, or (d) makes Claude a better reader of the market. A clear, proven "no"
is a full result. Never oversell: past order flow filters failed here, and the owner wants the truth.

## Start where we left off (never repeat a test)
- `python tools/mnemosyne.py search <words>`; `docs/TESTED_AND_REJECTED.md` (grep your topic).
- `research/orderflow/LITERATURE.md`, `research/day-1215-flow/PLAYBOOK.md` (23 taught setups) + `RESULT.md`,
  `research/foundry/orderflow/PREREG.md` (S01-S11), `research/discretion/d-flow/SOURCES.md` + `PREREG.md` (D01-D12),
  `research/wave1211/of-edge/`, `research/quant/x-blind/` if present (Claude read 240 blind charts: no edge).
- Known: 5-minute delta explains the bar it happens in (r +0.47), not the next one (r -0.02). LIT wins when flow is AGAINST it. Order flow
  filters on LIT / ATLAS cost money (40+ versions). 23 frozen rules (S01-S11, D01-D12) wait for the PC's tick year (EXPORT_ALL, needs the
  owner at the PC): do NOT change them, do NOT run them on NQ days again.

## Data
| what | where | use |
|---|---|---|
| NQ order book, every order, one real day (Mon 2026-08-24, 387 MB parquet) | huggingface.co/datasets/ticksstart/cme-nq-futures-order-book-mbo-1-day | mechanics of NQ. ONE day: describes how the book works, never proves an edge |
| MNQ and ES order books, every order, the SAME day (Mon 2026-11-09, 1.2 GB / 300 MB) | huggingface.co/datasets/ticksstart/cme-mnq-futures-order-book-mbo-tick-data-1-day, cme-es-futures-order-book-mbo-tick-data-1-day | mechanics, ES vs MNQ timing |
| Nasdaq's own free full days, every order of every stock, incl. QQQ, Apple, Nvidia, and the auction imbalance messages | emi.nasdaq.com/ITCH/Nasdaq%20ITCH/ : S112825, S120825, S120925, S121025, S121125, S121225, S121625, S121725, S121825 (-v50.txt.gz), itch50_05_15.gz, itch50_05_18.gz, S061226-v50.txt.gz (5-18 GB each, about 7 MB/s) | the stocks inside NQ. Context and mechanics |
| our real NQ flow sessions (91: 2026-07-23..11-26) | `research/athena/of_bars5m.parquet`, branch `of-days` | already heavily used: IN-SAMPLE forever |
| NQ / ES bars 2021-10..2026-12 (5m, 15m, 1h, 1d), NQ 1m from 2025-12-28, VIX, VXN, dealer gamma (GEX_1d) | `data/` | the only source that may PROVE an NQ rule |
| BTC / ETH perpetual futures, every trade with its aggressor side, 2020-2026 | data.binance.vision (futures/um) | METHOD LAB: does a flow idea have a real mechanism over years? Never proof for NQ |
| China futures ticks with book, 2018-2026 | huggingface.co/datasets/dwjoeikr/cn-futures-ticks (license "other": read it first, skip if research use is not allowed) | METHOD LAB, same rule |

Rules for data
- Raw records and anything they could be rebuilt from (tick, order, per-second or per-minute tables of these samples) are NEVER committed: this
  repo is public and the licenses forbid it. Commit code, statistics and small charts only. Work in your machine's temp folder and stream:
  never keep more than you need on disk (about 30 GB free). Parse big files with a small C / C++ or Rust program, not Python loops.
- CLAUDE.md "futures data only" stands: stocks and crypto teach method; no strategy number from them is ever shown as an NQ result.
- A site that answers 403 is off limits (cftc.gov, ssrn, finra, sec.gov, cmegroup): use another source, never a workaround. No sign-ups, no
  payments, no keys. Never put anything about the owner in a request.

## How we decide what is true
1. **Write the test down first.** `PREREG.md` in your folder, committed before the first run: question, exact rule, data, costs, number of tests.
2. Costs in every money number: $1.90 a micro round trip + 1 tick slippage each fill, unless you measured better (then show both).
3. Count every test you ran. The captain corrects the whole wave together (Benjamini-Hochberg), so report the raw p and the count.
4. For a rule on NQ: the CG-1 bar in `research/foundry/WAVE2_BRIEF.md` ("Gate update 2026-12-23"). Passing it = paper and red team. Never live.
5. Look-ahead is the usual killer: a feature at time t uses only records with an exchange time <= t; order entry at the next price you could get.
6. Grade each claim: **A** proven on NQ out of sample; **B** strong public evidence or years of real data elsewhere, not yet proven on NQ;
   **C** plausible or expert opinion; **D** tested and false.

## What every lane delivers (folder `research/flowbase/<lane>/`)
- `RESULT.md`: first paragraph in plain words a non-coder understands: what we now know and what it means in $. Then numbers, then method.
- `findings.jsonl`: one line per claim, 8 to 60 lines, exactly these keys:
  `{"id":"<lane>-01","region":"<region>","claim":"<plain words, under 180 characters>","grade":"A|B|C|D","status":"kept|rejected|waiting|known",
  "market":"NQ|ES|stocks|crypto|china|general","n":<number or null>,"effect":"<number with unit>","so_what":"<what we do because of it>",
  "money":"<$ effect or null>","source":"<url or repo path>","asof":"YYYY-MM-DD"}`
- regions (the parts of the brain): `tape` (trades, delta), `book` (resting orders), `levels` (stops, sweeps, volume at price), `options`
  (dealers, gamma), `clock` (time of day, auctions), `cross` (ES, stocks, lead and lag), `fills` (cost, queue), `risk` (size, prop rules),
  `mind` (how an AI should decide), `news`, `data` (sources), `memory` (tested before).
- code that reruns with one command, under a minute on a small slice (`--smoke`).
Never invent a number or a source. A paper you could not open is marked "abstract only". Quote no more than a short phrase from any source.

## Lanes (branch `night-1225-of-<lane>`; edit only your own folder unless the table says so)
| lane | question |
|---|---|
| k-papers | What does science say? 60+ papers on order flow: order flow imbalance, impact, VPIN, queue imbalance, long memory, metaorders, spoofing, stop runs, intraday momentum, 2023-2026 deep learning on order books. Per paper: claim, market, horizon, size after costs, does it fade, can we test it, link. Then the 10 strongest effects ranked by what is left for someone trading at 1-5 second speed |
| k-pros | How do people who make a living from tape, footprint and DOM really trade? Axia, Jigsaw, FT71, Bookmap, prop-desk interviews, 2024-2026 material; what they look at, when they do NOT trade, how they manage. Extend PLAYBOOK.md (new setups and rules only), mark who shows audited proof. End with one page: the reader's routine, minute by minute, for a US morning in NQ |
| k-options | Dealers and forced flow: gamma, 0DTE, charm, vanna, leveraged ETF rebalancing, buybacks, month-end, index rebalances, CTA triggers. What is proven, when in the day it hits NQ, what we can see for free. Test at most 6 pre-registered questions on NQ 5m 2021-26 with data/GEX_1d, VIX |
| k-data | Every order flow data source there is, free and paid: what it holds, years, price today, license, what it unlocks, whose hands it needs. Verify each free one by opening it. Rank 25 by $ value for us. Include the sellers of NQ order book history (price, who the seller is, whether it is a licensed CME distributor) with a plain "worth it / not worth it", never a purchase |
| k-ai | How do AI traders win and lose? Published results of language models, reinforcement learning and machine learning in live or paper trading (contests, funds, papers, 2023-2026), why most fail, what the few good ones do. Our own record too (x-blind, x-team, ML lanes). Then write `HOW_CLAUDE_TRADES.md`: the decision routine Claude follows: what to read, in what order, how to state odds, when to pass, how to score itself |
| d-nqbook | Rebuild the NQ book order by order (2026-08-24). Depth, spread, order size, life of an order, cancel rates by minute; icebergs, large orders, what happens just before and after a 20+ point move, how far flow moves price, what absorption really looks like, how long any signal lasts (1 s to 15 min) |
| d-fills | What do our orders really cost? On the NQ and MNQ days: market, stop and limit orders of 1, 2, 5, 10, 40 micros at every minute: slippage in ticks and $, fill odds and waiting time of a limit order, what the price does right after our fill, stop slippage in fast minutes. Then: $ a month our bots would save by entry type (LIT, ATLAS trade counts in STATE.md / live_model files, read only) |
| d-leadlag | ES and MNQ on the same day (2026-11-09), to the microsecond: who moves first, by how much, how long the lag lasts, how much is left at 100 ms, 1 s, 5 s, 60 s |
| d-itch | The stocks inside NQ: from the free Nasdaq days, build per-second flow and book imbalance for QQQ and the 15 biggest names, then ask what NQ (our 5m / 1m bars of the same days) did next. Commit statistics only |
| d-close | The auctions: imbalance messages of the opening and closing auctions on the same free days (message types I, Q, plus trades). What do they say about 9:28-9:45 and 15:50-16:00 in QQQ and in NQ? How early is it knowable? |
| d-nqflow | Base rates on our 91 real NQ flow sessions: no new strategies. For every hour, regime and distance to a level: how often does heavy buying at a high continue or fail, with honest error bars; what the sample can and cannot tell us; exactly how many sessions we need for a verdict on each of the 23 waiting rules (power study) |
| m-crypto | The long lab: run the 23 frozen rules (S01-S11, D01-D12), scaled to volatility, unchanged otherwise, on 2020-2026 BTC and ETH futures trades. Which families have a real mechanism over six years, which are noise? Rank the 23 for the PC's NQ year before it arrives |
| m-futures | The same on 2018-2026 China futures ticks (index and the most liquid commodities) if the license allows; otherwise on another free multi-year futures or stock tick source you verify |
| m-learn | Machine learning on flow: train on years of crypto / China flow with purged walk-forward, simple models first (logistic, trees), one small neural model; how much is left after costs at each horizon; does anything carry over to our 91 NQ sessions (one look, pre-registered)? |
| b-stops | Where the stops are: NQ and ES 5m 2021-26, NQ 1m 2026: every sweep of a prior day / overnight / session / equal high or low and round numbers: how far beyond, how long, come back or go, by hour, regime, first or second touch. LIT lives on this: what do the best and the worst sweeps have in common (describe; LIT changes need CLAUDE.md's proof) |
| a-reader | The exam: can Claude read flow? Build 300 anonymous flow pictures and tables (no dates, no prices) from the 91 sessions, plus 300 from the crypto lab; answer them blind with odds; score against base rates and against a simple formula (Brier, calibration, $ after costs). Show where Claude is better, worse, overconfident |
| z-skeptic | Try to break every claim graded A or B and every $ number: rerun, look for look-ahead, wrong costs, too few days, wrong sign, duplicates of old tests. Writes `research/flowbase/SKEPTIC.md` and corrects grades |
| z-library | Captain. See below |
| v-brain-a, v-brain-b | The giant brain that looks like a person. See below |

**z-library (captain).** In the first 20 minutes push `research/flowbase/tools/build.py` (validates every findings.jsonl, merges them to
`research/flowbase/KNOWLEDGE.json`, writes `docs/ORDER_FLOW_BASE.md`, the readable book: one chapter per region, best claims first) and a small
`brain.json` (per region: counts by grade and status, the three most useful claims) for the brain lanes, filled first with what the repo already knows
(TESTED_AND_REJECTED, PLAYBOOK, LITERATURE: 100+ claims with sources). As lanes finish, merge them into `night-1225-of-all`, send each finished
branch to z-skeptic, apply its corrections. Write `research/flowbase/TOP.md`: the 15 things that matter most, each with $ meaning and the next step,
and `research/flowbase/DATA_IDEAS.md` from k-data. Add an MNEMOSYNE entry per new rejected idea in the format of docs/TESTED_AND_REJECTED.md. Report to the
lead session_0157vZy9yroQd2RyVxNCbDwo: once when all lanes are in (or at 20:30 ET with what is there), once when final.

**v-brain-a / v-brain-b.** One full-screen page each, `research/flowbase/<lane>/index.html` (preview only, one folder that works by itself, no CDN,
under 6 MB, no network calls; data in a local `brain.json` you replace with the captain's when it exists). Load the `designfit-craft:designfit-craft` skill.
- a: a huge human head and shoulders made of tens of thousands of points of light on black, slowly breathing and turning to follow the finger, the
  skin half see-through, a real folded brain inside. The brain's 12 regions are the 12 regions above; each glows by how much we know there; every
  finding is a neuron (kept = bright, waiting = pulsing softly, rejected = dim); signals run along fibers from one region to the next when it thinks.
- b: a whole standing person seen from below, giant: the brain in the head, and the nervous system running down through the body as the flow of the
  market (data comes in at the hands and eyes, decisions leave through the heart line); the same regions and neurons.
- Both: tap a region: the camera flies in, the region opens, the name and its three best claims appear in plain words (grade in words: proven,
  likely, idea, false); one tap back out. A "think" button: it walks one question from data to decision through the regions. Text 13 px or larger, contrast 4.5:1.
- iPhone 16 Pro first (402 x 874 at 3x): 60 frames a second, WebGL points / lines with real depth, light and glow, no banding, no hard edge of the
  picture, no white bars. Smooth only: no shake, no beat. Black background, neon purple light with ice blue signals and white; no gold, no purple page
  background, no serif. Reduced motion = a still, finished picture that still opens regions. It must be beautiful in a still screenshot; compare
  yours with film-quality work and redo it until it holds up. Never show account money, live prices or the owner's name.
- Send the captain and the lead three screenshots' paths and the branch when the first version stands (aim: 2 hours), then polish.

## Working rules
- No bot code: never touch `engine/`, `server.py`, `live_model*.json`, `data/`. No PC command, no order, no sizing or strategy change. Trading is off.
- Push only to your own branch (commit as "Claude" <noreply@anthropic.com>, trailers as in CLAUDE.md / the last commits). Never push to pc, never publish.
- Never name the hidden paper bot. No personal data, account ids or account money anywhere.
- Usage is there today: go deep, use up to 3 helpers of your own, but do not repeat a finished run. Scripts that check something finish in about a minute.
- Time: first result pushed within 90 minutes, final by **19:30 ET** (00:30 UTC). Partial and honest beats late.
- Report to the captain with `send_message` (claude-code-remote): branch, last commit, number of tests, the 5 strongest claims with grade and $
  meaning, what failed, what needs the owner's hands. Ten lines, plain words.
