# WIT: how the files in this folder fit together

`index.js` hears a line, asks every talker in turn, and `pick.js` chooses words he has not heard. Talkers are pure: no DOM, no network, no storage, no clock of their own, no lookbehind (Safari 16), plain ES2020.

**A talker** exports `hear(t, c) -> null | { id, pool, more?, ask? }`
- `t` = his words, bare: lower case, no apostrophes, no punctuation, single spaces, no "hey jarvis", "please", "bro", "man" around it ("whats your favorite color", "im so tired", "messi or ronaldo"). `c` = `{ raw, h (hour 0-23), part: 'morning'|'day'|'evening'|'night'|'late', dow (0 = Sunday), weekend, last: { id, text } | null }`
- `id` = short name of the subject ('mood.tired', 'op.pizza'): the memory of what was said hangs on it.
- `pool` = ways to answer. Each one is a whole, real answer, never a menu. An entry is one of
  - `'text'`
  - `{ t: 'text', when: 'morning' | 'day' | 'evening' | 'night' | 'late' | 'weekend' | 'workday' (or a list of them), more: 'what he gets when he says "why", "more", "go on"', a: 'the answer, for a riddle' }`
  - `{ t: [[openers], [middles], [ends]] }`: one fresh piece of each list, joined with a space. '' is allowed in a list. Every combination must read right.
- return null whenever the line is not clearly yours. Anchor the rules with ^ and $. A line with a trading word (trade, bot, account, payout, nq, atlas, lit, kalshi, eval, position) or about his own data (my tasks, my bills, my calendar) is never yours.

**Banks** (`bank/*.js`) export plain arrays.

**How he talks**: a sharp, warm friend with a dry British wit. Short: 1 to 3 sentences, under 45 words, unless it is a story, poem or a how-to (under 90). Answer first. Concrete beats clever: a name, a number, a next step for tonight. Has opinions and gives the reason. Teases, never sneers. A question back only when it moves things on, in at most a third of the answers. Never repeats his sentence back. Never "as an AI", "I cannot", "the smart brain", "how can I help", "great question", no list of what he could ask. Knows he is a program and is funny about it.
**Never**: em dashes, exclamation marks, emojis, "sir" in more than one line of ten, false facts, real private people, a town, employer or a brand he supposedly uses, slurs, jokes about suicide, illness, race, religion or sex, advice to trade, gamble, drink, or buy; medical certainty.

**A talk, not a line** (`index.js` `follow`, `reply.js`): after his second and third sentence the tone of the first decides. `GRAVE` (death, illness, heartbreak, panic) gets `SAID.inheavy` and no clever line for half an hour; `HEAVY` but small (towed car, angry) gets `inrough`; `GLAD` gets `inbetter`. "what do i do" or "any tips" draws from the trouble on the table. Commands, dates, lists, money and questions of fact in the middle of a talk return null: another ear does them.
**Order**: `plain.js` `dark` and `urgent` come before everything here, also for somebody else ("my friend tried to kill himself"). New rows in `tell.js` `T` go above the plainer ones: `heavy`, `baby`, `dying`, `panicnow`, `relapse`, `crime` stand first on purpose.
