# Rapid EOD 50K: 5 steps from the phone (only if you decide to buy it)

Price $165 (your CLUB price). Buy ONLY while LIT trades like 2026. Right now LIT is in a dry spell (Zlarior 50K room about $1,300), so the Decide card says LATER.
Claude never buys and never arms. You type the phrase yourself.

1. **Buy it on MFFU:** Rapid EOD 50K, code CLUB, $165. Wait for the NinjaTrader login. Your 25K Rapid and the other accounts stay as they are.
2. **Copy the new account Name** from NinjaTrader (Accounts tab). On the PC (or your Tailscale link) open `http://localhost:8766/add-account/`, pick **Rapid EOD 50K**, paste the Name, press **Add + start trading**. (Or double-click ADD_ACCOUNT.bat, type 3, paste.)
3. **Check the green line:** `[OK] Rapid EOD 50K (Rapid #2) = <Name> ... NOT armed` and `target +$3,000 ... a winning day <= $855 ... ATLAS <= $500`. Anything else (25K, NOT ADDED, both slots taken): stop and tell Claude.
4. **START BOT** when flat: STOP BOT, then double-click START BOT. Check the line `Zlarior + ATLAS -> Rapid EOD 50K <Name>`, then type `I ACCEPT LIVE RISK` yourself. That one phrase also turns the 7-day keep-alive ON for this account.
5. **Check it:** `python -X utf8 -m engine.rapid --status` shows `balance $50,000 (target $53,000) ... ARMED`. After that the PC alerts you on the phone if a trade is missed or the account sits too long without one.

What to expect (6 months, after fees; Eval economics page):

| Market | Pass | Net |
|---|---|---|
| Like Jul-Oct 2026 | 91% in about 23 sessions | +$13,100 (first payout about 2 months) |
| Like Jan-Jun 2026 | 94% | +$29,035 |
| 2021-25 mix | 10% | -$607 |
| 2025-like | 14% | -$303 |

Rules the bot keeps for you: no winning day over $855 (30% rule), loss floor $2,000 below the best close, flat 3:55 PM ET, 4+ trading days to pass.
Full detail: docs/RAPID_EOD_SETUP.md.
