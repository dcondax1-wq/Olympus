# night-1225-all 3a6cb8a2 against pc 1d9c0a26 (12-24, 20:15 to 21:00 ET)

56 pages, all open. t-dataroom and t-buttons were not merged yet. One visit each; the 30 pages that looked slow were visited again alone.
On 3D pages "usable" and "longest freeze" are the processor's part only (drawing switched off) and fps is software drawing: compare, never quote.

## The regression
Trading: longest freeze 74 -> 496 ms. Two causes, both in the new NQ line:
- `renaissance/home8.js:25` `etParts` builds a new clock formatter for every bar, and `nqline.js` `barsOf` goes through all bars 4 times per draw.
- `renaissance/nqline.js` `paint`: the reflection is blurred on a full 3x canvas.
`trading-freeze.patch` (2 rounds): freeze 510 -> 72 ms, usable 2249 -> 530 ms, same words, same picture by eye. Bump `?v=` of both files.

## 3D hubs: drawing cost, software, one alternating round (pc fps -> new fps)
    renaissance/hubs/vol.html fps 4.5 -> 1.5 cost x 3.0 draws 29.0 -> 28.0 mpx 3.0 -> 3.0
    renaissance/hubs/terrain.html fps 2.6 -> 2.6 cost x 1.0 draws 45.0 -> 23.0 mpx 3.0 -> 3.0
    renaissance/hubs/calendar.html fps 3.4 -> 3.4 cost x 1.0 draws 65.0 -> 48.0 mpx 3.0 -> 3.0
    renaissance/hubs/brain.html fps 2.1 -> 2.1 cost x 1.0 draws 32.0 -> 35.0 mpx 3.0 -> 3.0
    renaissance/hubs/liquidity.html fps 5.1 -> 2.9 cost x 1.76 draws 38.0 -> 41.0 mpx 3.0 -> 3.0
    renaissance/hubs/gamma.html fps 3.8 -> 2.2 cost x 1.73 draws 25.0 -> 18.0 mpx 3.0 -> 3.0
    renaissance/hubs/twins.html fps 6.5 -> 2.8 cost x 2.32 draws 47.0 -> 29.0 mpx 3.0 -> 3.0
    renaissance/hubs/earnings.html fps 5.2 -> 3.0 cost x 1.73 draws 76.0 -> 33.0 mpx 3.0 -> 3.0
    renaissance/hubs/rates.html fps 4.9 -> 2.9 cost x 1.69 draws 40.0 -> 69.0 mpx 3.0 -> 3.0
    renaissance/hubs/scout.html fps 60.0 -> 60.0 cost x 1.0 draws 0.0 -> 0.0 mpx 3.0 -> 3.0
`hubs-sharpness.patch` (one round): start phones at 2x sharpness (`hubs.js:32`), Volatility with fewer cloud steps (`s_vol.js`).
Vol 1.5 -> 3.8 fps, Twins 2.9 -> 5.5, Gamma 1.9 -> 3.9 against the new build. It also makes `filmkit.js:7` load the same `hubs.js?v=8` as the
hubs, not a second copy (12.7 KB; no speed difference measured). Screenshots of Vol and Twins, shrunk to 2x, look alike; the Vol cloud is a little grainier. Loss of fine sharpness needs a real phone.

## Every page, before -> after

| page | usable ms | longest freeze ms | jump | fps idle | MB |
|---|---|---|---|---|---|
| renaissance/hubs/terrain.html | 1653 -> 1915 | 545 -> 808 | 0.0 -> 0.0 | 2 -> 2 (software) | 0.34 -> 0.37 |
| renaissance/brainview.html | 1369 -> 1452 | 615 -> 732 | 0.0 -> 0.0 | 7 -> 8 (software) | 0.27 -> 0.27 |
| renaissance/graph.html | 1623 -> 1514 | 566 -> 507 | 0.0 -> 0.0 | 2 -> 2 (software) | 0.32 -> 0.32 |
| renaissance/trading.html | 569 -> 2155 | 74 -> 496 | 0.0 -> 0.0 | 60 -> 60 | 0.28 -> 0.34 |
| renaissance/data.html | 1313 -> 1253 | 365 -> 453 | 0.1 -> 0.1 | 60 -> 60 | 1.04 -> 0.64 |
| renaissance/hubs/brain.html | 2230 -> 1958 | 431 -> 404 | 0.1 -> 0.2 | 1 -> 2 (software) | 0.40 -> 0.43 |
| renaissance/dataroom.html | 4545 -> 587 | 303 -> 355 | 0.0 -> 0.0 | 11 -> 21 (software) | 0.67 -> 0.67 |
| renaissance/hubs/vol.html | 1259 -> 1642 | 340 -> 351 | 0.0 -> 0.0 | 4 -> 1 (software) | 0.26 -> 0.29 |
| renaissance/hubs/twins.html | 1243 -> 1524 | 328 -> 322 | 0.0 -> 0.0 | 6 -> 3 (software) | 0.25 -> 0.27 |
| renaissance/hubs/calendar.html | 1560 -> 1211 | 474 -> 320 | 0.0 -> 0.0 | 3 -> 3 (software) | 0.25 -> 0.28 |
| renaissance/hubs/rates.html | 1297 -> 1447 | 340 -> 299 | 0.0 -> 0.0 | 4 -> 3 (software) | 0.26 -> 0.28 |
| renaissance/hubs/gamma.html | 1185 -> 1464 | 305 -> 297 | 0.0 -> 0.0 | 3 -> 2 (software) | 0.25 -> 0.26 |
| renaissance/hubs/earnings.html | 1163 -> 1933 | 324 -> 289 | 0.0 -> 0.0 | 4 -> 3 (software) | 0.26 -> 0.27 |
| renaissance/hubs/liquidity.html | 2412 -> 1362 | 464 -> 268 | 0.2 -> 0.1 | 4 -> 2 (software) | 0.30 -> 0.33 |
| renaissance/hubs/scout.html | 894 -> 1786 | 199 -> 213 | 0.0 -> 0.0 | 15 -> 16 | 0.13 -> 0.14 |
| renaissance/home.html | 907 -> 741 | 203 -> 207 | 0.0 -> 0.0 | 60 -> 60 | 0.24 -> 0.25 |
| agency/ | 1572 -> 1672 | 206 -> 198 | 0.0 -> 0.0 | 60 -> 60 (software) | 0.39 -> 0.40 |
| nq/ | 7351 -> 1532 | 1003 -> 191 | 0.8 -> 1.1 | 8 -> 26 (software) | 0.95 -> 0.91 |
| ledger/ | 1421 -> 1502 | 195 -> 178 | 0.0 -> 0.0 | 20 -> 31 (software) | 0.54 -> 0.56 |
| kalshi/ | 685 -> 793 | 180 -> 160 | 0.0 -> 0.0 | 48 -> 48 (software) | 0.49 -> 0.50 |
| nq/orderflow.html | 790 -> 835 | 132 -> 160 | 0.0 -> 0.1 | 59 -> 58 | 0.16 -> 0.17 |
| nq/terminal.html | 1061 -> 1098 | 167 -> 143 | 0.0 -> 0.0 | 19 -> 60 | 0.13 -> 0.14 |
| renaissance/planner.html | 774 -> 779 | 147 -> 142 | 0.0 -> 0.0 | 60 -> 60 | 0.32 -> 0.34 |
| nq/week.html | 720 -> 560 | 211 -> 133 | 0.4 -> 0.0 | 60 -> 60 | 0.07 -> 0.08 |
| renaissance/today.html | 644 -> 684 | 97 -> 117 | 0.0 -> 0.0 | 60 -> 60 | 0.39 -> 0.41 |
| settings/ | 2081 -> 739 | 305 -> 114 | 0.1 -> 0.0 | 60 -> 60 | 0.46 -> 0.28 |
| research/foundry/ | 542 -> 522 | 111 -> 108 | 0.0 -> 0.0 | 60 -> 60 | 0.14 -> 0.15 |
| nq/trainer.html | 280 -> 448 | 0 -> 102 | 0.0 -> 0.0 | 60 -> 60 | 0.09 -> 0.12 |
| business/plan.html | 636 -> 529 | 60 -> 100 | 0.0 -> 0.0 | 60 -> 60 | 0.19 -> 0.21 |
| nq/brains.html | 641 -> 808 | 145 -> 99 | 0.0 -> 0.0 | 60 -> 60 | 0.25 -> 0.28 |
| nq/replay.html | 715 -> 778 | 234 -> 95 | 0.1 -> 0.0 | 32 -> 49 | 0.27 -> 0.29 |
| agency/call.html | 611 -> 687 | 234 -> 90 | 0.0 -> 0.0 | 60 -> 60 | 0.21 -> 0.23 |
| pc/ | 244 -> 344 | 79 -> 89 | 0.0 -> 0.0 | 60 -> 60 (software) | 0.23 -> 0.24 |
| nq/market.html | 476 -> 505 | 100 -> 88 | 0.0 -> 0.0 | 60 -> 60 | 0.20 -> 0.20 |
| journal/ | 897 -> 815 | 192 -> 85 | 0.0 -> 0.0 | 60 -> 60 | 0.26 -> 0.28 |
| nq/accounts.html | 533 -> 578 | 72 -> 83 | 0.1 -> 0.0 | 60 -> 60 | 0.24 -> 0.25 |
| nq/live.html | 437 -> 534 | 83 -> 80 | 0.0 -> 0.0 | 60 -> 60 | 0.20 -> 0.25 |
| renaissance/money.html | 589 -> 564 | 87 -> 80 | 0.0 -> 0.0 | 60 -> 60 | 0.16 -> 0.18 |
| renaissance/bots.html | 370 -> 457 | 93 -> 74 | 0.0 -> 0.7 | 60 -> 60 | 0.24 -> 0.27 |
| business/taxes.html | 528 -> 514 | 96 -> 70 | 0.0 -> 0.0 | 60 -> 60 | 0.12 -> 0.15 |
| renaissance/more.html | 486 -> 546 | 71 -> 65 | 0.0 -> 0.0 | 21 -> 60 (software) | 0.56 -> 0.64 |
| nq/pchealth.html | 318 -> 444 | 0 -> 64 | 0.1 -> 0.0 | 60 -> 60 | 0.13 -> 0.14 |
| agency/factory/ | 3956 -> 268 | 2606 -> 64 | 0.0 -> 0.0 | 60 -> 60 | 0.24 -> 0.26 |
| renaissance/activity.html | 627 -> 562 | 59 -> 63 | 0.0 -> 0.0 | 60 -> 60 | 0.24 -> 0.25 |
| nq/alerts.html | 401 -> 450 | 0 -> 62 | 0.0 -> 0.0 | 60 -> 60 | 0.09 -> 0.11 |
| renaissance/mffu.html | 306 -> 371 | 0 -> 61 | 0.0 -> 0.0 | 60 -> 60 | 0.21 -> 0.24 |
| research/litautopsy/ | 425 -> 403 | 157 -> 57 | 0.0 -> 0.0 | 60 -> 60 | 0.10 -> 0.06 |
| agency/demos/ | 244 -> 284 | 0 -> 57 | 0.0 -> 0.0 | 60 -> 60 | 0.06 -> 0.15 |
| agency/expert/ | 374 -> 477 | 61 -> 55 | 0.0 -> 0.0 | 60 -> 60 | 0.10 -> 0.12 |
| renaissance/personal.html | 336 -> 447 | 73 -> 54 | 0.0 -> 0.0 | 60 -> 60 | 0.12 -> 0.15 |
| nq/payouts.html | 435 -> 446 | 50 -> 53 | 0.0 -> 0.0 | 60 -> 60 | 0.10 -> 0.14 |
| renaissance/agency.html | 368 -> 377 | 64 -> 53 | 0.0 -> 0.0 | 60 -> 60 | 0.07 -> 0.22 |
| renaissance/night.html | 267 -> 321 | 0 -> 0 | 0.0 -> 0.0 | 60 -> 60 | 0.03 -> 0.09 |
| widget/ | 276 -> 392 | 57 -> 0 | 0.0 -> 0.0 | 60 -> 60 | 0.06 -> 0.07 |
| renaissance/portfolio.html | 258 -> 293 | 0 -> 0 | 0.0 -> 0.0 | 60 -> 60 | 0.04 -> 0.06 |
| agency/audit/ | 208 -> 196 | 0 -> 0 | 0.0 -> 0.0 | 60 -> 60 | 0.00 -> 0.00 |

## slower than before

- renaissance/trading.html (t-trading): use 569 -> 2155, lt_max 74 -> 496, kb 276 -> 342
- renaissance/mffu.html (t-accounts): kb 210 -> 237
- renaissance/bots.html (t-bots): kb 236 -> 267, cls 0 -> 0.7
- nq/live.html (t-bots): kb 201 -> 253
- nq/ (t-trading): cls 0.8 -> 1.1
- nq/brains.html (t-bots): kb 254 -> 281
- nq/trainer.html (t-terminal): lt_max 0 -> 102
- nq/pchealth.html (t-bots): fcp 280 -> 444
- renaissance/hubs/terrain.html (t-hubs-a): cpu_lt_max 545 -> 808, kb 339 -> 373
- renaissance/hubs/vol.html (t-hubs-a): cpu_use 1259 -> 1642, kb 256 -> 290
- renaissance/hubs/calendar.html (t-hubs-a): kb 251 -> 282
- renaissance/hubs/liquidity.html (t-hubs-a): kb 300 -> 333
- renaissance/hubs/gamma.html (t-hubs-b): cpu_use 1185 -> 1464
- renaissance/hubs/twins.html (t-hubs-b): cpu_use 1243 -> 1524
- renaissance/hubs/scout.html (t-hubs-b): use 894 -> 1786
- renaissance/hubs/earnings.html (t-hubs-b): cpu_use 1163 -> 1933
- renaissance/more.html (t-jarvis): kb 564 -> 635
- renaissance/night.html (t-jarvis): kb 26 -> 86
- renaissance/portfolio.html (t-money): kb 35 -> 63
- nq/payouts.html (t-accounts): kb 100 -> 145
- business/taxes.html (t-money): kb 118 -> 146
- renaissance/agency.html (t-agency): kb 75 -> 216
- agency/demos/ (t-agency): kb 58 -> 152
- renaissance/personal.html (t-personal): kb 124 -> 152

56 pages, 24 slower
