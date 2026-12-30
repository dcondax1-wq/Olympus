"""FRIDAY: one record of what every bot did, checks on every layer, replay, incidents and experiments. It reads. It never sends, arms, sizes or pauses anything.

  venues.py      what a market is: identity, $ per point, fees, hours, settlement (futures, Kalshi, + the documented third)
  journal.py     the one event format, append only, same thing twice = once, corrections beside the original
  book.py        events -> positions, results, fees, what is pending and what is unknown (pure)
  checks.py      six layers of checks -> findings with their evidence (pure)
  sources.py     the records we already keep -> events
  strategies/    one file per strategy: its own rules stay in there
  replay.py      strategies + bars + faults -> the same events, on simulated accounts
  learn.py       incidents, similar cases, experiments (old against repaired on the same input)
Manual: docs/os/FRIDAY.md"""
import pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
