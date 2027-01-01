# PAPER, night of 2027-01-01

From the first email to the last payment every letter and paper stands ready; he opens his mail and presses send himself. JARVIS sends nothing.

## Say this (shops are invented)
1. "Write the first email to Pine Street Plumbing, there is no phone number on their page", then "shorter", "make it warmer".
2. "I sent it" (the follow-up gets its day: 3 and 7 days on, never a third). "They never answered".
3. "They asked how much", "too expensive", "they want to think about it until Friday".
4. "Write the proposal", "they said yes", "yes", "show the agreement", "they signed", "I sent it".
5. "Pine Street Plumbing paid the deposit", "Pine Street Plumbing is live", "they paid the rest", "thank them" (asks for one name).
6. "Show my deals", "where are we with Pine Street Plumbing", "how much money is open", "who do I follow up with today".
7. "Practice a sales call with me", "be a tough customer" (three levels, a score at "stop").

A cold email without his name, business name or postal address gets no mail button, only "Fill the blanks". Prices come from `agency/pricebook.json`.

## Wire (please do these)
- **MIND, `renaissance/os/jarvis-plus.js`, in `J.ask`, right before `if (p0 && p0.text && ...`. The most important one.** Without it the quick answers of the page sometimes take "they said yes", "they said no" and lines said to the practice customer, and "be a tough customer" stays level 2:
  `{ const X = P0 && !(op && op.exact) && !(J.refuses && J.refuses(t)) ? await ideas : null, h = X && X.first ? await X.first(t).catch(() => null) : null; if (h) { const r = await heardBy(t, h); X.note(t, r); P0.note(t, r); reader.then((S) => S && S.note(t, r)); return r; } }`
  Tested in a local copy, not committed.
- **MEMORY, `core/tools_daily.py client_add`, first lines** (his own sentence is stopped already, this stops an AI that calls the tool; tested on a copy):
  `from . import earn_stop` and `if no := earn_stop.said(name.strip(" .\"'")): raise Refused(f"No. {no} So I did not file them as a client.", "denied")`
- **LEADS, `core/tools_earn.py first_mail`**: the emails of the work block still end in "[your mailing address]" and are not on the deal board. `tools_path.who_am_i()` has the address, `tools_path.mark(name, state="ready", saw=...)` files the deal. An idea, not tested.
- **SCREEN**: on a 320 x 640 phone with a long shop name the button under the answer is below the fold; he has to scroll.
- **HOLO**: letters, papers and deals use your kinds `mail`, `paper`, `deal`. Without your branch no picture shows.
- **Lead**: rebuild the pocket (`test_pocket_private` is red until then) and raise `?v=` for `jarvis/ideas.js`, `jarvis/work-block.js`, `jarvis/extra/paper.js`.

## Changed files
New: `core/tools_path.py`, `tests/test_n0101_paper.py`, `tests/test_n0101_paper.mjs`. Changed: `core/tools_deal.py`, `core/earn_words.py`, `core/earn_play.py`, `core/tools_ideas.py`, `jarvis/extra/paper.js`, `jarvis/ideas.js`, `jarvis/work-block.js`, `tests/test_core_shops.py`, `tests/test_core_earn.py` (in the last two the wording or the tool name changed on purpose).

## Tests
New: 10 of 10 (engine), 7 of 7 (page). Core earn, shops, ideas, bills, goals, practice, never, edith: OK. `test_jarvis_ideas` 29, `test_jarvis_work` 32, `test_extra` 5, `test_few_words` 31, `test_jarvis_talk work` 53 of 53 with and without the wire line. no_gold and no_greek pass.
Catalog: four red, the same four on the base (J537_edge, J292_edge, sixty_in_a_row, weather_hard).

## Not done, or not perfect
- "Practice a discovery call" still brings Dana: the catalog asks for that buyer and her score.
- "Hi" alone to the practice customer is answered by JARVIS. "Jarvis, what time is it" ends the practice.
- "I emailed Birch Lane Cafe" without a letter of ours keeps the older rule: one follow-up, then silence.
- "How do I get paid" still answers with the trading payout.
- Only a real phone shows: his mail app opening with the words in it, sharing the PDF, and the voice.
- A lawyer has to read the agreement before its first use; the paper says so itself.
