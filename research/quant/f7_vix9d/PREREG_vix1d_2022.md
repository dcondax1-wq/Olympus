# Original F7 (real VIX1D/VIX) on 2022-05-13..2023-05-12: written BEFORE the run (2026-12-22)

Why: F7 as coded could not fire here (blank pre-VIX1D days counted as "not below" in the trailing-year percentile).

One variant: F7 identical to `../study1221/f7_overnight.py` (entry 18:00 ET, stop 0.5 x ATR14, exit 09:30 ET, long only, same
costs), except the percentile is EXPANDING over all real VIX1D/VIX values so far (share of earlier values below the current
one, >= 2/3), and a night is allowed only with at least 60 earlier values (first about August 2022). Nights up to 2023-05-12.

Report 2022-08..2022-12, 2023-01..2023-05-12 and both together: trades, PF, net $ per MNQ, $/month at $250 risk (sum R x 250 /
covered months), max DD $, placebo p (random side / random night, study code, 200 runs, seed 7).
Known limit: under a year of nights, and 2023-01..05 partly overlaps trades the original already had.
