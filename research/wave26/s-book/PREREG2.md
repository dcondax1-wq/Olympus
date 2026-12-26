# s-book, second registration (committed before its run, after the first results were read)
(Clock note: the times written in PREREG.md were guesses and run fast; the git commit times are the proof of order.)

The monthly machine failed, and its picks' $ a trade fell by more than half after being picked. Next question: does a harder entry bar fix it?
Pool: the clean pool (published rules minus s-vix/V5, which is the mined s-ibext trade for trade, and s-momentum/M5, up to 13 positions at once). Same months, costs, account, 8 rules at most,
correlation < 0.30. If no rule passes, the book sits out.
- **T2**: a rule needs t >= 2.0 to date. Neighbours T1.5 and T2.5.
- **EY**: a rule needs net > 0 in every finished calendar year so far (2021-22 is one block) and PF >= 1.05: s-combo's rule M, done forward. Neighbour: at most 4 rules.
5 variants. Pass marks 1-4 of PREREG.md, nulls = SIDE and DAY with donor days AFTER the signal only (donor.py shows days before are not neutral), 500 draws, on T2 and EY;
multiplicity: p < 0.025 each (two ideas).
