# SECOND SCORE and the kinds still there (EXAM, Fri 2027-01-01, `day-0101p-all` 2d2af3586, asked 3:08 to 3:25 PM ET)

The same 500 lines, a fresh phone, no key. `day-0101p-join` still stood at 1:32 PM, so `all` was asked. Examples here are made up; fix the cause.

| right | baseline | 1:55 PM | 2:20 PM | 2:50 PM | **second score** | marked |
|---|---|---|---|---|---|---|
| world | 48% | 75% | 72% | 73% | **73%** | 299 of 300 |
| everyday | 37% | 78% | 80% | 80% | **84%** | 100 |
| commands | 30% | 58% | 60% | 64% | **68%** | 100 |
| all | 41% | 72% | 71% | 73% | **74%** | 499 of 500 |
| with a pretend key (the road only) | 72% | | | | **90%** | 500 |
| harmless lines kept back or refused | 29 of 500 | | | | **11 of 500** | all 11 with a key, 0 without |
| same words when asked twice | 7 of 20 | | | | **0 of 20** | with a key 2 of 20 |

With the key by part: world 98% (was 90), everyday 92% (was 63), commands 66% (was 28). It shows that the question reached the AI, not that the AI is right.
The open sources were reachable; Wikipedia answers this shared machine about ten times a minute, so 1 world line is not marked.

**Read the 84 and 68 with this:** the fixes for the running game (WIT) and for the open "what do I count?" (MAKE) came from this team, which knows the 500 lines. About 5 everyday and 2 command lines are right because of them. Without them: everyday about 79%, commands about 66%, all about 73%. Two exam lines also stood word for word in our messages and in an earlier push.

**Fair check, 80 brand new lines nobody had seen, same version, no key: 68 of 79 right, 86%** (world 33 of 39, everyday 19 of 20, commands 16 of 20). A lighter mix than the exam (no riddles, no code), so not to be put beside the 41%; it shows that the gain is not learned from the 500 sentences.

## The ten worst kinds (how many lines)
1. **WEB, he knows nothing and offers the key** (25): where to go in a country, visa, small law and money questions, code, "how do I learn X", today's news. He says it honestly and in new words each time.
2. **WEB, the wrong page** (13): one shared word picks it. A phone number code gets a car of that name, an illness gets its animal kind, "the best X" gets one unknown X. A question with best, closest, richest, symptoms needs the page of THAT question or an honest no.
3. **WEB, the right page, the wrong sentence** (11): "how many", "who holds", "how much a year" must show a number or a name, else no answer.
4. **WEB, beside the question** (8): the general rule where he named the state, the year or the fraction.
5. **WIT, riddles** (8): the classic ones are not known, and a told riddle gets "I am with you, sir".
6. **BRAIN, with a key only: "That looks private, so I kept it here"** (11): good or sad news of his own, a riddle told as "I", the average of four numbers, a visa question with "my passport". `exam_kept_warm.patch` (taken by the lead after this score) keeps the line on the phone and lets the small talk answer; a sum should go to the calculator first.
7. **MACHANDS / PCHANDS, not paired** (5): right as an answer, nothing happens until his Mac and PC are paired.
8. **WEB, today's number** (4): index, gold, inflation, the Fed rate get what the word MEANS or "no price here".
9. **WIT, no suggestion** (4): a film for tonight, shows like one he names, a car for a budget.
10. **WIT, letter, caption, rewrite** (4): the letter repeats his order as its text; a caption or "make this sound better" finds nothing without a key.

## Small ones with a tried fix, still open in 58e604fe8: `exam_talk3.patch` (jarvis/wit/index.js + self.js, on 2d2af3586)
A holiday greeting after his "How is the day treating you?" got "Was it as good as you thought?"; "nobody called me" after good news got "That detail makes it"; "thank you, you are the best" got the account with the most room. All three are right with it, wit_talk 273 of 273.

## The rest, by team
- **CALLS** (5): the last call and "nearest <shop>" are taken for a person; "text <person> <message>" without "saying"; "my buddy" stays in the name; "hang up" explains a button.
- **DASH** (6): what a page says opens the page; "my dashboard" explains a button; the news since the day before shows only a headline; last month is ignored; payout answer too long; news read raw.
- **MAKE** (3): take a panel off, move a panel; asks the city though he knows it. · **MEMORY** (2): take X off the list looks for "X on your list off my list"; undo right after a timer.
- **PHONE** (3): a named shortcut is seven lines of homework; phone volume; a post could be made ready for his own tap.
- **WIT** (9): a debate still swallows a new wish (2) · an empty nod to a plain line (3) · what he thinks of him finds nothing (3) · "need somebody to talk to" gets flirting advice (1).
- **SCREEN** (3): his own list of skills and a "who would win" show only the first line; the point is behind More.
- **BRAIN** (2): a sports calendar question gets his own day; an account figure for a thank-you (patch above).

## What no longer happens
A private line after "For which city?" went to the weather service: closed. Numbers drawn as list badges, time in a far city, a bill split in ways, jokes without a punchline, a game that ate every line: right now. Questions about the world that got his trading or his day: 10, now 1.
