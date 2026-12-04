# Critic v8 LIVE pass — 19:31 ET, https://dcondax1-wq.github.io/nq/v5.html (real PC data, 14 min old)

Health: 0 console errors and 0 page errors at 390 and 1440, 1 WebGL context, no sideways scroll, all 11 stations mounted, dock in order.
All round-2 visual fixes are live (Brain single empty row, Core tags + legend, System plain cadences, Accounts holo chip + ring satellite).

## Regressions vs round 2 (only these were sent)
1. **Worlds / NQ City**: the city is pushed to the right third of its card; the left ~60% is black with one plate floating
   (`04-worlds-390-screen.png`). In r2 the city filled the card. → worlds
2. **Numbers disagree (truth)**: Journal "+$3,470 · net of 20 trades listed" vs Perf "+$3,132 · 19 trades" (both Oct 28 – Dec 3).
   In v6 round 3 they matched. → journal / perf / qa
3. **Armed state disagrees (truth)**: Accounts header "4 ARMED" and Trade "ATLAS armed", while Brain says "LIT off · ATLAS off"
   ("off 2/10"). If "off" means "not in its window", the word must differ from the account's armed state. → brain / accounts / qa

Consistent: day $ = $0 in the top bar, Command and Accounts (new session since 18:00); NinjaTrader DOWN on Ports, System and Command's
"6 things need a look".
