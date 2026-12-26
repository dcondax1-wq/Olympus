# The paper desk (SIMULATED MONEY ONLY)

Proves or kills ideas forward in time. It reads public prices and writes a text file. No wallet, no key, no order, no code that could send one.

`python -X utf8 -m memelab.paper nightly` : one run, under 5 minutes, safe to run twice. Settles what is due, decides, waits a minute, looks, books, writes `research/memelab/paper_state.json`.
One run reads about 8 to 12 hours of new coins from the chain; `hours_behind` in the state says what is left. The chain does not forget, so nothing is lost: run it two or three times a day to keep up.
`python -m memelab.paper check` : is the ledger unbroken? `python -m memelab.paper.proof <cohort files>` : makes `proof.json` again.

## The rules (settings.json, copied into line 1 of each ledger before the first trade)
- Each desk has its own simulated $1,000: at most $25 a coin, 10 open, 30% of the money in at once. Down 30% = it never buys again.
- Decide, write it down, THEN look. The price comes from a look at least 60 seconds after the decision; the delay is on every line.
- Costs from `memelab/costs.py` on the pool's real size: on Ethereum about $6.67 of every $25 goes to the network fee alone, there and back.
- Cannot be bought = a logged miss. Gone, or under $100 in the pool at the exit = $0. A look that could not be made = "unknown": it stays open for 72 hours, then it is booked at $0 with that reason.
- Sell taxes are not known, so each result is there twice: as it is, and with a 10% tax each way (`net_tax10`).
- `settings.json` says "about 18:08"; the ledger's own clock says 18:04:58 New York for line 1. The ledger is right: the settings came first.
- `settings.json` changed after the start = nothing is bought any more. A new idea needs a new ledger, not an edit.

## Two ledgers, never mixed
- `ledger/live.jsonl`: every buy is a look made at that moment. The sale after one hour may be read later from the chain's record, but its moment was fixed when the coin was bought.
- `ledger/chain.jsonl`: the desk "read from the chain". The rule was written first; coins born AFTER that line are read back from the chain's own record. The trades were not made at the moment, so they
  have their own file and their own desk. The choices are fixed by the rule, and anybody can read the same blocks and check them.
Each line holds the hash of the line before it. A changed, lost or swapped line is found, and then nothing more is written. The state file keeps the last hash, so lines cut off the end are found too.
Whoever can rewrite the whole folder can also make a new chain: the git history is the proof of when.

## When may anybody say "it works"?
The numbers are in `proof.json` (from the spread of the past results at $25 a coin, not a round number):
<!-- RULE -->
- **At least 670 closed trades on one desk, over at least 30 days.** The count alone could be there after 12 days (about 59 coins a day can be bought), but the past result was drawn from 30 days, and a shorter test would be thinner than the one we already have. The live desk, one look a night, would need about 1,630 nights: alone it can never settle this.
- If a 10% tax each way is the truth, there is no plus left to prove.
- About 14% of the accounts drawn from the past at that length were stopped at -30% first, even with the plus in them. The chain desk goes on counting after a stop, as evidence only.
- All of this believes the past average. A plus that was picked because it looked good is usually smaller in truth, and then it takes longer.
<!-- /RULE -->
- And even then only if the low end of the 95% range (redrawn by day) is above $0, the result without the best 5% is above $0, and the random-coin desk did worse.
- Fewer trades than that = "not proven", whatever the total says. A desk that is stopped at -30% has failed as an account; the chain desk goes on counting coins after that, as evidence, never as money.

## Operator-run coins
Most of the past plus is one operator's script buying its own coins and then emptying the pool (m-odds, `memelab/odds/crowd.py`). A paper trade cannot show what that script does with a stranger's money, so **even enough good trades would not prove it can be earned**.
The line `rule` in each ledger, written before the first coin trade was closed, says how a coin is labelled; the lines `crowd` hold the first 8 signs of its first-hour buyers. `groups` in the state counts operator-run, others and not read yet apart. An early coin can get its label later, when more coins are known.
`why` in the state starts with that warning. `settings.json` was not touched, because the ledger started with it.

## Needs
`memelab/odds` (reads births and pools from public nodes). Not there = "not available" in `problems`, the other desks go on. `MEMELAB_EXTRA=<another memelab folder>` lends it before the branches are merged.
