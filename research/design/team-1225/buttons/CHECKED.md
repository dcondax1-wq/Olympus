# Checked by hand: the list to work from (12-24, 20:20 ET, branch pc before the wave)

| lane | page | what | fix |
|---|---|---|---|
| t-agency | agency/showcase | "See the demo" for Salon and for Home services lead to pages that do not exist (404 on the live site too) | drop the two links or point them at a demo that exists (showcase.js) |
| t-hubs-b (shared hubs.js `scrub()`) | the hubs with a time slider | the round play button can only start: while it says "Playing" a tap does nothing, there is no pause | toggle `st.held`, show a pause icon while playing |
| t-terminal | nq/trainer.html | "Next session" does nothing on the newest day, the day the page opens on | disable `nextDay` / `prevDay` at the ends |
| t-dataroom | renaissance/dataroom.html | "Reel" is dead with Reduce Motion or on the still tier | hide the button there |
| no lane (lead) | pc_feed.js | loaded with import() it looks for pc_key_trust.js in the page's own folder: 404 on journal, ledger, business, ares, kairos, epilogue, nemesis | take the folder from pc_feed.js's own address, not from the page |

Where the robot list (BROKEN.md) disagrees, this table wins: a page that moves by itself can make a dead button look alive.
