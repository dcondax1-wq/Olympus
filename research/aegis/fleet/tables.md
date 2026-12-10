# AEGIS fleet tables, round 2 (report.py from results_pc.json: the PC's real start state; n = 1000 paths a market)

### Fleet policies: cash to you a month after MFFU's split, minus new eval fees (6 months)

| policy | Jan-Jun 2026 net $/mo | Jul-Oct 2026 net $/mo | 2021-25 net $/mo | Jan-Jun 2026 blow-up in 60 d | Jul-Oct 2026 blow-up in 60 d | 2021-25 blow-up in 60 d | worst fleet day p5, Jul-Oct | ATLAS signals taken, Jul-Oct |
|---|---|---|---|---|---|---|---|---|
| P0 today: every account takes every signal | $5,302 | $2,975 | -$108 | 24.9% | 37.3% | 95.3% | -$2,482 | 99.3% |
| CA300 ATLAS signal fleet cap $300 | $2,212 | $1,514 | -$65 | 17.8% | 26.7% | 77.9% | -$2,127 | 47.9% |
| CA500 ATLAS signal fleet cap $500 | $3,072 | $1,784 | -$95 | 23.3% | 27.9% | 87.9% | -$2,127 | 78.1% |
| CX300 every signal fleet cap $300 | $1,099 | $195 | -$46 | 6.4% | 5.4% | 53.2% | -$610 | 48.3% |
| CX500 every signal fleet cap $500 | $2,237 | $1,063 | -$90 | 21.0% | 12.8% | 83.3% | -$1,092 | 78.4% |
| N1 ATLAS on 1 account per signal | $2,236 | $1,957 | -$23 | 23.6% | 22.2% | 86.1% | -$2,411 | 99.5% |
| N2 ATLAS on 2 accounts per signal | $2,874 | $2,261 | -$52 | 22.1% | 25.4% | 91.0% | -$2,340 | 99.4% |
| N3 ATLAS on 3 accounts per signal | $3,733 | $2,600 | -$73 | 22.8% | 33.5% | 93.3% | -$2,411 | 99.4% |
| STAG ATLAS staggered (ATLAS 25K always, the other 4 alternate in pairs) | $3,659 | $2,544 | -$48 | 24.9% | 30.8% | 92.9% | -$2,340 | 98.7% |
| H500 half size on evals under $500 room | $5,276 | $2,972 | -$93 | 23.6% | 36.4% | 94.9% | -$2,482 | 99.4% |
| H800 half size on evals under $800 room | $5,165 | $2,965 | -$75 | 21.3% | 33.1% | 93.2% | -$2,482 | 99.4% |
| CP500 post-hoc: $500 per ATLAS signal filled in order (ATLAS 25K, funded, then evals by room) | $3,478 | $2,261 | -$98 | 24.8% | 31.0% | 93.2% | -$2,411 | 99.5% |

### Today's policy: fleet $ at risk on ONE signal (every account that takes it stopped out)

| market | ATLAS, next month | ATLAS, 6 months | LIT, next month | LIT, 6 months |
|---|---|---|---|---|
| Jan-Jun 2026 | $435 (p90 $728, 3.56 accts) | $637 (p90 $1,012, 4.06 accts) | $393 (p90 $626, 2.5 accts) | $586 (p90 $939, 3.46 accts) |
| Jul-Oct 2026 | $504 (p90 $807, 3.68 accts) | $664 (p90 $1,055, 4.02 accts) | $457 (p90 $767, 2.6 accts) | $619 (p90 $1,022, 3.25 accts) |
| 2021-25 | $375 (p90 $671, 3.79 accts) | $333 (p90 $599, 3.25 accts) | $502 (p90 $818, 3.05 accts) | $530 (p90 $906, 3.11 accts) |

### Today's 4 evals, pass / fail within 60 days, Jul-Oct 2026-like market, per policy

| policy | 50K eval pass / fail in 60 d | 25K #2 eval pass / fail in 60 d | Rapid eval pass / fail in 60 d | Rapid #2 eval pass / fail in 60 d |
|---|---|---|---|---|
| P0 | 87.0% / 11.3% | 72.8% / 1.5% | 76.5% / 1.3% | 64.5% / 1.4% |
| CA300 | 83.7% / 13.9% | 65.7% / 2.3% | 47.2% / 0.0% | 30.2% / 0.0% |
| CA500 | 85.8% / 11.1% | 70.4% / 2.3% | 63.0% / 0.2% | 45.1% / 0.3% |
| CX300 | 61.2% / 3.3% | 30.2% / 0.9% | 1.7% / 0.0% | 0.1% / 0.0% |
| CX500 | 88.8% / 7.4% | 71.0% / 1.1% | 32.8% / 0.1% | 15.3% / 0.1% |
| N1 | 85.0% / 10.6% | 70.6% / 1.9% | 35.3% / 0.0% | 19.4% / 0.0% |
| N2 | 87.4% / 10.1% | 70.1% / 2.0% | 41.6% / 0.0% | 22.8% / 0.0% |
| N3 | 86.2% / 11.8% | 70.1% / 2.8% | 59.6% / 0.0% | 35.6% / 0.2% |
| STAG | 85.5% / 11.2% | 71.5% / 1.9% | 60.6% / 0.0% | 46.7% / 0.2% |
| H500 | 87.6% / 11.2% | 72.9% / 1.9% | 76.7% / 0.7% | 64.9% / 0.7% |
| H800 | 89.4% / 7.8% | 74.9% / 1.5% | 74.4% / 0.4% | 63.0% / 0.6% |

### Today's 4 evals, pass / fail within 60 days, Jan-Jun 2026-like market, per policy

| policy | 50K eval pass / fail in 60 d | 25K #2 eval pass / fail in 60 d | Rapid eval pass / fail in 60 d | Rapid #2 eval pass / fail in 60 d |
|---|---|---|---|---|
| P0 | 93.5% / 5.7% | 79.4% / 4.0% | 69.1% / 0.2% | 52.5% / 0.2% |
| CA300 | 89.1% / 7.9% | 83.9% / 2.3% | 34.2% / 0.0% | 18.9% / 0.0% |
| CA500 | 90.5% / 7.7% | 77.3% / 4.3% | 40.8% / 0.0% | 23.1% / 0.0% |
| CX300 | 88.4% / 2.2% | 84.1% / 0.5% | 1.9% / 0.0% | 0.0% / 0.0% |
| CX500 | 91.4% / 6.5% | 76.3% / 3.0% | 18.5% / 0.0% | 6.7% / 0.0% |
| N1 | 87.0% / 8.4% | 77.8% / 2.1% | 22.5% / 0.0% | 11.1% / 0.0% |
| N2 | 94.0% / 4.7% | 78.5% / 2.3% | 30.2% / 0.0% | 13.1% / 0.0% |
| N3 | 94.5% / 4.5% | 82.7% / 2.7% | 39.5% / 0.0% | 22.1% / 0.0% |
| STAG | 91.4% / 6.5% | 78.8% / 2.4% | 48.1% / 0.1% | 30.1% / 0.0% |
| H500 | 93.1% / 5.6% | 80.2% / 3.4% | 68.7% / 0.2% | 52.5% / 0.2% |
| H800 | 93.9% / 3.8% | 84.0% / 2.2% | 64.4% / 0.0% | 48.5% / 0.0% |

### Today's 4 evals, pass / fail within 60 days, 2021-25-like market, per policy

| policy | 50K eval pass / fail in 60 d | 25K #2 eval pass / fail in 60 d | Rapid eval pass / fail in 60 d | Rapid #2 eval pass / fail in 60 d |
|---|---|---|---|---|
| P0 | 36.8% / 57.8% | 19.6% / 42.9% | 11.3% / 60.8% | 6.1% / 62.6% |
| CA300 | 35.6% / 53.1% | 19.2% / 35.6% | 3.8% / 21.9% | 1.6% / 22.3% |
| CA500 | 35.9% / 56.4% | 21.5% / 38.4% | 6.0% / 47.7% | 2.0% / 47.9% |
| CX300 | 11.1% / 40.1% | 7.5% / 8.0% | 0.7% / 6.6% | 0.2% / 6.5% |
| CX500 | 28.8% / 55.7% | 17.4% / 23.1% | 3.7% / 40.2% | 1.4% / 40.6% |
| N1 | 39.9% / 37.7% | 21.0% / 26.7% | 3.0% / 2.4% | 0.9% / 2.3% |
| N2 | 37.1% / 48.8% | 21.6% / 28.0% | 5.7% / 11.9% | 1.6% / 12.0% |
| N3 | 36.6% / 54.5% | 23.1% / 33.3% | 8.0% / 32.2% | 4.8% / 31.2% |
| STAG | 39.1% / 51.9% | 20.0% / 38.0% | 9.1% / 31.8% | 3.7% / 29.2% |
| H500 | 36.6% / 57.9% | 19.7% / 38.2% | 11.2% / 53.9% | 5.7% / 55.4% |
| H800 | 36.3% / 52.1% | 18.3% / 36.0% | 9.7% / 45.3% | 5.1% / 45.5% |

### Today's policy: each eval's pass / fail within 30 and 60 days, median sessions to pass

| eval | Jan-Jun 2026 | Jul-Oct 2026 | 2021-25 |
|---|---|---|---|
| Builder 50K eval | 30 d 84.9% / 4.3%, 60 d 93.5% / 5.7%, median 8.0 | 30 d 79.4% / 7.9%, 60 d 87.0% / 11.3%, median 7.0 | 30 d 30.9% / 42.5%, 60 d 36.8% / 57.8%, median 10.0 |
| Builder 25K #2 eval | 30 d 68.4% / 2.3%, 60 d 79.4% / 4.0%, median 10.0 | 30 d 61.1% / 0.3%, 60 d 72.8% / 1.5%, median 10.0 | 30 d 15.7% / 17.5%, 60 d 19.6% / 42.9%, median 12.0 |
| Rapid EOD 25K eval | 30 d 21.4% / 0.1%, 60 d 69.1% / 0.2%, median 32.0 | 30 d 42.6% / 0.0%, 60 d 76.5% / 1.3%, median 24.0 | 30 d 5.1% / 21.8%, 60 d 11.3% / 60.8%, median 25.0 |
| Rapid EOD 25K #2 eval | 30 d 8.3% / 0.1%, 60 d 52.5% / 0.2%, median 41.0 | 30 d 25.1% / 0.0%, 60 d 64.5% / 1.4%, median 31.0 | 30 d 2.0% / 21.6%, 60 d 6.1% / 62.6%, median 34.0 |

### Today's policy: where the money comes from (6 months)

| market | cash $/mo | fees $/mo | net $/mo | net 6 mo, worst 10% | net 6 mo below $0 | net, month 1 | net, first 2 months | first cash (median session) | blow-ups per 6 mo | 3+ blow-ups in 2 weeks | worst fleet day p5 / worst | worst single signal p5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Jan-Jun 2026 | $5,353 | $50 | $5,302 | $13,526 | 0.1% | $1,083 | $4,815 | 13.0 | 1.38 | 9.4% | -$2,351 / -$2,684 | -$2,011 |
| Jul-Oct 2026 | $3,034 | $59 | $2,975 | $6,091 | 0.6% | $749 | $3,210 | 18.0 | 2.43 | 20.8% | -$2,482 / -$2,601 | -$2,598 |
| 2021-25 | $96 | $203 | -$108 | -$1,615 | 84.1% | -$20 | -$110 | 23.0 | 14.44 | 97.9% | -$2,531 / -$3,020 | -$2,102 |

### ATLAS 25K first payout: $1,350 (your rule, kept) vs $1,600 / $2,100 (info only)

| first payout at | horizon | market | first cash within 60 d | median session | median 1st payout (gross) | lost before the first payout | ATLAS slot cash | ATLAS slot worst 10% | fleet net $/mo |
|---|---|---|---|---|---|---|---|---|---|
| $1,350 (your rule, kept) | 6 mo | Jan-Jun 2026 | 87.7% | 12.0 | $707 | 8.7% | $3,367 | $2,016 | $5,302 |
| $1,350 (your rule, kept) | 6 mo | Jul-Oct 2026 | 80.7% | 19.0 | $712 | 7.4% | $2,643 | $1,242 | $2,975 |
| $1,350 (your rule, kept) | 6 mo | 2021-25 | 20.8% | 14.0 | $749 | 76.2% | $212 | $0 | -$108 |
| $1,350 (your rule, kept) | 12 mo | Jan-Jun 2026 | 88.6% | 11.0 | $682 | 7.4% | $7,220 | $4,800 | $6,398 |
| $1,350 (your rule, kept) | 12 mo | Jul-Oct 2026 | 79.2% | 19.0 | $712 | 8.5% | $5,615 | $2,976 | $3,505 |
| $1,350 (your rule, kept) | 12 mo | 2021-25 | 22.0% | 14.0 | $788 | 76.4% | $297 | $0 | -$117 |
| $1,600 (info) | 6 mo | Jan-Jun 2026 | 86.2% | 15.0 | $869 | 8.9% | $3,391 | $2,098 | $5,309 |
| $1,600 (info) | 6 mo | Jul-Oct 2026 | 77.5% | 21.0 | $879 | 7.4% | $2,680 | $1,337 | $2,988 |
| $1,600 (info) | 6 mo | 2021-25 | 17.4% | 16.5 | $878 | 79.3% | $211 | $0 | -$108 |
| $1,600 (info) | 12 mo | Jan-Jun 2026 | 86.4% | 14.0 | $842 | 7.7% | $7,266 | $4,795 | $6,404 |
| $1,600 (info) | 12 mo | Jul-Oct 2026 | 76.0% | 21.0 | $882 | 8.5% | $5,696 | $3,056 | $3,519 |
| $1,600 (info) | 12 mo | 2021-25 | 19.5% | 18.0 | $875 | 78.3% | $296 | $0 | -$117 |
| $2,100 (info) | 6 mo | Jan-Jun 2026 | 79.2% | 20.0 | $1,000 | 9.1% | $3,391 | $2,400 | $5,311 |
| $2,100 (info) | 6 mo | Jul-Oct 2026 | 67.0% | 28.0 | $1,000 | 7.4% | $2,685 | $1,600 | $2,999 |
| $2,100 (info) | 6 mo | 2021-25 | 12.4% | 23.0 | $1,000 | 83.1% | $188 | $0 | -$112 |
| $2,100 (info) | 12 mo | Jan-Jun 2026 | 80.5% | 20.0 | $1,000 | 7.7% | $7,194 | $4,800 | $6,401 |
| $2,100 (info) | 12 mo | Jul-Oct 2026 | 69.0% | 28.0 | $1,000 | 8.5% | $5,724 | $3,200 | $3,541 |
| $2,100 (info) | 12 mo | 2021-25 | 12.6% | 22.0 | $1,000 | 83.9% | $254 | $0 | -$121 |

### STRESS: ATLAS trades like 2021-25 from tomorrow, LIT like Jul-Oct 2026 (6 months, 1,000 paths)

| policy | net $/mo | net 6 mo, worst 10% | blow-ups per 6 mo | blow-up in 60 d | 50K pass / fail 60 d | 25K #2 pass / fail | Rapid pass / fail | Rapid #2 pass / fail | ATLAS 25K lost before 1st payout | Jan-Jun / Jul-Oct 2026 $/mo |
|---|---|---|---|---|---|---|---|---|---|---|
| P0 today | $775 | -$843 | 7.94 | 87.7% | 73.2 / 25.8% | 48.9 / 4.0% | 28.5 / 32.8% | 18.2 / 35.0% | 77.9% | $5,302 / $2,975 |
| CA300 ATLAS fleet cap $300 | $1,138 | $880 | 3.71 | 51.6% | 78.2 / 20.3% | 62.4 / 2.0% | 29.6 / 6.3% | 15.2 / 6.8% | 60.9% | $2,212 / $1,514 |
| CA500 ATLAS fleet cap $500 | $965 | -$162 | 5.93 | 73.8% | 74.9 / 23.4% | 54.7 / 3.5% | 28.0 / 22.1% | 16.5 / 23.1% | 72.3% | $3,072 / $1,784 |
| CX500 every-signal cap $500 | $409 | -$693 | 5.84 | 70.7% | 73.2 / 22.3% | 47.2 / 3.2% | 8.5 / 26.4% | 2.8 / 26.5% | 74.2% | $2,237 / $1,063 |
| N1 ATLAS on 1 account | $1,510 | $982 | 3.1 | 78.9% | 84.5 / 11.0% | 70.3 / 1.8% | 35.1 / 0.0% | 20.0 / 0.0% | 78.1% | $2,236 / $1,957 |
| N2 ATLAS on 2 accounts | $1,227 | -$317 | 4.14 | 80.4% | 80.1 / 16.5% | 70.5 / 2.1% | 35.1 / 1.0% | 19.8 / 1.2% | 78.0% | $2,874 / $2,261 |
| STAG ATLAS staggered | $1,110 | $451 | 5.09 | 84.2% | 78.9 / 19.4% | 60.7 / 3.3% | 32.8 / 7.9% | 19.2 / 8.4% | 77.9% | $3,659 / $2,544 |
| H800 half size evals < $800 room | $769 | -$659 | 6.7 | 85.6% | 74.3 / 22.1% | 52.3 / 2.6% | 29.2 / 16.9% | 18.5 / 17.5% | 77.9% | $5,165 / $2,965 |
| AF ATLAS only on funded accounts | $951 | -$380 | 5.38 | 84.1% | 85.3 / 10.5% | 70.6 / 1.9% | 35.2 / 0.0% | 19.5 / 0.0% | 78.1% | $3,606 / $2,454 |
| A0 ATLAS off (reference) | $1,490 | $1,537 | 0.99 | 17.2% | 85.3 / 10.5% | 70.6 / 1.9% | 35.2 / 0.0% | 19.5 / 0.0% | 0.0% | $1,598 / $1,490 |

### Early-warning line on ATLAS (size-free R per trade; $ at today's ~$300 ATLAS 25K trade)

| line | how it was set | $ on the ATLAS 25K | false alarm in 6 mo, Jul-Oct-like | false alarm, Jan-Jun-like | alarm in 6 mo, 2021-25-like | median wait to the alarm, 2021-25 |
|---|---|---|---|---|---|---|
| last 20 ATLAS trades sum < -1.42R | pre-registered: 5th percentile of all 20/40-trade sums on H1 | -$426 | 48.9% | 57.6% | 100.0% | 20.0 trades / 24.0 sessions |
| last 40 ATLAS trades sum < 6.64R | pre-registered: 5th percentile of all 20/40-trade sums on H1 | $1,992 | 34.7% | 31.7% | 100.0% | 40.0 trades / 44.0 sessions |
| last 20 ATLAS trades sum < -9.44R | post-hoc (labelled): calibrated on H1 so at most 10% of 6-month H1 paths ever alarm | -$2,832 | 2.9% | 8.5% | 97.4% | 31.0 trades / 34.0 sessions |
| last 40 ATLAS trades sum < -1.58R | post-hoc (labelled): calibrated on H1 so at most 10% of 6-month H1 paths ever alarm | -$474 | 8.2% | 9.7% | 99.2% | 40.0 trades / 45.0 sessions |

### Post-hoc candidate: today's fleet until the line fires, then ATLAS on 1 account (net $/mo)

| rule | Jan-Jun-like | Jul-Oct-like | 2021-25-like | STRESS | STRESS blow-ups per 6 mo | fires by mistake, Jul-Oct-like |
|---|---|---|---|---|---|---|
| W20 (20-trade line) | $5,233 (today $5,302) | $2,966 (today $2,975) | -$57 (today -$108) | $1,068 (today $775) | 4.96 (today 7.94) | 2.7% |
| W40 (40-trade line) | $5,213 (today $5,302) | $2,951 (today $2,975) | -$61 (today -$108) | $1,044 (today $775) | 5.22 (today 7.94) | 7.8% |

### Month 1 (Dec 10 - Jan 8): cash minus fees with the holiday calendar, today's policy

| market | no calendar (21 sessions) | CME calendar (20 sessions) | calendar + 2021-25 holiday weeks | 6-mo net $/mo: none / cal / weak | blow-up in 60 d: none / cal / weak |
|---|---|---|---|---|---|
| Jan-Jun 2026 | $1,083 (71.4% get a payout) | $971 (69.3%) | $28 (21.3%) | $5,302 / $5,221 / $3,939 | 24.9 / 25.1 / 70.8% |
| Jul-Oct 2026 | $749 (57.9% get a payout) | $674 (55.1%) | -$47 (8.7%) | $2,975 / $2,938 / $2,239 | 37.3 / 37.5 / 75.2% |
| 2021-25 | -$20 (16.4% get a payout) | -$19 (15.6%) | -$106 (8.9%) | -$108 / -$112 / -$141 | 95.3 / 95.6 / 97.1% |

### Early-warning line, out of sample: ATLAS Oct 17 - Dec 3 (research twin) + Dec 9 live

| line | window trades | window result | lowest sum in window | fired? twin / + live | outcome | $ impact of the switch | ATLAS on 1 account all window |
|---|---|---|---|---|---|---|---|
| last 40 trades < -1.58R | 22 + 2 live | PF 3.16, +25.9R | +9.46R (11.0R above) | no / no | correct quiet | $0 | -$4,868 |
| last 20 trades < -9.44R | 22 + 2 live | PF 3.16, +25.9R | +7.58R (17.0R above) | no / no | correct quiet | $0 | -$4,868 |

### What changed: round 1 (estimated floors) vs round 2 (the PC's real numbers), same paths

| number | round 1 (estimates) | round 2 (PC feed) | change |
|---|---|---|---|
| today's fleet net $/mo, Jul-Oct 2026 | $2,978 | $2,975 | -$3 |
| today's fleet net $/mo, Jan-Jun 2026 | $5,310 | $5,302 | -$8 |
| today's fleet net $/mo, 2021-25 | -$109 | -$108 | $1 |
| blow-up in 60 d, Jul-Oct 2026 | 37.6% | 37.3% | -0.3 pts |
| blow-up in 60 d, Jan-Jun 2026 | 23.8% | 24.9% | +1.1 pts |
| blow-up in 60 d, 2021-25 | 95.5% | 95.3% | -0.2 pts |
| Builder 50K eval pass / fail 60 d, Jul-Oct | 86.9 / 11.4% | 87.0 / 11.3% | +0.1 / -0.1 pts |
| Builder 25K #2 eval pass / fail 60 d, Jul-Oct | 73.2 / 1.7% | 72.8 / 1.5% | -0.4 / -0.2 pts |
| Rapid EOD 25K eval pass / fail 60 d, Jul-Oct | 76.3 / 1.1% | 76.5 / 1.3% | +0.2 / +0.2 pts |
| Rapid EOD 25K #2 eval pass / fail 60 d, Jul-Oct | 64.3 / 1.2% | 64.5 / 1.4% | +0.2 / +0.2 pts |
| Builder 25K #2 eval pass / fail 60 d, Jan-Jun | 83.0 / 2.6% | 79.4 / 4.0% | -3.6 / +1.4 pts |
| ATLAS 25K first payout, median session (Jul-Oct) | 19.0 | 19.0 | +0 |
| worst fleet day p5, Jul-Oct | -$2,482 | -$2,482 | $0 |
| fleet policies passing the rules | 0 of 10 | 0 of 10 | same |
| STRESS today's fleet net $/mo | $782 | $775 | -$7 |
| STRESS ATLAS on 1 account net $/mo | $1,519 | $1,510 | -$9 |
| W40 switch, STRESS net $/mo | $1,053 | $1,044 | -$9 |
| $1,600 vs $1,350 first payout, fleet $/mo Jul-Oct | $13 | $13 | $0 |

### Decision rules (PREREG.md) applied

- CA300: NO (rule a False, rule b False)
- CA500: NO (rule a False, rule b False)
- CX300: NO (rule a False, rule b False)
- CX500: NO (rule a False, rule b False)
- N1: NO (rule a False, rule b False)
- N2: NO (rule a False, rule b False)
- N3: NO (rule a False, rule b False)
- STAG: NO (rule a False, rule b False)
- H500: NO (rule a False, rule b False)
- H800: NO (rule a False, rule b False)
- payout $1,600 by the written rule: YES ({'yes_1600': True, 'slot_more_both': True, 'net_more_both': True, 'risk_ok': True}); the owner's rule ($1,350) stands
