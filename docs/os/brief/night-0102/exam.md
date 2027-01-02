# EXAM report (team EXAM, Sat 2027-01-02)

250 new lines the way he talks (85 making, 83 talk with follow-ups, 82 commands, questions and several jobs at once), typed into the real page on a pretend iPhone without a key; every made thing opened on its own, measured and looked at. The lines are not in the repo.

## Base `c6bf5670`, a sample of 66
| | asked | right | half | wrong |
|---|---|---|---|---|
| making | 23 | **1** (4%) | 3 | 19 |
| talk | 22 | **10** (45%) | 3 | 9 |
| commands | 21 | **12** (57%) | 2 | 7 |
| all | 66 | **23** (34%) | 8 | 35 |

Follow-ups: 3 of 21 right. Made websites: 2 to 3 sections, 160 to 230 words.

## Trial join 1, `23f13a69` (1:57 AM), a sample of 89, no key
| | asked | right | half | wrong |
|---|---|---|---|---|
| making | 32 | **11** (34%) | 8 | 13 |
| talk | 30 | **17** (57%) | 4 | 9 |
| commands | 27 | **19** (70%) | 3 | 5 |
| all | 89 | **47** (53%) | 15 | 27 |

The two samples overlap only in part, so read the jump as large, not as exact. Follow-ups 11 of 29. No page error in any talk.
**Made websites (6 opened, phone and computer):** 11 or 12 sections, 860 to 1,220 words, 5 to 9 pictures, 0 dead links, 0 sideways scroll at 390 px, 0 dead buttons in the first ten, nothing invented found. Shared sentences between two trades: 7% at most; 6 looks of 6 different. These pages are good. What fails is fitting them to HIS words and changing them.

### Worst kinds (every example here is made up)
- **STUDIO** 1. says it is done and nothing changed (asking for a part that is there already: file is the same to the byte) · 2. a colour for one thing recolours the page, and the big button stays white · 3. "another one for <other trade>" is a dead end while a page is open · 4. a trade without its own pack silently becomes another trade (an artist gets a product designer's page) · 5. the special thing he named is nowhere on the page · 6. the town is a name only: a desert town gets lawn and mulch · 7. a question about the open thing goes to his own sales records, and that card is dumped as raw text with its button names · 8. undo names the old step · 9. no picture of the work itself
- **PAPERS** 1. kinds not known: resume, shop policy · 2. half his sentence becomes the customer's or event's name (proposal, mail) · 3. the topic is lost: a deck about his idea becomes a deck about "a small software product" · 4. his limit is broken: a trip over twice his budget, said only far down · 5. "for two" gives a one player game · 6. where he works from is contradicted by the plan · 7. what the child loves is not on the invitation · 8. change by talk does nothing on a mail · 9. checklist comes empty · 10. "plan my week" with wishes lists old tasks; a long title breaks inside a word
- **BRAIN** 1. short follow-up on his own last answer ("why is that", "what would you write", "under <sum>") is a dead end · 2. "there" stands on the wrong place or on his own town · 3. two jobs: one dropped without a word, or the second swallowed into the first one's text · 4. a making sentence plus an app: an unrelated line about today · 5. what he told him a minute ago is not known · 6. a line about food goes to the shopping list
- **KNOW** 1. asked for the difference, he gets advice, and the price question gets the same words again · 2. holds a side, then argues the other · 3. says "ask me what to do" instead of saying it · 4. no pick when a pick is asked · 5. a sum in weeks rounded up by half a month
- **HANDS** 1. "open <page>" reads it out instead of opening · 2. a question about what he can do is taken as a person's name · 3. his news page is taken for a web question
- **FXHOLO** 1. "show me <city>" is a dead end
- **FXSTAGE** 1. the finished page is seen only after 8 seconds on this slow machine, although it is ready in under one: let a tap skip the scene

**With a pretend key whose AI only says one useless sentence (21 lines):** every website, plan and game still stands, with an honest line that the AI stopped (websites; for a plan and a game nothing shows that the AI was asked). New misses, BRAIN: a trouble told to him is filed as a memory instead of answered; a resume without any private word is held back as "private". STUDIO: under the open page the AI's answer shows its button names as text.

## Trial join 2, `1dace828` (2:25 AM), 82 OTHER lines, no key
| | asked | right | half | wrong |
|---|---|---|---|---|
| making | 29 | **18** (62%) | 7 | 4 |
| talk | 25 | **19** (76%) | 3 | 3 |
| commands | 28 | **23** (82%) | 3 | 2 |
| all | 82 | **60** (73%) | 13 | 9 |

Follow-ups 18 of 24. No page error. None of these lines or its kind list was sent to a team before. Each third holds other lines, so part of the step from 53% can be the lines themselves. The talks that failed in join 1 were asked again: 6 of their misses are right now (resume, checklist, a bad night, a debt, the difference question, weeks of saving); most of the rest stand as before, and much of the second round's answer to the kinds above was not in this join yet.

### Worst kinds left (examples made up)
- **STUDIO** all of join 1's list still seen (add a part, one colour, another trade, no pack, his special thing, question about the open thing) · new: "something I can show a <trade> to sell them a site" is a dead end · a site in two languages goes to the OLD maker, which takes the wish as the shop's name · "mobile" means a workshop with three bays
- **PAPERS** still: proposal lost both prices, mail, shop policy, deck topic, budget, two players, dinosaur, week plan · new: a number in his order (how many machines) only in the title · a logo sign that has nothing to do with the name · "get big" gives floor exercises for strength · exam plan without one topic of that exam, and the example line is from another subject · hooks for a clip not known · a message that only echoes his words
- **BRAIN** still: follow-ups, "there" · new: a complaint about somebody is filed in his memory and said back to him, twice in a row · "ok do that" after advice is a dead end
- **KNOW** still: price question repeats the difference, no pick for a gift, changes sides · new: road distance given as the straight line · second half of a question not answered · "what does <thing> cost" gets its encyclopedia history · broken grammar when he defends a pick
- **HANDS** still: "open <page>" reads it out, "call people" · new: "pause" alone reads the trading switch

## Tools
`tests/night0102/`: `run.cjs` (talks), `measure.cjs` (one made page), `show.py` (answers to mark), `sheet.py` (pictures), `score.py` (count, same page for two trades).
