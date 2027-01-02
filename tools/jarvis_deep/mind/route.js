/* JARVIS in the Claude app: what kind of question is this (2027-01-01). Decided on the page in no time and for free; Claude can still send it back
 * (@@look, @@desk in character.js), so a wrong guess costs a few seconds and never an answer.
 *   lane   talk   small talk, feelings, jokes, writing, opinions, sums: what never changes. One call, no web.
 *          world  everything else in the world: one call that may search the web, words from the first second.
 *          own    his accounts, bots, pages, plans, agency: tools over his data (the web as one of them).
 *          mail   Gmail, Notion, calendar: own, and the web is shut.
 *          order  "add a feature to ...": a clear order for his builder.
 * Pure; test: tests/test_p0101_appbrain_mind.mjs */
export const norm = (s) => String(s || '').toLowerCase().replace(/[’‘`´]/g, "'").replace(/[“”]/g, '"').replace(/\s+/g, ' ').trim();
const bare = (s) => norm(s).replace(/^(?:(?:hey|hi|yo|ok|okay|so|well|um+|uh+|please|jarvis|and|but|also|now|sir|man|bro|dude)[,.!]? )+/, '').replace(/[,.!?]*(?: (?:please|jarvis|sir|man|bro|dude|thanks|thank you))*[.!?]*$/, '');

/* his own things. MINE names them; WEAK only counts together with "my / our / we" */
const MINE = /\b(?:atlas|zlarior|rapids?(?: eod)?|builder 50k|mffu|olympus|nq summit|war room|botlight|bot light|weekly command|second brain page|keep.?alives?|ninja ?trader|start_bot|decisions page|kalshi (?:page|bot|paper|box)|paper bot|my bots?|the bots?|trading pc|lit strategy|agency hq|mercury|(?:turn|switch|put|get|go) (?:my |the )?(?:trading|bots?) (?:back )?(?:on|off)|trading (?:back )?(?:on|off)|(?:which|what|best|useful|my|your) (?:\w+ )?dashboards?)\b/;
/* the same words in the rest of the world */
const SKY = /\b(?:planets?|mons|mount|mountain|sun|orbit|retrograde|astrology|thermometer|fish|tuna|poison\w*|toxic|metal|element|gods?|goddess|myth\w*|greek|roman|shrugged|titan|freddie|queen|boston dynamics|rocket|moon|stones?|river|camera|white ?water|raft\w*|hawks?)\b/;
const WEAK = /\b(?:accounts?|evals?|evaluations?|pay ?outs?|draw ?down|room|balances?|profits?|p ?& ?l|pnl|trades?|trading|strateg(?:y|ies)|backtests?|stats|win rate|agency|leads?|prospects?|clients?|customers?|websites?|sites?|pipeline|proposals?|outreach|dashboards?|pages?|data|numbers|money|spending|spent|costs?|income|budget|bills?|plans?|week|month|day|year|goals?|tasks?|to.?do(?:s| list)?|priorit\w+|decisions?|planner|files?|docs?|notes?|projects?|progress|system|setup|rules|tests?|ideas?)\b/;
const POSS = /\b(?:my|our|mine|ours|we|we've|we're|i've|have i|did i|am i|do i have(?! to)|i have(?! to)|i had(?! to)|i made|i lost)\b/;
const NOTME = /\bmy (?:mom|mum|dad|mother|father|brother|sister|wife|husband|girlfriend|boyfriend|friend|boss|dog|cat|kid|son|daughter|car|phone|iphone|laptop|macbook|pc|computer|head|back|knee|stomach|hair|skin|body|sleep|room(?:mate)?|bed|house|apartment|kitchen|landlord|teacher|class|school|essay|paper|homework|exam|resume|cv)\b/;
const DOCS = /\b(?:tested and rejected|did we (?:test|try)|have we (?:tested|tried)|what did we|account rules?|first payout|payout rules?|sim payouts?)\b/;
const TODAY = /^(?:what (?:should|do|can) i (?:do|focus|work|start)|what(?:'s| is| are)? (?:my|the) (?:plan|priorit\w+|focus|next step|top)|what(?:'s| is) next|where do i start|brief me|give me (?:my|the|a) (?:brief|briefing|rundown|update|status)|catch me up|status(?: report)?|how are (?:we|things) (?:doing|going|looking)|what(?:'s| is| has)? changed|what did i miss|anything (?:new|important|urgent|i should know)|how much (?:am i|are we|have i|did i|do i))\b/;

const MAIL = /\b(?:e-?mails?|gmail|inbox|unread|(?:my|the|any|new) mail|wrote to me|sent me (?:an?|the)|my (?:notion|calendar|schedule|agenda|appointments?|meetings?)|notion|on my calendar|am i (?:free|busy)|(?:any|next|what) (?:meetings?|appointments?))\b/;
const MAILNOT = /\b(?:write|draft|compose) (?:me )?(?:a|an) (?:cold |sales |follow.?up |polite |short |angry )*e-?mail\b(?!.*\b(?:reply|answer|inbox|gmail|draft in)\b)|\be-?mail (?:marketing|campaign|templates?|subject lines?|etiquette)\b|\bwhat is (?:an? )?(?:e-?mail|gmail|notion)\b|\b(?:how (?:do|can|to)|best way).*\be-?mails?\b/;

/* a job for his builder: a verb of building + a thing that is his */
const BUILD = /^(?:(?:can|could|would|will) you |i (?:want|need|would like|'d like) (?:you )?(?:to )?|let's |go |just |make it so |have (?:him|claude|them) )*(?:add|build|create|make|put|install|fix|repair|change|redesign|rework|improve|rename|move|remove|replace|hook up|connect|wire|upgrade|update)\b/;
const THING = /\b(?:features?|buttons?|panels?|widgets?|tabs?|sections?|screens?|dashboards?|pages?|war room|olympus|jarvis|planner|home page|kalshi|nq summit|agency hq|the (?:app|site|website|globe|reactor|menu|board|map)|dark mode|yourself|your (?:voice|look|color|colour|screen|memory)|notifications?|alerts?)\b/;
const THINGNOT = /\b(?:workout|meal|diet|study|travel|trip|essay|poem|story|song|joke|recipe|resume|cv|playlist|spreadsheet|for (?:a|my|the) (?:client|customer|friend|mom|dad|school|class)|landing page for|website for|page for a|in (?:python|javascript|html|react|excel|css)|wordpress|shopify|wix)\b/;
const WISH = /^(?:send|give|hand|pass) (?:this|that|it) to (?:claude(?: code)?|the builder)\b|^(?:tell|ask) (?:claude code|the builder) to\b|\b(?:feature request|new feature)\b/;

/** his own system is meant, so the maker must not take it: these names always, the bare words (a panel, a feature) only while no made thing is open */
const OURS = /\b(?:olympus|jarvis|war room|(?:weekly )?planner|nq summit|agency hq|(?:the|my) kalshi|kalshi (?:page|bot|panel)|second brain|the (?:app|globe|reactor)|yourself|your (?:voice|look|colou?r|screen|memory|face)|(?:claude code|the builder))\b/, BARE = /\b(?:features?|panels?|widgets?|dark mode|notifications?|alerts?)\b/;
export const ours = (q, open) => { const t = bare(q); return WISH.test(t) ? !open : (BUILD.test(t) && (OURS.test(t) || (!open && BARE.test(t) && !THINGNOT.test(t) && !/\b(?:website|web ?site|landing page|app|game|deck) (?:for|about|that|with|to)\b/.test(t)))); };

/* what can have changed since a model learned it */
const FRESH = /\b(?:today|tonight|tomorrow|yesterday|right now|currently|current|latest|newest|recent(?:ly)?|news|headlines?|this (?:week|month|year|season|morning|weekend)|last (?:night|week|month|game|match|fight)|next (?:game|match|fight|week|month|election|launch|season|episode)|upcoming|live|scores?|standings|who won|who(?:'s| is) winning|playing tonight|prices?|cost|how much (?:is|are|does|do)|worth|cheapest|best (?:deal|price)|stock|shares|bitcoin|btc|eth|ethereum|crypto|gold price|oil|rates?|mortgage|inflation|cpi|fed\b|fomc|jobs report|earnings|weather|forecast|temperature outside|rain|snow|open (?:now|today|on)|hours|closed|president|prime minister|ceo|mayor|governor|senator|king|pope|champion|net worth|how old is|still alive|is .{2,30} dead|died|release(?:d|s)? date|coming out|come out|out yet|version|update|ios|iphone \d+|tesla|nvidia|openai|anthropic|tax(?:es)? (?:bracket|rate|deadline)|minimum wage|visa|law|legal|election|polls?|war|strike|traffic|flights?|tickets?|box office|trending|viral|20(?:2[5-9]|3\d))\b/;
/* what never does */
const STILL = /^(?:(?:write|draft|compose|rewrite|rephrase|shorten|translate|proofread|correct|finish|continue|rhyme|roast|sing|imagine|pretend|play|let's play|quiz me|test me|tell me (?:a|an|another|something) ?(?:joke|story|riddle|secret|funny|scary|weird|interesting)?|make me laugh|cheer me|motivate me|calm me|talk to me|i'm bored|im bored|thank|thanks|good (?:morning|night|evening|afternoon)|hello|hi|hey|yo|sup|what's up|whats up|how are you|how do you feel|who are you|what are you|are you|do you (?:like|love|hate|ever|have|think|believe|dream|know me)|what do you think of me|i (?:feel|am|'m|love|hate|miss|think|don't|can't|just|need to vent)|debate me|argue)\b)/;
/* and these only when they are the whole sentence: "why" is talk, "why is the sky dark" is a question */
const WORD = /^(?:nice|cool|lol|haha+|ok(?:ay)?|yes|yeah|yep|no|nope|nah|maybe|sure|really|why|wow|damn|good|great|perfect|true|fair|whatever|right|got it|makes sense)(?: (?:one|point|enough|man|bro|sir|then))?[.!?]*$/;
/* the talk itself */
const TALKED = /\b(?:what (?:did|have|were) (?:we|i|you) (?:just |been )?(?:talk\w*|discuss\w*|say|said|ask\w*|tell|told)|what was (?:my|your) (?:last|first) (?:question|answer|message)|(?:sum up|summari[sz]e|recap) (?:this|our) (?:talk|chat|conversation))\b/;
/* how he feels is talk, whatever day it is */
const FEEL = /^(?:i(?:'m| am| feel| felt|'ve been| have been| got| was| just| failed)|im|(?:she|he|they|we|my (?:girl|girlfriend|boyfriend|ex|dog|cat|mom|dad|grandma|grandpa|grandmother|grandfather|friend|uncle|aunt))|feeling|today (?:was|is|has been)|this (?:week|day) (?:was|is|has been)|my (?:day|week) (?:was|is|has been))\b.*\b(?:crap|shit|awful|terrible|horrible|sad|down|low|lonely|alone|tired|exhausted|burn(?:t|ed) out|stressed|anxious|angry|mad|furious|lost|stuck|failure|loser|worthless|hopeless|numb|scared|afraid|overwhelmed|depressed|heartbroken|jealous|ashamed|guilty|bored|happy|proud|excited|rejected|dumped|ghosted|cheated|fired|failed|died|broke up|passed away|rough|hard|bad|great|amazing)\b/;
const SUM = /^(?:what(?:'s| is) |calculate |how much is |solve )?[\d(.][\d\s,.()+\-*/x×÷^%$=]*(?:plus|minus|times|divided by|percent of|% of|squared|[\d)%])?[\d\s,.()+\-*/x×÷^%$=]*\??$/;
const TIMELESS = /\b(?:riddle|joke|poem|haiku|rap|lyrics for|story about|essay|cover letter|code|function|regex|script|sql|python|javascript|css|html|algorithm|equation|derivative|integral|prove|proof|probability of|square root|synonyms?|antonyms?|rhymes? with|spell|grammar|translate|in (?:spanish|french|german|italian|greek|portuguese|japanese|latin)|meaning of life|trolley problem|would you rather|hypothetically|brainstorm|name ideas?|names for|slogans?|captions?|pickup lines?|comebacks?)\b/;

const HARDQ = /\b(?:strateg(?:y|ies|ic)|trade.?offs?|forecast|scenarios?|business plan|root cause|risk of ruin|expected value|analy[sz]e|analysis|prove that|derive|optimi[sz]e|debug|architecture|deep dive|think (?:hard|carefully|it through)|in depth|thoroughly|game theory|step by step plan|plan (?:for )?my (?:life|year|career|business))\b/;
const DEEP = /\b(?:deep(?:er| dive)?|in depth|in detail|detailed|everything (?:about|you know)|thorough(?:ly)?|long version|full (?:explanation|story|guide)|explain (?:it )?(?:fully|properly)|teach me|essay|report on|research)\b/;
/* a real decision with something at stake: this one is planned, drafted and read again (think.js); "should i learn python" is not, his plan pays for every call */
const DECIDE = /\b(?:should (?:i|we)|help me (?:decide|choose|figure out)|(?:is it|would it be) (?:worth|smart|stupid|a mistake|a good idea|better)|what would you do|which (?:one )?(?:should|would|is better)|can i afford|talk me (?:out of|into)|pros and cons|better off|or (?:should|keep|stay|wait))\b/, STAKE = /\b(?:jobs?|quit|career|salary|raise|house|home|apartment|rent|lease|mortgage|loan|debt|credit|savings?|save|invest\w*|retire\w*|ira|401k|car|truck|mov(?:e|ing) (?:to|out|in)|marry|marriage|divorce|break up|degree|college|school|drop out|business|company|partner|hire|fire|client|contract|deal|price|charge|offers?|sue|lawyer|surgery|insurance|full.?time|\$ ?\d[\d,.]*k?|\d+ ?k|\d+ (?:dollars|bucks))\b/;
const BIGQ = /\b(?:trade.?offs? (?:of|between)|business plan|root cause|risk of ruin|game theory|think (?:hard|carefully|it through)|step by step plan|plan (?:for )?my (?:life|year|career|business)|worst case|best strategy (?:for|to)|what(?:'s| is) the smartest)\b/;
/* several searches and a report, only when he says so */
const RESEARCH = /^(?:(?:can|could|would) you |i (?:want|need) (?:you )?to |go |now |just )*(?:do (?:some |a |me a |your |the )?(?:deep |real |proper |thorough |market )?(?:research|deep dive|homework)|research|deep.?research|investigate|dig (?:deep )?into|deep dive (?:on|into)|look (?:deep(?:ly)? )into|look into .{3,}\b(?:deeply|properly|thoroughly|for me)|find (?:out )?everything|study up on|write (?:me )?a (?:research )?report (?:on|about)|give me a (?:full |deep |research )*report (?:on|about)|(?:get|find) me the facts (?:on|about))\b|\b(?:research (?:it|this|that) (?:deeply|properly|thoroughly|for me)|with (?:several|many|real|multiple) sources|deep research)\b/;
const BACK = /\b(?:it|its|it's|that|that's|this|these|those|they|them|their|he|him|his|she|her|there|one|ones|both|either|same|again|more|else|other|another|instead|then|so)\b|^(?:why|how|how so|how come|when|where|who|and|but|or|what about|how about|really|are you sure|source|sources|says who|go on|continue|shorter|longer|simpler|explain|example|for example|like what|such as)\b/;
/* a piece of a sentence hangs on the one before: "for two people", "cheaper ones", "on android", "the second option" */
const BIT = /^(?:for|in|on|with|without|under|over|at|to|from|about|only|just|not|no|even|still|than|using|as)\b|^(?:cheaper|better|bigger|smaller|faster|slower|easier|harder|closer|earlier|later|newer|older|healthier|stronger|simpler|funnier|nicer|warmer)\b|\b(?:first|second|third|fourth|last|next|cheaper|better|other) (?:ones?|options?|step|part|point|idea|pick|choice|way|source|reason)\b|^(?:step|number|option|part|point) (?:\d|one|two|three|four|five)\b/;
const PLACE = /\b(?:weather|forecast|rain|snow|temperature|near me|nearby|around here|close to me|closest|nearest|in my (?:area|town|city)|local|where can i (?:eat|get|buy|go)|open now|sunset|sunrise)\b/;

/** o: { last: { lane } of the turn before, apps: [ids that are on], pictures, hard } -> { lane, web, hard, deep, back, place, fresh } */
export function route(q, o) {
  o = o || {}; const t = bare(q), n = t.split(' ').length, last = o.last || null, big = (!!o.hard || (n >= 7 && ((DECIDE.test(t) && STAKE.test(t) && !/^(?:how|where|when|who|explain|what (?:kind|sort|should|time|color|is|are|does))\b|\bshould i (?:be worried|expect|call|wear|say)\b/.test(t)) || BIGQ.test(t)) && !/^(?:what(?:'s| is| are| does) (?:a|an|the)? ?\w+(?: \w+)?|define)\??$/.test(t)));
  const fresh = FRESH.test(t), deep = DEEP.test(t), hard = !!o.hard || HARDQ.test(t) || t.length > 420, place = PLACE.test(t);
  const back = !!last && ((n <= 14 && BACK.test(t)) || (n <= 6 && BIT.test(t))), R = (lane, web) => ({ lane, web, hard: hard || big, deep, back, place, fresh, big: big && lane !== 'order' && lane !== 'mail', research: false });
  if (RESEARCH.test(t) && !MAIL.test(t) && !(MINE.test(t) && !SKY.test(t)) && n > 1) return { ...R('world', true), research: true, big: false };
  if (WISH.test(t) || (BUILD.test(t) && THING.test(t) && !THINGNOT.test(t) && !/\?$/.test(norm(q).replace(/^(?:can|could|would|will) you.*$/, '')))) return R('order', false);
  if (TALKED.test(t)) return R('talk', false);
  if (FEEL.test(t) && !MINE.test(t) && !/^(?:how|what|why|who|when|where|can|should)\b|\?$/.test(norm(q))) return R('talk', false);
  if (MAIL.test(t) && !MAILNOT.test(t)) return R('mail', false);
  const mine = (MINE.test(t) && !(SKY.test(t) && !/\b(?:my|our|we)\b/.test(t))) || DOCS.test(t) || TODAY.test(t) || (POSS.test(t) && WEAK.test(t) && !NOTME.test(t));
  if (mine) return R('own', fresh || /\b(?:market|nq|nasdaq|fed|news|rules?|law|tax)\b/.test(t));
  if (back && last.lane === 'mail') return R('mail', false);
  if (back && last.lane === 'own' && !fresh) return R('own', false);
  if (!t || SUM.test(t) || WORD.test(t)) return R('talk', false);
  if (!fresh && (STILL.test(t) || TIMELESS.test(t))) return R('talk', false);
  if (back && last.lane === 'talk' && !fresh && n <= 6) return R('talk', false);
  if (o.pictures && !fresh) return R('talk', false);
  return R('world', true);
}
/** how alike two questions are, 0..1 (for "he asked this before") */
const SMALL = new Set('the a an of to in on is are was were do does did i me my you your it and or for with what whats how please jarvis can could tell so just now then that this'.split(' '));
const bag = (s) => new Set((norm(s).match(/[a-z0-9]+/g) || []).filter((w) => !SMALL.has(w)));
export function alike(a, b) { const A = bag(a), B = bag(b); if (!A.size || !B.size) return norm(a).replace(/\W/g, '') === norm(b).replace(/\W/g, '') ? 1 : 0; let n = 0; for (const w of A) if (B.has(w)) n++; return n / (A.size + B.size - n); }
