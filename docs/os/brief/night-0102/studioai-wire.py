#!/usr/bin/env python3
"""THE WRITER, WHAT IS STILL TO WIRE (STUDIOAI, 2027-01-02, second part). The 36 places of the first part are in the join since 2f858aa9. This adds the words of the newer pages to BRAIN's front.js, so that "make an agenda", "make a sudoku", "make name tags for 20 people", "open my sudoku" reach the workshop and not the chat.
   python docs/os/brief/night-0102/studioai-wire.py [ROOT]     after merging night-0102-studioai; a second run changes nothing. Then: NODE_PATH=$(npm root -g) node tests/studioai/wired.cjs
"""
import os, sys
ROOT = os.path.join(sys.argv[1] if len(sys.argv) > 1 else '.', 'tools/web_public/jarvis'); P = os.path.join(ROOT, 'front.js')
# [what it is, the end of the list as it stands, the same place, the words to put in between]
STEPS = [
    ['words that mean: make it', '|(?:monthly|printable|blank|wall|one page) calendars?|calendars? for', ')";', r'''|su ?dokus?|mazes?|labyrinths?|(?:name|price|gift|luggage) tags?|raffle tickets?|labels?|bookmarks?|(?:voice ?mail|answering machine) (?:greetings?|messages?)|(?:out of office|vacation|auto) (?:repl(?:y|ies)|messages?)|(?:complaint|review) (?:repl(?:y|ies)|responses?|answers?)|(?:repl(?:y|ies)|responses?) to an? (?:angry|unhappy|upset|bad|rude|negative|one star)|obituar(?:y|ies)|vows?|(?:birthday|anniversary|get well|congratulations?|christmas|holiday|new year'?s?) (?:messages?|wish(?:es)?|notes?|texts?|greetings?)|one[- ]?pagers?|(?:company|business) profiles?|(?:media|press|welcome) kits?|(?:welcome|onboarding) pack(?:et|age)s?|(?:website|creative|design|project|client|marketing|logo) briefs?|(?:care|maintenance|service|website) packages?|objections?|(?:payment|invoice|overdue) (?:reminders?|notices?)|review requests?|(?:messages?|texts?) asking for (?:an? )?(?:google )?(?:reviews?|testimonials?|referrals?)|referral (?:messages?|texts?|programs?|requests?)|signatures?|thank[- ]you (?:messages?|texts?)|side hustles?'''],
    ['words that mean: open it', '|flash ?card|letter|poem|song|script|price list', '|made things?|', r'''|sudoku|maze|agenda|minutes|waiver|permission slip|seating chart|bucket list|goal sheet|vision board|order form|intake form|(?:baby ?)?sitter sheet|emergency (?:contact )?list|(?:reading|mileage|sleep|maintenance) log|place card|name tag|price tag|label|bookmark|loyalty card|voicemail greeting|obituary|wedding vow|swot analysis|one[- ]?pager|company profile|media kit|welcome packet|brief|care plan|maintenance plan|marketing plan|launch plan|project plan|payment reminder|review request|referral program|calculator'''],
]
s = open(P, encoding='utf-8').read(); done, bad = 0, []
if 'the writer is wired in' not in open(os.path.join(ROOT, 'studio/index.js'), encoding='utf-8').read(): print('the first part is missing here: take the join 2f858aa9 or later'); sys.exit(1)
for name, a, z, new in STEPS:
    if a + new + z in s: done += 1
    elif s.count(a + z) == 1: s = s.replace(a + z, a + new + z); done += 1
    else: bad.append(name)
open(P, 'w', encoding='utf-8', newline='\n').write(s); print(f'{done} of {len(STEPS)} places wired'); [print('  not found:', b) for b in bad]; sys.exit(1 if bad else 0)
