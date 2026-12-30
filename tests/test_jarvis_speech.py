"""Jarvis SOUNDS LIKE A PERSON (2026-11-18, owner: "Jarvis voice sucks, it sounds like a bot, it should sound like a person. I'm only
asking once to fix it." He picked Male, British). Node only, no browser, ~10 s:
  a. speech-text.js parses, Safari 16 safe (no lookbehind, no ?? / ?. / .at()), no console logging, no imports, no network
  b. the words a person says (speech-text.js): the owner's examples ($3,807, -$113, P&L, 25K, 6:45 PM), times, dates, money with cents
     and per month, prices read like a trader in a trade sentence, decimals, ranges, tickers and names in capitals, markdown / emoji / links
     never read, contractions; nothing left that a voice would read as a symbol or a digit
  c. the pieces a voice makes (sentences): a short first piece cut at a comma, never mid-phrase, every word kept in order
The voice itself (say.js): tests/test_say.cjs, tests/catalog/test_voice.cjs
    python -X utf8 -m tests.test_jarvis_speech
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JV = os.path.join(ROOT, "tools", "web_public", "jarvis")
RES = []


def check(name, ok, info=""):
    RES.append(bool(ok))
    print(("[PASS] " if ok else "[FAIL] ") + name + ("" if ok else f"  -> {str(info)[:700]}"), flush=True)


def read(name):
    return open(os.path.join(JV, name), encoding="utf-8").read()


# ------------------------------------------------------------------------------------------------ a. files
def part_files():
    for name in ("speech-text.js",):
        src = read(name)
        ok = subprocess.run(["node", "--check", "--input-type=module"], input=src, capture_output=True, text=True)
        check(f"a. {name} parses as an ES module", ok.returncode == 0, ok.stderr)
        check(f"a. {name}: Safari 16 safe (no lookbehind, no ?? / ?. / .at()), no console logging",
              "(?<" not in src and "??" not in src and not re.search(r"[\w)\]]\?\.[\w(\[]", src) and ".at(" not in src
              and not re.search(r"\bconsole\.(log|warn|error|info|debug)", src), name)
    st = read("speech-text.js")
    check("a. speech-text.js: no imports, no network", not re.search(r"^\s*import ", st, re.M) and "fetch(" not in st and not re.findall(r"https?://", st))



NODE = r"""
import { pathToFileURL } from 'node:url';
const dir = process.argv[2];
const imp = (f) => import(pathToFileURL(dir + '/' + f).href);
const S = await imp('speech-text.js');
const out = [];
const ck = (name, ok, info) => out.push({ name, ok: !!ok, info: ok ? '' : JSON.stringify(info === undefined ? null : info) });
const say = (t) => S.speechText(t);
const has = (t, w) => say(t).toLowerCase().indexOf(w.toLowerCase()) >= 0;
const st0 = setTimeout;
const wait = (ms) => new Promise((ok) => st0(ok, ms));

// ---------------------------------------------------------------- b. the words
ck("b. the owner's examples: $3,807, -$113, P&L, 25K, 6:45 PM", say('$3,807') === 'Three thousand eight hundred and seven dollars.' && say('-$113') === 'Minus a hundred and thirteen dollars.'
  && say('P&L') === 'P and L.' && say('25K') === 'Twenty-five K.' && say('6:45 PM') === 'Six forty-five PM.', ['$3,807', '-$113', 'P&L', '25K', '6:45 PM'].map(say));
const T1 = [['9:30 AM', 'nine thirty AM'], ['10:00 AM', 'ten AM'], ['18:00 ET', 'six PM Eastern'], ['12:00 PM', 'noon'], ['9:05', "nine oh five"], ['at 5pm', 'five PM'], ['0:00', 'midnight']];
ck('b. times read naturally (9:30 AM, 10:00 AM, 18:00 ET, noon, 9:05, 5pm, midnight)', T1.every((x) => has(x[0], x[1])), T1.map((x) => say(x[0])));
const M1 = [['$12.50', 'twelve dollars and fifty cents'], ['~$1,250/mo', 'about twelve hundred and fifty dollars a month'], ['+$213 today', 'up two hundred and thirteen dollars today'],
  ['lost -$50', 'lost fifty dollars'], ['$0.50', 'fifty cents'], ['$1', 'one dollar'], ['made $1.2k', 'twelve hundred dollars'], ['$49,192.78', 'forty-nine thousand one hundred and ninety-two dollars and seventy-eight cents'],
  ['$1,025 room', 'a thousand and twenty-five dollars'], ['49,193 dollars', 'forty-nine thousand one hundred and ninety-three dollars'], ['minus 113 dollars', 'minus a hundred and thirteen dollars'],
  ['Builder 50K $91.80', 'fifty K ninety-one dollars and eighty cents']];
ck('b. money: cents, per month, up / minus, already-worded dollars, British "and"', M1.every((x) => has(x[0], x[1])), M1.filter((x) => !has(x[0], x[1])).map((x) => [x[0], say(x[0])]));
ck('b. the trade alert: prices read like a trader (twenty-four nine fifty-five), the 50K as "fifty K"',
  say('Zlarior just went long on the 50K. Stop is at 24,955, target 25,360.') === 'Zlarior just went long on the fifty K. Stop is at twenty-four nine fifty-five, target twenty-five three sixty.',
  say('Zlarior just went long on the 50K. Stop is at 24,955, target 25,360.'));
ck('b. prices with quarters (ES at 6,812.25), never trader-style outside a trade sentence', has('ES at 6,812.25.', 'sixty-eight twelve and a quarter') && has('25,360.75 stop', 'twenty-five three sixty and three quarters')
  && has('ATLAS funded is at 24,887 dollars.', 'twenty-four thousand eight hundred and eighty-seven dollars'), [say('ES at 6,812.25.'), say('ATLAS funded is at 24,887 dollars.')]);
const N1 = [['PF 1.85', 'profit factor one point eight five'], ['up 2.5%', 'two point five percent'], ['2-4 trades/week', 'two to four trades a week'], ['8R', 'eight R'], ['the 1st', 'first'],
  ['Nov 18', 'November the eighteenth'], ['2026-11-18', 'November the eighteenth, twenty twenty-six'], ['Wed Nov 18', 'Wednesday November the eighteenth'], ['7 min ago', 'seven minutes ago'],
  ['#2', 'number two'], ['3 trades', 'three trades'], ['113 sessions', 'a hundred and thirteen sessions'], ['silent for 3.5 hours', 'three and a half hours'],
  ['long 1 MNQ at 24,955.25', 'long one M N Q at twenty-four nine fifty-five and a quarter'], ['1.5M views', 'one point five million'], ['~2.3 $/market-day', 'about two dollars and thirty cents per market-day']];
ck('b. numbers, percent, ranges, R, ordinals, dates, minutes, "number two"', N1.every((x) => has(x[0], x[1])), N1.filter((x) => !has(x[0], x[1])).map((x) => [x[0], say(x[0])]));
const W1 = [['NQ opens', 'N Q opens'], ['MFFU rules', 'M F F U rules'], ['ATLAS is funded', 'Atlas is funded'], ['ZEUS is running', 'Zeus is running'], ['Open LE START on the PC', 'Open L E Start on the P C'],
  ['edge GREEN', 'edge Green'], ['PnL today', 'P and L today'], ['max DD', 'max drawdown'], ['the VIX', 'the vix']];
ck('b. tickers and names in capitals said the way a trader says them (N Q, M F F U, Atlas, L E Start)', W1.every((x) => has(x[0], x[1])), W1.filter((x) => !has(x[0], x[1])).map((x) => [x[0], say(x[0])]));
const md = say('## Today\n**Zlarior**: $49,193 · _room_ $1,025 😀 → see https://example.com/x `code` [the Board](https://x.y)\n- ATLAS ok');
ck('b. markdown, emoji, links and code are never read; a list line becomes its own sentence', !/[#*_`😀→\[\]()]|https?:/.test(md) && /a link/.test(md) && /the Board/.test(md) && /Atlas okay\.$/.test(md), md);
const F1 = [['Best: teeth.txt', 'the teeth file'], ['4 files, notes.txt, logo.png, Proposal v2.md and more', 'four files, the notes file, the logo picture, Proposal version two and more'], ['page.py:17 still calls it', 'the page file, line seventeen still calls it'], ['Report copy.md is the same', 'Report copy is the same'], ['Price list (1).md', 'Price list, one'],
  ['Copy .env.example to .env there', 'Copy dot env dot example to dot env there'], ['MAIL_KEY is missing', 'mail key is missing'], ['1 problem(s) and 2 file(s)', 'one problem and two files'], ['the USB drive', 'the U S B drive']];
ck('b. file names are said by their name, never with a stray "Png." (2026-12-30)', F1.every((x) => has(x[0], x[1])) && !/\b(png|md|txt|py)\b/i.test(F1.map((x) => say(x[0])).join(' ')), F1.filter((x) => !has(x[0], x[1])).map((x) => [x[0], say(x[0])]));
const F2 = [['J.A.R.V.I.S. is ready.', 'Jarvis is ready.'], ['I am J.A.R.V.I.S.', "I'm Jarvis."], ['in the U.S. today', 'in the U S today'], ['from me@garden.example, today', 'me at garden dot example, today'], ['at garden.example/book now', 'at garden dot example now'], ['a1234567@x.example', 'an email address'],
  ['localhost:5432 is off', 'port five four three two on this computer is off'], ['It works: 127.0.0.1 shows it', 'this computer shows it'], ['tested with 0.180.0.', 'zero point one hundred and eighty point zero'], ['#C9CCD2 on #FFFFFF', 'light gray on white'], ['#14452F', 'dark green'], ['cd site && git status', 'cd site, then git status']];
ck('b. his name, addresses, versions, colors and this computer said the way a person says them (2026-12-30)', F2.every((x) => has(x[0], x[1])), F2.filter((x) => !has(x[0], x[1])).map((x) => [x[0], say(x[0])]));
const F4 = [['$1.00 is ¥156.', 'one dollar is a hundred and fifty-six yen'], ['£100.00 is 184.86 CAD.', 'Canadian dollars'], ['It opens in 6 hours 31 minutes.', 'six hours and thirty-one minutes'], ['11,512,500 SEK', 'Swedish kronor']];
ck('b. yen, currency codes, hours and minutes (2026-12-30)', F4.every((x) => has(x[0], x[1])), F4.filter((x) => !has(x[0], x[1])).map((x) => [x[0], say(x[0])]));
const F3 = [['2026-09 $500', 'September twenty twenty-six five hundred dollars'], ['Mon Dec 28 10:25 ET', 'Monday December the twenty-eighth at ten twenty-five Eastern'], ['7 entries to Dec 30, 2026, each', 'December the thirtieth, twenty twenty-six, each'], ['€1,000 is $1,100 (1 EUR = $1.1)', 'a thousand euros is eleven hundred dollars, one euro is one dollar and ten cents'], ['1600 × 2000 px', 'sixteen hundred by two thousand pixels'], ['5.443 kg', 'five point four four three kilograms'], ['3.2 MB', 'three point two megabytes'], ['=SUM(B2:B4)', 'the sum of B two to B four']];
ck('b. months, date and time, euros, sizes and sums (2026-12-30)', F3.every((x) => has(x[0], x[1])), F3.filter((x) => !has(x[0], x[1])).map((x) => [x[0], say(x[0])]));
const all = ['ZEUS · Wed Nov 18 · PC ok | Zlarior 50K $49,193 ($3,807 to pass) · 25K #2 $25,000 ($1,500 to pass)', 'Good morning. NQ opens at 9:30 AM ET. **Today**: 2-4 trades/week, PF 1.85, ~$1,250/mo. 😀',
  'It is 18:00 ET. I do not see a setup. The PC reported 7 min ago.', 'Room 42% · VIX 18.5 · 3x size? x=2 @ 5 & more <b>', 'On 2026-11-18 you made $1.2k. Max DD $400. Balance $49,192.78.'].map(say);
ck('b. nothing a voice would read as a symbol or a digit is left ($ % & @ # * _ ~ | < > = digits)', all.every((t) => !/[$%&@#*_~|<>=\d]/.test(t)), all);
ck('b. how a person talks: contractions ("It\'s", "don\'t"), "Yes, it is." kept whole, "However," -> "But"',
  say('It is 18:00 ET. I do not see a setup.').indexOf("It's six PM Eastern. I don't see a setup.") === 0 && say('Yes, it is.') === 'Yes, it is.' && say('However, we wait.') === 'But we wait.', [say('It is 18:00 ET. I do not see a setup.'), say('Yes, it is.')]);
ck('b. numberWords / moneyWords / priceWords / timeWords building blocks', S.numberWords(3050) === 'three thousand and fifty' && S.numberWords(101000, { a: true }) === 'a hundred and one thousand'
  && S.moneyWords(-113) === 'a hundred and thirteen dollars' && S.priceWords(25045) === 'twenty-five oh forty-five' && S.priceWords(25300) === 'twenty-five three hundred'
  && S.timeWords(18, 30) === 'six thirty PM' && S.yearWords(2026) === 'twenty twenty-six', [S.numberWords(3050), S.priceWords(25045), S.timeWords(18, 30)]);

// ---------------------------------------------------------------- c. the pieces
const long = say("Here's where you stand. Zlarior 50K: $49,193, $1,025 of room, $3,807 to pass. ATLAS funded 25K: $24,887, and today it's -$113.");
const pcs = S.sentences(long, { first: 60, max: 220 });
const words = (t) => t.toLowerCase().replace(/[^a-z' -]/g, ' ').split(/\s+/).filter(Boolean);
ck('c. pieces: the first is the first sentence or its first clause (<= 60, cut at a comma), each <= 220, every word kept in order',
  pcs.length >= 3 && pcs[0].length <= 60 && pcs.every((p) => p.length <= 220) && JSON.stringify(words(pcs.join(' '))) === JSON.stringify(words(long)), pcs);
const p2 = S.sentences('Zlarior fifty K eval is at forty-nine thousand one hundred and ninety-three dollars, three thousand eight hundred and seven dollars to pass.', { first: 60 });
ck('c. a long first sentence is cut at its comma, never in the middle of a phrase', p2.length === 2 && /dollars,$/.test(p2[0]) && /^three thousand/.test(p2[1]), p2);
ck('c. a tiny piece rides with the next ("Yes." + the sentence); a single short line stays whole', S.sentences('Yes. The PC checked in just now.').length === 1 && S.sentences('Voice on.').join('|') === 'Voice on.', S.sentences('Yes. The PC checked in just now.'));

console.log(JSON.stringify(out));
"""


def part_node(tmp):
    script = os.path.join(tmp, "speech.mjs")
    with open(script, "w", encoding="utf-8") as f:
        f.write(NODE)
    r = subprocess.run(["node", script, JV], capture_output=True, text=True, timeout=120)
    try:
        rows = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        check("b-c. the node checks run", False, (r.stderr or r.stdout)[-1500:])
        return
    for row in rows:
        check(row["name"], row["ok"], row["info"])


def main():
    part_files()
    with tempfile.TemporaryDirectory(prefix="le_jarvis_speech_") as tmp:
        part_node(tmp)
    n = sum(RES)
    print(f"\njarvis speech: {n}/{len(RES)} " + ("ALL PASS" if n == len(RES) else "FAILED"))
    return 0 if n == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
