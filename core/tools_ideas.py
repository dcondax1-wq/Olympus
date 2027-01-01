"""The idea judge (owner 2026-12-31: "I feel like I'm just spitting ideas and don't really know what to do."). No AI, no network, everything stays on this device.

    he says an idea      "what if I sell stickers on Etsy", "idea: a dog groomer app", "is a vending machine worth it"
    one line back        DO, PARK or DROP, what it could earn and where that number is from (or "I do not know"), what kills it
    why                  hours, cost, whether we tried it, what would turn it into a DO; his own numbers beat mine ("it costs 200 and brings 50 a month")
    then silence         a parked idea is never brought up before Sunday, and then only the best one

DO    somebody is ready to pay, or it leads to the first client, or it pays within about two weeks and costs nothing first
DROP  tried here and failed, ruled out by him, costs money before anybody wants it with poor odds, or breaks a rule
PARK  everything else: maybe good, not now
KINDS holds what is known. A number there changes only together with its source and day. No kind ever says DO to a trade, a bet, an account or a bot.
Read on December 31, 2026: support.google.com/youtube/answer/72851 (1,000 subscribers, 4,000 hours) | help.etsy.com article 115014483627 (fees) | sell.amazon.com/pricing | consumer.ftc.gov multi-level marketing page | developer.apple.com/programs
| papers.ssrn.com abstract 3423101 (day traders in Brazil) | nerdwallet.com and thehustle.co on vending machines (self-reported) | shopify.com/blog on the cost of dropshipping | kdp.amazon.com G200644210 | bls.gov/ooh (medians of 2025)
Our own: docs/MONEY_MACHINES.md (November 14, estimates), docs/TESTED_AND_REJECTED.md, docs/os/INCOME.md, the ways and prices in core/tools_earn.py
mine(sentence) says which tool a sentence belongs to and changes nothing."""
import datetime as dt, re, time
from . import brain, context, store, tools
from .tools import Refused, tool

G, T, FLOOR = "Markets and money", {"type": "string", "maxLength": 2000}, 8          # FLOOR: the least a paid study pays for an hour (Prolific's help pages, read Dec 31): an idea under it is worse than what he can do tonight
WEEKS = 52 / 12
usd = lambda n: f"{'-' if n < 0 else ''}${abs(n):,.0f}"
cap = lambda s: s[:1].upper() + s[1:]
low = lambda s: s[:1].lower() + s[1:]
today = lambda: dt.date.today()
nice = lambda d: store.nice(dt.date.fromisoformat(d), "%B %d")


# ------------------------------------------------------------------ what is known. earn = the words he hears; lo, hi = dollars a month after about three months (None = I do not know); hours a week; first = dollars before the first sale
OWN = "our own estimate from November 14"
KINDS = []


def K(id, rx, name, verdict, why, *, earn="", src="", lo=None, hi=None, hours=None, first=0, costs="nothing first", kill="", tried="", change="", step=""):
    KINDS.append(dict(id=id, rx=re.compile(rx, re.I), name=name, verdict=verdict, why=why, earn=earn, src=src, lo=lo, hi=hi, hours=hours, first=first, costs=costs, kill=kill, tried=tried, change=change, step=step))


# ---- markets and bets: what our own tests said. Never a DO
NOTRADE = "a rule written down first, a test on old and new data with the costs in, and your own words that trading is back"
K("kalshi", r"\bkalshi\b|\bpolymarket\b|prediction markets?|bet(?:ting)? on (?:the )?(?:weather|elections?|bitcoin)", "Betting on Kalshi", "DROP", "we tested it several ways and the market's price was better than ours", earn="our tests lost money: the best Bitcoin rule about $181 a month at ten contracts", src="our own exam, December 28", lo=-322, hi=0, first=100, costs="the stakes", kill="fees and spread cost about 3 cents a contract, our signal was worth 1.2", tried="Yes. Dec 28 and 29: the old bot's rules, quoting both sides (48 of 48 versions lose), a Bitcoin model on 8,137 unseen windows. All failed.", change=NOTRADE)
K("options", r"\b(?:options?|covered calls?|iron condors?|0 ?dte|wheel strategy|(?:sell(?:ing)?|cash secured) puts?|theta)\b(?! (?:trader|market)ing agency)(?<!stock options)", "Selling options", "DROP", "it won most months and still earned less than the plain index", earn="put selling made 7.1% a year against 8.7% for the index, with a 37% drop on the way", src="our own test on Cboe's indices, December 28", first=2000, costs="real capital", kill="one bad month takes back a year of small wins", tried="Yes, December 28, on 2007 to 2026. Same-day options were not tested.", change=NOTRADE)
K("evals", r"\b(?:more|five|ten|\d+|extra|several) (?:prop |funded |eval(?:uation)? |trading )*(?:accounts?|evals?|evaluations?)\b|prop firm", "More prop firm accounts", "DROP", "the strategies are off, and our test said more accounts are not the way", earn="five accounts at half our edge: about $247 to $296 a month on paper, and about half the years lost money", src="our own test, December 29", lo=0, hi=296, first=92, costs="a fee for every account", kill="all accounts take the same trades, so they win and lose together", tried="Yes, December 29: 25 sizes, 4,000 one-year paths. Rejected as the way to $10,000.", change=NOTRADE)
K("meme", r"\bmeme ?coins?\b|shit ?coins?|pump ?(?:dot|\.)? ?fun|\bnfts?\b|air ?drops?|launch(?:ing)? (?:a |my own )?(?:coin|token)", "Meme coins or tokens", "DROP", "it pays through rare giant winners, and nobody can count on catching one", earn="I do not know of an honest number", first=100, costs="whatever you put in, and it can all go", kill="most coins go to zero, and the fast ones are bots", tried="We built a test bench for it. It counts luck as luck, and nothing there is proven.", change=NOTRADE)
K("signals", r"(?:sell(?:ing)?|offer(?:ing)?|rent(?:ing)?|market(?:ing)?|(?:pay|charge) for) (?:my |our |the |a |some )*(?:trading |trade |nq |futures |crypto )*(?:signals?|bots?|strateg(?:y|ies)|indicators?|alerts?|algos?)\b|(?:signals?|trading) (?:group|discord|room|course)|copy ?trading", "Selling signals or a trading bot", "DROP", "we have no proven edge to sell, so it would be selling hope", earn="I do not know", kill="selling trade advice for money can need a registration, and an unhappy buyer has a point when it loses", costs="nothing first, the risk is legal", tried="The strategy itself was tested on 2021 to 2025 and showed no proven edge there (December 29).", change="a proven record on live accounts and a lawyer's yes")
K("trade", r"\b(?:day|swing|forex|crypto|futures|gold|oil|stock|penny stock|news|algo(?:rithmic)?|bitcoin|nasdaq|nq)[- ]?trad(?:e|ing|er)\b|\btrad(?:e|ing) (?:forex|crypto|futures|gold|silver|oil|stocks?|penny stocks?|the news|bitcoin|options|nq|es|full[- ]time|for a living)\b|\b(?:forex|scalp(?:ing)?|arbitrage bot|crypto bot|trading bot|grid bot|martingale)\b|new (?:trading )?strategy", "Trading another market or rule", "DROP", "trading is off by your own word, and money with a date cannot come from there", earn="97% of day traders who kept going for 300 days lost money; that is Brazil, index futures", src="a study by Chague, De-Losso and Giovannetti", first=100, costs="the losses", kill="costs and luck; most rules we wrote down died on data they had not seen", tried="Yes, for months: opening ranges, dips, trend rules, machine learning, order flow. The rejected list has over 400 lines.", change=NOTRADE)
K("bet", r"\b(?:sports?|matched) ?bet(?:s|ting)?\b|\bgambl\w+|\bcasinos?\b|\bpoker\b|\blotter(?:y|ies)\b|draft ?kings|fan ?duel|\bparlays?\b|scratch ?(?:offs?|cards?)", "Betting", "DROP", "the house keeps a share of every bet", earn="on average less than you put in", first=50, costs="the stakes", kill="the built-in cut, every single time", change="nothing I know of")
K("crypto", r"\b(?:mine|mining|stak(?:e|ing)|buy(?:ing)?|hold(?:ing)?|hodl(?:ing)?|invest(?:ing)? in) (?:some |a |more |in )*(?:bitcoin|btc|crypto\w*|eth(?:ereum)?|solana|dogecoin|coins)\b", "Putting money into crypto", "DROP", "yours to decide, but it is a bet with money you could need, not an income", earn="I do not know, and nobody does", first=100, costs="whatever you put in", kill="a fall in the month you need the money", change="bills covered, a cushion saved, and money you will not miss")

# ---- things that pay the seller of the idea
K("mlm", r"\b(?:mlm|multi[- ]?level|network marketing|pyramid|herbalife|amway|avon|mary kay|primerica|downline|upline)\b", "Multi-level marketing", "DROP", "most people who join make little or nothing, says the FTC", earn="little or no money for most, and some lose", src="the FTC's consumer page", lo=0, hi=0, first=100, costs="a starter kit and monthly orders", kill="the income comes from recruiting friends", change="nothing I know of")
K("fake", r"\bfake (?:reviews?|followers?|accounts?|clients?|testimonials?)|\b(?:buy|sell)(?:ing)? (?:reviews?|followers|likes)\b|\bspam(?:ming)?\b|mass (?:e-?mail|dm|text)\w*|scrap(?:e|ing) (?:e-?mails?|numbers?)", "Fake reviews, bought followers or mass messages", "DROP", "it breaks the rules, and it can cost you every client after it", earn="nothing I would count", kill="a fine or a closed account", change="nothing", costs="your name")
K("survey", r"\b(?:surveys?|swagbucks|survey junkie|cash ?back apps?|watch(?:ing)? ads|play(?:ing)? (?:mobile )?games for money|receipt apps?)\b", "Survey and point apps", "DROP", "it pays about $1 to $3 an hour", earn="$1 to $3 an hour", src="our own notes, December 31", hours=3, lo=10, hi=40, kill="your evening is worth more; paid studies start at $8 an hour", change="nothing; ask me about paid studies instead")
K("dropship", r"drop[- ]?ship\w*|\btiktok shop\b|\btemu\b|\bali ?express\b", "Dropshipping", "DROP", "I would leave it: you pay for ads every month before anybody buys", earn="I do not know. Shopify says $200 to $600 a month in costs at the start; beginner income claims come from people who sell the tools", src="Shopify's own blog", first=200, costs="$200 to $600 a month for the shop and ads", kill="ads eat a 20 to 50% margin, and returns come to you", change="one product that ten strangers have already paid you for")
K("fba", r"\bfba\b|\bamazon (?:seller|store|business|brand)\b|sell(?:ing)? (?:\w+ ){0,3}on amazon|private label|wholesal(?:e|ing) products", "Selling stock on Amazon", "DROP", "you buy stock first and pay monthly before you know if it sells", earn="I do not know", first=500, costs="$39.99 a month for the plan, a cut of each sale, and the stock (Amazon's price page)", kill="a pallet that does not sell", change="money you can lose and a product you already sold by hand")
K("buycourse", r"\b(?:buy|take|sign up for|join|pay for) (?:a |an |the |this |some |his |her )?(?:\w+ ){0,3}(?:course|mentorship|bootcamp|master ?mind|coaching program)\b", "Buying a course", "DROP", "you are not missing knowledge, you are missing the first ten emails", earn="it earns the seller, not you", first=100, costs="the course", kill="it feels like work and brings no client", change="a client has asked for exactly that skill")

# ---- ruled out by him: in person, calls to strangers
K("vending", r"\bvending\b|\batms?\b|claw machines?|laundromats?|\bcar ?wash(?! (?:website|site|page))\b|\bfranchise\b|food trucks?|open(?:ing)? (?:a |my own )?(?:restaurant|cafe|coffee shop|gym|store|bar|barber ?shop|salon)\b", "A machine or a place with stock", "DROP", "it needs thousands first and you on the road, and you said remote only", earn="for one vending machine guides say about $50 to $400 a month after costs", src="business guides, not checked by us", lo=50, hi=400, hours=4, first=1200, costs="a used vending machine is about $1,200 to $3,000, a place far more", kill="a bad location, and you own the machine", change="spare cash of several thousand and a signed location before you buy")
K("gigapp", r"\b(?:door ?dash|uber|lyft|instacart|deliver(?:y|ing) (?:food|packages|groceries)|amazon flex|task ?rabbit|driving for)\b", "Driving and delivery apps", "DROP", "it pays quickly, that is true, but it is in person, and you ruled that out", earn="I do not know your area's rate", costs="gas and wear on the car", kill="the car pays part of your wage", change="you say in-person is fine again")
K("labor", r"\b(?:lawn|mow(?:ing)?|landscap\w+|pressure wash\w*|power wash\w*|window clean\w*|house clean\w*|cleaning (?:business|company|service|houses|offices)|junk removal|mov(?:ing|ers) company|snow (?:removal|shovel\w*)|gutter\w*|paint(?:ing)? houses?|car detailing|detailing cars|dog walk\w*|walk(?:ing)? dogs?|pet sit\w*|baby ?sit\w*|handyman|photo ?booth|dj(?:ing)?|personal train\w*|notary|house sit\w*)\b(?! (?:web ?site|site|page|app))", "Work on site", "DROP", "honest work, but in person, and you said remote only", earn="I do not know the price in your town", costs="tools and a way to get there", kill="it needs your free evenings, the same hours the first client needs", change="you say in-person is fine again. Then this pays sooner than most ideas here")
K("coldcall", r"\bcold[- ]?call\w*|tele ?marketing|phone sales|call center|appointment sett\w*|door[- ]to[- ]door", "Selling by phone or at the door", "DROP", "you do not call strangers, that was your rule", earn="I do not know", costs="nothing first", kill="you would stop after a week, and that is fine", change="you change the rule. First emails do the same job in writing", step="write the first email to one business")
K("rental", r"\bair ?bnb\b|rental arbitrage|\bturo\b|rent(?:ing)? out (?:a |my )?(?:room|car|house|apartment|garage|truck)|buy(?:ing)? (?:a |an )?(?:rental|house|duplex|property)|house (?:hack\w*|flip\w*)|flip(?:ping)? houses|real estate|wholesal(?:e|ing) (?:houses|homes)", "Property and rentals", "PARK", "it can be real, but it needs money and time you want for the first client", earn="I do not know without the place and its costs", first=1000, costs="deposits, insurance, repairs", kill="one empty month or one bad guest", change="your bills covered three months ahead, and the rules of your lease or loan read")

# ---- the goal: the first client
K("client", r"\b(?:web ?sites?|web ?pages?|landing pages?|home ?pages?|web design|web agency|sites?) (?:for|to) (?:\w+ ){0,3}(?:business\w*|shops?|barbers?|salons?|plumbers?|roofers?|dentists?|restaurants?|garages?|bakery|bakeries|gyms?|trades?|contractors?|cafes?|churches?|groomers?|florists?|realtors?|lawyers?|clients?|people|companies|locals?)\b|\b(?:build|make|sell|offer)(?:ing)? (?:\w+ ){0,2}web ?sites?\b(?! templates?)|web ?site (?:business|agency)|first (?:paying )?client|pay me (?:for|to) .{0,30}web ?sites?", "Websites for local businesses", "DO", "it is the one goal: one yes is worth more than all the small ideas", earn="{half} at the start and {rest} when it is live, then {month} a month, for one client", src="your price book. When the first yes comes, nobody knows", hours=4, costs="nothing first", kill="nobody gets asked", tried="Set up, priced and ready. What is missing is people who were asked.", change="", step="write the first email to one business, 15 minutes")
K("aiagency", r"\b(?:ai|chat ?bots?|automations?|voice agents?|ai receptionist|receptionist)\b.{0,30}\b(?:agency|business(?:es)?|shops?|clients?|companies|dentists?|service|sell|offer)\b|\b(?:sell|offer|build)(?:ing)? (?:\w+ ){0,3}(?:chat ?bots?|automations?|ai agents?|ai receptionists?)\b", "Chatbots and automation for businesses", "PARK", "sell it as an extra to the first website client, not as a second business", earn="I do not know: nobody has been asked", hours=6, costs="little, but each one needs care after the sale", kill="two offers at once, and neither gets sold", tried="The chat widget and other extras are built and priced, none sold yet that I know of.", change="one website client who asks for it")
K("seo", r"\b(?:seo|google (?:business )?(?:profile|listing)s?|google maps|review (?:cards?|systems?)|qr (?:codes?|cards?))\b", "Google profile and review help for shops", "PARK", "a good small second offer once somebody said yes to a site", earn="$30 to $140 a job", src="our gig prices, set inside what others asked on November 14", lo=0, hi=200, hours=3, kill="small jobs, each needs its own customer", tried="Written as gigs, ready to paste. No order on file.", change="a client who already trusts you", step="offer it in the last line of your next first email")
K("rank", r"rank[- ]and[- ]rent|lead[- ]gen(?:eration)?\b|sell(?:ing)? leads", "Rank and rent sites", "PARK", "it earns nothing for months, and maybe never", earn="$0 after 3 months, $0 to $750 a month for one site after a year", src=OWN, lo=0, hi=0, hours=4, first=12, costs="about $12 a year for the address", kill="it does not reach page one", tried="Researched only. We said: after the agency runs.", change="the agency has clients and a free weekend comes up")

# ---- slow, real, or small
K("sellown", r"\bsell(?:ing)? (?:off )?(?:my|some of my|the|an|some) (?:old |used |unused |extra )*(?!\w*(?:app|site|website|course|art|service|template|design|sticker|candle|cookie|cake|music|photo|print|shirt)s?\b)(?:stuff|things|clothes|shoes|sneakers|phone|ipad|laptop|computer|monitor|desk|couch|sofa|bike|guitar|camera|console|xbox|playstation|ps\d|games?|books|tools|furniture|tv|watch|cards|collection|closet|junk)\b|declutter\w*|garage sale|yard sale", "Selling things you own", "DO", "it is the fastest honest money, and it costs nothing", earn="about $150 in a month, once", src="my own guess from December 28", lo=0, hi=150, hours=2, costs="a box and the postage", kill="it works once, then the shelf is empty", step="photograph two things tonight and list them, by mail")
K("sellbig", r"\bsell(?:ing)? (?:my|the|our) (?:old |second )?(?:car|truck|motorcycle|scooter|boat|ring|instrument|piano)\b", "Selling something big you own", "PARK", "only if you do not need it to get to work", earn="once, about what the same one sold for last week; I do not know your model", hours=3, kill="you need it back in a month and pay more", change="you have not used it in two months", step="look up three finished sales of the same model")
K("flip", r"\b(?:flip(?:ping)?|resell(?:ing)?|thrift(?:ing)?|retail arbitrage|sneaker (?:bot|resale)|buy low|buy and sell|garage sale flip\w*)\b", "Buying and reselling", "PARK", "you buy first, and finding stock means driving around", earn="I do not know: it depends on what you find", first=50, hours=6, costs="the stock", kill="time spent hunting, and boxes in your room", change="you sold ten of your own things and know what goes", step="sell two things you own first. Same skill, no stock to buy")
K("studies", r"\b(?:paid (?:studies|research|focus groups?)|focus groups?|prolific|user ?testing|website tests?|testing (?:websites|apps)|test(?:ing)? (?:websites|apps)|clinical trials?)\b", "Paid studies and website tests", "DO", "small but real, and you can start tonight", earn="at least $8 an hour on Prolific, only for the studies you fit", src="Prolific's help pages, December 31", lo=20, hi=150, hours=3, costs="nothing first; an ID check", kill="too few studies fit you, and your own answers only, no AI", step="open Prolific and finish the sign-up, 10 minutes")
K("training", r"\b(?:data ?annotation|ai training|train(?:ing)? ai|rate ai|outlier|label(?:ing|ling)? data|remotasks)\b", "AI training tasks", "PARK", "worth one rested evening for the entry test, not more", earn="about $15 to $25 an hour once you pass, as reported", src="our research from November 17", hours=5, costs="nothing first", kill="one try at the test, and AI answers are banned", change="a rested evening with an hour free", step="take the entry test on a rested evening")
K("gigs", r"\b(?:fiverr|upwork|freelanc\w+|contra|gigs?|logos?|social media (?:posts?|manag\w+)|run(?:ning)? (?:their )?instagram|thumbnails?|video edit\w*|edit(?:ing)? videos?|copy ?writing|ghost ?writ\w+|proof ?read\w*|write (?:blogs?|articles?)|resumes?|cover letters?)\b", "Small freelance gigs", "PARK", "real, but crowded, and the first order can take weeks", earn="$0 to $400 a month after three months", src=OWN, lo=0, hi=400, hours=8, costs="nothing on Fiverr, about $30 for 15 bids on Upwork", kill="no reviews yet: the first five orders are the hard part", tried="Eight gigs are written and ready to paste. No order on file.", change="ten first emails are out and you have an evening left", step="paste one gig, the one-page website")
K("va", r"\b(?:virtual assistant|data entry|transcri\w+|caption(?:s|ing)?|bookkeep\w+|book-keep\w+|customer support|remote (?:job|work|admin)|part[- ]time (?:remote )?job)\b", "Remote work for a wage", "PARK", "it pays for sure once you are hired, but the hiring takes weeks", earn="employed office clerks in the US earn a median of $21.64 an hour, bookkeepers $24.36", src="the US labor bureau, 2025. Side work often pays less", hours=10, costs="nothing first. Whoever wants a fee is a scam", kill="many people answer each post", change="a post that names the pay and the company", step="say: find me 3 remote jobs")
K("tutor", r"\b(?:tutor\w*|teach(?:ing)? (?:online|english|math|kids|coding|people)|coach(?:ing)?\b(?! program)|lessons)\b", "Tutoring or coaching online", "PARK", "it can pay well by the hour, but each student has to be found", earn="I do not know your subject or your price", hours=4, costs="nothing first", kill="finding students takes longer than teaching them", change="one person asks you to teach them", step="ask two people you know whether they know a student")
K("etsy", r"\betsy\b|\bprint[- ]on[- ]demand\b|\bmerch\b|\bstickers?\b|\bt-?shirts?\b|\bmugs?\b|\bcandles?\b|\bhand ?made\b|\bjewel(?:le)?ry\b|\bposters?\b|\bbak(?:e|ing) (?:and sell )?\w*|\bcookies\b|\bcrochet\w*|\b3d[- ]print\w*", "A shop with small things", "PARK", "a shop nobody knows sells little", earn="$0 to $100 a month for digital goods; I have no number for things you make by hand", src=OWN, lo=0, hi=100, hours=3, first=20, costs="on Etsy $0.20 a listing, 6.5% of each sale and 3% + $0.25 for the payment (Etsy's fee pages)", kill="no audience, and your hours are not in the price", change="ten people who paid you, friends not counted", step="sell five by hand first, before any shop")
K("templates", r"\b(?:templates?|digital products?|printables?|planners?|spreadsheets?|notion|gumroad|payhip|presets?|e-?books?|kindle|kdp|write (?:a |my )?book|workbooks?|audio ?books?|stock photos?|sell(?:ing)? (?:my )?photos?)\b", "Digital products", "PARK", "the work is done once, but nobody finds it without an audience", earn="$0 to $100 a month after three months, $50 to $500 after a year", src=OWN, lo=0, hi=100, hours=2, costs="nothing on Payhip; on Kindle you keep 35 or 70% of the price", kill="no audience. More products do not change that", tried="Eight trading and business products are built. No sale on file.", change="a page or a channel that people already visit", step="upload one finished product, 15 minutes, and leave it")
K("audience", r"\b(?:you ?tube|tik ?tok|twitch|stream(?:ing|er)?|podcast\w*|blog(?:ging)?|newsletter|sub ?stack|influencer|instagram|faceless|patreon|only ?fans|discord server|content (?:creator|creation))\b", "Building an audience", "PARK", "not for money this year: it pays after many people follow, and that takes months without a dollar", earn="$0 until 1,000 subscribers and 4,000 watch hours on YouTube; a local tips account we put at $0 to $100 a month on November 14", src="YouTube's help page", lo=0, hi=100, hours=6, kill="it stops in week three, before anybody has noticed", change="you would do it for a year without being paid", step="write down ten titles. If that is hard, let it go")
K("course", r"\b(?:sell|make|create|launch|build)(?:ing)? (?:a |an |my |my own |online )*(?:\w+ ){0,2}(?:course|class|workshop|webinar|membership|community)\b", "Selling a course or a community", "PARK", "people pay for a result you can show, and that comes after the first clients", earn="I do not know", hours=10, costs="weeks of work first", kill="nobody knows you for it yet", change="three clients and their honest words", step="write down what the first client teaches you")
K("affiliate", r"\baffiliate\w*|referral (?:links?|programs?)|sponsor(?:ship)?s?\b", "Affiliate links", "PARK", "a link needs visitors, and there are none yet", earn="about $0 without an audience", lo=0, hi=30, src="the same accounts we put at $0 to $30 a month on November 14", hours=2, costs="nothing first", kill="no visitors; and every paid link has to say so", change="a page that people already visit")
K("bonus", r"\b(?:bank|checking|savings|credit card|new[- ]account|sign[- ]?up|brokerage) (?:account )?(?:bonus(?:es)?|offers?)\b|\bchurn(?:ing)?\b|bank account bonus", "New-account bonuses", "PARK", "real money, but it comes one to three months later and wants your direct deposit", earn="what the offer says, once for each account. I have not checked any offer", hours=1, costs="nothing if you meet every rule; a monthly fee or an early closing fee if you do not", kill="one missed date, and it is taxable income most of the time", change="an offer with no monthly fee whose rules fit your paycheck. You open it yourself, I track the dates", step="read the rules, then tell me: I opened an account, 300 dollar bonus, deposit 1,000 within 90 days")
K("app", r"\b(?:apps?|saas|software|chrome extension|browser extension|plugin|web ?app|platform|marketplace|start ?up|game|roblox|api)\b", "Building an app", "PARK", "the building is the easy half, finding people who pay is the hard one", earn="I do not know. Nobody has said they would pay", hours=10, first=99, costs="$99 a year to be in Apple's store and 15% of the sales; a web page costs nothing", kill="months of building before the first person is asked", change="five people who pay something before it exists", step="ask five people who have the problem what they pay for it today")
K("domains", r"\bdomain (?:flip\w*|names?)|(?:flip|sell|buy)(?:ping|ing)? domains?|expired domains?", "Buying and selling domains", "DROP", "most of them are never sold, and you pay for each every year", earn="I do not know", first=12, costs="$10 to $20 a year for each", kill="you keep paying and nobody asks", change="somebody has asked for the exact name")
K("music", r"\b(?:beats|spotify|sell(?:ing)? (?:my )?(?:music|songs|art|paintings?|drawings?)|ai art|voice ?overs?|audiobook narrat\w+)\b", "Music, art or voice work", "PARK", "do it because you like it, the money comes late if it comes", earn="I do not know", hours=5, costs="nothing first", kill="a very full market", change="somebody asks for a second piece")
K("loan", r"\b(?:loan|borrow(?:ing)?|credit card cash|cash advance|payday)\b", "Borrowed money", "DROP", "a debt is not an income", earn="it costs the interest", first=1, costs="interest from the first day", kill="the first bad month", change="a signed job that pays more than the loan costs")

EARN = re.compile(r"\b(?:sell(?:ing)?|money|earn\w*|business|side (?:hustle|gig|job)|charge (?:people|for|them)|customers?|subscription|get paid|paid for|profit\w*|income|rent(?:ing)? out|launch(?:ing)?|invest(?:ing)?|(?:buy(?:ing)?|get(?:ting)?|own(?:ing)?) (?:a |an |some )(?:\w+ ){0,3}(?:machines?|truck|cart|kiosk|stand|warehouse)|start(?:ing)? (?:a|an|my) (?:\w+ )?(?:company|service|brand|agency|shop|store|side))\b", re.I)
PERSON = re.compile(r"\b(?:in person|on site|at (?:their|people's|peoples) (?:house|home|place)s?|drive (?:to|around)|local fairs?|flea market|farmers? market)\b", re.I)
READY = re.compile(r"\b(?:some(?:one|body)|a (?:client|customer|friend|guy|lady|woman|man|shop|business|neighbou?r|coworker)|my (?:boss|friend|neighbou?r|cousin|uncle|aunt|coworker|barber|dentist|landlord)|they|he|she|two people|three people|people) (?:has |have |had |is |are |just )*(?:already )?(?:asked (?:me|us) (?:for|to|if|about)|want(?:s|ed)? to (?:pay|buy|hire)|offered (?:me|to pay)|(?:will|would) pay|paid me|said yes|ordered|ready to pay|pays? me)\b", re.I)


# ------------------------------------------------------------------ is this sentence an idea?
LEAD = r"(?:(?:ok(?:ay)?|so|well|hey|hi|jarvis|and|now|please|yo|alright|hmm+|u[hm]+|but|then|actually|honestly|yeah|sir|listen|wait|oh|friday|like|you know)[, ]+)*"
X = r"(?P<x>.+)"
SAYS = [re.compile("^" + r + "$", re.I) for r in (
    rf"(?:please )?(?:judge|rate|grade|check|weigh|score|evaluate|look at) (?:this |my |the |that |an? )?(?:new |next |business |money |crazy |stupid |dumb |little |side )*idea(?: for me)?(?: of mine)?[:,. -]*(?: ?(?:of|to|about|for|where i|that i))? ?{X}",
    rf"(?:here(?:'s| is) )?(?:(?:a|an|my|another|one more|next|random|quick) )*(?:new |business |money |crazy |stupid |dumb |little |side )*idea(?: for you| of mine| to make money)?(?: ?[:,.-]+ ?| is (?:to )?| would be (?:to )?){X}",
    rf"i(?:'ve| have)?(?: just)? (?:got|had|have|came up with|thought of) (?:an?|this|another|one more|a new) (?:\w+ )?(?:idea|thought)(?: (?:to|of|about|for|where|that))?[:,. -]* ?{X}")]
ASKS = [re.compile("^" + r + "$", re.I) for r in (
    rf"(?:what|how) (?:if|about if) (?:i|we|you and i)(?: (?:just|started?|were to|maybe|also))* {X}", r"what if (?P<x>(?:(?:a|an|the|my|there) ).+)", rf"(?:should|could|can|shall) (?:i|we)(?: (?:just|maybe|also|even|really))* {X}",
    rf"(?:maybe |perhaps )?(?:i|we)(?:'m| am| was|'re| are)? ?(?:(?:could|might|should|can|want to|wanna|would like to|'d like to|thinking (?:about|of)|thought (?:about|of)|plan(?:ning)? to|going to|gonna|consider(?:ing)?|just|maybe|also|always|really|kind of|try(?:ing)? to|start(?:ing)?) ?)+ {X}", rf"(?:maybe |perhaps )?(?:i|we) (?:could|might|should|want to|wanna|was thinking (?:about|of)|am thinking (?:about|of)|'m thinking (?:about|of))(?: (?:just|maybe|also|try|start))* {X}",
    rf"(?:i'm |i am |been )?(?:thinking (?:about|of)|considering) {X}", rf"(?:what about|how about|what do you (?:think|say) (?:about|of|to)|what(?:'s| is) your (?:take|opinion) on|thoughts on|opinion on) {X}", r"(?:is|are|would|was) (?P<x>.+?)(?: be)?(?: still| even| really)? (?:worth (?:it|my time|the money|trying|doing|starting)|a (?:good|smart|bad|dumb|stupid|great) (?:idea|business|move|side hustle)|legit|profitable|any good)(?: .{0,20})?", rf"is it (?:still |even |really )?(?:worth (?:it )?|smart |a good idea |dumb |stupid |profitable )(?:to |for me to )?{X}",
    r"(?:would|will|does|could) (?P<x>.+?) (?:make|bring|earn|pay)(?: me| us)?(?: (?:any|some|real|good|decent))?(?: (?:money|well|anything|off|in money|in anything|cash)).{0,20}", r"(?:would|will|does|could) (?P<x>.+?) (?:work|sell)(?: out| for me)?", rf"(?:can|could|do) (?:i|you|people) (?:really |actually )?(?:make|earn)(?: any| some| real| good)? (?:money|a living|cash) (?:with|by|from|on|off|doing) {X}", rf"how much (?:can|could|would|do) (?:i|you|people|we) (?:make|earn) (?:with|by|from|on|off|doing) {X}")]
NOTIDEA = re.compile(r"\b(?:this|that|the|these|those|our|their|his|her) (?:\w+ )?(?:site|website|page|business|company|client|customer|shop|lead|campaign|version|draft|offer)s?\b|\b(?:practi[cs]e|role[- ]?play|rehears\w+|contact|remind|pay(?:ing)? off|consolidat\w+|debt|cancel|unsubscribe|keep my|timer|alarm|calendar|appointment|weather|birthday|gift|another (?:account|eval\w*)|today'?s?|keep[- ]alive|payout|(?:text|call|email|tell|ask|write|send) (?:her|him|them|my|the)|quit|refund|raise (?:my|the) price|lower|charge (?:for|\$?\d)|first (?:price|message|line))\b|\b(?:for|on|to) (?:the|my|a|this|their) (?:garden|home ?page|proposal|invoice|project|email|video|post|meeting|logo|slide)\b", re.I)
WORN = re.compile(r"(?:it'?s|it is|it has|the)\b.*\b(?:broken|dead|crack\w*|scratch\w*|old|from (?:19|20)\d\d|does(?: not|n't) (?:work|turn on|charge)|missing|worn|used)\b.*", re.I)          # said about a thing he wants to sell
DAILY = re.compile(r"^(?:do|say|go|eat|wear|watch|cook|post|focus|work on|start with|sleep|take a|call|write) ?\b", re.I)          # "should I do the dishes" is no idea, "should I do logos" is one
EARNS = re.compile(r"^(?:should i (?:start |make |do )?(?:a |an |my )?freelance or|freelanc\w+ (?:better|or|vs))", re.I)
bare = lambda t: re.sub(rf"^{LEAD}", "", " ".join(str(t).replace("’", "'").split()), flags=re.I).strip(" .!?")


APP = re.compile(r"\b(?:apps?|saas|software|extension)\b", re.I)
def kind_of(x):
    k = next((k for k in KINDS if k["rx"].search(x)), None)
    return next(q for q in KINDS if q["id"] == "app") if k and k["id"] in ("vending", "labor", "rental", "tutor", "etsy", "music") and APP.search(x) else k          # "a car wash app" is an app, not a car wash


def idea_of(text):
    """the idea in a sentence, or ''. Called an idea = always one when it is about money at all; "should I ...", "what if ..." only when I know the kind or it is plainly about earning"""
    t = bare(text)
    if len(t) > 1500 or not t: return ""
    for r in SAYS:
        if m := r.match(t):
            x = m["x"].strip(" .,:;-"); return x if re.search(r"[a-z]{3}", x, re.I) and (kind_of(x) or EARN.search(x) or re.match(r"(?:please )?(?:judge|rate|grade|weigh|score|evaluate)\b", t, re.I)) and not re.match(r"(?:is |are |was )?(?:bad|good|great|stupid|over|gone)$", x, re.I) else ""
    if NOTIDEA.search(t) or EARNS.search(t): return ""
    for r in ASKS:
        if m := r.match(t):
            x = m["x"].strip(" .,:;-")
            if NOTIDEA.search(x) or DAILY.match(x) and not kind_of(x): return ""
            if kind_of(x) or kind_of(t) or EARN.search(x): return x
    return ""


# ------------------------------------------------------------------ his own numbers
N = r"\$? ?(?P<{}>\d[\d,]*(?:\.\d+)?)(?P<{}k>k\b)?(?: ?(?:dollars|bucks|usd))?"
n_ = lambda a: N.format(a, a) + r"(?![\d.]*\d)"
val = lambda m, a: float(m[a].replace(",", "")) * (1000 if m[a + "k"] else 1)
PER = {"day": 365 / 12, "night": 365 / 12, "evening": 365 / 12, "weekday": 261 / 12, "week": WEEKS, "weekend": WEEKS, "month": 1, "year": 1 / 12}
_p = r"(?:a|per|each|every|/) ?(?P<{}>day|night|evening|weekday|week|weekend|month|year)"


def numbers(text):
    """what he said about money and time -> {price, unit, sold (a month), gross (a month), first, monthly (cost), hours (a week)}; only what is really there"""
    t = " ".join(str(text).lower().replace("’", "'").split()); t = re.sub(r"\b(one|two|three|four|five|six|seven|eight|nine|ten|twenty|thirty|fifty)\b", lambda m: {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10", "twenty": "20", "thirty": "30", "fifty": "50"}[m[1]], t); d = {}
    def take(key, rx, f):
        nonlocal t
        if m := re.search(rx, t): d[key] = f(m); t = t[:m.start()] + " | " + t[m.end():]
    take("hours", r"(?P<h>\d+(?:\.\d+)?) ?(?:hours?|hrs?|h) " + _p.format("p"), lambda m: float(m["h"]) * PER[m["p"]] / WEEKS)
    take("monthly", r"(?:costs?|pay(?:ing)?|fees? (?:of|is)|spend(?:ing)?|rent (?:is|of)) (?:me |us |about |around |maybe )*" + n_("a") + " " + _p.format("p"), lambda m: val(m, "a") * PER[m["p"]])
    take("gross", r"(?:mak(?:e|es|ing)|bring(?:s|ing)?(?: in)?|earn(?:s|ing)?|pays?(?: me)?|get(?:s|ting)?|charge|sell(?:s|ing)?(?: it)? for|for) (?:me |in |people |them |about |around |maybe |up to )*" + n_("a") + " " + _p.format("p"), lambda m: val(m, "a") * PER[m["p"]])
    take("unit", r"(?:costs? me|make (?:them|it|one)? ?for|buy (?:them|it)? ?for|material(?:s)?(?: costs?| is| are)?) (?:me |about |around |maybe )*" + n_("a") + r"(?: (?:each|a piece|apiece|to make|per piece))(?! ?(?:a|per|every) )", lambda m: val(m, "a"))
    take("first", r"(?:costs?(?: me)?|need|pay|spend|buy(?:ing)? (?:it|one|them)? ?for|invest) (?:me |about |around |maybe |like )*" + n_("a") + r"(?: (?:to start|up ?front|first|once|at the start|to begin|to set up))?(?! ?(?:a|per|each|every) )", lambda m: val(m, "a"))
    if "first" not in d: take("first", n_("a") + r" (?:to start|up ?front|to begin|to set up|first)\b", lambda m: val(m, "a"))
    take("sold", r"sell(?:ing)? (?:about |around |maybe |like )?(?P<a>\d[\d,]*)(?: (?!hours?|dollars|minutes?|bucks)\w+)? " + _p.format("p"), lambda m: float(m["a"].replace(",", "")) * PER[m["p"]])
    take("price", r"(?:for|at|say|charge|cost(?:s|ing)?|price(?:d)?(?: at| of)?|sell(?:ing)?(?: it| them| each)?(?: for| at)?) (?:them |people |about |around |maybe |like )*" + n_("a") + r"(?: (?:each|a piece|apiece|per piece|a pop|per order|a job|per job|per site|a site))?(?! ?(?:hours?|minutes?|days?|weeks?|months?|years?|people|percent|%))", lambda m: val(m, "a"))
    if "sold" not in d: take("sold", r"(?:about |around |maybe |like )?(?P<a>\d[\d,]*)(?: (?!hours?|dollars|minutes?|bucks)\w+)? " + _p.format("p"), lambda m: float(m["a"].replace(",", "")) * PER[m["p"]])
    return d


def sums(d):
    """his numbers worked out -> {net, hour, back (months until the first money is back)} or {}"""
    gross = d.get("gross") or (d["sold"] * d["price"] if d.get("sold") and d.get("price") else 0)
    if not gross: return {}
    net = gross - d.get("monthly", 0) - d.get("sold", 0) * d.get("unit", 0); h = d.get("hours", 0) * WEEKS
    return {"net": net, "hour": net / h if h else None, "back": d["first"] / net if d.get("first") and net > 0 else None}


# ------------------------------------------------------------------ the verdict
def fill(s):
    if "{" not in s: return s
    from . import tools_earn as E
    b = E.book(); return s.format(half=E.usd(b["half"]), rest=E.usd(b["rest"]), month=E.usd(b["month"]))


def judge(idea, more=None):
    """one idea -> everything known about it, and one of three words. more = his own numbers from a later sentence"""
    k = kind_of(idea) or {}; market = k.get("id") in ("kalshi", "options", "evals", "meme", "signals", "trade", "bet", "crypto", "mlm", "fake", "loan"); d = {**numbers(idea), **(more or {})}; s = sums(d); v = dict(id=k.get("id", ""), title=low(short(idea)) if not re.match(r"[A-Z]{2}|I\b", short(idea)) else short(idea), name=k.get("name") or cap(short(idea)), verdict=k.get("verdict", "PARK"), why=k.get("why", ""), earn=fill(k.get("earn", "")) or "I do not know", src=k.get("src", ""), lo=k.get("lo"), hi=k.get("hi"), hours=k.get("hours"), first=k.get("first", 0), costs=k.get("costs", ""), kill=k.get("kill", ""), tried=k.get("tried", ""), change=k.get("change", ""), step=k.get("step", ""), known=bool(k), his=d)
    if not k:
        v.update(why="nobody has said yet that they would pay for it", costs="I do not know", kill="building it before one person has paid", change="one person who pays or puts a deposit down", step="ask five people who have the problem, before you build or buy anything")
        if PERSON.search(idea): v.update(verdict="DROP", why="it needs you in person, and you said remote only", change="you say in-person is fine again")
    if d.get("hours"): v["hours"] = d["hours"]
    if d.get("first"): v.update(first=d["first"], costs=f"{usd(d['first'])}, as you said")
    if d.get("monthly"): v["costs"] = (f"{usd(d['first'])} first and " if d.get("first") else "") + f"{usd(d['monthly'])} a month, as you said"
    if market: return v                                                                      # no number he hopes for turns a bet into a DO
    if s:
        v.update(lo=min(0, s["net"]), hi=s["net"], earn=f"{usd(s['net'])} a month" + (f", {usd(s['hour'])} an hour" if s["hour"] is not None else ""), src="your own numbers, not tested")
        if s["net"] <= 0: v.update(verdict="DROP", why="by your own numbers it costs more than it brings", change="a higher price or a lower cost, checked with one real buyer")
        elif s["hour"] is not None and s["hour"] < FLOOR: v.update(verdict="DROP", why=f"that is less than the $8 an hour a paid study pays at least", change=f"a price that brings more than ${FLOOR} an hour")
        elif s["back"] and s["back"] > 6 and v["verdict"] != "DROP": v.update(verdict="PARK", why=f"it takes about {round(s['back'])} months to get your {usd(d['first'])} back, if every month goes as planned")
    if READY.search(idea) and v["id"] not in ("vending", "dropship", "fba", "buycourse", "domains") and not (s and s["net"] <= 0): v.update(verdict="DO", why="somebody is ready to pay, and that beats every idea here", step="answer them today: what they get, the price, half to start, and the day it is done", change="")
    return v


def short(s, most=70):
    s = re.sub(r"^(?:to |of |about |where i |that i |i (?:could |can |would )?|starting |start |started |doing |do |making |made |make |making |money with |money from |try |trying |launching |launch |maybe |just )+(?=\w)", "", s.strip(" .,:;-"), flags=re.I); s = re.sub(r"^(?:bought|sold|opened|built|rented)\b", lambda m: {"bought": "buy", "sold": "sell", "opened": "open", "built": "build", "rented": "rent"}[m[0].lower()], s, flags=re.I); s = re.split(r"[.;!?] |, (?:it|and it|that|they|which)\b| (?:it|they) (?:costs?|would|takes?|brings?)\b", s)[0]
    return s if len(s) <= most else s[:most].rsplit(" ", 1)[0]


def line(v, room=300):
    """the one line he hears: the word, the idea, why, the money and where that is from; then what kills it, the hours and what we tried, as far as it fits. The sheet has all of it"""
    e, src = v["earn"].split(";")[0], v["src"].split(";")[0].split(". ")[0]; money = "What it earns I do not know." if e.startswith("I do not know") else f"Money: {e}" + (f" ({src})." if src else ".")
    P = [f"{v['verdict']}: {v['title']}.", f"{cap(v['why'])}.", money, f"Hours: {v['hours']:g} a week." if v["hours"] else "", f"First: {v['costs'].split(';')[0]}." if v["first"] else "", "Tried here, and it failed." if v["tried"].startswith("Yes") else "", f"What kills it: {v['kill']}." if v["kill"] else "", f"First step: {v['step']}." if v["verdict"] == "DO" and v["step"] else ""]
    keep, n = set(), 0
    for i in (0, 1, 7, 2, 6, 5, 3, 4):
        if P[i] and (i in (0, 1, 7) or n + len(P[i]) < room): keep.add(i); n += len(P[i]) + 1
    return " ".join(P[i] for i in sorted(keep))


def hours_say(v): return "I do not know" if not v["hours"] else f"about {v['hours']:g} a week" + (", as you said" if v["his"].get("hours") else ", my guess")
def sheet(v):
    s = sums(v["his"]); rate = v["hi"] / (v["hours"] * WEEKS) if v["hi"] and v["hi"] > 0 and v["hours"] and not (s and s["hour"] is not None) else None
    L = [line(v), "", f"Could earn: {v['earn']}" + (f". From: {v['src']}" if v["src"] else "") + ".", *([f"At best about {usd(rate)} an hour of yours, from those two numbers."] if rate and rate >= .5 else []), f"Hours: {hours_say(v)}.", f"Costs: {v['costs']}.", f"Tried before: {v['tried'].rstrip('.') if v['tried'] else 'not that I know of'}.", f"What kills it: {v['kill']}."]
    if v["change"]: L.append(f"What would change my mind: {v['change']}.")
    if v["step"] and v["verdict"] != "DO": L.append(f"If you still want it, start here: {v['step']}.")
    return "\n".join(L)


# ------------------------------------------------------------------ remembered on this device: kind "idea", status do | park | drop | done
KEEP = 45 * 60
def all_(status=None): return [r for r in store.find("idea", scope="real", limit=2000) if status is None or r.get("status") in status]
def key_of(idea, v): w = [x for x in re.findall(r"[a-z0-9]+", short(idea, 200).lower()) if x not in STOP]; return " ".join(sorted(dict.fromkeys(w))[:12]) or v["id"]
STOP = set("a an the my some to of for and or in on with by i we it is that this sell selling start starting do doing make making business idea thing things online people maybe just try open launch money from at local little small new own".split())
def now_():
    """the idea we are on, or None: only while the last thing I did for him was about an idea"""
    m = store.meta("ideas.now") or {}; did = context.talk().get("did") or []
    if not m or time.time() - m.get("at", 0) > KEEP or did and not did[0]["tool"].startswith("idea_"): return None
    r = store.get(m["id"]); return r if r and not r["gone"] else None
def on(r): store.meta("ideas.now", {"id": r["id"], "at": time.time()}); return r
def named(words):
    """an idea by a few of its words"""
    W = {w for w in re.findall(r"[a-z0-9]+", words.lower()) if w not in STOP}; L = [(len(W & set(re.findall(r"[a-z0-9]+", f"{r['title']} {r.get('text', '')} {r.get('name', '')}".lower()))), r) for r in all_()]
    L = [x for x in L if x[0] and x[0] >= len(W) * .5]; return max(L, key=lambda x: (x[0], x[1]["at"]))[1] if W and L else None


def next_sunday(d=None): d = d or today(); return d + dt.timedelta((6 - d.weekday()) % 7 or 7)
def out(say, detail="", **k): return {"say": say, "read": True, "private": True, **({"detail": detail, "aloud": True} if detail and detail != say else {}), **k}
WORD = {"do": "DO", "park": "PARK", "drop": "DROP"}


@tool("idea_judge", "Judge one idea for making money: what it could earn and where that number is from, hours, cost, whether it was tried, what kills it, and DO, PARK or DROP", G, "write", {"idea": T})
def idea_judge(ctx, idea=""):
    text = " ".join(idea.split())
    if not text: raise Refused("Go ahead: one sentence, what you would sell and to whom.", "which", slot="idea", args={}, want="text")
    v = judge(text); key = key_of(text, v); old = next((r for r in all_() if r.get("key") == key), None); before = ""
    if old:
        before = f" You asked on {nice(old['day'])}, and " + ("it is the same answer." if old["said"] == v["verdict"] else f"then I said {old['said']}.")
        if old["status"] == "done": before = f" You did this one already, by your own word."
    status = old["status"] if old and old.get("yours") and old["status"] != "done" else v["verdict"].lower()          # what he decided himself stays decided
    open_ = next((r for r in all_(("do",)) if not old or r["id"] != old["id"]), None)
    r = store.put("idea", {"title": v["title"], "text": text, "name": v["name"], "said": v["verdict"], "status": status, "of": v["id"], "his": v["his"], "score": score(v), "day": old["day"] if old else str(today()), "asked": (old.get("asked", 1) if old else 0) + 1, "back": (old or {}).get("back", [])}, key=key, by=ctx["agent"]); on(r)
    order = f" But finish this first: {low(open_['title'])}." if v["verdict"] == "DO" and open_ else ""
    quiet = " It stays quiet until Sunday." if v["verdict"] == "PARK" and not before else ""
    if old and old.get("yours") and WORD.get(old["status"]) not in (None, v["verdict"]): before = f" You decided {WORD[old['status']]} yourself, and that stands."
    return out(line(v) + order + before + quiet, sheet(v) + (f"\n{(order or before or quiet).strip()}" if order or before or quiet else ""), verdict=v["verdict"], idea=r["title"], follow=["Why?", "Do it anyway" if v["verdict"] != "DO" else "Park it", "What would change your mind?"])


def score(v):
    """which parked idea is worth another look: dollars an hour at the middle of the range, less what has to be paid first; unknown money counts as little, never as nothing"""
    mid = ((v["lo"] or 0) + v["hi"]) / 2 if v["hi"] is not None else 20
    return round(mid / ((v["hours"] or 6) * WEEKS) - min(v["first"], 2000) / 200, 2)


PART = {"earn": r"money|earn|make|numbers?|pay|worth", "hours": r"hours?|time|long", "cost": r"cost|price|need", "tried": r"tried|try|before|tested", "kill": r"kill|wrong|risk|catch|problem|fail", "change": r"change|mind|make it a do|instead"}
@tool("idea_why", "The whole sheet behind a verdict, or one part of it", G, "read", {"part": {"type": "string", "enum": [*PART, "all"]}, "idea": T})
def idea_why(ctx, part="all", idea=""):
    r = named(idea) if idea else now_()
    if not r and not (idea and kind_of(idea)): raise Refused("Which idea? Say it once more, and I judge it.", "bad_input")
    if r: on(r)
    v = judge(r["text"], r.get("his")) if r else judge(idea)
    if part == "all": return out(f"{cap(v['kill'])}. That is what kills it. Hours: {hours_say(v)}. Cost: {v['costs']}. " + (f"I change my mind for this: {v['change']}." if v["change"] else ""), sheet(v))
    say = {"earn": f"Could earn: {v['earn']}" + (f". That is from {v['src']}." if v["src"] else "."), "hours": f"Hours: {hours_say(v)}.", "cost": f"Costs: {v['costs']}.", "tried": v["tried"] or "Not that I know of. Nothing about it is in our notes or on the rejected list.", "kill": f"What kills it: {v['kill']}.", "change": f"This: {v['change']}." if v["change"] else "It is a DO already."}[part]
    return out(say, say + "\n\n" + sheet(v))


@tool("idea_facts", "Judge the idea again with his own numbers: price, cost, hours, or a buyer who is ready", G, "write", {"facts": T}, need=["facts"])
def idea_facts(ctx, facts):
    r = now_()
    if not r: raise Refused("Which idea are those numbers for? Say the idea first.", "bad_input")
    if WORN.fullmatch(bare(facts)) and r.get("of") in ("sellown", "sellbig"): on(r); return out(f"Then sell it as it is, for parts or repair, and say what is wrong in the first line. It brings less, and nobody sends it back. Still {r['said']}: {r['title']}.", follow=["Why?", "Drop it"])
    d = {**(r.get("his") or {}), **numbers(facts)}; text = r["text"] + (". " + facts if READY.search(facts) else ""); v = judge(text, d); was = r["said"]
    r = on(store.put("idea", {"text": text, "his": d, "said": v["verdict"], "status": v["verdict"].lower(), "yours": None, "score": score(v)}, id=r["id"], by=ctx["agent"])); word = "Still" if was == v["verdict"] else "That changes it."
    return out(f"{word} {line(v)}", sheet(v), verdict=v["verdict"], idea=r["title"], follow=["Why?", "Drop it" if v["verdict"] != "DROP" else "Park it"])


@tool("idea_set", "He decides himself: do, park, drop or done", G, "write", {"to": {"type": "string", "enum": ["do", "park", "drop", "done"]}, "idea": T}, need=["to"])
def idea_set(ctx, to, idea=""):
    r = named(idea) if idea else now_()
    if not r: raise Refused(f"I have no idea on file like that{': ' + idea if idea else ''}.", "bad_input")
    v = judge(r["text"], r.get("his"))
    if to == "do" and v["id"] in ("kalshi", "options", "evals", "meme", "signals", "trade", "bet", "crypto", "loan", "fake", "mlm"): on(r); return out(f"That one stays off my list: {v['why']}. It is your money and your call, but I do not help with it.")
    r = on(store.put("idea", {"status": to, "yours": to, "ended": str(today()) if to in ("done", "drop") else None}, id=r["id"], by="owner")); t = r["title"]
    return out({"do": f"Then we do it: {low(t)}. First step: {v['step'] or 'ask one person to pay for it'}." + (f" I still say this kills it: {v['kill']}." if v["verdict"] != "DO" else ""), "park": f"Parked: {low(t)}. You hear nothing about it before {next_sunday():%A}.", "drop": f"Dropped: {low(t)}. Off your mind.", "done": f"Written down as done: {low(t)}."}[to], idea=t)


def best(L=None):
    """the one parked idea worth another look; one that came back before stands further behind each time"""
    L = all_(("park",)) if L is None else L; return max(L, key=lambda r: ((lambda s, n: s / (1 + 3 * n) if s > 0 else s - n)(r.get("score", 0), len(r.get("back") or [])), r["at"]), default=None)


@tool("idea_sunday", "The best parked idea, one only. Quiet on every other day unless he asks", G, "write", {"asked": {"type": "boolean"}})
def idea_sunday(ctx, asked=True):
    d, sunday = str(today()), today().weekday() == 6; L = all_(("park",)); seen = store.meta("ideas.sunday") or {}
    if not asked and (not sunday or seen.get("day") == d): return {"say": "", "quiet": True}
    if not L: return {"say": "", "quiet": True} if not asked else out("Nothing is parked. Nothing is waiting for you.")
    r = next((x for x in L if x["id"] == seen.get("id")), None) if seen.get("day") == d else None; r = r or best(L); v = judge(r["text"], r.get("his"))
    if sunday and seen.get("day") != d: store.meta("ideas.sunday", {"day": d, "id": r["id"]}); r = store.put("idea", {"back": [*(r.get("back") or []), d]}, id=r["id"], by=ctx["agent"])
    on(r); n = len(r.get("back") or []); rest = len(L) - 1
    old = f" It has come back {n} Sundays without a start, so I would drop it." if n >= 3 else ""
    return out(f"{'Sunday. ' if sunday else ''}One parked idea is worth another look: {low(r['title'])}. {'Money: ' + v['earn'] if not v['earn'].startswith('I do not know') else 'What it earns I do not know'}. First step: {v['step'] or 'ask one person to pay for it'}.{old} Do it, keep it parked, or drop it?", sheet(v) + f"\n\n{rest} more {'is' if rest == 1 else 'are'} parked and stay quiet.", idea=r["title"], follow=["Do it anyway", "Park it", "Drop it"])


@tool("idea_list", "Every idea on file by its verdict", G, "read", {"which": {"type": "string", "enum": ["park", "drop", "do", "done", "all"]}})
def idea_list(ctx, which="all"):
    L = all_(None if which == "all" else (which,)); name = {"park": "parked", "drop": "dropped", "do": "to do", "done": "done", "all": "on file"}[which]
    if not L: return out(f"No idea is {name}." + ("" if which != "all" else " Say one out loud, and I judge it."))
    A = [f"{len(X)} {n}" for s, n in (("do", "to do"), ("park", "parked"), ("drop", "dropped"), ("done", "done")) if (X := [r for r in L if r["status"] == s])]; b = best([r for r in L if r["status"] == "park"])
    return out(f"{', '.join(A)}." + (f" The best one parked: {low(b['title'])}." if b else ""), "\n".join(f"{WORD.get(r['status'], 'DONE')}: {r['title']} ({nice(r['day'])})" for s in ("do", "park", "drop", "done") for r in L if r["status"] == s))


# ------------------------------------------------------------------ which of these a sentence means. Nothing is changed here
IT = r"(?:it|that|this|that one|this one|that idea|this idea|the idea)"
ON = [(k, re.compile("^" + r + "$", re.I)) for k, r in (
    ("why", r"(?:but |and |ok )?why(?: (?:not|drop|park|do|is that|so|that|do you say that|drop it|park it))?|how come|explain(?: that| it)?|show me (?:the )?(?:numbers|sheet|why)|(?:give me |tell me )?(?:the )?(?:details|more|the rest)|more"),
    ("why2", r"(?:and |but |so )?(?:what(?:'s| is| are| would| could| does| do)?|how|did|have|has|where) .{0,60}\b(?:kills?|earn|make|costs?|hours|time|tried|try|change your mind|catch|risks?|go wrong|numbers?|long|makes? it a do)\b.{0,24}"),
    ("do", rf"(?:no[, ]+|ok[, ]+|yes[, ]+)?(?:(?:i(?:'ll| will)|let'?s|we) )?do (?:{IT} )?(?:anyway|any way|regardless)|(?:ok[, ]+|yes[, ]+)?(?:let'?s do|make) (?:{IT})(?: a do| anyway)?|i(?:'ll| will|'m going to) do (?:{IT})(?: anyway)?"),
    ("park", rf"(?:ok[, ]+|no[, ]+|yes[, ]+|then )?(?:keep |leave )?(?:{IT} )?park(?:ed)?(?: {IT})?(?: (?:then|for now|please|anyway))?|(?:ok[, ]+)?(?:keep|leave) {IT} parked|not now|later|maybe later"),
    ("drop", rf"(?:ok[, ]+|no[, ]+|yes[, ]+|then )?(?:drop|forget|kill|scrap|bin|trash)(?: (?:about )?{IT})?(?: (?:then|please|anyway))?"),
    ("done", rf"(?:i )?(?:did|finished|done with) {IT}|{IT}(?:'s| is) done"))]
LISTS = [(re.compile("^" + r + "$", re.I), x) for r, x in (
    (r"(?:show |list |what are |tell me |read )?(?:me )?(?:all )?(?:my |the |our )?(?P<w>parked|dropped) (?:ideas?|list)|(?:what|which)(?: of my)? ideas? (?:is|are|did (?:i|we|you)|have (?:i|we)|do i have) (?P<w2>parked?|dropped|drop)(?: .{0,20})?|(?:what|which) (?:is|are) (?P<w3>parked|dropped)|what(?:'s| is) (?:in the )?(?:parking lot|parked)", "list"),
    (r"(?:show |list |what are |read )?(?:me )?(?:all )?(?:of )?my (?:money |business )?ideas(?: list)?|what ideas (?:do i have|have i had|did i have)|(?:show me |open )?the idea (?:list|judge)|how many ideas (?:do i have|have i got).*", "all"),
    (r"(?:what(?:'s| is)|show me|give me|tell me|which is) (?:my |the )?best (?:parked )?idea(?: (?:right now|so far|this week|i had|parked))?|(?:the |my )?sunday idea|(?:any|which|what) (?:parked )?ideas? (?:worth|deserves?|for) (?:another look|a second look|a look|sunday|this week|doing)|which idea (?:is back|comes? back)", "best"))]
SET = re.compile(r"^(?:please )?(?P<to>park|drop|forget|kill|scrap|revive|bring back|do|done with|finished) (?:about )?(?:the |my |that )?(?P<x>.+?) idea(?: anyway| please)?$", re.I)


ALONE = re.compile(r"(?:(?:i(?: have|'ve)?(?: just)? (?:got|had|have) |i've |here'?s |here is )?(?:an?|another|a new|one more|my)? ?(?:new |business |money )?idea(?: for you)?|(?:judge|rate) (?:this|my idea|an idea|this idea)(?: for me)?|(?:can|will) you judge (?:an|my) idea|can i (?:tell|give) you an idea)", re.I)
TRIED = re.compile(r"(?:did|have|has) (?:we|i|you|jarvis) (?:already |ever |not )*(?:try|tried|test|tested|done|do|look(?:ed)? (?:at|into)) (?P<x>.+?)(?: (?:already|before|yet|once))?", re.I)


def mine(text):
    """-> (tool, inputs) or None"""
    t = bare(text)
    if not t: return None
    if ALONE.fullmatch(t): return "idea_judge", {}
    if (m := TRIED.fullmatch(t)) and kind_of(m["x"]): return "idea_why", {"part": "tried", "idea": m["x"]}
    new = kind_of(t); n = now_() if new else None
    if new and READY.search(t) and (not n or new["id"] != n.get("of")) and re.search(r"\bfor\b", t): return "idea_judge", {"idea": t}          # "my neighbor wants to pay me for a website"
    if new and (x := idea_of(t)) and (not n or new["id"] != n.get("of")): return "idea_judge", {"idea": x}          # a new one, not a question about the last
    if m := SET.match(t):
        if named(m["x"]): return "idea_set", {"to": {"park": "park", "revive": "park", "bring back": "park", "do": "do", "done with": "done", "finished": "done"}.get(m["to"].lower(), "drop"), "idea": m["x"]}
    for r, how in LISTS:
        if m := r.match(t):
            if how == "best": return "idea_sunday", {}
            if how == "all": return "idea_list", {}
            w = next((x for x in m.groups() if x), "parked").lower(); return "idea_list", {"which": "drop" if w.startswith("drop") else "park"}
    if len(t) < 400 and any(r.match(t) for _, r in ON) or numbers(t) or READY.search(t) or WORN.fullmatch(t):
        if now_():
            for k, r in ON:
                if not r.match(t): continue
                if k == "why": return "idea_why", {}
                if k == "why2": p = next((p for p, x in PART.items() if re.search(rf"\b(?:{x})\b", t, re.I) and not (p == "earn" and re.search(r"\bcosts?\b|kill|makes? it a do", t, re.I))), "all"); return "idea_why", {"part": p}
                return "idea_set", {"to": k}
            if WORN.fullmatch(t): return ("idea_facts", {"facts": t}) if now_().get("of") in ("sellown", "sellbig") else None
            if re.match(r"(?:and |but |no |well |it|that|they|each|i(?:'d| would| can| could|'ll)? (?:make|need|charge|sell|spend|pay|get|can|could)|some(?:one|body)|a (?:client|customer|friend|guy|lady|shop|business)|my (?:friend|boss|neighbou?r|cousin)|say |with |if |for \$?\d|\$?\d)", t, re.I) and not idea_of(t): return "idea_facts", {"facts": t}
    x = idea_of(t); return ("idea_judge", {"idea": x}) if x else None


def first(text, page=False):
    """asked by the planner before the work block, "why?" and the splitter get the sentence (they would take "should I start a YouTube channel", "why" and "it costs 8, I sell 10 a week"). page = the answer before came from the page, so a bare "why" or "drop it" is about that one"""
    from . import tools_bills, tools_goals, tools_path
    if x := tools_path.first(text): return None if store.meta("stop") else x                                                                                # a deal: first email, price, proposal, yes, thank-you (core/tools_path.py); also while another question is open
    if context.talk().get("ask"): return None
    x = tools_goals.early_goals(text) or tools_bills.early_bills(text) or early_ideas(text)
    return None if x and page and (x[0] == "idea_facts" or x[0] in ("idea_why", "idea_set") and "idea" not in x[1] or x[0] == "move_mark" and not tools_goals.OWN.fullmatch(bare(text))) else x
def early_ideas(text):
    try: return mine(text)
    except Exception as e: store.log("jarvis", f"tools_ideas could not read a sentence: {type(e).__name__}", level="warn"); return None          # a fault here never stops the rest of him
tools.EARLY[:] = [f for f in tools.EARLY if f.__name__ != "early_ideas"]; tools.EARLY.insert(0, early_ideas)
