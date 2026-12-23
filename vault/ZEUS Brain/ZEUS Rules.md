---
tags:
  - zeus/hub
  - zeus/rule
type: "hub"
---

# ZEUS Rules

> [!warning] 11 hard rules
> From CLAUDE.md: every helper reads them before any work.

- [[Rule TRADING OFF (owner 12-22 05-30 ET- -Get rid of trading for|TRADING OFF (owner 12-22 05:30 ET: "Get rid of trading for ...]]: **TRADING OFF (owner 12-22 05:30 ET: "Get rid of trading for now. Don't take trades at all"), EXCEPT the 7-day keep-alive (owner 12-22 ~06:50 ET: "Keep the accounts alive with ...
- [[Rule PC remote commands (owner 12-22 ~21-20 ET- -Yes- to -let|PC remote commands (owner 12-22 ~21:20 ET: "Yes" to "let ...]]: **PC remote commands (owner 12-22 ~21:20 ET: "Yes" to "let me update and restart the bot myself" + "start PC sessions without being blocked"):** Claude may send the ...
- [[Rule Paper only for Claude|Paper only for Claude]]: **Paper only for Claude:** never arm live, never place real orders; the owner types the live phrase himself.
- [[Rule No secrets|No secrets]]: **No secrets** in repo or chat. **No paid services.** Treat the owner's name/email/account ids as private.
- [[Rule Futures data only|Futures data only]]: **Futures data only** (TradingView NQ1!/ES1! exports in `data/`, NinjaTrader bars); never Yahoo, never CFD.
- [[Rule Strategy changes|Strategy changes]]: **Strategy changes** only with proof: LIT picked on 2026 Jan-Jun, checked on Jul-Oct (both better); others both 2026 halves and 2021-25; any trade count (owner 12-21: "if it's ...
- [[Rule Stops|Stops]]: **Stops** 1 tick beyond the sweep extreme, size follows the stop; one target (VIX band, banked at 8R).
- [[Rule Prop prices|Prop prices]]: Prop prices: owner's real prices (Builder 50K $91.80, 25K $63 / $43), never list prices.
- [[Rule Olympus look|Olympus look]]: Olympus look (owner 2026-12-15, replaces OLYMPUS NIGHT/AGORA): no Greek theme anywhere (no serif, laurels/columns/marble, Greek page names) and no purple backgrounds. Every page ...
- [[Rule MFFU sim-funded accounts START AT $0|MFFU sim-funded accounts START AT $0]]: MFFU sim-funded accounts START AT $0: MFFU shows profit as the balance (ATLAS funded "$401", not $25,401); show them that way. Every account's rules: `docs/ACCOUNT_RULES.md` ...
- [[Rule Helpers never edit `sw|Helpers never edit `sw]]: Helpers never edit `sw.js`, `tools/build_web_dashboard.py`, `jarvis/apps.js`, the `olympus.js` APPS table; the lead wires.

Back to [[ZEUS Home]]
