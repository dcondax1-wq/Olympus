# Every Olympus page, checked 2026-12-29

One list: `core/rooms.json` (id, name, file, room, purpose, source; `hidden` = not in the menu, `goes_to` = an old address that opens another page). Search reads it; the menu can.
It follows `renaissance/rooms.js`; `tests/test_core_org.py` fails when a menu page is missing here.

**How:** a script opened 448 pages at 402 and 1440 px and pressed up to 40 buttons on each of the 129 menu pages (phone size). Tab was pressed through the nine rooms. Not opened: the 4,822 generated client samples in `agency/f/`.
Links to other websites were not followed. A "dead" button is one that changed nothing; an ever-moving page can hide one.

| Room | File | What feeds it | Links, buttons, keyboard | Left to do |
|---|---|---|---|---|
| Home | `home.html` | site to-do list, board, the Planner list | good | nothing |
| Trading | `trading.html` | board; the trading computer when it is on | good | numbers are from Dec 28, 3:56 AM ET (the page says so) |
| Data | `data.html` | `nq/dataroom.json` | good | price files 2 sessions behind |
| JARVIS | `more.html` | the core and the site files | good | nothing |
| Planner | `planner.html` | the list in this browser | good | nothing |
| Money | `money.html` | entries in this browser, `money/truth.json` | good | nothing |
| Prop accounts | `mffu.html` | board, `mffu_rules.json` | good | same dollars as Trading and Account details |
| Agency | `agency.html` | `agency_one.json`, the lead list in this browser | good | nothing |
| Personal | `personal.html` | this browser only | good | nothing |

**Whole site:** no page failed to open, no dead link inside the site, no sideways scroll or cut-off text on a menu page.

**Fixed:** Midas showed an empty, nameless box when nothing waited for an OK.

**Left, most useful first**
1. Old agency numbers: `agency/leads.json` (Nov 14), `offers.json` and `playbook.json` (Nov 20), `portal/book.json` (Nov 21). They need a new run of their builders.
2. The age of the last PC report is rounded two ways: "2 d ago" on Home and Activity, "1 days old" on the NQ desk. Same report. Several files hold their own copy of that rule.
3. With no internet and no saved copy, `nq/` shows example numbers next to real ones. They are marked DEMO.
4. Text under 11 px on 61 pages, none in the menu (worst: `omega/poseidon`, the `nq/lab-*` pages, `cities/hub`).
   Many menu pages still use 12 to 14 px for small labels; the 15 px rule holds only for the new core screens.
5. 319 pages are outside the menu. Three only open another page. The rest still work; retiring them is the owner's choice.
6. `fx/dev.html` (a test bench) breaks without its data file; `olympus/people-lab.html` is 7 px too wide at 1440.
