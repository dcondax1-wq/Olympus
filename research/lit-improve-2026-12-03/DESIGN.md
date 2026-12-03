# LIT (Zlarior) improvement candidates, 2026-12-03 - PRE-REGISTERED before any number

Owner ask (2026-12-03): "Really focusing on our strategies too ... see what we can do to keep improving, learning the market,
how it moves, draws on liquidity." PAPER RESEARCH ONLY. Nothing in live_model.json / live_model_lit.json changes.

## Base
Live LIT replay of `research/dol-targets-2026-12-01/lit_run.py` (identity-checked vs the stored live exits, 0 mismatches
expected), costs in (engine/costs overlay: +1 tick entry, +1 tick on market exits, $0.50/micro), LIT size, live 50K eval path
(two_week room_f 0.4 to session 80). Spans: pick = 2026 Jan-Jun (H1), check = 2026 Jul-Nov (H2), sanity = 2021-25.
Each candidate only changes the SIZE of an existing live trade (x0 = skip). Size multipliers are applied in the LIT-size
money AND in the eval path (the eval path's `run_eval` is patched to multiply the live qty by m, floor, min 1 when m > 0;
earlier tilt studies left the eval path at x1).

## Prior-test check (docs/TESTED_AND_REJECTED.md + research/writeups)
Already rejected and NOT repeated: round numbers, level type / age / touches, displacement speed / volume, rel. volume at the
sweep, outside / inside days, premium-discount vs the 18:00 open / prior day / prior week, VIX / VXN / VVIX / SKEW / VIX1D
regime, news days, weekday / calendar, streak sizing, 2 a day, BE / partials / locks / afternoon target cap, DOL as TARGETS or
EXITS (dol-targets, dol-engine), stop floors / caps, NQ/ES strength + SMT, logistic P(win) context model, room < target.
New here: (1) the learned DOL draw probability used as ENTRY size (never used for entries), (2) ATLAS's own signal as a
second opinion on LIT (only the reverse, ATLAS sized by LIT, was tested), (3) session VWAP side (VWAP never tested on LIT),
(4) share of the VIX-implied daily move already spent at entry (nearest: L-R1 ATR room, batch3b 4R bank on low range use).

## The 5 variants (counted; Holm over 5)
- **V1 DRAW+**: x1.25 when, at the fill, a CLEAR (no obstacle) unswept target-side pool sits between 1.5R and the trade's
  target with learned hit probability >= 0.35 (engine/dol_map.py walk-forward monthly model, research/dol-engine-2026-12-01/
  models.json; map from closed 5m bars only). Else x1. No model for the month -> x1.
- **V2 DRAW0**: skip (x0) when NO unswept target-side pool between 1.0R and the target has learned probability >= 0.15
  ("nothing pulling price our way"). No model -> x1.
- **V3 ATLAS-AGREE**: ATLAS live members (EMA / MD / S-R, identity-checked replays of research/dol-targets-2026-12-01/
  atlas_run.py) that ENTERED in the 120 minutes before LIT's fill, same session: only same-direction -> x1.25; only
  opposite -> x0.75; none / mixed -> x1.
- **V4 VWAP-SIDE**: session VWAP from 18:00 ET over 5m bars closed before the fill (typical price x volume). Long below VWAP
  or short above (buying cheap / selling rich vs the day's average) -> x1.25; the other side -> x0.75.
- **V5 SPENT**: session range (18:00 ET to the last closed 5m bar) >= 1.0 x the VIX-implied daily move (prior VIX close /
  100 / sqrt(252) x prior NQ daily close) -> x0.5; else x1.

## Pass rule (all must hold)
$/month at LIT size better than live in H1 AND H2; 50K eval 2-week pass (p10) not lower in either half and 2-week fail
(f10) not higher; 2021-25 $/month not worse by more than $100; trades/week 2-4 in both 2026 halves; stress costs (+1 tick
each side) still better in both halves. Permutation p (sign flips of daily $ diffs over H2 + 2021-25, 10,000) reported with
Holm over the 5. Any PASS = a yes/no card for the owner, never a live change by a helper.
