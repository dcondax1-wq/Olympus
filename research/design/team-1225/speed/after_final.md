# FINAL build a295add1 against pc 1d9c0a26 (12-24, 21:00 to 21:25 ET)

Hubs, nq/ and nq/live: 2 rounds. The other seven: 1 round. All other pages: after_all.md (3a6cb8a2).
On 3D pages usable and freeze are the processor only; draw cost = new / old, software drawing, one round (scout: no reading).

| page | usable ms | longest freeze ms | jump | fps idle | MB | draw cost |
|---|---|---|---|---|---|---|
| renaissance/hubs/vol.html | 1208 -> 1224 | 316 -> 294 | 0.0 -> 0.0 | 4 -> 4 sw | 0.26 -> 0.29 | 0.96 |
| renaissance/hubs/terrain.html | 1544 -> 1694 | 520 -> 687 | 0.0 -> 0.0 | 2 -> 2 sw | 0.34 -> 0.37 | 0.96 |
| renaissance/hubs/calendar.html | 1308 -> 1114 | 376 -> 278 | 0.0 -> 0.0 | 3 -> 3 sw | 0.25 -> 0.28 | 0.97 |
| renaissance/hubs/brain.html | 1320 -> 1346 | 324 -> 287 | 0.0 -> 0.1 | 2 -> 2 sw | 0.40 -> 0.43 | 0.9 |
| renaissance/hubs/liquidity.html | 1421 -> 1301 | 312 -> 253 | 0.2 -> 0.1 | 4 -> 4 sw | 0.30 -> 0.33 | 1.06 |
| renaissance/hubs/gamma.html | 1276 -> 1318 | 327 -> 310 | 0.0 -> 0.0 | 4 -> 4 sw | 0.25 -> 0.26 | 0.95 |
| renaissance/hubs/twins.html | 1237 -> 1412 | 316 -> 310 | 0.0 -> 0.0 | 6 -> 3 sw | 0.25 -> 0.27 | 1.66 |
| renaissance/hubs/earnings.html | 1379 -> 1328 | 348 -> 275 | 0.0 -> 0.0 | 4 -> 4 sw | 0.26 -> 0.28 | 1.19 |
| renaissance/hubs/rates.html | 1382 -> 1500 | 400 -> 389 | 0.0 -> 0.0 | 4 -> 3 sw | 0.26 -> 0.28 | 1.31 |
| renaissance/hubs/scout.html | 888 -> 1577 | 197 -> 190 | 0.0 -> 0.0 | 15 -> 16 | 0.13 -> 0.14 | - |
| nq/ | 9633 -> 3900 | 1484 -> 248 | 1.4 -> 1.0 | 8 -> 19 sw | 0.91 -> 0.84 | - |
| nq/live.html | 440 -> 548 | 82 -> 88 | 0.0 -> 0.0 | 60 -> 60 | 0.20 -> 0.26 | - |
| renaissance/data.html | 1023 -> 1491 | 239 -> 355 | 0.1 -> 0.0 | 60 -> 60 | 1.04 -> 0.62 | - |
| renaissance/dataroom.html | 581 -> 551 | 278 -> 259 | 0.0 -> 0.0 | 16 -> 14 sw | 0.67 -> 0.67 | - |
| renaissance/graph.html | 1018 -> 1105 | 330 -> 359 | 0.0 -> 0.0 | 3 -> 3 sw | 0.32 -> 0.32 | - |
| renaissance/brainview.html | 1141 -> 1269 | 533 -> 152 | 0.0 -> 0.2 | 11 -> 9 sw | 0.27 -> 0.27 | - |
| nq/orderflow.html | 715 -> 1420 | 134 -> 155 | 0.0 -> 0.0 | 60 -> 60 | 0.16 -> 0.17 | - |
| renaissance/trading.html | 503 -> 2099 | 64 -> 493 | 0.0 -> 0.0 | 60 -> 60 | 0.28 -> 0.34 | - |
| renaissance/bots.html | 349 -> 458 | 87 -> 81 | 0.0 -> 0.7 | 60 -> 60 | 0.24 -> 0.27 | - |

trading-freeze.patch on a295add1 (2 rounds): freeze 547 -> 135 ms, usable 2322 -> 694 ms.
Second look, 2 rounds, pc -> a295add1: data usable 1102 -> 1448, freeze 310 -> 378; orderflow usable 734 -> 939, freeze 148 -> 135.
hubs-sharpness.patch is for 3a6cb8a2 only: the hub lanes changed the same lines since, and it is no longer needed for Volatility.

## Newest tip 9c2eb9db against pc 1d9c0a26 (12-24, 21:30 ET)

2 rounds: Trading usable 528 -> 677, freeze 69 -> 120. Bots usable 369 -> 474, freeze 94 -> 88, no jump. Home usable 568 -> 578, freeze 142 -> 149.

Hub drawing cost, one round:

    renaissance/hubs/vol.html fps 4.7 -> 5.0 cost x 0.94 draws 29.0 -> 26.3 mpx 3.0 -> 3.0
    renaissance/hubs/terrain.html fps 2.7 -> 2.8 cost x 0.96 draws 45.0 -> 22.0 mpx 3.0 -> 3.0
    renaissance/hubs/calendar.html fps 3.2 -> 3.4 cost x 0.94 draws 65.0 -> 47.0 mpx 3.0 -> 3.0
    renaissance/hubs/brain.html fps 1.9 -> 2.0 cost x 0.95 draws 32.0 -> 34.0 mpx 3.0 -> 3.0
    renaissance/hubs/liquidity.html fps 4.6 -> 4.6 cost x 1.0 draws 38.0 -> 39.0 mpx 3.0 -> 3.0
    renaissance/hubs/gamma.html fps 3.7 -> 3.8 cost x 0.97 draws 25.0 -> 5.0 mpx 3.0 -> 3.0
    renaissance/hubs/twins.html fps 6.3 -> 3.6 cost x 1.75 draws 47.0 -> 28.0 mpx 3.0 -> 3.0
    renaissance/hubs/earnings.html fps 4.6 -> 4.0 cost x 1.15 draws 76.0 -> 32.0 mpx 3.0 -> 3.0
    renaissance/hubs/rates.html fps 4.3 -> 3.4 cost x 1.26 draws 40.0 -> 68.0 mpx 3.0 -> 3.0
