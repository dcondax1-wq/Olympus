# Old-years exam: how to run it (lane `oldyears`)

**Ready. The only thing missing is the Databento key.** What is tested and what counts as a pass: `PREREG.md` (sealed). Nothing here places orders or touches anything live.

## When the owner has an account
1. In a cloud session on this environment, ask for the key with the secure form: host `hist.databento.com`, type **basic**, user name = the key (`db-...`), password empty. Nobody pastes it in a chat, no file here ever reads it.
2. `pip install numba scipy zstandard` (once per container)
3. Then, from `research/night1228/oldyears`:
```
python -X utf8 fetch.py cost        # free: prints the price, buys nothing
python -X utf8 fetch.py buy         # stops above $60 in all; buys each contract once; downloads
python -X utf8 clean.py             # our bar format + the Oct-Dec 2021 check
python -X utf8 exam.py ~/oldyears_data/root      # the one reading -> RESULT.md, RESULT.json: commit both
```
`buy` spends the owner's credit: only after his own yes to the printed price.

- **Stopped halfway?** Run the same command again. It asks Databento which orders exist before it orders anything. New container, files gone: same command, free again for 30 days.
- The bars stay in `~/oldyears_data`, outside git: the licence does not allow publishing them. RESULT.md holds only our own numbers.
- If the form refuses an empty password, see "Not checked".

## Proof on made-up bars
`python -X utf8 prove.py` (about two minutes on 4 CPUs) runs all of the above against a stand-in Databento on two made-up markets. In the one without an edge nothing may pass, in the one with an edge both primaries must. Reports: `proof/`. **Made-up numbers: they say nothing about NQ.**

| File | Does |
|---|---|
| `rules.py`, `frozen/`, `frozen.json` | the 12 rules, exact copies of the lanes' code, on any bars |
| `fetch.py`, `clean.py`, `exam.py` | buy, clean and check, read once |
| `seal.json` | fingerprints of the plan and the code; one changed byte = no reading |
| `own_years.json`, `own_trades.json` | the same rules on our own years: the yardstick, and the check that the copies are exact |
| `events_2010_2021.csv` | Fed, CPI and jobs days |
| `fake.py`, `prove.py`, `proof/` | made-up bars, stand-in server, the proof |

## Not checked
- The real price. Databento does not publish it per GB; NQ is about 0.23 GB as they count it, ES the same. $60 is enough for NQ alone up to about $265 a GB.
- Whether the secure form takes an empty password, and how Databento answers a real order. The calls follow Databento's own Python client 0.94; without a key the real server answered 401, as expected.
- How their bars match ours: that is what the overlap check is for.
