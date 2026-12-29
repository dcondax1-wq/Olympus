# Exam B: LIT with its real 1-minute entry, Oct 2021 - Dec 2025 (written Mon 2026-12-28, 23:31 ET, before any of these minutes exist)

Separate from the old-years exam (PREREG.md). It changes nothing there and is not counted there. Paper research only.

**Why.** Live, LIT enters on a 1-minute turn. We only have real minutes from 2025-12-28 on, and LIT was tuned on 2026. On 5-minute bars it made about nothing in 2021-25 (audit lane: -$191 at 1 MNQ). Nobody knows whether the 1-minute entry worked before 2026. This is the one honest test of that.

**What is tested.** `engine/lit.py` with `live_model_lit.json` as it stands, not one number changed. 1 MNQ, a trade only where the live size rule gives at least one micro. The weekly half size cannot act at one micro and is off. The VIX target is taken from the price the contract really had, as live does (the joined file sits up to 32% too high in 2022); the result with the joined price is shown beside it.

**Bars.** The owner's own NinjaTrader minutes for the 18 contracts already on the export list (NQ 12-21 to NQ 03-26), put together and checked by `tools/nt_hist_1m.py`. Setups come from our 5-minute file as always, entry and exits from the minutes. Only sessions with their minutes count (that tool's 97% rule).
- Fewer than 80% of the sessions, or less than 90% equal to TradingView's minutes in the Dec 28 - Jan 9 overlap: no reading, nothing used up.
- If only the live 1-point tolerance reaches 80%, that version is the reading (the tool's own rule of Dec 10).

**Costs.** 4 ticks at entry, 2 at stops and every other market exit, 0 at the target limit, $1.90 a round trip.

**Pass, all three:**
1. Luck under 5% that the money is above zero (5-day blocks, 20,000 draws, seed 1228).
2. Up in at least 3 of the 4 years 2022, 2023, 2024, 2025.
3. Luck under 5% against the same trades moved 1-20 sessions later, on a random side, with LIT's own exits.

**Fail:** money lost in all, or up in fewer than 2 of the 4 years. **Anything else: NOT PROVEN.** No second look, no other settings, no "but without 2022".

**What the exam can see** (8,000 re-draws of LIT's 2026 days):

| LIT's true edge in 2021-25 | passes | fails |
|---|---|---|
| as good as 2026 (+$523 a month at 1 MNQ) | 100% | 0% |
| half of it | 80% | 1% |
| a third of it | 51% | 6% |
| none | 5% | 52% |

**Shown beside, never judged:** the same days on 5-minute bars, one minute late, worst fills, without the 10 best trades, exits by kind. EXPORT ALL also runs the older rule of `research/aegis/litbase/DATA_REQUEST.md` section 5 (1 tick of slippage, LIT's own size) on the PC. It may be seen first. It changes nothing here: this page is sealed.

**What follows.** PASS does not turn trading on: trading is off, only the owner turns it back on. FAIL means the 2026 result was fitted, and LIT should not go back on an account as it is.

**Where results go.** `<OLDYEARS_DATA>/private/RESULT_B.md`, outside git. NinjaTrader's own data licence has not been checked, so bars and trade lists stay out of the public repo.
