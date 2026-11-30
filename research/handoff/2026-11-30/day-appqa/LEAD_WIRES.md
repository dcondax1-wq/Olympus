# day-appqa (2026-11-30 phone QA of the live NQ app): lead wires

Web fixes are on branch day-appqa (see the commit list). For you:

1. `python tools/bump_versions.py --apply` at landing (changed: nq.js, nqdesk.js, live.js, livecore.js, acctcore.js, accounts.js, braincore.js,
   brainviewcore.js, lcmodel.js, nqbars.js, strat.js, roi.js, share.js, sharecard.js, weekcore.js, week.js, weekahead.js, biascard.js,
   payfan.js/css, pnlcal.css, nqhero.css; warroom/warcore.js, brain/braincore.js, cities/mind/mindcore.js, pillars/datacore.js,
   trading/tradingcore.js) + sw.js.
2. PC side (not web):
   - 08:30 post: pc.glance LIT pos = SHORT 3 on the 50K and at.a[mffu50k_eval].tr has a 02:10 row with dir +1, qty 3, no prices,
     after the owner closed the 50K by hand (the 09:0x post moved to SHORT 1). The site now says "no fill price: check NinjaTrader"
     for such rows instead of LONG/SHORT + OPEN, but the bot's own position state should be checked.
   - The chart post (bars topic) lists z50k (no prices) + atlas25f opens but NOT z25k2's open SHORT 1 @ 27,127; the home + accounts
     now fill it from the status post's trade rows.
   - Zlarior 25K #2 has no balance / room in the post ("no PC numbers"): only its trade rows and 7-day clock come through.
   - market_learn's regime line is as of Nov 20 (10 days old); week_review.json built Fri 11-27 (Week page "built 3 days ago");
     replay/index.json (Story + Replay day lists) has no Fri 11-27 (the half day with Rapid EOD's real +$304).
3. tests/test_bias_card.py launches Playwright's default Chromium (not installed in cloud sessions): pass executable_path like the other
   suites, or skip.
