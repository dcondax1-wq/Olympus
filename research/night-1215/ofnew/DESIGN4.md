# Order flow ROUND 4 (night-1215-ofnew, 2026-12-15) - ONE PC-only test, PRE-REGISTERED before the PC sees it

Found AFTER looking (descriptive, `dose.py` -> `dose.json`): LIT's mean R rises with flow toxicity (round 1's VPIN rank) on the
cloud's real flow (terciles +0.29R / +0.70R / +0.98R, 12-13 trades each) AND on the 2021-25 bar proxy (-0.19R / +0.09R / +0.11R,
163-164 each). The cloud data and the proxy are therefore used up for this idea; the only clean test is the PC's real flow on the
LIT trades before 2026-07-23 (none of which the cloud has seen with real flow).

- C1 LIT: skip the trade when round 1's VP rank (engine/of_new.features raw "vp_rank") < 0.40 (calm flow).
Verdict (PC, entries outside SAMPLE, engine/of_new.grade with this keep flag): weak while < 10 skipped or < 20 kept; PASS when the
skipped sum R < 0, permutation p < 0.10, each 2026 half with >= 5 skipped <= 0 and >= 50% kept; else FAIL. A PASS is a lead only
(then: a paper month and the owner's yes / no). Code: engine/of_new3.py (sha-frozen in engine/of_new_night.py), status line key "C".
