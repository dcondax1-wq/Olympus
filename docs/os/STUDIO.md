# EDITH: call log and website studio

A call becomes facts, the facts become a page, and every page can say which call it came from. Nothing here publishes, sends or charges.

**Open it:** Olympus, EDITH, Agency. Press *Sample*, then *Load two invented clients*. `N` logs a call.

| Part | File |
|---|---|
| Calls: read a note, match the person, correct, follow up | `agency/os/calls.py` |
| Websites: pages, versions, changes, form, papers, export | `agency/os/studio.py` |
| The page builder, four looks (garden, workshop, roofer, agency), pictures | `agency/os/sections/` |
| Tools | `core/tools_studio.py` |
| Screen | `tools/web_public/renaissance/os/edith.js` |
| Tests | `python -m unittest tests.test_core_studio`, `node tests/test_core_studio.cjs [picture folder]` |

## How it holds together
- A page keeps `{areas}`, not the words. Changing a fact lists every section, email, post, proposal and unpaid invoice it touches; only the ticked ones change.
- An approved page is its own frozen file in `$OLYMPUS_HOME/sites/`. An approved email stays; a new draft is written beside it.
- Going back makes a new version. No version is lost.
- The note of a call is never changed. Corrections sit beside it. The same call or the same form twice is one record.
- Two people on one number, or an unknown caller: the owner chooses, EDITH does not guess.
- What we wrote and no client said is marked "Not confirmed" and listed under "Before it can go live".
- A page for a business that is not a client says "Draft made for <name>, not their official site", is kept from search engines, and its form goes to the test inbox.
- Real, sample and test never mix, in lists or in money.

## Not connected
- **Publishing.** Needs a host and a domain; both are the owner's yes. The client copy (zip) opens anywhere, but its form is off until `data-to` has an address.
- **Client preview link.** The view and the comments work with the client's code on this computer. A client elsewhere cannot open it yet.
- **Phone calls.** Typed or pasted notes only. No recording, no automatic transcript.
- **The agency's name.** The page says `[Agency name]`.
- **Picture uploads** are limited to about 145 KB each: the core takes 200 KB per request.

## Remake the garden pictures
`python agency/os/sections/art/garden.py out.png 1440 1760 90 [close]` with Blender's `bpy`. Our own work, no licence needed.
