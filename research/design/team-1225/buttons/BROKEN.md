# Button robot: what is dead or broken, by lane

2026-12-25 01:17 UTC · 103 pages · 3105 controls checked in 1447 s · **1 dead · 6 covered · 0 throw an error · 2 broken links** · 101 under 44 px · 0 the robot could not finish

Rerun one lane: `python -X utf8 tools/button_robot.py --live-data --lane <lane> --out /tmp/robot`. A false alarm is possible where only a 3D canvas reacts: look before you change.

## no lane (captain): 5 to fix

- **epilogue/index.html**
  - "Back to Home" (`a.ag-navback`) after "Tick when done": cannot be tapped: `span` is on top
  - "Go to another app" (`button.gn-go`) after "Tick when done": cannot be tapped: `a` is on top
  - "Back to Home" (`a.ag-navback`) after "Tick when done": cannot be tapped: `span` is on top
- **kairos/index.html**
  - "Back to Home" (`a.ag-navback`) after "# to # # trades# too few t": cannot be tapped: `span` is on top
  - "Go to another app" (`button.gn-go`) after "# to # # trades# too few t": cannot be tapped: `a` is on top
- Under 44 px (works, hard to hit):
  - nemesis/index.html: "on" 24x24
  - pillars/index.html: "Pillar data ›" 95x37, "The Brain ›" 94x37, "Trades ›" 77x37, "Strategy Brain ›" 122x37, "Research Hub ›" 121x37, "Accounts ›" 93x37, "43 bar / LVN proxy tes" 340x18

## t-accounts: 1 to fix

- **nq/accounts.html**
  - "Zlarior 50K EVAL · MFFU Builder 50K - Today - To" (`article.a3-card`) after "History": cannot be tapped: it sits outside the screen
- Under 44 px (works, hard to hit):
  - research/litautopsy/index.html: "Losing streak Oct 17 -" 215x40, "2026 Jan-Jun winners" 167x40, "2026 Jan-Jun losers" 156x40, "2021-25" 81x40, "All" 46x40

## t-agency: 2 to fix

- **agency/showcase/index.html**
  - link "See the demo ›" -> `../demos/home-services/`: page does not exist: agency/demos/home-services/index.html
  - link "See the demo ›" -> `../demos/salon/`: page does not exist: agency/demos/salon/index.html
- Under 44 px (works, hard to hit):
  - agency/demos/detailer/index.html: "Glossworks Detail Stud" 148x34
  - agency/demos/estate/index.html: "Willow Row Realty, top" 138x34
  - agency/demos/restaurant/index.html: "Lantern and Thyme, top" 185x34
  - agency/demos/roofer/index.html: "Northgable Roofing, to" 216x34
  - agency/demos/shed/index.html: "Cedar Hollow Sheds, to" 201x34
  - agency/factory/index.html: "Open" 61x36, "Copy link" 86x36, "Share" 63x36, "Open" 61x36, "Copy link" 86x36, "Open" 61x36
  - agency/leads/index.html: "on" 22x22, "on" 17x22

## t-bots: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - kalshi/index.html: "on" 22x22, "on" 22x22, "on" 22x22, "on" 22x22, "on" 22x22, "on" 22x22
  - kalshicity/index.html: "on" 22x22

## t-dataroom: 1 to fix

- **renaissance/dataroom.html**
  - "Play the reel: every scene in 8 seconds" (`button#drReel`): does NOTHING he can see
- Under 44 px (works, hard to hit):
  - renaissance/dataroom.html: "1. Pulse" 32x28, "2. Signals" 32x28, "3. Order flow" 32x28

## t-home: 0 to fix

- nothing dead or broken

## t-hubs-a: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - renaissance/hubs/brain.html: "What it means Olympus'" 344x40, "Every star is a note i" 344x40
  - renaissance/hubs/calendar.html: "How right it has been:" 209x24, "Each moon is a US rele" 344x40
  - renaissance/hubs/liquidity.html: "How right it has been:" 209x24, "Replay the session" 174x28, "What it means Dealers " 344x40, "Stops rest above old h" 344x40
  - renaissance/hubs/terrain.html: "How right it has been:" 224x24, "Replay Dec 23" 159x28, "The last three NQ sess" 344x20
  - renaissance/hubs/vol.html: "How right it has been:" 209x24, "Walk the 30 days" 174x28, "Nasdaq volatility as w" 344x20

## t-hubs-b: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - renaissance/hubs/earnings.html: "NVIDIA, next report Fe" 40x44, "Microsoft, next report" 40x44, "Apple, next report Jan" 40x44, "Amazon, next report Fe" 40x44, "Broadcom, next report " 40x44, "Meta, next report Jan " 40x44, "Alphabet, next report " 40x44, "Tesla, next report Jan" 40x44 and 1 more
  - renaissance/hubs/gamma.html: "Walk 250 days" 182x28, "What it means Gamma is" 344x40
  - renaissance/hubs/rates.html: "What it means The yiel" 344x40, "Back = a year ago, fro" 344x20, "Fed Dec 9 · raised to " 344x18
  - renaissance/hubs/scout.html: "MARKET CLOSED · WED DE" 156x11, "Replay time: drag to s" 218x32, "Done" 58x36, "WHEN THE SPIDERS READ " 332x38, "Reading mode: bigger t" 141x36, "All 88" 78x38, "Filings 42" 102x38, "Earnings 8" 110x38 and 8 more
  - renaissance/hubs/twins.html: "What it means The 5 lo" 344x40

## t-jarvis: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - widget/glance.html: "Get the real iPhone wi" 243x18

## t-money: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - business/taxes.html: "on" 22x22
  - ledger/index.html: "Previous month" 40x44, "Next month" 40x44, "Plan" 106x23
  - renaissance/money.html: "Jan 2026. In: $.. Out:" 27x154, "Feb 2026. In: $.. Out:" 27x154, "Mar 2026. In: $.. Out:" 27x154, "on" 22x22

## t-personal: 0 to fix

- nothing dead or broken

## t-planner: 0 to fix

- nothing dead or broken

## t-terminal: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - nq/terminal.html: "5m" 31x44, "15m" 38x44, "1h" 28x44, "Pause" 35x44, "Replay speed" 37x44, "All" 31x44, "5+" 32x44, "10+" 39x44 and 1 more
  - nq/trainer.html: "on" 16x16, "Reset scorecard" 84x23

## t-trading: 0 to fix

- nothing dead or broken
