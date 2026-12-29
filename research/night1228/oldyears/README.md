# Two exams, ready to run (lane `oldyears`)

| | Exam B: LIT, 1-minute entry, Oct 2021 - Dec 2025 | Exam A: 15 simple rules, 2010 - Oct 2021 |
|---|---|---|
| Plan, sealed | `PREREG_B.md` | `PREREG.md` |
| Missing | only the owner's PC: one click on EXPORT ALL, NinjaTrader open | old minutes. NinjaTrader first (needs `nt_old_years.patch` landed), Databento as backup |
| Known to be available? | not yet: NinjaTrader has not been asked | **unknown** whether NinjaTrader's server has anything before Oct 2021 |

Nothing here places orders or touches anything live. Results go to `~/oldyears_data/private`, never into git.
Once per container: `pip install numba scipy zstandard`. All commands from `research/night1228/oldyears`.

## Exam B first
1. The owner clicks EXPORT ALL on his PC in the evening (menu M, 55), NinjaTrader open. The minutes land in the private repo `olympus-data` (about 1-2 hours).
2. In a cloud session: attach `olympus-data`, then
```
python -X utf8 ../../../tools/data_pull_private.py      # files into data/nt_hist
python -X utf8 exam_b.py                                # checks the minutes, then the one reading (about half a minute)
```

## Exam A with NinjaTrader
1. Land `nt_old_years.patch` (`git apply research/night1228/oldyears/nt_old_years.patch`; it was made against pc d47f084e; the lead decides). It asks for NQ 12-21 back to NQ 06-10 after the present list, newest first, and stops after three contracts in a row without a bar. Without it the PC's add-on refuses every date before 2019.
2. EXPORT ALL again, then `tools/data_pull_private.py`, then
```
python -X utf8 nt.py                                    # our bar format + the Oct-Dec 2021 check; says how far back the files reach
python -X utf8 exam.py ~/oldyears_data/root             # the one reading
```

## Exam A with Databento (backup, costs money)
Only after the owner's own yes to the printed price. The owner opens the account and enters the key himself in the secure form: host `hist.databento.com`, type **basic**, user name = the key, password empty. Nobody pastes it in a chat, no file here reads it.
```
python -X utf8 fetch.py cost        # free: prints the price, buys nothing
python -X utf8 fetch.py buy         # stops above $60 in all; buys each contract once; downloads
python -X utf8 clean.py
python -X utf8 exam.py ~/oldyears_data/root
```
- **Their agreement (1.5e) allows internal use only, "other information derived from the same" included.** So bars, trades, tables and verdict stay in `~/oldyears_data`. Never in a commit, STATE.md or a page. Closing the account may end the right to use the data.
- **Stopped halfway?** Run the same command again. It asks Databento which orders exist before it orders anything. New container, files gone: same command, free again for 30 days.
- It buys June 2010 to Dec 2021 only. Oct 2021 on comes from NinjaTrader for free.

## Proof on made-up bars
`python -X utf8 prove.py` (about four minutes on 4 CPUs) runs all of the above on made-up files: a stand-in Databento, NinjaTrader files in both layouts, two made-up markets. In the one without an edge nothing may pass, in the one with an edge all three deciders must. Reports: `proof/`. **Made-up numbers: they say nothing about NQ.**

| File | Does |
|---|---|
| `exam_b.py`, `own_b.json`, `seal_b.json` | exam B; LIT on our own 2026 minutes (the yardstick); fingerprints |
| `rules.py`, `frozen/`, `frozen.json` | the 15 rules, exact copies of the lanes' code, on any bars |
| `nt.py` or `fetch.py`, then `clean.py`, `exam.py` | NinjaTrader files or Databento's, clean and check, read once |
| `nt_old_years.patch` | the longer export list for the PC, with tests. **Not landed** |
| `seal.json` | fingerprints of the plan and the code; one changed byte = no reading |
| `own_years.json`, `own_trades.json` | the same rules on our own years: the yardstick, and the check that the copies are exact |
| `events_2010_2021.csv` | Fed, CPI and jobs days |
| `fake.py`, `prove.py`, `proof/` | made-up bars, stand-in server, the proof |

## Not checked
- NinjaTrader: whether its server has minutes before Oct 2021 at all, or for expired contracts. The patch ran against the tests' fake history server only, never on the PC.
- NinjaTrader's own data licence. Until someone reads it, bars and trade lists stay private.
- The real price. Databento does not publish it per GB; NQ is about 0.23 GB as they count it, ES the same. $60 is enough for NQ alone up to about $265 a GB.
- Whether the secure form takes an empty password, and how Databento answers a real order. The calls follow Databento's own Python client 0.94; without a key the real server answered 401, as expected.
- How their bars match ours: that is what the overlap check is for.
