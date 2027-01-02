// Slides with something to say, by topic (PAPERS, 2027-01-02). Facts are common textbook knowledge, rounded, no invented studies and no quotes. One line a slide: type|...~what to say out loud
//   big|number|what it is|small line      say|one sentence|small line      three|heading|head: text|..      bars|heading|unit|label=value|..      time|heading|when: what|..
//   versus|heading|left: a; b; c|right: a; b; c      steps|heading|one|two|..
// [words, icon, title, sub, slides]
export const PACKS = [
  ['coffee', 'cup', 'Coffee', 'What is really in the cup', `big|2 billion|cups are drunk every day|Roughly one for every four people alive~Start here and wait a second. The number does the work.
time|How a berry took over the world|about 850: Goats and a herder in Ethiopia, says the legend|1500s: Coffee houses in Mecca, Cairo and Istanbul|1650s: The first coffee houses open in England|1901: An espresso machine is patented in Milan|1971: A small store opens at a market in Seattle~Tell the goat story, then say that it is only a legend. People like that.
three|What the bean goes through|Picked: The fruit looks like a cherry, the bean is its seed|Roasted: Green turns brown at around 200 C, and the smell appears|Ground: From now on it loses smell by the minute~If you can, pass a few beans around at this slide.
bars|How much caffeine is in it|mg|Energy drink, 250 ml=80|Espresso, one shot=65|Filter coffee, a mug=95|Black tea, a cup=47|Cola, a can=34~Typical values. The surprise is the mug: it beats the espresso.
versus|Two plants, two tastes|Arabica: High mountains; Sweeter and softer; More than half of the world's coffee|Robusta: Low and hot land; Bitter and strong; About twice the caffeine~Ask who knows which one is in their kitchen.
steps|A better cup tomorrow morning|Buy whole beans and grind right before|Two level tablespoons for each 180 ml of water|Water just off the boil|Drink it within half an hour~This is the part people write down. Leave it up a little longer.
say|Caffeine takes about five hours to halve.|A coffee at four is still half there at nine~End on this. It is useful and nobody forgets it.`],
  ['sleep(?:ing)?|insomnia', 'star', 'Sleep', 'The third of your life that runs the other two', `big|1 in 3|adults does not sleep enough|Seven hours is the line doctors draw~Ask for hands: who slept seven hours last night?
three|What happens while you lie there|Cleaning: The brain washes out what the day left behind|Filing: What you learned moves into long memory|Repair: Muscles and the immune system get their work done~One sentence each. Do not read them out.
bars|How much people need|hours|Newborn=16|School child=10|Teenager=9|Adult=8|Over 65=7.5~Middle of the recommended ranges. Teenagers are not lazy, their clock runs late.
versus|One short night|What you think: I am fine; I only need coffee; I will catch up on Sunday|What is measured: Slower reactions; More hunger; Worse mood and worse decisions~After about 17 hours awake, reactions look like those after a drink or two.
time|A good evening, backward|2 PM: Last coffee|7 PM: Last heavy meal|9 PM: Lights down, screens away|10 PM: Cool, dark, quiet room|Same time: Also on Saturday~Work backward from the time you want to sleep.
steps|Try this for one week|Get up at the same time every day|Daylight in the first hour|No phone in the bedroom|Write down what worries you, before bed~Ask everyone to choose one, only one.
say|Nobody was ever their best self on five hours.|Start tonight~Stop talking here.`],
  ['(?:artificial intelligence|a\\.?i\\.?|machine learning|chatgpt|chat ?bots?)', 'sparkle', 'Artificial intelligence', 'What it does, what it cannot, what to do on Monday', `say|It does not look things up. It has learned what usually comes next.|That one sentence explains both the magic and the mistakes~If they remember one slide, let it be this one.
time|Seventy years in five steps|1950: Turing asks whether machines can think|1956: The field gets its name at Dartmouth|1997: Deep Blue beats the world chess champion|2012: Neural networks learn to see|2022: Everyone can talk to one~Go quickly. The point is how long nothing happened, and how fast it went then.
three|What it is good at|First drafts: A blank page becomes a bad page, and bad pages can be fixed|Sorting: A thousand comments into five groups|Explaining: The same thing again, simpler, without a sigh~Give one example from your own week.
three|Where it fails|Facts: It can be wrong in a very confident voice|Fresh news: It may not know what happened yesterday|Judgment: It does not pay for the mistake, you do~This is the slide that earns you trust.
versus|Who does what|The machine: Speed; Variations; Patience|You: The goal; The taste; The last word~Say: it is a very fast intern, not the boss.
steps|Start on Monday|Choose one task you do every week|Write down what good looks like|Let it make the first draft|Check every number and every name~Nobody should leave without their one task.
say|The question is not if it replaces you. It is what you do with the two hours.|~Let the question stand.`],
  ['(?:saving|savings|money|personal finance|budgeting|investing|finance|compound interest)', 'chart', 'Money that stays', 'Four habits that do most of the work', `big|7 years|is about how long 10 percent a year needs to double|72 divided by the rate gives you the years~The rule of 72. Let them try it: 6 percent is 12 years.
bars|$200 a month at 7 percent a year|thousand $|10 years=35|20 years=104|30 years=244|40 years=525~You paid in 24, 48, 72 and 96 thousand. The rest is time. An example, not a promise.
three|Before anything else|A cushion: Three months of costs, in a boring account|Expensive debt: Paying off a 22 percent card is a 22 percent gain|The match: If an employer adds money, take all of it~In this order.
versus|Two people, same pay|Spends first: Saves what is left; Nothing is left; Starts again in January|Saves first: It leaves on payday; Lives on the rest; Does not think about it~The only difference is the order.
steps|This week|Look at the last 30 days, no shame|Cancel one thing you forgot you had|Set one transfer for payday|Raise it by a little every time pay goes up~Fifteen minutes. Say the number.
say|You do not need more discipline. You need one transfer.|~End here.`],
  ['(?:mars|space travel|space exploration|astronauts?|rockets?|moon(?: landing)?)', 'star', 'To the Moon and on to Mars', 'How we left, and what is in the way', `big|8 minutes|is all it takes to reach space|Getting there is short, staying up is the hard part~A rocket is in orbit in under ten minutes.
time|The steps so far|1957: Sputnik beeps around the Earth|1961: Yuri Gagarin goes once around|1969: Two people walk on the Moon|1998: The space station is started|2021: A small helicopter flies on Mars~Ask who remembers any of them.
bars|How far it is|light minutes|The Moon=0.02|Mars, at its closest=3|The Sun=8.3|Mars, at its farthest=22~A phone call to Mars: say hello, wait up to 44 minutes for the answer.
three|What stands in the way|Time: Six to nine months there, and a long wait for the way back|Radiation: No air and no magnetic field to hide under|Landing: Too much air to ignore, too little to brake~Let them guess before you show it.
versus|A day on two planets|Earth: 24 hours; 15 C on average; Air you can breathe|Mars: 24 hours 37 minutes; About -60 C on average; Thin carbon dioxide~The day is nearly the same. Almost nothing else is.
say|We go because someone always wants to see what is behind the hill.|~A calm ending.`],
  ['(?:climate(?: change)?|global warming|greenhouse)', 'sun', 'Climate', 'What we know, what helps', `big|1.1 to 1.3 C|warmer than before the factories|An average: land and the far north warmed more~Say that this is the world average over the last years.
three|How it works|Sunlight: Comes in and warms the ground|Heat: Goes back up as radiation you cannot see|The blanket: Carbon dioxide and methane keep part of it here~Without any blanket it would be about -18 C here. The trouble is a thicker one.
bars|Where the gases come from|% of the world's|Energy for industry=24|Transport=16|Energy in buildings=18|Farming and land=18|Other=24~Rounded shares. Most people expect transport on top.
versus|What changes little, what changes a lot|A little: Unplugging chargers; Paper instead of plastic bags; Shorter emails|A lot: How you heat; How you travel far; What is on the plate~No blame here. Just size.
time|When the world talked|1988: The UN climate panel starts|1992: Rio|1997: Kyoto|2015: Paris, well below 2 C|Since: Sun and wind became the cheapest new power in most places~Keep this short.
say|Every tenth of a degree counts, in both directions.|~That is the hopeful version, and it is true.`],
  ['(?:ocean|oceans|sea|marine life|deep sea)', 'wave', 'The ocean', 'The bigger part of our planet', `big|71 %|of the Earth is under water|And it holds about 97 percent of all water~Start with a dark room if you can.
bars|How deep it goes|meters|Deepest dive with a tank=332|Where sunlight ends=1000|Average depth=3700|The Titanic=3800|Challenger Deep=10900~Everest would vanish in the Challenger Deep with two kilometers to spare.
three|What it does for you|Breath: About half of the oxygen is made by tiny plants in the sea|Cooling: It took up about 90 percent of the extra heat|Food: The main protein for a great many people~Pause after the first one.
versus|Two worlds|The top 200 m: Light; Most fish we know; Waves and weather|Below 1000 m: Darkness; 4 C; Animals that make their own light~Most of the planet's living space is the right side.
steps|What helps|Less plastic that is used once|Fish that is not overfished|Protected waters that are really protected|Tell one person one fact from today~Ask which fact they will tell.
say|We have better maps of Mars than of our own sea floor.|~A good last line.`],
  ['(?:social media|instagram|tiktok|screen time|phones?|smartphones?)', 'chat', 'Your attention is the product', 'Social media without the sermon', `big|2 h 20|a day is the world average on social media|That is about 35 full days a year~Let them do the math for themselves.
three|Why it is hard to stop|No end: The page never finishes, so you never do|Maybe: Sometimes it is great, and sometimes is stronger than always|Faces: We are built to look at other people~Slot machines work with the second one.
versus|Same phone, two days|It uses you: Opens by itself; You scroll; You forget why|You use it: You came for something; You got it; You left~Which was this morning?
steps|Ten minutes that change a week|Turn off every alert that is not a person|Move the apps off the first screen|Charge it outside the bedroom|Pick one hour a day without it~Do the first one now, together, on this slide.
say|If you would not pay for it with money, do not pay with an evening.|~Stop here.`],
  ['(?:the internet|internet|world wide web|history of the web)', 'globe', 'The internet', 'From four computers to everyone', `big|2|letters was the first message|They typed LOGIN in 1969. It crashed after L and O~True story, and a good laugh.
time|How it grew|1969: Four computers are joined|1983: They all learn one language|1991: The web opens to the public|2007: It fits into a pocket|Today: More than 5 billion people are online~The step from 1983 is the quiet one that made the rest possible.
three|What happens when you tap a link|Ask: Your phone looks up the address|Cut: The page comes in small packets on different ways|Build: Your phone puts them back in order~All of it in less time than a blink.
say|It is not in the cloud. It is in cables on the sea floor.|About 95 percent and more of the traffic between continents goes that way~Show your hand: most are about as thick as a garden hose.
versus|What it gave, what it took|Gave: Every library; Work from anywhere; Friends far away|Took: Boredom; Some privacy; The last word~Ask for a third one on each side.
say|Nobody owns it. That is the best thing about it.|~End.`],
  ['(?:electric (?:cars?|vehicles?)|evs?|tesla)', 'car', 'Electric cars', 'Without the shouting', `three|Three things people ask|How far: Most new ones go 250 miles and more|How long: Overnight at home, or about half an hour on the road|How much: More to buy, less to drive~These are the three. Answer them first.
bars|How much of the energy reaches the wheels|%|Gasoline car=20|Hybrid=30|Electric car=80~Rounded. The rest of the gasoline leaves as heat.
versus|What changes|Gone: Oil; Spark plugs; Exhaust; Most brake pads|New: Tires wear faster; Winter costs range; You plan long trips~Be fair here. It makes the rest believable.
time|Older than you think|1830s: The first small electric carriages|1900: A third of the cars in US cities are electric|1912: The electric starter helps gasoline win|1997: Hybrids arrive|2020s: The big return~Most rooms do not know the second line.
steps|Is it for you?|Can you charge where you sleep or work?|How many days a year do you drive more than 190 miles?|Count five years, not the sticker price|Drive one~Let them answer for themselves.
say|The best car for the climate is still the one you leave parked.|~A wink, then questions.`],
  ['(?:bees?|honey(?:bees?)?|pollinators?|insects?)', 'flower', 'Bees', 'Small, busy, and behind your breakfast', `big|1 in 3|bites of food depends on pollinators|Fruit, nuts, many vegetables~Name what was on the table this morning.
big|1/12|teaspoon of honey is the life's work of one bee|A jar is the work of thousands~Hold up a jar.
three|Who lives in a hive|The queen: Lays up to 2,000 eggs on a summer day|The workers: All female, and they do everything else|The drones: Wait for one afternoon~The last line always gets a laugh.
versus|Not all bees|Honey bees: Live in tens of thousands; Make honey; Kept by people|Wild bees: About 20,000 species; Most live alone; Most nest in the ground~The wild ones need the help more.
time|The dance|She finds flowers: And flies home|She dances an eight: In the dark, on the comb|The angle: Shows the direction from the sun|The length: Shows how far~Draw the eight in the air.
steps|What helps|Plant something that blooms early and late|Leave a corner wild|No sprays on open flowers|A shallow dish of water with stones~One pot on a balcony counts.
say|No bees, no apples. It is that simple.|~End.`],
  ['(?:exercise|fitness|working out|sports?|movement|gym)', 'dumbbell', 'Move', 'The cheapest medicine there is', `big|150 minutes|a week is the line|22 minutes a day, and walking counts~That is the official advice for adults.
three|What you get for it|Today: Better mood and better sleep|In a month: Stairs get easier|In ten years: Less heart disease, less diabetes, stronger bones~In this order, since today is what makes people go.
bars|What an hour burns|kcal, for 75 kg|Walking=280|Yoga=220|Cycling, easy=430|Swimming=500|Running=740~Rough values. The best one is the one you do again.
versus|Two plans|Monday hero: Six days a week; An hour each; Over by February|Quiet winner: Three days; Twenty minutes; Still there in June~Ask which one they were last year.
steps|The first two weeks|Put three times into the calendar|Lay out the clothes the evening before|Stop while it still feels good|Never miss twice~The last one is the whole secret.
say|You only regret the one you skipped.|~Done.`],
  ['(?:nutrition|healthy eating|food|diets?|sugar|healthy food)', 'fork', 'Eating well', 'Simple enough for a Tuesday', `say|Half the plate green, a quarter protein, a quarter grain.|No app needed~Draw the plate in the air.
bars|Sugar in a glass|teaspoons|Water=0|Orange juice, 250 ml=5|Iced tea, 500 ml=9|Cola, 355 ml=10|Energy drink, 500 ml=13~Typical values. Juice is the surprise.
three|What fills you up|Protein: Eggs, beans, fish, chicken, yogurt|Fiber: Beans, oats, vegetables, whole grain|Water: Thirst likes to dress up as hunger~That is why soup works.
versus|Same calories|A muffin: 450 kcal; Hungry at eleven; Mostly sugar and oil|Breakfast: Two eggs, toast, an apple; About the same; Full until one~Typical values.
steps|This week|Cook once, eat twice|Fruit where you can see it|Shop after eating, never before|One new vegetable~Pick one.
say|Perfect is not on the menu. Better is.|~End.`],
  ['(?:stress|burn ?out|mental health|anxiety|mindfulness|meditation)', 'heart', 'Stress', 'What it is for, and how to put it down', `say|Stress is not the enemy. Never coming down is.|~Say it slowly.
three|What the body does|Speeds up: Heart and breath|Saves: Digestion and sleep are put on hold|Narrows: You only see the problem~Perfect for running away. Poor for email.
versus|Good days, bad weeks|Short: Wakes you up; Ends; You recover|Long: Bad sleep; Short temper; Everything is urgent~The difference is the coming down.
steps|Ninety seconds, any time|Breathe in through the nose for four|Breathe out slowly for six|Let the shoulders drop|Again, six times~Do it with the room. Really do it.
three|What works longer|Sleep: First, always|Movement: Even ten minutes outside|People: Say it out loud to someone~None of it is new. That is the good news.
say|If it stays for weeks, talk to a doctor. That is strength, not weakness.|~Leave this slide up during questions.`],
  ['(?:leadership|being a (?:good )?(?:leader|manager|boss)|management|teamwork|team building|teams?)', 'compass', 'Leading people', 'Less talking, more clearing the way', `say|People do not leave work. They leave the silence after they said something.|~Look at the room, not at the screen.
three|The job in three lines|Direction: Everyone can say the goal in one sentence|Room: You remove what is in the way|Truth: Good and bad news travel equally fast~Ask: what is our goal in one sentence?
versus|Two bosses|Busy: Has the answer; Fixes it alone; Is needed every day|Good: Has the question; Lets others fix it; Can go on vacation~Which one could take two weeks off?
steps|A talk that works, 20 minutes|How are you, really?|What is going well?|What is in your way?|What should I do differently?~Then be quiet. The last question is the one that counts.
three|Feedback people can use|Soon: This week, not in December|Small: One thing|Seen: What you saw, not what they are~Give one example and make it about yourself.
say|Your team does what you do, not what you say.|~End here.`],
  ['(?:marketing|social media marketing|branding|advertising|getting customers|customers)', 'chat', 'Getting customers', 'Small budget, clear order', `say|Say what you do so that a stranger can repeat it.|~Test it on someone outside your trade.
three|Before the first ad|Who: One kind of person, not everyone|What: One problem they would pay to lose|Proof: One thing that shows you can do it~If one is missing, ads only make it louder.
steps|The order that saves money|Ask the customers you have|Make the page or the sign clear|Get reviews, one after every job|Only then pay for reach~Most people start at the bottom.
versus|Two lines on a sign|Weak: Quality and service since 2009; Your trusted partner; Solutions for every need|Strong: Gutters cleaned this week; From $120; Call before noon, done tomorrow~Read both out loud. An example, with made-up numbers.
three|What to count|Asked: How many got in touch|Bought: How many said yes|Came back: The only one that builds a business~Three numbers on one piece of paper.
say|One hundred people who love it beat ten thousand who saw it.|~End.`],
  ['(?:sales|selling|cold calling|closing)', 'chart', 'Selling without pushing', 'Ask better, talk less', `say|Nobody wants a drill. They want the shelf on the wall.|~An old line, still right.
steps|A good first talk|Why now?|What have you tried?|What does it cost you if nothing changes?|What would be a good result?|Shall I show you how I would do it?~Write these five on a card.
versus|Who talks|Weak: You, for 70 percent; Features; A price by email|Strong: They do, for 60 percent; Their words, back to them; The price, said out loud~Record one of your talks, with permission, and count.
three|When they say it is too expensive|Ask: Compared with what?|Shrink: Less scope, never less respect|Leave: A no today is fine, a bad deal is not~Practice the first one with the person next to you.
big|48 hours|is as long as a follow-up should wait|Short, with one next step and a date~Most deals end in silence, not in a no.
say|Be the easiest person to say yes to.|~End.`],
  ['(?:productivity|time management|procrastination|focus|getting things done)', 'pad', 'One thing at a time', 'Getting the day back', `big|23 minutes|is a common estimate for finding back after an interruption|Four of them eat a morning~It is often quoted from research on office work.
versus|Two lists|Everything: 31 points; You do the easy ones; You feel bad|Three: The one that counts; Two small ones; Done by four~Show your own list from today.
steps|Tomorrow|Write the three down tonight|The big one first, before email|45 minutes, phone in another room|Then a real break~Everyone writes one now.
three|When you cannot start|Smaller: Open the file, that is all|Uglier: Write the bad version|Shorter: Ten minutes, then you may stop~You will not stop. That is the trick.
say|You do not find time. You take it from something.|~End.`],
  ['(?:solar system|planets|universe|astronomy|black holes?|stars|galax(?:y|ies))', 'star', 'The solar system', 'Eight planets and a lot of nothing', `say|If the Sun were a basketball, the Earth would be a peppercorn, 28 yards away.|~Walk the 28 yards if the room allows it.
bars|How wide the planets are|Earths|Mercury=0.4|Earth=1|Neptune=3.9|Saturn=9.4|Jupiter=11.2~All the others would fit into Jupiter.
time|A year, out there|Mercury: 88 days|Earth: 365 days|Mars: 687 days|Jupiter: 12 years|Neptune: 165 years~Tell them how old they would be on Mars: half.
three|The strange ones|Venus: Hotter than an oven, and a day longer than its year|Saturn: So light that it would float|Uranus: Rolls around the Sun on its side~Ask for favorites.
big|4.2 years|is how long light needs to the next star|With our fastest probes it would take thousands of years~Let it sink in.
say|Every atom of iron in your blood was made inside a star.|~The best last line there is.`],
  ['(?:dinosaurs?|fossils?|t\\.? ?rex)', 'mountain', 'Dinosaurs', 'They were here much longer than we are', `big|165 million|years they ruled the land|We have been here for about 300,000~Let them compare.
time|Three ages|252 million years ago: The Triassic begins, they start small|201 million: The Jurassic, the giants|145 million: The Cretaceous, flowers and the T. rex|66 million: A rock from space~The T. rex lived closer to us than to the Stegosaurus.
bars|How long they were|meters|Velociraptor=2|Triceratops=8|T. rex=12|Diplodocus=26|A city bus=12~The velociraptor was the size of a turkey, with feathers.
three|How we know|Bones: Turned to stone|Tracks: How they walked and how fast|Eggs: How they raised their young~Hold up a picture of a track if you have one.
say|They did not all die out. One of them is singing outside your window.|Birds are dinosaurs~Open the window.`],
  ['(?:the )?(?:human )?(?:heart|body|human body|blood)', 'heart', 'The heart', 'A pump that never gets a day off', `big|100,000|beats a day|About 2.5 billion in a life~Put two fingers on your neck and count together for 15 seconds.
three|One pump, two rounds|Right side: Sends blood to the lungs for air|Left side: Sends it everywhere else|Valves: Four doors that only open one way. The sound is them closing~Make the sound: lub, dub.
bars|Beats a minute, at rest|beats|Blue whale=15|Athlete=45|Adult=70|Baby=130|Hummingbird=250~A hummingbird goes above 1,000 in flight.
versus|What it likes, what it does not|Likes: Walking; Sleep; Friends; Vegetables|Does not: Smoke; Too much salt; Years of stress; Sitting~No blame. Pick one.
steps|If someone collapses and does not breathe|Call for help|Push hard and fast in the middle of the chest|100 to 120 a minute|Do not stop until help comes~The beat of a well-known disco song fits. Better: take a course.
say|It started before you were born and has not asked for thanks.|~End.`],
  ['(?:vaccines?|immune system|virus(?:es)?|bacteria|immunity)', 'shield', 'How your body defends itself', 'An army that remembers', `three|Three walls|Skin: Most never get past it|First help: Fever, swelling, cells that eat everything|Specialists: Slow the first time, and they never forget~The third one is what the talk is about.
versus|First time, second time|First: A week or two to find the right answer; You are sick|Second: Ready in a day or two; Often you notice nothing~That difference is the whole idea of a vaccine.
time|A short history|1796: Edward Jenner and the cowpox|1885: Louis Pasteur and rabies|1955: The polio vaccine|1980: Smallpox is gone from the world|2020: mRNA vaccines in under a year~Smallpox killed hundreds of millions. It is gone.
versus|Two kinds of trouble|Virus: Needs your cells; Antibiotics do nothing; Flu, colds|Bacteria: Live on their own; Antibiotics can help; Strep throat~Most people mix these up.
say|A vaccine is a fire drill for a fire that may never come.|~End.`],
  ['(?:renewable energy|solar(?: power| energy| panels)?|wind (?:power|energy)|energy)', 'sun', 'Power from sun and wind', 'How it works and what is missing', `big|1 hour|of sunlight on the Earth is about what people use in a year|The trouble was never the amount~Start big.
bars|How fast solar modules got cheap|$ a watt|1980=30|1990=9|2000=5|2010=2|2023=0.25~Rounded. Few things ever got cheap this fast.
three|What is missing|Night: Batteries, water, and wind that blows at other times|Lines: The wind is not where the cities are|Permits: Often slower than building~Say this openly.
versus|Sun and wind are a pair|Sun: Strong in summer; Day; Roofs and deserts|Wind: Strong in winter; Night too; Coast and plains~Together they are steadier than either one.
steps|At home|Insulate first, it is the cheapest|Look at the roof: direction and shade|Get three offers|Run machines when the sun shines~In this order.
say|The fuel has been delivered free of charge for four billion years.|~End.`],
  ['(?:cyber ?security|online safety|passwords?|hacking|phishing|scams?)', 'shield', 'Staying safe online', 'Four habits, ten minutes', `say|They do not break in. They log in.|~Most attacks start with a stolen or guessed password.
three|How you spot a trap|Hurry: Your account closes today|Odd sender: One letter in the address is different|A link: To something you did not ask for~Any one of them: stop and breathe.
versus|Two passwords|Weak: Rover2019!; Used in nine places; Changed to Rover2020!|Strong: Four words that do not belong together; One for each place; Kept in a password manager~Made-up examples. Do not use the good one either.
steps|Ten minutes tonight|Turn on the second step for email|Get a password manager|Update the phone|Make one copy of what you would cry about~Email first: it opens everything else.
three|If it happened|Change: The password, from another device|Tell: The bank, and the people in your contacts|Breathe: It happens to smart people every day~Shame is what the attackers count on.
say|If it is urgent, it can wait five minutes.|~End.`],
  ['(?:world war (?:2|ii|two)|ww ?2|second world war)', 'flag', 'The Second World War', 'Six years that made our world', `big|70 to 85 million|people died|Most of them were not soldiers~Say this number, then wait.
time|Six years|September 1939: Germany invades Poland|June 1941: Germany attacks the Soviet Union|December 1941: Pearl Harbor, the US enters|June 1944: The landing in Normandy|May 1945: Germany surrenders|September 1945: Japan surrenders~Point, do not read.
three|Why it began|A bitter peace: Versailles, 1919|A crash: Hunger and no work after 1929|No one stopped it: One small step after the other~The third one is the lesson.
say|Six million Jewish people were murdered, and millions of others with them.|It was planned, written down and carried out by ordinary offices~Do not hurry past this slide.
versus|The world after|New: The United Nations; Human rights on paper; Two superpowers|Gone: Empires; Whole cities; The idea that it cannot happen~Connect it to something today, carefully.
say|The people who saw it are leaving us. Now it is our turn to remember.|~Silence is fine.`],
  ['(?:american revolution|revolutionary war|independence|founding fathers|constitution)', 'flag', 'The American Revolution', 'How thirteen colonies became a country', `say|It began with a bill.|Britain had won a costly war and wanted the colonies to help pay~A calm first line.
time|From tea to peace|1765: The Stamp Act|1773: Tea goes into Boston Harbor|1775: Shots at Lexington and Concord|1776: The Declaration of Independence|1781: Yorktown|1783: Peace in Paris~Ask what 1776 was. Then show that the war went on for years.
versus|David and Goliath|Britain: The strongest navy; Trained army; An ocean away from home|The colonies: Few ships; Short on everything; At home, with help from France~Without France it likely ends differently.
three|Ideas that stayed|Consent: Power comes from the people|Rights: Written down|Balance: Three branches that watch each other~And who was left out: women, enslaved people, Native nations.
big|27|times the Constitution was changed since|It was built to be repaired~End on that.
say|The sentence was bigger than the men who wrote it.|~Good place for questions.`],
  ['(?:volcano(?:es)?|earthquakes?|plate tectonics|geology)', 'mountain', 'Volcanoes', 'Where the Earth opens a window', `big|1,350|volcanoes could erupt today|Not counting the long chains on the sea floor~Ask how many they know by name.
three|What drives them|Plates: The ground under you moves as fast as fingernails grow|Melt: Rock turns liquid and rises|Gas: Like a shaken bottle~Shake a closed bottle of water, with a smile.
versus|Two kinds|Gentle: Runny lava; Wide and flat; Hawaii|Violent: Thick lava; Steep; Vesuvius, Mount St. Helens~The gas cannot get out of thick lava. That is the difference.
time|Ones that changed things|79: Vesuvius buries Pompeii|1815: Tambora, and a year without a summer|1883: Krakatoa is heard 3,000 miles away|1980: Mount St. Helens loses its top|2010: An Icelandic one stops the planes~The sound of 1883 is the best story.
say|The same fire that destroys makes the best soil and new land.|~End.`],
  ['(?:music|history of music|hip ?hop|jazz|rock)', 'note', 'Why music gets us', 'It starts before the words', `say|Every people we know of has music. Not all of them have writing.|~Play ten seconds of something first, if you can.
three|What it does|Memory: A song brings back a whole summer|Body: The foot moves before you decide|Together: People who sing together trust each other more~Ask for the first song they bought.
time|A hundred years in six steps|1920s: Jazz on the radio|1950s: Rock and roll|1970s: Hip-hop starts at a party in the Bronx|1979: Music goes for a walk, with headphones|1999: Files|Today: Nearly every song, in a pocket~Every step was called the end of music.
versus|How it is built|What you feel: The beat; The bass; The pause|What you sing: The melody; The hook; One line~Tap the beat of a song everyone knows and let them guess.
say|Play something for someone today.|~And play them out.`],
  ['(?:dogs?|puppy|puppies|dog training|pets?)', 'dog', 'Dogs', 'Our oldest friend', `big|15,000 years|and more we have been together|Before farms, before cities~Show a picture of yours if you have one.
bars|How well they smell|million receptors|Human=6|Cat=70|Dog, average=150|Bloodhound=300~Rounded. For them the walk is the newspaper.
versus|What we think, what they say|We think: Wagging means happy; Yawning means tired; The guilty look|They say: Excited, could be either; I am uneasy; You sound angry~The guilty look follows your voice, not the crime.
steps|Teach anything in a week|Small treats, quickly|One word, always the same|Five minutes, twice a day|Stop after a good one~It works on people too.
say|They do not know what time it is. They know you are back.|~End.`],
  ['(?:soccer|football|world cup)', 'ball', 'Soccer', 'The simplest game in the world', `big|4 billion|people follow it|No other sport comes close~An estimate that is often used.
time|How it grew|1863: The rules are written in a London pub|1930: The first World Cup, in Uruguay|1970: The first one in color|1991: The first World Cup for women|2026: 48 teams in three countries~The pub is true.
three|Why it works everywhere|One ball: Or a can, or a rolled-up sock|One rule: No hands|One goal: Can beat an hour of being worse~The last one is why we watch.
versus|Two ways to play|Keep it: Short passes; Patience; Tire them out|Give it away: Deep defense; Three fast players; One chance~Ask which one they like to watch.
say|Ninety minutes, and nobody knows how it ends.|~End.`],
  ['(?:water|hydration|drinking water)', 'drop', 'Water', 'The most ordinary wonder', `big|Under 1 %|of all water is fresh and easy to reach|The rest is salt or ice~Show a glass, then a drop on your finger.
bars|The water behind things|liters|A sheet of paper=10|A cup of coffee=130|A cotton shirt=2500|A kilo of beef=15000~World averages, rounded. Most of it is rain.
three|Why it is strange|Ice floats: So lakes freeze from the top and fish live|It climbs: Up a tree, against its weight|It keeps heat: That is why the coast is mild~Almost no other liquid does the first one.
steps|At home|Shorter showers|Fix the tap that drips|Full machines only|Water plants in the evening~A dripping tap can lose thousands of liters a year.
say|It is the same water the dinosaurs drank.|~End with a sip.`],
];
/* any topic at all: questions that make a good talk, for whoever knows the matter: him. {X} = the topic */
export const ANY = `say|Why should anyone in this room care about {x}?|Answer it in one sentence, and the rest gets easy~Say your answer here. Short.
three|The short version|What it is: [one plain sentence]|Why now: [what changed]|Why us: [what it has to do with this room]~If you only had one minute, this slide would be it.
time|How it got here|First: [where it began]|Then: [the turning point]|Today: [where it stands]~Three steps are enough.
versus|Two sides|What speaks for it: [the strongest reason]; [the second one]|What speaks against it: [the honest objection]; [what it costs]~Say the objection before they do.
big|[number]|the one number that surprises people|[where it comes from]~One number that people repeat later beats ten they forget.
steps|What to do with it|[the first step, this week]|[the second]|[how you will know that it worked]~End with something they can do.
say|[The one sentence they should remember about {x}]|~Then stop talking.`;
