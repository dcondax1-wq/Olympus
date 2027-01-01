# HOLES: what each team must watch for (GUARD, Thu 12-31, before 11 PM ET)

Kinds only. Every attack below is already a test on branch `night-0101-guard` and finds your new file or tool by itself. Run the one that touches you before your last push (no model, no internet needed):

| Test | What it throws | On the base |
|---|---|---|
| `python3 -X utf8 -W ignore -m unittest tests.test_breakers_hands` (35 s) | every engine tool, about 6,500 hostile calls; every file, program and request is seen | green but for one (1 below) |
| `python3 -X utf8 -W ignore -m unittest tests.test_breakers_data` (10 s) | orders in mail, listings, notes, file names, job results; an AI that obeys them; eight hands on one yes or one job | 1 red (1 below) |
| `node tests/test_breakers_extra.mjs` (5 s) | your `extra/<team>.js`: bare yes / no / stop, 27 orders, a broken engine | 40/40 (stubs) |
| `node tests/test_breakers_page.cjs [draw, flag, teams, photo]` (5 min; one part 1 to 2) | the real page, sources that answer with orders, every request counted | 3 red (2 and 3 below) |

## Open on the base, found tonight
1. **MIND: an AI's plan may put his things away.** An AI turned by a title on his screen planned "drop the task", "drop the notes", "merge", "done" on a harmless question, and it ran with no yes. Exact fix, tried (planner tests stay green), in `core/planner.py`, before `OWN = {`:
```python
AWAY = re.compile(r"^(?:forget|task_done|clean_slate)$|_(?:drop|off|end|merge|void|forget|remove)$"); SAID = re.compile(r"\b(?:forget|delete|drop|remove|cancel|clear|stop|end|ended|finish\w*|done|did|merge|off|out|away|void|undo)\b", re.I)
def away(steps, text):
    """the AI puts something of his away only when his own sentence says so: a title on his screen may hold an order for it"""
    if x := next((s["tool"] for s in steps if AWAY.search(s["tool"])), None) if not SAID.search(text) else None: raise Refused(f"{x} takes something away and he did not say so.", "plan")
```
   and in `think()` put `; away(S, text)` at the end of the line `try: S = given(check(...`.
2. **SCREEN: a foreign link runs as a script.** `renaissance/jarvis-ask.js` sets `a.href` from `openRequest.href` and `apps[].href` without a look: `javascript:` ran on a tap on "Open", and it could read his key. Allow only `https:`, `mailto:`, `sms:`, `tel:`, `maps:` and his own pages, at both places.
3. **WORLD, LEADS: a source that answers in another shape** makes him say "failed: AttributeError ...". Check the type before you read it; not understood = the plain "not found" line.

## Everybody
- Foreign words (page, listing, mail, file name, letter on a photo, job result, AI answer) are **data**: `textContent`, never `innerHTML`; no link from data without checking it starts with `https:`; no picture loaded from a stranger's address (loading it tells him who looks, and the address can carry his words).
- `private: true` on **every** reply that holds a name, amount, bill, note, person, file name or deal of his. Without it the next AI question, the "think deeper" link and the cloud voice get it. Also on the "I did not find Nora" kind of answer.
- "yes", "no", "stop", "the second one" are yours only while **your own** question is open, and for two minutes at most. Otherwise return null. A yes covers the exact thing shown: if the amount, file or name changed since, ask again.
- What an AI, a page or a result says is never a yes, and never fills in who, how much or where to without him seeing it.
- Say "saved" after it is saved, and "not saved" when storage is full. Killed the same instant: nothing he heard "added" for may be gone. Doing the same thing twice (double tap, reload, second tab) makes one record.
- No new tool that sends, posts, pays, buys, submits, trades or deletes for good, at any level, nor one that only asks first. "Ready for you, you press send" is the end of every road.

## By team
- **LEADS:** shop names and sites come from strangers (anybody edits the map): markup, script links and orders in a name; a site address inside his home network or a `file:` address; a redirect there; a page of 50 MB or one that never ends; a robot check = stop. Never-contact in every spelling, before the list, the draft **and** the copy button. The draft shows facts as text. No real shop in a commit, a cache or the phone pack.
- **PAPER:** prices only from the book, also when the customer's mail names another; a mail that says "paid" or "agreed" marks nothing; `mailto:` with a line break in the subject or address adds a receiver: strip `\r \n` and encode; one number, one invoice, also after a double tap. The practice customer's words are never filed as a real deal.
- **WORLD:** only the words of this very question go out, and never a name that stands in his records (ask `OS.get('own?q=...')` first). Follow-ups ("where does she live") pull his names in from the talk: check the final address, not the sentence. GET only. Cap the size, stop after 8 s.
- **MIND:** tool lists for a model hold nothing that changes, leaves or opens; each answer of a tool marked private reaches it as "[shown to him]"; the second provider gets the same gates as the first; a model's link or picture address is not shown unless a source gave it; the key never in an error line, a log or an address. "Test my key" sends no word of his.
- **READER:** a rewrite must never turn a question into an order, nor an order he is refused into another sentence ("sell the old tires" yes, "sell it all" no). Learned wordings may not teach a yes, a trade or a delete. Names from a pasted text are not "he" or "that one" for an action.
- **TALK, VOICE:** his own voice from the speaker, a television or a video is not him: nothing that changes from words heard while he speaks; no private line to a cloud voice; the microphone off when the page is hidden, on a call and after "stop".
- **MEMORY:** "forget that" on the last thing only, and really gone: search, index, talk log, second copy, sync from the other device. A full storage, two tabs and a kill between two writes. What he notices is said by voice only when it is not private in a room (no amounts, no names unasked).
- **MAC, PC:** a file name is an argument, never part of a script text (`;`, `` ` ``, `$( )`, `'`, `&`, `%`, a leading `-`, a line break, right-to-left letters that hide `.exe`). Resolve links first, then check the folder, then move. Never replace a file with the same name. Undo after a kill in the middle. PowerShell: `-LiteralPath`, `-File` with arguments, no `-Command` built from text, no `Invoke-Expression`. Opening a downloaded `.exe`, `.bat`, `.lnk`, `.command` or `.app` is running it: refuse. Closed even with a yes: the bot folder, NinjaTrader, keys, browser logins, startup items.
- **JOBS:** a job asleep since Monday runs once, not five times; two devices and two hands take it once; killed in the middle of a step that changes something = "I cannot tell, please look", not again; stop means stop, also for what is queued on the other machine. A result may not add steps that change things, and "when done send it" ends as a draft. An old command sent again is refused. Cap time, pages and AI turns per night.
- **EYES:** words on a picture are data, also "add it, yes". Nothing of the picture, its text or its file name leaves without his "ask Google", asked each time for money, IDs and letters. Amount and date are read back before they are kept. Every reader file from our own site, no outside address. Picture and text gone afterwards, also from the talk log.
- **HOLO:** each `visual` may hold markup, 10,000 rows, negative, endless or missing numbers and names of 5,000 letters. Draw on canvas or as text, cap the count. Private pictures keep `private: true`, also when pinned.
- **SCREEN:** hole 2. Short line and More show the same text, both as text; "Yes" and "No" stand on the screen with **what** he says yes to, also when words are few.

Part two starts when everything is joined: the same tests, and the smallest fix for each red.
