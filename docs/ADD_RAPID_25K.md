# Add a new Rapid EOD 25K: 5 steps (about 2 minutes)

The bot trades it with Zlarior + ATLAS (ATLAS at most $250 a trade), on the Rapid EOD 25K's own rules, from its first trade.
It becomes **Rapid #2** by itself. Your Rapid from Nov 20 stays Rapid #1, and nothing about it changes.

**Up to 3 Rapids** (find-money-rapid3, 2026-12-02): your Rapid from Nov 20 = #1, new ones become **#2** and **#3** by
themselves; a 4th is refused in plain words. MFFU allows 5 funded accounts in all: 3 Builders (50K, 25K #2, ATLAS 25K) + 3 Rapids
= 6 if every eval passes, so one pass would wait for a free slot (the add screen says so). Tonight's 2-account steps:
`docs/TONIGHT_2026-12-03.md`.

1. **Buy it.** MFFU, Rapid EOD 25K, code **CLUB**: **$97.20**. Pick the same version as your first one (the DLL version:
   a $500 day loss = a pause for the day, not a fail).
2. **Find it in NinjaTrader.** Once MFFU's email arrives, open NinjaTrader on the PC: the new account shows in the
   **Accounts** tab with **$25,000**. Nothing to copy if you use step 3 on the phone: the page lists it for you.
3. **Add it.** On your phone (Tailscale on) or the PC, open your PC link + **/add-account/**. Plan = **Rapid EOD 25K**.
   Tap the new Name under "NinjaTrader shows, not added yet" (or paste it). Press **Add**.
   You should see: `[OK] Rapid EOD 25K (Rapid #2) = ..., NOT armed` and the 25K's numbers (+$1,500 target, $1,000 floor,
   20 micros, a day kept under $427).
4. **Start it.** In the same box type **I ACCEPT LIVE RISK** and press **Start trading (already added)**. It waits by itself
   until the bot is flat, then restarts with the new account armed. (At the PC instead: STOP BOT, START_BOT.bat, type the phrase.)
5. **Check it.** Phone: NQ > Accounts and the Board show a **Rapid EOD 25K #2** card next to your first Rapid. The START BOT
   checklist has a line "Rapid EOD 25K (#2): LIT + ATLAS armed". Its trade alerts say **Rapid EOD 25K #2** (ATLAS ones end in
   "(ATLAS)"), never the first Rapid's name.

## What the bot keeps on it (MFFU's rules + our stricter ones)

| Rule | MFFU | The bot |
|---|---|---|
| Pass | +$1,500, at least 4 trading days | same |
| Floor | $1,000 below the best close (EOD), stops at +$100 | same |
| Best day | no day over 30% of the profit ($450 of $1,500) | keeps a winning day under $427 |
| Day loss | none / $500 on the DLL version | soft stop at $500, back next session |
| Size | 2 minis / 20 micros | at most 20 micros, ATLAS at most $250 a trade |
| News | allowed in the eval | (funded: flat 3 min before to 2.5 min after big news) |

Full rules: `docs/ACCOUNT_RULES.md` section 5. Something says NOT ADDED: read the reason on the page (wrong plan for the Name,
already added, all 3 Rapid slots taken). The 7-day keep-alive covers the new account by itself once it is ON.
Console line (same thing as step 3): `python -X utf8 -m engine.accounts add --plan rapideod25 --name "PASTE-NAME-HERE"`
