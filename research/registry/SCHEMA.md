# Experiment registry: one JSON row per experiment (ASC-032)

`research/registry/experiments.jsonl`: one line per experiment, append-only. Validate: `python research/registry/check.py`
(exit 0 = valid). Add a row from code: `check.append(row)` (validates, rejects a duplicate id). The factory appends a row per
spec with `python tools/factory/run.py <spec> --registry research/registry/experiments.jsonl`. A manual study adds its row
when it lands (land-helper). Paper research only; a row never changes anything live.

Why: hundreds of experiments live as prose (docs/TESTED_AND_REJECTED.md, handoff reports). Rows make dedupe, ranking and a
global multiple-testing count possible (sum of `n_variants` per family).

## Fields
| field | type | required | meaning |
|---|---|---|---|
| `id` | str | yes | unique, `YYYY-MM-DD-<area>-<slug>` (lowercase, digits, `-_.`) |
| `date` | str | yes | YYYY-MM-DD the result was produced |
| `title` | str | yes | one line, plain words |
| `family` | str | yes | idea family (trend, meanrev, orb, orderflow, atlas-member, eval-mc, ...) |
| `level` | str | yes | `variant` (one rule) or `family` (a pre-registered grid reported as one row) |
| `parent` | str | no | id of the family row this variant belongs to |
| `hypothesis` | str | yes | what was expected and why |
| `target` | str | yes | `new` (stand-alone strategy), `filter:LIT`, `filter:ATLAS`, `filter:LIT+ATLAS`, `portfolio`, `sizing`, `account` |
| `prereg` | obj/null | yes | `{"commit": sha or null, "path": file}` written BEFORE results; null = not pre-registered (say so) |
| `data` | obj | yes | `{"source": ..., "start": date, "end": date}`; futures only (TradingView NQ1!/ES1! exports, NinjaTrader bars/ticks) |
| `splits` | list | yes | `[{"name", "start", "end", "role": pick / check / report / forward / in-sample}]` |
| `costs` | obj | yes | `{"comm_rt_usd": >0, "slip_ticks_per_side": >=0, "unit": "1 MNQ" or "$<risk> risk"}`; costs are always in |
| `n_variants` | int | yes | every variant run in this family (the honest count for DSR / Holm) |
| `metrics` | obj | no | per split name: `{"trades", "tr_wk", "PF", "net_usd", "usd_mo", "max_dd_usd"}` (numbers exactly as published) |
| `tests` | obj | no | `{"placebo_dir_p", "placebo_time_p", "dsr", "holm_p", ...}` |
| `verdict` | str | yes | PASS, REJECTED, LEAD, NOT-YET, PRE-REGISTERED, KEEP, OWNER-DECISION, PAPER-SHADOW, INFO |
| `why` | str | yes | the one reason in plain words |
| `report` | str | yes | repo path of the write-up (must exist in the repo or its git index) |
| `files` | list | no | scripts / result files (repo paths or "scratch:" for session-only files) |
| `touches_live` | bool | yes | always false for research rows |
| `source_row` | str | no | where the numbers were copied from (file + key), for audit |

Rules: no account ids, no owner name, no secrets. Never edit a published row's numbers; a re-run is a new row (new id) that
names the old one in `parent` or `why`.
