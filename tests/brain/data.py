"""JARVIS's practice: the sentences he learns from, by hand (hand_*.txt) and by pattern (patterns.txt), with typos, speech slips and half sentences. All names are invented.
    python3 tests/brain/data.py            counts, and what was left out because it was too near an exam line
A line of the exam, or one that shares 6 words in 10 with it, is never trained on. Held back: a fifth of the hand lines, and a fifth of the PATTERNS (every sentence of them)."""
import collections, glob, hashlib, pathlib, random, re
HERE = pathlib.Path(__file__).resolve().parent; SLOT = re.compile(r"\{(\w):([^}]*)\}")
def strip(s): return SLOT.sub(lambda m: m[2], s)
def norm(s):
    s = re.sub(r"[’'`]", "", s.lower()); s = re.sub(r"(\d),(?=\d{3}\b)", r"\1", s); s = re.sub(r"\d+(?:[:.]\d+)*", "0", s); return re.sub(r"[^a-z0$% ]+", " ", s).split()
def hand(pat="hand_*.txt"):
    out = []
    for f in sorted(glob.glob(str(HERE / pat))):
        for l in open(f, encoding="utf-8"):
            if l[0] == "#" or ":" not in l: continue
            w, r = l.split(":", 1); out += [(w, x.strip()) for x in r.split(" | ") if x.strip()]
    return out
def exam(*names):
    return [tuple(l.strip().split(" ", 1)) for n in names or [p.name for p in sorted(HERE.glob("exam*.txt"))] for l in open(HERE / n, encoding="utf-8") if l.strip() and l[0] != "#"]

L = lambda s: [x.strip() for x in s.split("|")]
NAMES = L("theo|rosa|jules|lina|marcus|priya|dana|omar|kate|ben|tasha|luis|nina|sam|grace|hector|ivy|paul|mei|carlos|abby|frank|zoe|devon")
KIN = L("my mom|my dad|my brother|my sister|my wife|my girlfriend|my boss|my landlord|my cousin|my roommate|my buddy|the plumber|the dentist|my manager|my uncle|my aunt|my client|my neighbor|mom|dad|grandma|the mechanic|the office|my teacher|my coach|the guys")
WHO = NAMES + KIN; NUMW = L("a|one|two|three|four|five|six|ten|fifteen|twenty|thirty|forty five")
DAYS = L("monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|next week|this weekend|next monday|the weekend|tonight|later|next friday|the 14th|the 3rd|tmrw|today")
HOUR = lambda r: r.choice([f"{r.randint(1,12)}", f"{r.randint(1,12)}:{r.choice(['00','15','30','45','10','05'])}", f"{r.randint(1,12)} {r.choice(['15','30','45'])}", f"{r.randint(1,12)} {r.choice(['am','pm'])}", f"{r.randint(1,12)}:{r.choice(['15','30','45'])} {r.choice(['am','pm'])}", "noon", f"half past {r.choice(['six','seven','eight','nine'])}", f"quarter to {r.choice(['six','seven','eight','five'])}", r.choice(["six","seven","eight","nine","five thirty","six thirty"])])
UN = lambda r: r.choice(["minutes", "minute", "min", "mins", "minutes", "hours", "hour", "seconds", "sec"])
DUR = lambda r: r.choice([f"{r.choice([2,3,4,5,7,8,9,10,12,15,18,20,25,30,35,40,45,50,60,90])} {UN(r)}", f"{r.choice(NUMW)} {UN(r)}", "half an hour", "a half hour", "an hour", "an hour and a half", "a couple minutes", "a minute"])
MONEY = lambda r: r.choice([f"{r.randint(3,900)}", f"${r.randint(3,900)}", f"{r.randint(3,900)} {r.choice(['dollars','bucks'])}", f"{r.randint(2,99)}.{r.randint(10,99)}", f"{r.choice(['ten','twenty','fifty','forty','a hundred','two hundred','a thousand','sixty'])} {r.choice(['dollars','bucks'])}"])
TASK = L("call the bank|take out the trash|pay rent|pick up my shirt|email rosa|feed the dog|check the mail|send the invoice|call back theo|buy flowers|clean the fridge|walk the dog|renew my passport|water the plants|print the tickets|charge my phone|go to the gym|take my vitamins|book the hotel|drop the car off|return the package|submit my hours|move the car|turn off the sprinkler|finish the logo|call my mom|sign the papers|wash my uniform|get gas|order contacts|start dinner|check on the site|text the landlord|update my resume|back up the laptop|lock the garage|pick up the kids|cancel the trial|grab the prescription|study for the exam")
LISTS = {
 "DUR": DUR, "CLOCK": HOUR, "TASK": TASK, "MONEY": MONEY, "DAY": DAYS, "WHO": WHO,
 "WHEN": lambda r: r.choice([f"at {HOUR(r)}", f"{r.choice(DAYS)}", f"{r.choice(DAYS)} at {HOUR(r)}", f"in {DUR(r)}", f"on {r.choice(DAYS[:7])}", "tonight", "later", "tomorrow morning", "in the morning", "after work", "before bed", f"by {r.choice(DAYS[:7])}", "every day", f"every {r.choice(DAYS[:7])}", f"{HOUR(r)}", "this afternoon", "after lunch"]),
 "DAYTIME": lambda r: r.choice([f"{r.choice(DAYS)} at {HOUR(r)}", f"at {HOUR(r)} {r.choice(DAYS)}", f"{r.choice(DAYS[:7])} {HOUR(r)}", f"on {r.choice(DAYS[:7])}"]),
 "NOUN": L("the dentist|the laundry|the oil change|the invoice|the homepage|the garage|the report|the car wash|the haircut|the package|the groceries|the taxes|my resume|the vet|the paperwork|the logo|the plumber|the contract|the dishes|the lawn|the meeting|the gym|the phone call|the order|the backup|laundry|the website thing|the closet|the insurance"),
 "FOOD": L("milk|eggs|bread|butter|cheese|coffee|rice|chicken|apples|bananas|onions|paper towels|toilet paper|dish soap|cereal|orange juice|tomatoes|pasta|ground beef|yogurt|trash bags|shampoo|toothpaste|dog food|cat litter|batteries|salt|sugar|olive oil|frozen peas|salsa|hot sauce|water|soda|chips|lettuce|milk and eggs|bread and butter|rice, beans and corn|apples, grapes and kiwis|two packs of bacon|a dozen eggs|some garlic|deodorant|sponges|light bulbs|peanut butter|turkey|bagels|creamer|tortillas|spinach|limes"),
 "FACT": L("the meeting is upstairs|the code is on the box|they want it in blue|ask about the parking|the owner is called omar|the leak is behind the sink|the filter is a 20 by 25|call before nine|the red one costs more|lunch was with grace|the invoice is wrong|try the other door|he likes short emails|check the tire pressure|the door sticks|use the back entrance|the kid starts school in august|the gym closes early|the logo needs more space|two pages is enough"),
 "FACTP": L("theo is vegetarian|rosa hates onions|my shoe size is 10|the gate code changed|my shirt size is medium|lina is allergic to nuts|the dog is called pepper|my favorite team is the bears|jules moved to ohio|my blood type is o positive|i like window seats|the landlord is out in may|my badge is blue|marcus drinks tea|the car takes regular|my middle name is lee|grace has two kids|i dont like calls before ten|the wifi is called bluebird|omar works nights"),
 "MINE": L("shoe size|shirt size|ring size|locker number|wifi name|favorite color|blood type|plate number|jacket size|badge number|middle name|gate code|room number"), "THING": L("keys|wallet|passport|charger|glasses|headphones|remote|umbrella|badge|backpack|laptop|spare key|jacket|receipts|tools|drill|scissors|birth certificate|gym bag|watch"),
 "PLACE": L("on the table|in the car|in the kitchen drawer|under the bed|at work|in my jacket|on the shelf|by the front door|in the garage|in the blue bag|behind the couch|in the closet|on my desk|in the glovebox|upstairs|in the top drawer|next to the lamp|at my moms house"), "PARK": L("on level 2|on oak street|by the elevator|in row c|behind the store|on the roof|in spot 41|at the back of the lot|near the entrance|on the second floor|across from the bank|in garage b"),
 "SAY": L("im on my way|ill be late|happy birthday|call me back|the site is done|i cant make it|see you at eight|thanks for dinner|im outside|did you eat|the package came|good luck|we need to talk|dinner is ready|im stuck in traffic|send me the address|sounds good|i got the job|lets move it to friday|i love you|ill bring the drinks|the meeting got moved|im running behind|its done"),
 "ASKS": L("theyre coming tonight|he got the money|she wants to meet|we are still on|they need help|i left my jacket there|friday works|the car is ready|what time it starts|where they are"), "ABOUT": L("the invoice|friday off|the broken heater|the quote|my schedule|the late delivery|the new site|a refund|the contract|moving the meeting|the deposit|the photos|being late|my last check|the design|next steps"),
 "WHOS": [n + "s" for n in NAMES] + L("my moms|my dads|my sisters|my brothers|my wifes|moms|dads|grandmas|my cousins"), "DATE": lambda r: r.choice([f"{r.choice(L('january|february|march|april|may|june|july|august|september|october|november|december'))} {r.randint(1,28)}", f"the {r.randint(4,28)}th of {r.choice(L('january|march|april|may|june|july|october'))}"]),
 "BUY": L("gas|lunch|groceries|coffee|dinner|a haircut|shoes|parking|an uber|tires|a book|snacks|the vet|a game|drinks|the pharmacy|clothes|a gift|breakfast|tickets|a jacket|the car wash|pizza|laundry|tools|sushi|new headphones|a phone case"), "BUYC": L("food|gas|coffee|eating out|groceries|clothes|games|uber|rent|going out|subscriptions"), "GIG": L("fixing a laptop|cutting grass|delivering food|selling shoes|helping a friend move|dog sitting|a logo|a small website|babysitting|driving"),
 "BILL": L("phone|rent|electric|internet|water|car insurance|gym|netflix|car payment|credit card|gas|spotify|student loan|storage"), "MDAY": lambda r: r.choice([f"the {n}" for n in L("1st|5th|10th|12th|15th|20th|22nd|25th|28th|3rd")] + ["the first", "the last day", "friday"]),
 "GOAL": L("save 3000|get two clients|lose 15 pounds|make 500 a week|read a book a month|run a marathon|pay off my card|buy a car|save up for a trip|quit smoking|get my first paying client|make 2000 a month|call 50 shops|finish the course|save 100 a week"), "FAR": L("summer|june|march|the end of the year|next month|christmas|my birthday|spring|august"),
 "N": lambda r: r.choice([str(r.randint(2, 2000)), str(r.randint(2, 99)), f"{r.randint(1,99)}.{r.randint(1,99)}"]), "PCT": lambda r: str(r.randint(3, 60)), "NP": L("2|3|4|5|6|two|three|four|five|three ways|four people|me and theo"), "CITY": L("boston|miami|paris|london|tokyo|denver|chicago|berlin|madrid|dallas|sydney|dubai|rome|seattle|new york|atlanta|mexico city|toronto|los angeles|athens"),
 "FEAST": L("christmas|halloween|thanksgiving|easter|new years|valentines day|the fourth of july|my birthday|summer|friday|april 20|march 3|june 1|the end of the month|the 15th|spring break|labor day|mothers day"), "WORD": L("frugal|tenacious|lien|collateral|invoice|escrow|ambiguous|pragmatic|equity|candid|obsolete|leverage|ubiquitous|concise|deductible|amortize|retainer|liability|vague|cordial|ephemeral|overhead"),
 "PHRASE": L("hello|good morning|thank you|how are you|good night|i love you|where is the bathroom|how much is it|excuse me|see you tomorrow|happy birthday|im sorry|cheers|nice to meet you|the check please|water"), "LANG": L("spanish|french|italian|german|portuguese|greek|japanese|polish|korean"), "MUSIC": L("jazz|rock|hip hop|country|some music|my playlist|lofi|drake|the beatles|something chill|classical|workout music|reggaeton|taylor swift|old school rap|piano|house music|music|a song|bad bunny"),
 "PAGE": L("planner|money|trading|kalshi|settings|memory|accounts|market|journal|agency|ledger|calendar|home|leads|goals|news"), "ACCT": L("atlas|the 50k|zlarior|the zlarior 50k|the rapid|the rapid 25k|the funded account|the 25k|rapid number 2|the big one|my 50k|the funded one"), "EVENT": L("cpi|the fed meeting|nfp|jobs report|fomc|ppi|the inflation report|gdp|the rate decision|retail sales|jobless claims"),
 "COIN": L("bitcoin|btc|ethereum|eth|solana|dogecoin|crypto"), "STOCK": L("nvidia|tesla|apple|amazon|google|microsoft|meta|netflix|amd|spy|gamestop|palantir|disney"), "SHOP": L("a barber shop|theos garage|a bakery|rosas salon|the gym|a plumber|a nail salon|linas cafe|a roofer|a dentist|the pizza place|a landscaper|omars auto shop|a tattoo shop|a cleaning company"),
 "EVENTS": L("a dentist appointment|a meeting|lunch with theo|a haircut|a call with rosa|a doctors appointment|dinner with lina|class|an interview|the gym|a job interview|coffee with grace|the mechanic|a party|church|practice"), "IDEA": L("an app for barbers|selling candles|a cleaning business|dropshipping|a food truck|flipping couches|a print shop|vending machines|a podcast|a car detailing business|reselling sneakers|an online course|a lawn care business|renting out tools|selling templates"),
 "HABIT": L("reading|meditating|walking|drinking water|stretching|journaling|going to the gym|push ups|flossing|waking up early|studying|running|cold showers|taking vitamins|learning spanish"), "HABITN": L("push ups|run|reading|workout|walk|stretching|meditation|homework|vitamins|pages|steps"), "KG": lambda r: r.choice([str(r.randint(120, 260)), f"{r.randint(120,260)}.{r.randint(1,9)}"]), "SPOT": L("gas station|coffee shop|pharmacy|pizza place|atm|hospital|barber|grocery store|parking garage|hardware store|gym|taco place|car wash|laundromat|bank"),
 "DEST": L("the airport|work|the gym|home|walmart|the mall|the beach|rosas house|the dentist|downtown|the bank|the nearest hospital|my moms house|the train station|school"), "DISH": L("rice|pasta|steak|chicken|salmon|eggs|pancakes|chili|potatoes|bacon|soup|french toast|broccoli|burgers|lasagna|beans|meatballs|corn|shrimp|a grilled cheese"),
 "TOPIC": L("black holes|the roman empire|photosynthesis|love|winter|inflation|world war one|machine learning|the ocean|bitcoin mining|the moon landing|gravity|socialism|friendship|summer nights|the constitution|electric cars|dinosaurs|compound interest|insurance|jazz history|mortgages|the immune system"), "TOPICQ": L("albert einstein|the great wall built|the first world war|the sky dark at night|cleopatra|the internet invented|beethoven|mars red|the first president|bananas curved|shakespeare born|the super bowl on|the mayans disappear|michael jordan|leaves green"),
 "PAIR": L("a cat and a dog as a pet|a mac and a pc|python and java|leasing and buying a car|cardio and weights|an llc and a corporation|oat milk and almond milk|a roth and a 401k|chrome and safari|hardwood and laminate"), "FIXIT": L("a leaky faucet|a flat tire|a clogged drain|a squeaky door|a cracked screen|mold in the shower|a running toilet|ants in the kitchen|a car battery|a hole in the wall|a red wine stain|a slow laptop|a stuck zipper"),
}
LISTS["WHO"] = WHO + NAMES
def pick(k, r): x = LISTS[k]; return x(r) if callable(x) else r.choice(x)
def close(s, i, a, b):
    d = 0
    for j in range(i, len(s)):
        d += (s[j] == a) - (s[j] == b)
        if not d: return j
    raise ValueError(s)
def cut(s):
    o, d, c = [], 0, ""
    for ch in s:
        d += ch in "([{"; d -= ch in ")]}"
        if ch == "|" and not d: o.append(c); c = ""
        else: c += ch
    return o + [c]
def grow(s, r):
    o, i = "", 0
    while i < len(s):
        if s[i] == "(": j = close(s, i, "(", ")"); o += grow(r.choice(cut(s[i + 1:j])), r); i = j + 1
        elif s[i] == "[": j = close(s, i, "[", "]"); o += grow(r.choice(cut(s[i + 1:j])), r) if r.random() < .45 else ""; i = j + 1
        elif s[i] == "{": j = s.index("}", i); k, v = s[i + 1:j].split(":"); o += "{" + k + ":" + (pick(v, r) if v in LISTS else v) + "}"; i = j + 1
        else: o += s[i]; i += 1
    return re.sub(r"\s+", " ", o).strip()

FRONT = L("hey|yo|ok|ok so|um|uh|jarvis|hey jarvis|can you|could you|please|real quick|so|alright|man|like|just|listen|also|quick|i want you to|go ahead and|bro|well|yeah|you know what|hey can you|oh and|actually"); BACK = L("please|for me|man|real quick|thanks|bro|ok|when you can|right now|jarvis|dude|if you can|you know|though|or whatever|lol|sir|then")
SLIP = {"want to": "wanna", "going to": "gonna", "have to": "hafta", "tomorrow": "tmrw", "tonight": "tonite", "you": "u", "are": "r", "because": "cuz", "about": "abt", "please": "pls", "minutes": "mins", "the": "da", "what": "wat", "to": "too", "remind": "remid", "timer": "timmer", "shopping": "shoping", "accounts": "acounts", "message": "mesage", "groceries": "grocerys", "their": "there", "for": "4", "schedule": "schedual", "weather": "wether", "tasks": "task", "with": "wit", "my": "mi", "add": "ad", "set": "sett", "read": "red", "whats": "wats", "how": "hw"}
def spoil(s, r):
    """a typo, a slip of the ear, words around it: only outside the slots, which stay as they are"""
    parts = re.split(r"(\{\w:[^}]*\})", s); o = []
    for p in parts:
        if p.startswith("{"): o.append(p); continue
        W = p.split(" ")
        for i, w in enumerate(W):
            x = r.random()
            if w in SLIP and x < .08: W[i] = SLIP[w]
            elif len(w) > 4 and x < .025: k = r.randint(1, len(w) - 2); W[i] = w[:k] + w[k + 1] + w[k] + w[k + 2:]
            elif len(w) > 4 and x < .05: k = r.randint(1, len(w) - 1); W[i] = w[:k] + w[k + 1:]
            elif w in ("the", "a", "is", "do", "to", "my") and x < .06: W[i] = ""
        o.append(" ".join(W))
    s = re.sub(r"\s+", " ", "".join(o)).strip()
    if r.random() < .22: s = r.choice(FRONT) + " " + s
    if r.random() < .15: s = s + " " + r.choice(BACK)
    return s
def patterns():
    return [tuple(x.strip() for x in l.split(":", 1)) for l in open(HERE / "patterns.txt", encoding="utf-8") if l.strip() and l[0] != "#"]
def fold(s): return int(hashlib.md5(s.encode()).hexdigest()[:8], 16) % 5
def far(rows, X, most=.6):
    """the lines that are not near a line of an exam -> (kept, how many were left out)"""
    E = [set(norm(strip(x))) for _, x in X]; keep = []
    for w, s in rows:
        a = set(norm(strip(s)))
        if a and all(len(a & e) / len(a | e) < most for e in E): keep.append((w, s))
    return keep, len(rows) - len(keep)
def build(per=42, seed=5):
    """-> {"train", "held_hand", "held_pattern"} of (wish, sentence with its slots)"""
    r = random.Random(seed); X = exam(); H, h_out = far(hand(), X); tr, hh = [x for x in H if fold(x[1])], [x for x in H if not fold(x[1])]; P = patterns(); by = collections.defaultdict(list)
    for i, (w, p) in enumerate(P): by[w].append((i, p))
    pt, ph = [], []
    for w, L_ in by.items():
        for i, p in L_:
            seen = {spoil(grow(p, r), r) for _ in range(per)}; (ph if len(L_) > 1 and fold(p) == 0 else pt).extend((w, s) for s in sorted(seen))
    pt, a = far(pt, X); ph, b = far(ph, X); return {"train_hand": tr, "train_pattern": pt, "held_hand": hh, "held_pattern": ph, "left_out": h_out + a + b}
if __name__ == "__main__":
    D = build(); print({k: v if isinstance(v, int) else len(v) for k, v in D.items()}, "sentences in all:", sum(len(v) for v in D.values() if not isinstance(v, int)))
    r = random.Random(1); [print("  ", *x) for x in r.sample(D["train_pattern"], 14)]
