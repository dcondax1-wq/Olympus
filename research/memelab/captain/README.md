# The captain's own checks (separate from the lanes' data)

Written 2026-12-26 17:10 New York, before any outcome of the pool sample was looked at.
1. **Listed coins** (`listed_hold.py`): buy $100 of every meme coin on Coinbase at the open of its second day there, hold to the last closed day, costs from `memelab/costs.py`,
   against bitcoin over the same days. The list is 18 coins still trading today, picked by the captain from memory: a SURVIVOR list, so the real result is worse than shown.
2. **New pools** (`collect.py`, run from its own folder): pools on GeckoTerminal's newest-pools page (Solana, Base, BSC), looked at again through DexScreener about every 15 minutes.
   Main number: of all pools with a first look, the share where $100 put in at the first look comes back as more than $100 about one hour later, costs in. Missing = shown twice: left out,
   and counted as dead. A lane's pool result that disagrees with this by more than the sampling error gets taken apart.
