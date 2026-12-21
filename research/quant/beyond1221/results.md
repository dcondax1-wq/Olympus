| id | rule | mkt | trades | tr/wk P1/P2/P3/P4 | PF P1/P2/P3/P4 | net $ P1/P2/P3/P4 (1 micro) | $/mo ALL | maxDD | p side/day | DSR | eval pass P2 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E1 | F7 VIX1D/VIX overnight long on ES (exact NQ rule) | ES | 120 | 0.8 / 1.8 / 1.0 / 3.0 | 4.76 / 1.68 / 5.71 / 1.24 | +3,039 / +2,525 / +1,850 / +707 | +403 | 1,091 | 0.005 / 0.005 | 0.9329 | 100.0% / 37d | rejected |
| E1ref | F7 on NQ, same ES-era days (reference, not a test) | NQ | 131 | 1.1 / 1.8 / 1.0 / 3.2 | 3.92 / 1.98 / 3.58 / 1.23 | +7,586 / +6,854 / +4,360 / +1,917 | +1,029 | 3,135 | - | - | - | - |
| S1NQ | triple-witching week long | NQ | 105 | 0.4 / 0.4 / 0.3 / 0.5 | 1.28 / 0.38 / 1.07 / 1.41 | +2,787 / -1,717 / +52 / +489 | +26 | 3,206 | 0.5124 / 0.4378 | 0.1072 | - | rejected |
| S2NQ | rebalance close momentum (TW Fri 15:00-15:55) | NQ | 20 | 0.1 / 0.0 / 0.1 / 0.0 | 1.01 / inf / inf / nan | +8 / +57 / +88 / +0 | +2 | 299 | 0.3881 / 0.2189 | 0.1083 | - | rejected |
| S3NQ | post-rebalance reversal (day after TW) | NQ | 19 | 0.1 / 0.0 / 0.1 / 0.0 | 0.38 / 0.0 / 0.0 / nan | -1,381 / -95 / -401 / +0 | -30 | 1,884 | 0.9652 / 0.9353 | 0.0 | - | rejected |
| S8NQ | Sunday 18:00 gap continuation | NQ | 75 | 0.2 / 0.5 / 0.3 / 0.7 | 1.87 / 0.4 / 2.06 / 1.17 | +4,209 / -1,923 / +474 / +377 | +51 | 4,275 | 0.2289 / 0.0846 | 0.1517 | 0.0% / Noned | rejected |
| S1ES | triple-witching week long | ES | 34 | 0.4 / 0.4 / 0.3 / 0.5 | 0.46 / 0.21 / 0.34 / 1.41 | -582 / -989 / -232 / +270 | -76 | 2,565 | 0.9403 / 0.9403 | 0.0029 | 0.0% / Noned | rejected |
| S2ES | rebalance close momentum (TW Fri 15:00-15:55) | ES | 5 | 0.1 / 0.0 / 0.1 / 0.0 | 1.42 / inf / 0.0 / nan | +17 / +4 / -19 / +0 | +0 | 33 | 0.2239 / 0.4328 | 0.0498 | - | rejected |
| S3ES | post-rebalance reversal (day after TW) | ES | 5 | 0.1 / 0.0 / 0.1 / 0.0 | 1.25 / 0.0 / 0.0 / nan | +50 / -68 / -191 / +0 | -10 | 456 | 0.8507 / 0.6617 | 0.0156 | - | rejected |
| S8ES | Sunday 18:00 gap continuation | ES | 45 | 0.4 / 0.7 / 0.4 / 0.7 | 1.59 / 0.17 / 0.99 / 1.47 | +380 / -2,441 / -3 / +457 | -80 | 3,554 | 0.8259 / 0.8109 | 0.0149 | 0.0% / Noned | rejected |
| S4ES | turn of month long | ES | 77 | 0.8 / 0.9 / 1.0 / 0.9 | 1.27 / 1.9 / 1.38 / 2.22 | +466 / +1,475 / +462 / +488 | +144 | 686 | 0.01 / 0.01 | 0.4883 | 100.0% / 92d | rejected |
| S5ES | monthly OpEx week long | ES | 99 | 1.1 / 1.2 / 1.3 / 1.0 | 0.75 / 1.27 / 0.34 / 0.38 | -784 / +602 / -1,121 / -1,489 | -139 | 4,345 | 0.9154 / 0.9403 | 0.0012 | 34.4% / 61d | rejected |
| S6ES | pre-holiday long | ES | 14 | 0.2 / 0.1 / 0.1 / 0.1 | 1.4 / 0.0 / 0.0 / inf | +146 / -225 / -336 / +681 | +13 | 736 | 0.4478 / 0.3085 | 0.072 | - | rejected |
| S7ES | quarter turn long | ES | 12 | 0.1 / 0.1 / 0.2 / 0.0 | 3.41 / 5.22 / 0.21 / nan | +422 / +727 / -263 / +0 | +44 | 347 | 0.1542 / 0.0547 | 0.2524 | - | rejected |

F7 ES vs NQ on the same nights: 120 nights, daily $ correlation 0.943
