---
tags:
  - zeus/apps
  - door/markets-brain
type: "apps"
door: "Markets & Brain"
---

# Markets & Brain

| App | Group | What it is | Data | Test |
|---|---|---|---|---|
| The Brain (`brain`) | trading | Every bot as one 3D brain: next trade | `learn.json`, `fixture.json` | `tests.test_brain` |
| Delphi (`delphi`) (retired) | trading | The oracle's briefing: plan, target, go / no-go | `fixture.json`, `../home.json`, `../ledger/rules.json` | `tests.test_delphi_page` |
| Forum (`forum`) | trading | Morning briefing at the real NY hour | `../pantheon/pantheon.json`, `../home.json`, `fixture.json` | `tests.test_forum_page` |
| Helios (`helios`) | trading | The morning briefing: today, drawdown, deals, plan | `../nq/brief.json`, `fixture.json`, `../pythia/events.json`, `../home.json`, `../money/index.json` | `tests.test_helios_page` |
| Herald (`herald`) (retired) | life | The daily paper: who built what, the day | `edition.json`, `editions/index.json`, `fixture.json`, `editions/${date}.json` | `tests.test_herald_page` |
| Oracle (`oracle`) | trading | The market radar, live | bundled fixture / its own files | `tests.test_oracle_page` |
| Pantheon (`pantheon`) | trading | The data gods: rates, liquidity, fear | `jarvis.json`, `pantheon.json`, `fixture.json` | `tests.test_pantheon` |
| Pheme (`pheme`) (retired) | trading | The word on the street: releases, and NQ's | `fixture.json`, `stats.json` | `tests.test_pheme_page` |
| Pythia (`pythia`) | trading | The risk calendar: the next 14 days, and | `fixture.json`, `events.json`, `../home.json` | `tests.test_pythia_page` |

Back to [[ZEUS Apps]]
