#!/usr/bin/env python3
"""THE WRITER, WHAT IS STILL TO WIRE (STUDIOAI, 2027-01-02, second part). The 36 places of the first part are in the join since 2f858aa9. This adds the words of the newer pages to BRAIN's front.js, so that "make an agenda", "make a sudoku", "make name tags for 20 people", "open my sudoku" reach the workshop and not the chat.
   python docs/os/brief/night-0102/studioai-wire.py [ROOT]     after merging night-0102-studioai; a second run changes nothing, and it also brings the words of an earlier run up to date. Then: NODE_PATH=$(npm root -g) node tests/studioai/wired.cjs
"""
import os, sys
ROOT = os.path.join(sys.argv[1] if len(sys.argv) > 1 else '.', 'tools/web_public/jarvis'); P = os.path.join(ROOT, 'front.js')
# [what it is, the end of the list as it stands, the same place, the words to put in between]
STEPS = [
    ['words that mean: make it', '|(?:monthly|printable|blank|wall|one page) calendars?|calendars? for', ')";', r'''|su ?dokus?|mazes?|labyrinths?|(?:name|price|gift|luggage) tags?|raffle tickets?|labels?|bookmarks?|(?:voice ?mail|answering machine) (?:greetings?|messages?)|(?:out of office|vacation|auto) (?:repl(?:y|ies)|messages?)|(?:complaint|review) (?:repl(?:y|ies)|responses?|answers?)|(?:repl(?:y|ies)|responses?) to an? (?:angry|unhappy|upset|bad|rude|negative|one star)|obituar(?:y|ies)|vows?|(?:birthday|anniversary|get well|congratulations?|christmas|holiday|new year'?s?) (?:messages?|wish(?:es)?|notes?|texts?|greetings?)|one[- ]?pagers?|(?:company|business) profiles?|(?:media|press|welcome) kits?|(?:welcome|onboarding) pack(?:et|age)s?|(?:website|creative|design|project|client|marketing|logo) briefs?|(?:care|maintenance|service|website) packages?|objections?|(?:payment|invoice|overdue) (?:reminders?|notices?)|review requests?|(?:messages?|texts?) asking for (?:an? )?(?:google )?(?:reviews?|testimonials?|referrals?)|referral (?:messages?|texts?|programs?|requests?)|signatures?|thank[- ]you (?:messages?|texts?)|side hustles?|signs?|(?:science |kitchen |easy )*experiments?|science (?:fair )?projects?|(?:card |coin |easy )?magic tricks?|(?:easy |paper |kids )?crafts?|paper (?:air ?)?planes?|phrase ?books?|(?:list of )?(?:italian|spanish|french|german|portuguese) (?:phrases|sentences)|petitions?|donation forms?|(?:moving|new address|change of address) (?:announcements?|notices?|cards?)|(?:list of )?questions for a first date'''],
    ['words that mean: open it', '|flash ?card|letter|poem|song|script|price list', '|made things?|', r'''|sudoku|maze|agenda|minutes|waiver|permission slip|seating chart|bucket list|goal sheet|vision board|order form|intake form|(?:baby ?)?sitter sheet|emergency (?:contact )?list|(?:reading|mileage|sleep|maintenance) log|place card|name tag|price tag|label|bookmark|loyalty card|voicemail greeting|obituary|wedding vow|swot analysis|one[- ]?pager|company profile|media kit|welcome packet|brief|care plan|maintenance plan|marketing plan|launch plan|project plan|payment reminder|review request|referral program|calculator|sign|experiment|magic trick|phrase ?book|petition|donation form|moving announcement'''],
]
s = open(P, encoding='utf-8').read(); done, bad = 0, []
if 'the writer is wired in' not in open(os.path.join(ROOT, 'studio/index.js'), encoding='utf-8').read(): print('the first part is missing here: take the join 2f858aa9 or later'); sys.exit(1)
for name, a, z, new in STEPS:
    i = s.find(a); j = s.find(z, i + len(a)) if i >= 0 else -1; mid = s[i + len(a):j] if j >= 0 else None      # empty: never wired; my own first words: an earlier version of this script ran
    if s.count(a) == 1 and mid is not None and (mid in ('', new) or mid.startswith(new[:7])): s = s[:i + len(a)] + new + s[j:]; done += 1
    else: bad.append(name)
open(P, 'w', encoding='utf-8', newline='\n').write(s); # finds in STUDIO's spoken.js: "change the phone number to 555 0142" became a price ($0142), "change the full groom to 85" wrote "is $85" over the name. A line STUDIO has changed meanwhile is left alone.
n = 0
FINDS = [
    [r'!/\b(?:headline|title|text|font|letters?|space|section|part|page|site|picture|photo|button|it|this|that|version|look)\b/i.test(m[1])', r'!/\b(?:phone|number|call|address|zip|year|\d{3,}|headline|title|text|font|letters?|space|section|part|page|site|picture|photo|button|it|this|that|version|look)\b/i.test(m[1])'],
    [r'''(.{3,30}?)(?: is| are|'s| costs?)? \$?(\d{1,5})(?: ?(?:bucks|dollars))?$/i.exec(t))) { const w =''', r'''(.{3,30}?)(?: is| are|'s| costs?)? \$?(\d{1,5})(?: ?(?:bucks|dollars))?$/i.exec(t)) && !/^(?:change|make|set|put|raise|lower|replace|swap|move|add|remove) /i.test(m[1])) { const w ='''],
    [r'''(.{3,40}?) (?:to |at |for |cost )?\$? ?(\d[\d,]{1,6})(?: ?(?:bucks|dollars))?$/i.exec(t)) && !/''', r'''(.{3,40}?) (?:to |at |for |cost )?\$? ?(\d[\d,]{0,6}(?:\.\d\d)?)(?: ?(?:bucks|dollars))?$/i.exec(t)) && (m[2].length > 1 || JSON.stringify([K.C.more, K.C.svc]).toLowerCase().includes(`"${m[1].toLowerCase()}"`)) && !/'''],      # "change the latte to 5"
    [r'''if (a === s0.pack && !NAMED[m[2].toLowerCase()]) return { do: 'trade',''', r'''if (a === s0.pack && (c && c !== s0.pack || /\b(?:company|business|service|shop|studio|store|bar|truck|place)$/i.test(m[2])) && !NAMED[m[2].toLowerCase()]) return { do: 'trade','''],      # "change espresso to ristretto" rebuilt the whole site for another trade
    [r'''|note|show)(?: in| on there| somewhere| on (?:the (?:site|page)|it))?(?: that)? ((?:we|they|i|he|she)''', r'''|note|show)(?: in| on there| somewhere| on (?:the (?:site|page)|it))?(?: that)? (?!(?:we|they|i|he|she) (?:instead|not|or)\b)((?:we|they|i|he|she)'''],      # "say I instead of we" wrote that very line on the page
]
MORE = [
    [r'''K.label = (id) => label(id, K); const p = spoken(text, s, K); if (!p) return edit(s, text, K);''', r'''K.label = (id) => label(id, K); text = String(text).replace(/^((?:we|i|they) )(?:also )?do not (?!only\b)/i, "$1don't ").replace(/^(?:change|set) (?:the |our |my )?service areas? to (?=\S)/i, 'we serve '); const two = /^(my name is [\p{L}'.-]+(?: [\p{L}'.-]+)?) and (i .{4,})$/iu.exec(text), p = two ? { chain: [two[1], two[2]] } : spoken(text, s, K); if (!p) return edit(s, text, K);'''],      # "i do not do electrical" wrote "Not do electrical" on his page as a service
]
# the invoice and the agreement (PAPERS): "they already paid 200" and "he has not paid yet" both made a PAID receipt out of an open invoice; "the client is called Ana Reed" printed "called Ana Reed"
MONEY = [
    ["function changeInvoice(spec, text) {\n", r'''function changeInvoice(spec, text) {
  text = String(text).replace(/\b((?:client|customer|business|company|shop)(?:['\u2019]s name)? is) (?:called|named) /i, '$1 ').replace(/^(?:(?:they|you|he|she) (?:can )?|please )?pay (?:me )?(?:by|with|via|through) (?=\S)/i, 'the payment is ');
'''],
    [r'''if (/\b(?:is |was |mark (?:it )?)?paid\b/.test(t) && t.split(' ').length < 6) {''', r'''const part = /\bpaid\b/.test(t) && !/\b(?:not|never|until|unless|when|if|once|will)\b|n['\u2019]t\b/.test(t) && (/\b(half)\b/.exec(t) || /(\d+(?:\.\d+)?)/.exec(t)); if (part && !(total(s) > 0 && +part[1] >= total(s))) { s.fill = { ...s.fill, pay: [(s.fill || {}).pay, `Already paid: ${part[1] === 'half' ? 'half' : usd2(+part[1])}, to be taken off the total.`].filter(Boolean).join(' ') }; return ok(`${part[1] === 'half' ? 'Half' : usd2(+part[1])} already paid is noted below the total. It stays an open ${s.doc}`); }
  if ((m = /^(?:change|make|set|raise|lower|put) (?:the )?(.{3,40}?) (?:to|at) \$?(\d+(?:\.\d+)?)(?: dollars| bucks)?$/.exec(t))) { const i = s.items.findIndex((x) => x[0].toLowerCase().includes(m[1])); if (i >= 0) { s.items[i][2] = +m[2]; s.some = true; return ok(`${s.items[i][0]}: ${usd2(s.items[i][1] * m[2])}`); } }
  if (/\b(?:is |was |mark (?:it )?)?paid\b/.test(t) && !/\b(?:not|never|until|unless|when|if|once|will)\b|n['\u2019]t\b/.test(t) && t.split(' ').length < 6) {'''],
]
DEAL = [
    ["function changeDeal(spec, text) { const t = plain(text),", r'''function changeDeal(spec, text) { text = String(text).replace(/^(?:the |my )?(?:client|customer)(?:['\u2019]s name)? is (?:called |named )?(?=[A-Z])/i, 'it is for ').replace(/^((?:my|the|our) (?:business|company|shop)) is (?:called|named) /i, 'my business is ').replace(/^half now\b.*$/i, 'half up front'); const t = plain(text),'''],
]
for f, L in (('site/spoken.js', FINDS), ('site/index.js', MORE), ('kinds/money.js', MONEY), ('kinds/words.js', DEAL)):
    Q = os.path.join(ROOT, 'studio', f); q = q0 = open(Q, encoding='utf-8').read()
    for a, b in L:
        if q.count(a) == 1 and b not in q: q = q.replace(a, b); n += 1
    if q != q0: open(Q, 'w', encoding='utf-8', newline='\n').write(q)
if n: print(f'{n} small fixes in studio/site and studio/kinds')
print(f'{done} of {len(STEPS)} places wired'); [print('  not found:', b) for b in bad]; sys.exit(1 if bad else 0)
