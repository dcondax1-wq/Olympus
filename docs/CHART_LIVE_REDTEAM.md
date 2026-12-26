# Red team: the live chart link (night-1225-chart-live)

Tested = a check in `tests/test_chartlink.py`, `test_chartdata.py` or `test_live_link.py` fails if it stops being true.

## What could leak
| Risk | What stops it | Left over |
|---|---|---|
| The real-time price reaches the public site or an ntfy topic | nothing here posts or uploads; the phone only reads. `PUBLIC_PRICES` stays 'off' (tested) | the PC's existing public posts still carry a price at post time, as before: the owner's open question in `docs/NQ_PRICE_TRUTH.md` section 4 |
| Another web site reads it through his phone's browser | the PC names exactly `https://dcondax1-wq.github.io`, never `*`; any other site gets 403 (tested in a browser) | any page on that same address could read NQ prices, nothing else |
| The Olympus page reads accounts, balances or the dashboard | only the two chart routes name the site; every other route is unreadable from it (tested in a browser) | none known |
| Someone on the home WiFi or the internet | only a device signed in to his Tailscale; Funnel, other tunnels, WiFi refused even with faked headers (tested) | a stolen unlocked phone sees NQ prices: remove it in Tailscale |
| The PC's private address | stored on the phone and in his PC user folder; in the QR it sits behind the `#`, which is not sent to the site (tested); never in the repo (tested) | with HTTPS on, the machine's name appears in the public certificate list, as with the link he already has. A name opens nothing |
| Account ids, names | the answers hold only bar, price, contract and clock fields (tested by name) | none known |

## What could hurt the bot
SETUP_EVERYTHING never switches this on: only `tools/bat/LIVE_LINK.bat` passes `-Chart` (tested).

| Risk | What stops it | Left over |
|---|---|---|
| A phone starts, stops or arms something | GET only; every POST over the link stays refused (tested on the real server) | none known |
| The bot slows down | no thread, no schedule. One ask reads at most 1 MB of new ticks; answers within 0.7 s share one read. Measured 0.6 to 0.75% of one core at 60 trades a second (limit 1%, tested) | the first ask after a long pause took up to about 0.1 s of work on the test machine |
| Memory on the 8 GB PC | 3 bars kept; day file at most 6 MB, passed through unread. Measured about 11 MB (limit 12, tested) | the day helper is a separate low-priority program for about a second |
| The new code crashes the server | loaded inside its own try; every answer catches its own errors; a missing, torn or rewritten file, a line with "nan" / "inf" and a damaged chart.json (check sum, built again) are tested | none known |
| It disturbs NinjaTrader | opens the recorder's file for reading, the same file the bot already reads | none known |
| LIVE_LINK takes 443 from another app | when the bot server already has its own private port (8444), that one is used and 443 is left alone (tested) | with no such port it still takes 443, as before |

## What could fool him
| Risk | What stops it |
|---|---|
| An old price that looks live | the age is recounted every second against the PC's clock, also after sleep and with a wrong phone clock (tested); over 60 s old is never called live |
| A frozen picture | no answer for 5 s: "No answer from your PC. Last price 12 s ago" |
| Test trades read as real ones | marked `src: 'test'`; the look must say so |
| A mock-up read as an order | no route here can place, size or arm anything |

| A slow PC clock hides a dead feed | a price "from the future" is never called live, and the phone's own watch times how long no new price came: 60 s = not live (tested, also with the phone's clock set back). Left over: a page opened for the first time on a frozen feed, at the very moment a slow PC clock passes its last price, can say Live for up to 60 s |
| A link to someone else's PC | with a PC saved, the page asks first, names both, "Keep mine" is the ready button (tested). Left over: a phone with no PC saved yet connects to the link it opens: scan only the code on your own PC |
| The contract rolls in the middle of a bar | the price moves on with the new contract (tested); that one bar keeps the old contract's volume until it closes |

## What could cost money
| Risk | What stops it |
|---|---|
| Tailscale starts to charge | free personal plan, no card on file: at worst the link stops and the chart shows the last session |
| Phone data | under 1 KB a second while the chart is open, nothing when it is hidden (tested) |
| Exchange rules on real-time prices | his own feed to his own signed-in devices. Do not share the link or invite others to his Tailscale |

Off in 10 seconds: `tools\bat\UNDO_LIVE_LINK.bat` on the PC.
