# Button robot AFTER the wave: night-1225-all at 57350aee, busiest pages again at 159f18c7 (12-24, 21:00 ET)

2026-12-25 01:58 UTC · 102 pages · 3163 controls checked in 1003 s · **0 dead · 4 covered · 0 throw an error · 1 broken links** · 43 under 44 px · 0 the robot could not finish

Rerun one lane: `python -X utf8 tools/button_robot.py --live-data --lane <lane> --out /tmp/robot`. A false alarm is possible where only a 3D canvas reacts: look before you change.

## no lane (captain): 4 to fix

- **epilogue/index.html**
  - "Back to Home" (`a.ag-navback`) after "Tick when done": cannot be tapped: `span` is on top
  - "Go to another app" (`button.gn-go`) after "Tick when done": cannot be tapped: `a` is on top
- **kairos/index.html**
  - "Back to Home" (`a.ag-navback`) after "# to # # trades# too few t": cannot be tapped: `span` is on top
  - "Go to another app" (`button.gn-go`) after "# to # # trades# too few t": cannot be tapped: `a` is on top
- Under 44 px (works, hard to hit):
  - nemesis/index.html: "on" 24x24
  - pillars/index.html: "Pillar data ›" 95x37, "The Brain ›" 94x37, "Trades ›" 77x37, "Strategy Brain ›" 122x37, "Research Hub ›" 121x37, "Accounts ›" 93x37, "43 bar / LVN proxy tes" 340x18

## t-accounts: 0 to fix

- nothing dead or broken

## t-agency: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - agency/leads/index.html: "on" 22x22, "on" 17x22

## t-bots: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - kalshicity/index.html: "on" 22x22

## t-dataroom: 0 to fix

- nothing dead or broken

## t-home: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - settings/index.html: "on" 51x31

## t-hubs-a: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - renaissance/hubs/calendar.html: "How right it has been:" 90x28
  - renaissance/hubs/liquidity.html: "How right it has been:" 89x28
  - renaissance/hubs/terrain.html: "How right it has been:" 105x28
  - renaissance/hubs/vol.html: "How right it has been:" 88x28

## t-hubs-b: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - renaissance/hubs/scout.html: "WHEN THE SPIDERS READ " 332x38, "Reading mode: bigger t" 146x36, "All 88" 78x38, "Filings 42" 102x38, "Earnings 8" 110x38, "Insiders 1" 105x38, "Fed 4" 78x38, "Fed talk 4" 104x38 and 13 more

## t-jarvis: 0 to fix

- nothing dead or broken

## t-money: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - ledger/index.html: "Previous month" 40x44, "Next month" 40x44, "Plan" 106x23
  - renaissance/money.html: "on" 22x22

## t-personal: 1 to fix

- **renaissance/personal.html**
  - link "Try Settings" -> `App-prefs:PASSWORDS`: unknown address type App-prefs:PASSWORDS
- Under 44 px (works, hard to hit):
  - renaissance/personal.html: "on" 22x22

## t-planner: 0 to fix

- nothing dead or broken

## t-terminal: 0 to fix

- nothing dead or broken
- Under 44 px (works, hard to hit):
  - nq/trainer.html: "on" 16x16

## t-trading: 0 to fix

- nothing dead or broken

## Not tested (time ran out)

- aegis/audit.html, agency/f/22vzyrf2/index.html, agency/f/msfa54mp/index.html, nq/bias.html, nq/datahealth.html
