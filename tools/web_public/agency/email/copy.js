/* EMAIL + TEXT CAMPAIGNS: the words. 12 trades x 6 flows (seasonal = 4 seasons), written out one by one.
   Plain format, read by mailcore.js parseCopy():
     # flow id            @<day> email | subject | preview line | headline      @<day> text      (then the body)
     blank line = new paragraph    - list row (Label: words)    > button words   (>tel = the phone, >rev = the review link)
   {name} {shop} {city} {phone} {signer} {link} {review} are filled in. No claim about the business, no price, no result and no
   review is written here: a line that is only true for one shop belongs in the shop's own "one true line" or offer. */

export const COPY = {};

COPY.dentist = `
# welcome
@0 email | Welcome to {shop} | What happens at a first visit, start to finish | Good to have you, {name}.
A first visit is easier when you know what is coming. Here is ours, in order.
- Before: Send us your insurance details and any recent x-rays, so nobody is filling in forms in the chair.
- During: An exam, a cleaning if it makes sense that day, and time for your questions.
- After: A written plan with the cost of each step. You choose what happens next.
> Book your first visit
@2 text
Hi {name}, want us to hold a time for your first visit? Pick one here: {link}
@5 email | Nervous about the dentist? Tell us | Say it when you book and we plan around it | It helps when we know.
Plenty of people put this off because of one bad visit years ago. If that is you, say so when you book. A single sentence is enough.
We can go slower, explain each step before it happens, and agree on a hand signal that means stop. You stay in charge of the pace.
> Call and talk to us @tel

# quote
@1 email | Your treatment plan: any questions? | What the plan says, in plain words | A plan is only useful if it makes sense.
You have your written plan from us. Read it when you have a quiet minute, and mark anything that is not clear.
- What is first: We can tell you which step matters most and which can wait.
- What it costs: Ask us to check what your insurance covers before you decide.
- Another opinion: Always fine. We will send your records wherever you like.
> Ask us a question
@4 text
Hi {name}, any questions about the plan we gave you? Reply here or call {phone}.
@10 email | Should we keep your plan open? | One short answer is all we need | Still thinking it over?
No pressure at all. We would just like to know where you are with it.
If you want to go ahead, book a time below. If you would rather wait, reply "later" and we will leave it there. If something about the plan is holding you back, tell us and we will talk it through.
> Book a time

# winback
@0 email | It has been a while, {name} | A checkup takes less time than you think | Your chair is still here.
Life gets busy and checkups slide. No lecture from us when you come back.
We will look, clean, tell you what we see, and that is it for the day unless you want more.
> Book a checkup
@6 text
Hi {name}, you are due for a checkup. Mornings or afternoons better? Book here: {link}
@16 email | Moved, or found another dentist? | Tell us and we will send your records | Either way, let us help.
If you have a new dentist, reply with their name and we will send your records over.
If you have just not found the time, we have saved you the search. Pick a day below.
> Find a time

# winter
@0 email | Benefits often reset in January | Worth a look before the year ends | Check your plan before it resets.
Many dental plans run on the calendar year, and what you have not used does not always carry over. Yours may be different, so look at the date in your plan or ask us to check.
If you have work planned, this is a sensible time to schedule it.
> Check my options
@8 text
Hi {name}, want us to check what is left in your dental plan this year? Call {phone}.

# spring
@0 email | Spring sports? Think mouthguard | A custom fit takes one short visit | Before the first practice.
Baseball, soccer, lacrosse: seasons start and so do elbows. A guard that fits is one a kid will actually keep in.
We take an impression in one short visit. Bring the old guard along if there is one.
> Book a fitting
@7 text
Hi {name}, need a mouthguard before the season starts? Book a quick fitting: {link}

# summer
@0 email | School is out. Checkups are easier | Weekday mornings, no missed class | The easy time for kids' checkups.
No missed class, no rush after school. Summer mornings are the calmest time to bring the kids in.
Bring brothers and sisters on the same day and do it in one trip.
> Book the kids in
@8 text
Hi {name}, want to get the kids' checkups done before school starts? Times here: {link}

# fall
@0 email | Halloween, from your dentist | What sticks, what does not, and when to brush | Eat the candy. Then do this.
We are not going to tell you to hand out toothbrushes.
- Better: Chocolate. It melts and rinses away.
- Worse: Sticky and sour. It hangs around on teeth.
- Best trick: Have it with a meal, drink water after, and brush before bed.
> Book a fall checkup
@9 text
Hi {name}, a good week for a checkup before the holidays fill up. Times here: {link}

# reminder
@0 email | Time for your next cleaning | Pick a day that suits you | Your next cleaning is due.
Most people come in about every six months. Yours may be sooner or later, depending on what we agreed.
Pick a time below. If anything has changed, such as new medicine or new insurance, tell us when you arrive.
> Pick a time
@5 text
Hi {name}, your cleaning is due. Pick a time that suits you: {link}

# thanks
@0 text
Thanks for coming in today, {name}. Any questions tonight, call us: {phone}
@2 email | How was your visit? | Two minutes, honest words | Tell us how it went.
If something was not right, reply to this email. It comes straight to us, and we want to hear it.
If you would like to share your visit with other people in {city}, you can leave a review below. Good or bad, honest words help.
>rev Leave a review
`;

COPY.hvac = `
# welcome
@0 email | Welcome to {shop}, {name} | Three things to know about your system | Let's keep your house comfortable.
You do not need to know much about heating and cooling. These three cover most of it.
- The filter: Look at it once a month. If it is grey, change it. Write the size on your phone.
- The outside unit: Keep two feet clear on every side. No leaves, no fence panel, no bikes.
- The breaker: Know which one is yours before the hot night you need it.
> Save our number @tel
@3 text
Hi {name}, reply with your filter size and we will keep it on file for you.
@7 email | When to call, and when not to | Some fixes cost nothing. Try these first | Check these before you pay anyone.
A visit you did not need is no fun for either of us. Look at these first.
- Thermostat: New batteries, right mode, right temperature.
- Filter: A clogged one can stop the whole system.
- Vents: Open, and not under a couch.
Still wrong? Then call. Tell us what you tried and we will start from there.
> Call us @tel

# quote
@1 email | Your estimate from {shop} | How to compare it with others | Comparing estimates? Good.
A new system is a big purchase, so get more than one price. Make sure each one answers the same questions.
- Size: Did they measure the house, or just read the old label?
- Included: Removal, permit, thermostat, and who registers the warranty.
- After: Who do you call in the first cold week?
Our answers are in your estimate. If one is missing, ask us.
> Ask about my estimate
@3 text
Hi {name}, any questions on your estimate? Reply here and a person will answer.
@8 email | Shall we hold your install date? | Yes, not yet, or no: all fine | Where are you with it?
We are planning the coming weeks and would rather ask than guess.
Reply "yes" and we will call to set a day. Reply "not yet" and tell us when to check in. Reply "no" and we will close the file with no hard feelings.
> Set a day

# winback
@0 email | How is the system running, {name}? | It has been a while since we looked | When did someone last look at it?
Heating and cooling problems usually start small: a rattle, a warm room, a bill that crept up.
If you have noticed one of those, tell us. If everything is fine, a yearly check keeps it that way.
> Book a check
@5 text
Hi {name}, any room too hot or too cold lately? Reply and we will take a look.
@14 email | Did we lose you? | If something went wrong, we want to know | Honest question.
If you went with someone else because of something we did, reply and tell us. We read every one.
If you just have not needed us, good. Keep this email for the day you do.
> Call when you need us @tel

# winter
@0 email | Before the first hard freeze | Four checks, ten minutes | Ten minutes now, a warm house later.
- Filter: Fresh one in.
- Vents: Clear the outside exhaust pipe of snow and leaves.
- Alarm: Test the carbon monoxide alarm. If it is old, replace it.
- Test run: Turn the heat on now, while it is not an emergency.
If it smells odd for more than a few minutes, turn it off and call. If your carbon monoxide alarm sounds, get everyone outside first and call 911.
> Book a heating check
@6 text
Hi {name}, cold week ahead. Test the heat today. If anything sounds wrong, call {phone}.

# spring
@0 email | Test the AC on the first warm day | Not on the first hot one | Turn it on early.
Pick a mild afternoon and run the cooling for fifteen minutes. The air from the vents should feel clearly colder than the room.
If it does not, you found out in April, when there is still time to fix it without sweating.
> Book a spring check
@7 text
Hi {name}, have you tested the AC yet? If it blows warm, book us before the rush: {link}

# summer
@0 email | Is your AC keeping up? | What is normal on a very hot day | When to worry on a hot day.
On the hottest days a healthy system can run for hours. That alone is not a fault.
- Call us: Ice on the pipes, warm air from the vents, or water near the indoor unit.
- Do now: If you see ice, turn cooling off and the fan on.
- Helps: Blinds shut on the sunny side by noon.
> Get it looked at
@5 text
Hi {name}, AC struggling in this heat? Tell us what it is doing and we will help: {phone}

# fall
@0 email | Your furnace has slept since spring | Wake it up before you need it | A quiet month to check the heat.
The first cold night is when everyone calls at once. A visit now is easier for you and for us.
We clean, test the safety controls, check the exhaust and show you anything we find.
> Book a furnace check
@7 text
Hi {name}, book your heating check now and pick your own day: {link}

# reminder
@0 email | Your yearly check is due | Same visit as last time | Time for the yearly look.
It has been about a year since we serviced your system. Many makers ask for yearly service to keep a warranty valid, so check yours.
Pick a day below and clear a path to the unit. We will do the rest.
> Pick a day
@4 text
Hi {name}, your yearly service is due. Pick a day here: {link}

# thanks
@0 text
Thanks for having us today, {name}. If anything does not feel right tonight, call {phone}.
@3 email | Is everything working as it should? | Tell us before it bothers you | Three days in. All good?
By now you will know if a room is still off or a noise came back. If so, reply and we will come and look.
If you want to tell your neighbors how it went, the link is below. Honest words, good or bad.
>rev Leave a review
`;

COPY.barber = `
# welcome
@0 email | You're in, {name} | How to get the cut you actually want | How to ask for the cut you want.
Three things to say when you sit down. They save a lot of guessing.
- Last time: When you had it cut, and what you liked or did not.
- Mornings: How long you spend on it. Be honest.
- Photo: Bring one. Even better, bring one of you on a good hair day.
> Book a chair
@2 text
Hi {name}, first cut with us? Pick your time here: {link}
@6 email | Making a cut last | Two small habits between visits | Keep it sharp for longer.
A cut grows out from the neck and ears first. That is why it can look tired while the top is still fine.
Ask about a quick clean-up between full cuts. And go easier on the shampoo: every other day is plenty for most hair.
> Book a clean-up

# quote
@1 email | Your group booking at {shop} | Weddings, teams, birthdays: the details | Getting the whole group sharp.
Thanks for asking about a group. To hold the right number of chairs we need three things.
- How many: Heads, and how many want a beard or shave too.
- Be done by: The time you must walk out the door.
- Who decides: One person to text if something changes.
> Send the details
@3 text
Hi {name}, still planning the group cut? Send the date and how many: {link}
@6 email | Should we hold the chairs? | We will let the time go otherwise | Last call on your date.
We have your group in mind but not on the books yet. Reply "book it" with your numbers and we will set the chairs aside.
Plans changed? Reply "no" and we will let the time go.
> Book the group

# winback
@0 email | {name}, how's the hair? | It has been a few weeks. Or more | We know what a few weeks does.
You know the feeling: hat on, tidy it with water, do that for ten days.
Your chair is open. Same cut as before, or tell us what to change.
> Get back in the chair
@4 text
Hi {name}, due a cut? This week's open chairs are here: {link}
@12 email | Growing it out? | We can help with that too | Growing it out on purpose?
Then you still need a barber, just a different kind of cut. Tidy the edges, take weight off the sides, leave the length.
If you were not happy last time, tell us. We would rather fix it than wonder.
> Book a shape-up

# winter
@0 email | Holiday photos are coming | A cut looks best a few days in | Book the week before, not the day before.
A fresh cut settles after three or four days. So for a party on Saturday, come in on Tuesday or Wednesday.
December fills up from the weekend backwards. Weekday mornings go last.
> Book before the holidays
@6 text
Hi {name}, need a cut before the holidays? Weekday chairs are still the easy ones: {link}

# spring
@0 email | Lose the winter hair | Shorter sides, less weight, no hat | Hat season is over.
Winter hair is heavier than you think. Take some weight out before the warm days start.
If you have worn the same cut for a year, spring is a good time to change one thing. Just one.
> Book a spring cut
@7 text
Hi {name}, ready to lose the winter hair? Book here: {link}

# summer
@0 email | Short, easy, pool-proof | A summer cut needs no product | A cut you can swim in.
Heat, chlorine and sunscreen are hard on hair. Go a bit shorter and rinse it after the pool.
One more thing: fresh fades burn. Put sunscreen on the back of your neck.
> Book a summer cut
@8 text
Hi {name}, big weekend coming up? Get the cut in first: {link}

# fall
@0 email | Back to school, back in the chair | Bring the kids. Get yours done too | One trip, everyone done.
The week before school starts is the busy one. Come the week before that and walk straight in to your booked time.
Bring the kids, and book yourself in the next chair.
> Book the family
@6 text
Hi {name}, back-to-school cuts: pick a time before the rush here: {link}

# reminder
@0 email | About that time, {name} | Your usual, whenever you are ready | Same again?
Your last cut is about due. Tap below, pick a time, and we will do your usual unless you say otherwise.
> Book my usual
@3 text
Hi {name}, about time for your next cut. Book your usual here: {link}

# thanks
@0 text
Thanks for coming in, {name}. If anything sits wrong tomorrow, come by and we will fix it.
@2 email | How's day two? | A cut tells the truth on day two | Happy with it?
You have washed it once and slept on it, so now you know. If something is off, reply and come back in. We will sort it.
If you want to tell others about it, honest words here help a small shop.
>rev Leave a review
`;

COPY.auto = `
# welcome
@0 email | Welcome to {shop} | How we work on your car | No surprises on the bill.
Nobody likes the phone call that starts with "we also found". Here is how it works with us.
- First: We look, then we tell you what we found and what it costs.
- Then: You say yes or no. Nothing gets fixed before that.
- After: Ask to see the old part. It is your car.
> Book your car in
@3 text
Hi {name}, reply with your car's year and mileage and we will note what is due next.
@7 email | That light on your dash | Which ones can wait, and which cannot | Read the color first.
- Red: Pull over when it is safe and turn the engine off. Oil, heat or brakes.
- Flashing engine light: Ease off and get it looked at right away.
- Steady engine light: Not an emergency. Book it this week.
Not sure which one you have? Send us a photo.
> Call us @tel

# quote
@1 email | Your repair estimate | What comes first and what can wait | You do not have to do it all today.
An estimate can look long. Ask us to split it into three lists and it gets easier.
- Now: Anything about stopping, steering or tires.
- Soon: Things that get more expensive if you leave them.
- Later: Things to keep an eye on.
> Ask us to split it
@3 text
Hi {name}, want to go ahead with the repair, or only what cannot wait? Reply or call {phone}.
@7 email | Still driving on it? | Tell us how it is behaving | How is the car doing?
If you had it fixed somewhere else, good, and no need to reply.
If it is still waiting, tell us how it is behaving. Louder, softer, worse in the morning: that helps us tell you if it can wait longer.
> Book the repair

# winback
@0 email | How many miles since we saw you? | Check the sticker on the windshield | Look at the sticker.
Top corner of the windshield. If your mileage has passed the number on it, you are due.
No sticker? Tell us the car and the miles, and we will tell you what the maker recommends.
> Book a service
@5 text
Hi {name}, past your oil change sticker? Pick a day here: {link}
@14 email | Sold the car? | Let us know and we will stop asking | New car, or just busy?
If you sold it, reply "sold" and we will stop reminding you about it. If there is a new one, tell us what it is and we will look up its schedule.
> Tell us about the car

# winter
@0 email | Cold mornings find weak batteries | A quick test tells you | Will it start in January?
Cold makes a battery weaker and an engine harder to turn. If yours is over three years old, have it tested before the first freeze.
- Also check: Tire pressure. It drops as it gets colder.
- And: Washer fluid that does not freeze, and wipers that wipe.
> Book a winter check
@6 text
Hi {name}, slow start this morning? That is usually the battery. Get it tested: {link}

# spring
@0 email | Potholes did something | Three signs your alignment is off | Did a pothole get you?
- It pulls: Let the wheel relax on a flat, empty road. It should track straight.
- The wheel sits crooked: Even when you are driving straight.
- Tires wear on one side: Run your hand across the tread.
One of these? Have it looked at before it eats a set of tires.
> Book an alignment check
@7 text
Hi {name}, car pulling to one side since winter? Let us check it: {link}

# summer
@0 email | Before the long drive | Five checks in your own driveway | Going far? Look at these.
- Tires: Pressure when cold, and the spare too.
- Coolant: At the line, engine cold. Never open it hot.
- Brakes: Any grinding means not yet.
- AC: Better to know now.
- Kit: Water, charger, jack.
> Book a trip check
@8 text
Hi {name}, road trip coming up? Get a quick check first. Times here: {link}

# fall
@0 email | It gets dark early now | Can you see, and be seen? | Lights, wipers, tires.
Walk around the car tonight with the lights on. One out? Cloudy lenses? Streaky wipers?
All are small jobs, and all matter most on a wet road at six in the evening.
> Book a fall check
@7 text
Hi {name}, a light out or streaky wipers? Quick fix. Pick a time: {link}

# reminder
@0 email | Your next service is due | By time or by miles, whichever is first | About time for service.
Going by our notes, your car is about due. Oil ages even when you do not drive much, so time counts as well as miles.
Drop it off or wait here. Tell us which when you book.
> Pick a day
@4 text
Hi {name}, your car is about due for service. Pick a day: {link}

# thanks
@0 text
Thanks for trusting us with the car, {name}. Anything feels odd, call {phone}.
@3 email | How is it driving? | Tell us if the noise is back | Better?
A few days of driving is the real test. If the noise is back or something new showed up, reply and bring it by.
If you want to help the next person choose a shop in {city}, leave an honest review below.
>rev Leave a review
`;

COPY.landscaping = `
# welcome
@0 email | Welcome, {name} | What we need to know about your yard | Your yard, before we touch it.
A few answers now save a lot of digging later.
- Pets and kids: Which gate stays shut, and where they play.
- Under the ground: Sprinklers, dog fences, drains. Show us once.
- What stays: The plant you love and the one you would not miss.
> Tell us about your yard
@3 text
Hi {name}, send us 2 or 3 photos of the yard and we will start with ideas.
@8 email | The cheapest fix in any yard | Mow higher. That is the tip | Raise the mower one notch.
Longer grass shades its own roots, holds water and crowds out weeds. Most lawns get cut too short.
Never take more than a third off at once. If it got away from you, do it in two goes.
> Ask us anything

# quote
@1 email | Your yard estimate | What you get, and what you can leave out | You can do it in steps.
A yard does not have to be done all at once. Your estimate can be split, and often should be.
- First: Drainage and grading. Everything else sits on it.
- Next: Paths, walls and beds.
- Last: Plants, lights and mulch. These can wait a season.
> Talk through the steps
@4 text
Hi {name}, want the estimate split into steps? Reply yes and we will send it.
@9 email | Shall we save you a spot? | Good planting weeks go first | Yes, later, or no?
We plan the season by weather and by yard, so it helps to know.
Reply "yes" and we will call to pick a week. Reply "later" and we will ask again next season. Reply "no" and we will leave you in peace.
> Pick a week

# winback
@0 email | How did the yard hold up? | Send a photo, get a straight answer | How is it looking out there?
Beds shrink, edges blur, one shrub takes over. It happens slowly, so you stop seeing it.
Send us a photo from the street. We will tell you the one thing we would do first.
> Send a photo
@6 text
Hi {name}, want the yard cleaned up this month? Pick a day: {link}
@15 email | Doing it yourself now? | We can take just the hard part | Keep the fun part.
Lots of people like mowing and hate everything else. That is a fine deal: you mow, we do the hedges, the edges and the hauling.
> Book just the hard part

# winter
@0 email | Now is when to plan the yard | Bare branches show you the bones | Look out the window.
With the leaves gone you can see what the yard is really made of: where it feels empty, what blocks the light, where the water sits.
Winter is also a good time to prune many trees. Not the ones that bloom early in spring, though.
> Plan for spring
@8 text
Hi {name}, thinking about a new patio or beds? Start the plan now: {link}

# spring
@0 email | Do these in this order | Clean, edge, feed, mulch | Spring, in the right order.
- Clean: Rake out the leaves once the soil is no longer soggy.
- Edge: A clean line does more than new plants.
- Feed: Only once the grass is growing.
- Mulch: Two to three inches, and never piled against a trunk.
Rather have your Saturday back? We do all four.
> Book a spring clean-up
@6 text
Hi {name}, want the spring clean-up done for you? Pick a week: {link}

# summer
@0 email | Water less often, but longer | Deep roots need deep water | Your lawn is not thirsty every day.
Most lawns want about an inch a week, rain included, in one or two long drinks. Early morning is best.
Brown in a dry spell is often just sleep, not death. It greens up when rain returns.
> Book summer care
@8 text
Hi {name}, going away this summer? We can look after the yard. Reply for details.

# fall
@0 email | Fall is the best time to plant | Warm soil, cool air, fewer weeds | Plant now, thank yourself in May.
The soil is still warm and the air is not. Roots grow quietly for weeks, and young grass has little competition.
Good now: trees, shrubs, grass seed and spring bulbs.
> Plan fall planting
@7 text
Hi {name}, leaves winning? Book a fall clean-up here: {link}

# reminder
@0 email | Your next visit is due | Hedges and beds, as before | It has grown since we were here.
The hedges have lost their line by now and the beds need a look. Same work as last time, unless you want to add something.
Pick a week and make sure the gate opens.
> Pick a week
@4 text
Hi {name}, time for the next yard visit. Pick a week: {link}

# thanks
@0 text
All done, {name}. Have a look around tonight. Anything we missed, tell us: {phone}
@4 email | Water it in, and tell us how it looks | New plants need you for two weeks | The first two weeks matter.
If we planted something, water it deeply every few days for the first two weeks, unless it rains.
If anything looks unhappy, send a photo. And if you would like to show people your yard, an honest review is welcome.
>rev Leave a review
`;

COPY.cafe = `
# welcome
@0 email | Hello from {shop} | What to order first, by mood | First time? Start here.
- You want it simple: Drip coffee, black, then decide about milk.
- You want it soft: A flat white or a latte.
- You want to stay up: An espresso, standing at the counter.
- You do not do coffee: Ask us about tea or hot chocolate. No judgment.
> See the menu
@3 text
Hi {name}, thanks for joining our list. Today's hours and menu: {link}
@7 email | Better coffee at home | Fresh beans, right grind, decent water | You already have the kit.
You do not need a machine. You need fresh beans, and to grind them just before you brew.
- Ratio: About 1 gram of coffee to 16 of water.
- Water: Just off the boil, and nice enough to drink.
- Beans: Keep them shut, dark and out of the fridge.
Bring us your questions, we like them.
> Visit us

# quote
@1 email | Coffee for your event | What we need to give you a firm price | Let's plan the coffee.
Thanks for asking about catering. Four answers and we can give you a firm number.
- When: Date, and the time people arrive.
- How many: A rough count is fine for now.
- Where: The address, and which door.
- Eating: Allergies or things to leave out.
> Send the details
@3 text
Hi {name}, still planning your event? Send the date and headcount: {link}
@6 email | Is the event still on? | A yes or no is plenty | Shall we put it in the book?
We need a little time to order and bake. If you want us there, reply with your final number.
If you went another way, just reply "no". Good luck with the day.
> Confirm the order

# winback
@0 email | Your cup misses you, {name} | Nothing dramatic. Just coffee | We have not seen you in a while.
Maybe the commute changed. Maybe you bought a machine. We understand.
Come by when you are near. No need to explain yourself.
> Plan a visit
@6 text
Hi {name}, passing by this week? Order ahead and it will be ready: {link}
@15 email | Too many emails? | You choose. The link is at the bottom | Fair question.
If you only want to hear about new things on the menu, reply "menu only". If you would rather not hear from us at all, the link at the bottom takes care of it.
And if you just want coffee, you know where we are.
> See what is new

# winter
@0 email | Something warm, please | The case for staying an extra ten minutes | Come in and thaw.
Cold hands, warm cup, a window that fogs up. That is most of what winter coffee is about.
Need a small gift? Beans are easy to wrap and nobody has to dust them.
> See the winter menu
@7 text
Hi {name}, cold out. Something hot is ready when you are: {link}

# spring
@0 email | The outside tables are back | Sun, cup, no plans | Sit outside with us.
The first warm week of the year deserves a slow coffee. Bring a book, a dog or a friend.
Mornings are quiet. After lunch you may have to share a table.
> See hours
@6 text
Hi {name}, the sun is out. So are the tables. Hours: {link}

# summer
@0 email | Cold brew is not iced coffee | One is patient, one is quick | Two kinds of cold.
- Cold brew: Steeped in cold water for many hours. Smooth and low on bite.
- Iced coffee: Brewed hot, poured over ice. Brighter, sharper.
Try both side by side once. Most people pick a team.
> See the cold drinks
@7 text
Hi {name}, too hot to cook? Order something cold ahead: {link}

# fall
@0 email | Sweater weather, coffee weather | Slow mornings are back | The best coffee season.
Cool air makes a hot cup taste better. We do not make the rules.
Meeting someone? Mid-morning, after the rush, is when you can hear each other.
> See the fall menu
@6 text
Hi {name}, first cold morning. The usual? Order ahead: {link}

# reminder
@0 email | Running low on beans? | They are best within a few weeks | Check the bag.
Beans taste best in the first few weeks after roasting. If you are down to the last scoop, tell us and we will set a bag aside.
Whole bean or ground? Tell us how you brew it.
> Set a bag aside
@4 text
Hi {name}, out of beans? Reply and we will set a bag aside for you.

# thanks
@0 text
Thanks for coming by, {name}. See you next time.
@2 email | How was it? | Tell us, we are right here | Was it good?
If the drink was not right, reply and tell us what you ordered. We would like another go.
If you want to tell others in {city}, honest words are welcome here.
>rev Leave a review
`;

COPY.gym = `
# welcome
@0 email | Welcome in, {name} | Your first three visits, planned | Do less than you want to.
Most people go too hard in week one and vanish in week three. Try this instead.
- Visit 1: Look around. Find the lockers, try four machines, leave.
- Visit 2: The same four, a little more weight.
- Visit 3: Add one new thing. Now it is a routine.
> Book your first visit
@2 text
Hi {name}, want someone to show you round on day one? Pick a time: {link}
@7 email | One week in | Sore is normal. Pain is not | How do you feel?
Sore muscles a day or two later are normal when you start. Sharp pain, or pain in a joint, is not: stop that move and ask us.
Two or three visits a week is plenty for now. The best plan is the one you still follow in March.
> Ask for help with a plan

# quote
@1 email | Which membership fits you? | Work it out by visits, not by price | Count your visits first.
Be honest about how often you will come. Then divide.
- Once a week: A visit pass may be all you need.
- Two or three times: A monthly plan usually works out cheaper per visit.
- Classes only: Ask what is included before you choose.
Not sure? Tell us your week and we will say which one we would pick.
> Compare the options
@3 text
Hi {name}, want to try one visit before you decide? Pick a time: {link}
@8 email | What is stopping you? | We have heard all of them | It is usually one of three things.
- "I am not fit enough": That is what the place is for.
- "I have no time": Two short visits beat one long one you skip.
- "Everyone will look": They are counting their own reps.
If it is something else, reply and tell us.
> Come and see it

# winback
@0 email | No speech, {name} | Just an easy way back in | You do not have to start over.
Strength comes back faster than it was built. The hard part is the first visit, so make it a small one.
Twenty minutes, half your old weights, then go home feeling you could have done more.
> Plan a comeback visit
@5 text
Hi {name}, 20 easy minutes this week? Pick a day and we will see you there: {link}
@14 email | Was it us? | Too busy, too loud, too far? | Tell us straight.
If something about the place put you off, reply and say it. We cannot fix what we do not hear.
If it was just life, the door is open. Come back on a quiet day.
> See quiet times

# winter
@0 email | Skip the resolution | Pick two days instead | Two days beats one big promise.
"Get fit" is not a plan. "Tuesday and Saturday at nine" is.
Pick two days now and put them in your phone. That is the whole trick.
> Pick your two days
@6 text
Hi {name}, which two days are yours this week? Book them now: {link}

# spring
@0 email | Take it outside, keep the strength | How to mix running and lifting | Running again?
First warm week, everyone runs, and knees complain by the second.
Build up slowly, and keep one strength day a week for hips and calves. Your knees will notice.
> Book a strength session
@7 text
Hi {name}, back to running? Keep one strength day a week. Book it here: {link}

# summer
@0 email | Holiday workout, no gear | Four moves, fifteen minutes | Pack nothing. Do this.
- Squats: 15
- Push-ups: 10, hands on a bench if you need it
- Lunges: 10 each side
- Plank: 30 seconds
Rest a minute and go round three times. Stop if anything hurts.
> See summer hours
@8 text
Hi {name}, back from your break? Ease in with one short visit: {link}

# fall
@0 email | Your routine wants you back | September is the real January | A better month to start.
School is on, evenings are dark, nobody is away. Fall is when routines stick.
Choose the same two times each week and guard them like an appointment.
> Set your schedule
@6 text
Hi {name}, new season, same plan? Pick your two days here: {link}

# reminder
@0 email | Time to change your program | Same workout for two months? | Still lifting the same weights?
If you have done the same thing for eight weeks, your body has worked it out. Change the weight, the reps or the move.
Book a short check-in and we will update your plan together.
> Book a check-in
@4 text
Hi {name}, time to refresh your program? Pick a slot: {link}

# thanks
@0 text
Good work today, {name}. Drink some water. See you next time.
@2 email | How was your visit? | Machines, music, people: tell us | What should we fix?
You saw the place with fresh eyes. If a machine was broken or something was not clean, reply and we will see to it.
If you want to help someone nervous about their first visit, an honest review does that.
>rev Leave a review
`;

COPY.law = `
# welcome
@0 email | Thank you for contacting {shop} | What happens next, and what to bring | What happens next.
Before we can advise you we need to check that we have no conflict of interest. After that we will set a first meeting.
- Bring: Letters, contracts, court papers and the dates on them.
- Write down: What happened, in order, in your own words.
- Do not: Post about it, or sign anything new, before we have talked.
Please do not send confidential details by email yet. Contacting us does not make us your lawyers until we both agree in writing.
> Request a meeting
@3 email | Questions to ask any lawyer | Including us | Ask these before you hire anyone.
- Who: Who will do the work, and who answers when I call?
- Cost: How do you charge, and what could make it cost more?
- Time: What are the likely steps, and which dates matter?
- Options: What happens if I do nothing?
A good answer is one you can repeat to someone at home.
> Ask us

# quote
@2 email | After our first meeting | How to decide, without hurry | Take the time you need.
You have our written terms. Read them, and mark any line you would like explained.
One caution: some legal matters have strict deadlines. If we named a date in our meeting, please keep it in mind, whichever lawyer you choose.
> Ask about the terms
@7 email | Would you like us to go ahead? | We have not started work yet | A short check.
We have not started, because we do not have your signed agreement. That may be exactly what you want, and it is your choice.
If you would like to go ahead, sign and return it, or call us. If you chose someone else, reply so and we will close our file. If a deadline applies to your matter, please act on it soon.
> Call the office @tel

# winback
@0 email | Has anything changed, {name}? | A short list for past clients | Old papers, new life.
We worked together a while ago. Life moves, and some papers do not move with it. Worth a look if you have had:
- Family: A marriage, a divorce, a child.
- Home: A purchase, a sale, a move to another state.
- Work: A new business, a partner, a lease.
If nothing has changed, you may not need us at all.
> Ask for a review
@12 email | Need a copy of something? | Tell us what you are looking for | We may still have your file.
If you need a copy of a document from your matter, reply with what it was and roughly when. We will tell you what we still hold.
> Contact the office

# winter
@0 email | One quiet hour for paperwork | A year-end list | Before the year turns.
- Find: Your will, insurance, deed and any power of attorney.
- Check: The names. Are they still the right people?
- Tell: One person you trust where it all is.
If a name is wrong or a paper is missing, that is the time to ask a lawyer.
> Ask for a review

# spring
@0 email | Signing a lease or a contract? | Three clauses to read twice | Read these three twice.
- The end: How do you get out, and what does it cost?
- The renewal: Does it renew by itself, and by which date must you object?
- The blame: Who pays if something goes wrong?
If one of them is unclear, ask before you sign, not after.
> Have it looked at

# summer
@0 email | Before a long trip | Papers worth having in order | Going away for a while?
If you travel with children without the other parent, a signed consent letter can save trouble at a border. Check what your destination asks for.
Also make sure someone at home can reach your important papers.
> Ask a question

# fall
@0 email | Does your business paperwork match? | A yearly look for owners | Your company, on paper.
Many states ask companies for a yearly report, and the due dates differ. Check yours before a late fee finds you.
While you are there: is the address right, are the owners right, and are your contracts with people who work for you signed?
> Book a yearly review

# reminder
@0 email | Time for the yearly look | As we agreed last time | A yearly look at your papers.
You asked us to remind you once a year. This is that note.
If nothing has changed, do nothing. If something has, book a short call and tell us what is new.
> Book a short call

# thanks
@2 email | Thank you for your trust | One question for you | Did we explain things clearly?
If any part of the work was unclear, or you still have a question about it, reply to this email. We would like to know.
If you choose to write a public review, please leave out private details of your matter. You are not expected to write one.
>rev Leave a review
`;

COPY.contractor = `
# welcome
@0 email | Welcome, {name} | Three things to decide before a price | Before anyone gives you a number.
Prices jump when the plan changes halfway. Settle these three first.
- Must have: What has to be different when we are done?
- Would like: What can go if the budget says so?
- By when: A real date, such as a baby or a holiday, or just "soon"?
> Tell us about the project
@3 text
Hi {name}, send us photos of the room and rough sizes and we will start there.
@8 email | How to check a contractor | Yes, including us | Check whoever you hire.
- License: Look the number up on your state's website.
- Insurance: Ask for the certificate, not just a yes.
- Payment: Tied to finished steps, never all up front.
- In writing: What is included, and how changes are priced.
> Ask us for ours

# quote
@1 email | How to read your estimate | And compare it with the others | Compare the same thing.
Two estimates are only comparable if they cover the same work. Check these lines.
- Included: Permits, demolition, hauling, painting.
- Allowances: Tile, taps and lights are often a set amount. Is it enough for what you like?
- Surprises: What happens if the wall hides something?
Send us the other one if you like and we will help you line them up.
> Go through it with us
@4 text
Hi {name}, want to go through the estimate line by line? Reply with a good time.
@10 email | Is the project still on? | Yes, later, or no | Where does it stand?
We order materials and plan crews ahead, so an early "later" helps as much as a yes.
If the price was the problem, tell us your number. We can show you what it buys, and what you could leave for a second phase.
> Talk about phase one

# winback
@0 email | How is it holding up, {name}? | A look at what we built | Is everything still right?
Houses move a little with the seasons. A door that sticks or a hairline crack is usually small, but tell us and we will say if it matters.
And if there is a next project on your list, we already know the house.
> Send us a photo
@7 text
Hi {name}, anything on the house list for this year? Reply with it and we will take a look.
@18 email | Got a list on the fridge? | Small jobs, one visit | Put the small ones together.
One sticking door is hard to get anyone out for. Six small jobs make a proper day of work.
Write your list, send it, and we will tell you if it fits in one visit.
> Send your list

# winter
@0 email | Planning season is now | Decide in winter, build in spring | Want it done by summer?
Then the drawing starts now. Permits, cabinets and windows can take weeks before anyone lifts a hammer.
Winter also suits indoor work: kitchens, baths, basements.
> Start the plan
@8 text
Hi {name}, want the project done by summer? Planning starts now: {link}

# spring
@0 email | Walk around your house once | What to look for after winter | Ten minutes outside.
- Roof: From the ground, look for lifted or missing shingles.
- Gutters: Full, loose, or pouring next to the wall?
- Deck: Push the railing. Does it move?
- Paint: Bare wood lets water in.
> Have it looked at
@7 text
Hi {name}, find anything after winter? Send a photo and we will tell you if it can wait.

# summer
@0 email | Is your deck safe for a crowd? | Check it before the party | Check under the deck.
Look where it meets the house. You want bolts, not just nails, and no soft or dark wood.
If the railing wobbles or a step moves, keep people off it until it is fixed.
> Book a deck check
@7 text
Hi {name}, having people over this summer? Get the deck checked first: {link}

# fall
@0 email | Close it up before the cold | Drafts, gaps and gutters | Find the drafts.
On a windy day, hold a tissue near doors, windows and outlets. Where it moves, heat gets out.
Seal the gaps, clear the gutters after the leaves drop, and shut off the outside taps before it freezes.
> Get it done
@7 text
Hi {name}, want the fall list done before it freezes? Pick a week: {link}

# reminder
@0 email | Time for the yearly walk-through | We look, you decide | Your yearly walk-through.
It has been about a year since we finished. Let us walk through it with you and look at caulk, doors and anything that moved.
You get a short list: fix now, watch, fine.
> Pick a day
@5 text
Hi {name}, time for the yearly look at the work we did. Pick a day: {link}

# thanks
@0 text
Thanks for having us in your home, {name}. Spot anything? Tell us and we will put it right.
@7 email | A week of living in it | What is not quite right yet? | Anything bugging you?
You notice things after a week that no one sees on the last day. Make a list, send it, and we will come back for it.
If you are happy to share how the job went, honest words help the next homeowner.
>rev Leave a review
`;

COPY.grooming = `
# welcome
@0 email | Can't wait to meet your pet | How to make the first visit easy | Tell us who is coming.
- Nerves: Dryers? Nail clippers? Other dogs? Tell us and we plan around it.
- Health: Sore spots, lumps, recent shots or medicine.
- The look: A photo of the cut you like. "Not too short" means something different to everyone.
A walk before the visit helps more than any treat.
> Book the first visit
@2 text
Hi {name}, tell us your pet's name, breed and anything that scares them. We will be ready.
@7 email | Brush here first | The four places mats start | Mats hide in four places.
- Behind the ears
- Under the front legs
- Under the collar
- The back of the back legs
Use a comb after the brush. If the comb stops, you found one. Do not cut it out with scissors: skin sits closer than it looks.
> Ask us to show you

# quote
@1 email | About the price we gave you | Why it depends on the coat | Why we ask about the coat.
Two dogs of the same breed can be an hour apart. Size, coat, and how they feel about it all count.
If mats are the reason for a higher price, brushing between visits brings it down next time.
> Book a time
@3 text
Hi {name}, want to go ahead with the groom? Pick a time here: {link}
@7 email | Nervous about leaving them? | Come and look first | Come and see where they will be.
If it is the first time you leave your pet with someone, that is a big one. Drop by without booking a groom, let them sniff around, and go home again.
Then decide.
> Arrange a look

# winback
@0 email | Is it hard to see their eyes yet? | It has been a while, {name} | We miss that face.
If the eyebrows have taken over, it is time. No scolding about the brushing.
Tell us if anything has changed since last visit: new medicine, new worries, new baby in the house.
> Book a groom
@5 text
Hi {name}, someone at your house need a haircut? Times here: {link}
@14 email | How is everyone at home? | Tell us so we get it right | One thing before we write again.
If your pet is no longer with you, we are so sorry. Reply with one word and you will not get another of these.
If you are grooming at home, good for you. We are here for the nails if you want them.
> Get in touch

# winter
@0 email | Salt, snow and paws | A two-minute habit | Rinse the paws.
Road salt dries out pads, and dogs lick it off. Rinse with lukewarm water when you come in, and dry between the toes.
Leave the coat longer in the cold, but keep brushing it. A matted coat does not keep anyone warm.
> Book a winter tidy
@7 text
Hi {name}, holidays coming. Want your pet fresh for the photos? Times here: {link}

# spring
@0 email | There is fur on everything | Why, and what helps | Shedding season.
The winter coat is leaving, and it is choosing your couch.
A bath, a proper blow-dry and a brush-out get a lot of it out at once. Then brush at home a few minutes a day.
> Book a de-shed
@6 text
Hi {name}, fur everywhere? Book a brush-out: {link}

# summer
@0 email | Do not shave a double coat | What to do in the heat instead | Shorter is not always cooler.
Dogs with a thick undercoat, like huskies and shepherds, use it as shade. Shaving can do more harm than good. A brush-out lets the air through.
Curly and single coats can go short. Not sure which you have? Send a photo.
And if the pavement is too hot for your hand, it is too hot for their feet.
> Ask about your dog
@8 text
Hi {name}, a cooler coat for the hot weeks? Pick a time: {link}

# fall
@0 email | Leaves, burrs and wet dogs | Keep a towel by the door | Mud season, round two.
Wet leaves and burrs twist into mats fast, mostly on the legs and belly. Comb those after every long walk.
If you have guests coming for the holidays, book early.
> Book ahead
@7 text
Hi {name}, want a groom before the holidays? Pick a day while there is choice: {link}

# reminder
@0 email | Time for the next groom | Same cut, or a change? | It is that time again.
Going by last time, the coat is about ready. Same cut as before, unless you tell us otherwise.
If the nails click on the floor, they are too long. We will do those too.
> Book the usual
@3 text
Hi {name}, time for the next groom. Book the usual here: {link}

# thanks
@0 text
All done and very good today. Thanks, {name}. Any redness or scratching tonight, call {phone}.
@2 email | How does it look at home? | And what did they roll in? | Still clean?
If something is uneven or a spot is bothering your pet, reply with a photo and we will put it right.
If you would like to help another nervous owner choose, an honest review does it.
>rev Leave a review
`;

COPY.medspa = `
# welcome
@0 email | Welcome to {shop}, {name} | What a first consultation is, and is not | First, we talk.
A consultation is a conversation. You leave with information and nothing you did not ask for.
- You tell us: What bothers you, and what you would leave alone.
- We tell you: What could help, what would not, the risks and the cost.
- You decide: Later, at home, if you like.
> Book a consultation
@3 text
Hi {name}, any questions before you visit us? Call {phone} and ask for a person.
@7 email | Five questions to ask any clinic | Ask us too | Ask these anywhere you go.
- Who: Who does the treatment, and what is their license?
- What: What exactly is being used?
- Risks: What can go wrong, and what do you do then?
- After: What will I look like tomorrow, and next week?
- No: What if I do nothing?
> Ask us these

# quote
@1 email | After your consultation | Take your time with it | No hurry from us.
You have what we talked about in writing. Sleep on it.
If you want to change something, start smaller, or not start at all, that is a good answer too.
> Ask a question
@4 text
Hi {name}, any questions since we met? Reply and we will call you back.
@10 email | Would you like to go ahead? | Or leave it, which is fine | Yes, not now, or no.
Reply with one of the three. For "yes" we will call to set a time and go through how to prepare. For "not now" tell us when to ask again. For "no" we will not ask again.
> Set a time

# winback
@0 email | It has been a while, {name} | Skin changes. Plans should too | Start with a fresh look.
What suited you last time may not be what suits you now. Come in and we will look again before we suggest anything.
Bring a list of new medicines, and tell us if you are pregnant or have been ill.
> Book a review
@7 text
Hi {name}, would you like a fresh look at your plan? Times here: {link}
@16 email | Were you happy with it? | Honest answers only | Tell us how it went.
If a visit was not what you hoped, we want to hear it. Reply or call and you will reach a person.
If you simply have not needed us, that is a fine reason.
> Call us @tel

# winter
@0 email | Dry air, dry skin | Three small changes at home | Winter skin likes less.
- Shorter showers: Warm, not hot.
- Moisturizer: On damp skin, within a few minutes.
- Fewer actives: If it stings, take a break from it.
Planning something before a big event? Ask us how long recovery takes, then count backwards.
> Plan ahead
@8 text
Hi {name}, big event coming up? Ask us early what timing makes sense: {link}

# spring
@0 email | Sunscreen, honestly | How much, how often | The step that matters most.
Broad spectrum, SPF 30 or more, every day. Use about two finger lengths for face and neck, and again every two hours outside.
If you have had a treatment lately, follow the sun advice we gave you, even on cloudy days.
> Book a skin check-in
@7 text
Hi {name}, not sure your routine suits spring? Book a quick skin check-in: {link}

# summer
@0 email | What to leave for later | Some treatments and sun do not mix | Not everything is for summer.
Some treatments need you to stay out of the sun before and after. If you are off to the beach, those can wait.
Tell us your travel dates and we will say what fits and what does not.
> Ask what fits
@8 text
Hi {name}, going somewhere sunny? Tell us your dates before you book anything with us.

# fall
@0 email | Less sun, more options | A good season to talk | A calm time to plan.
Shorter days make it easier to protect your skin afterwards. If something has been on your mind since summer, now is a good time to ask about it.
> Book a consultation
@7 text
Hi {name}, something on your mind since summer? Book a talk, no obligation: {link}

# reminder
@0 email | Time for a follow-up | As we agreed at your last visit | Shall we take a look?
At your last visit we agreed to check in about now. It is a look and a talk. If nothing is needed, we will say so.
Tell us about new medicines or health changes when you book.
> Pick a time
@5 text
Hi {name}, your follow-up is due. Pick a time: {link}

# thanks
@0 text
Thanks for visiting us, {name}. If anything worries you, day or evening, call {phone}.
@3 email | How are you feeling? | If something is not right, call | Checking in.
If something does not look or feel right, do not wait for an email. Call us, and in an emergency call 911.
Otherwise, tell us how the visit went. If you choose to post a public review, share only what you are comfortable with.
>rev Leave a review
`;

COPY.bakery = `
# welcome
@0 email | Hello from {shop} | When to come and what to ask for | Come early. Come hungry.
- For the most choice: The first hour we are open.
- For something special: Order ahead, and it has your name on it.
- For allergies: Ask us, every time. Recipes and kitchens change.
> See what we bake
@3 text
Hi {name}, want to order ahead? Tell us what and when: {link}
@8 email | Keep bread good for days | And never in the fridge | Not in the fridge.
The fridge makes bread stale faster. Keep it cut side down on the board, or in a paper bag, for the first day or two.
After that, slice it and freeze it. Toast straight from frozen.
And old bread with a splash of water and ten minutes in a hot oven comes back to life.
> Order a loaf

# quote
@1 email | About your cake | What we need to give you a price | Let's get the cake right.
- When: The date, and pick-up or delivery.
- How many: Guests eating cake, not guests invited.
- Flavor: One everyone likes beats three that half do.
- Look: Send a photo of one you love, and one you do not.
- Allergies: Tell us early.
> Send the details
@3 text
Hi {name}, still need the cake? Send the date and number of guests: {link}
@6 email | Shall we save your date? | We only bake so many in a day | Your date is still open here.
We have not written you in yet. Reply "yes" with the number of guests and we will confirm the price and the pick-up time.
Going another way? Reply "no" and have a lovely party.
> Confirm the cake

# winback
@0 email | Do you smell that, {name}? | Neither do we. You are too far away | You have not been by lately.
We will not make a big thing of it. But there is bread, it is warm in the morning, and the walk would do us all good.
> See today's bake
@5 text
Hi {name}, want something set aside for the weekend? Order here: {link}
@13 email | Tell us what you miss | One reply is enough | What should we bake again?
Is there something we used to make that you came for? Reply and tell us. If enough people say the same thing, that is how things come back.
> Reply with a wish

# winter
@0 email | Holiday orders are open | Pies, cookies, bread for the table | Order now, relax later.
Count the people, then count the breakfasts. Everyone forgets the morning after.
Tell us what you need and which day you pick it up. Once a day is full, it is full.
> Place a holiday order
@6 text
Hi {name}, holiday table sorted? Order bread and dessert here: {link}

# spring
@0 email | Something with lemon | Lighter bakes for lighter days | Goodbye, cinnamon. For now.
Spring wants citrus, berries and something you can eat outside.
Birthdays, graduations and brunches all land in the same few weekends, so give us the date early.
> See the spring bakes
@7 text
Hi {name}, party or graduation this spring? Save your date early: {link}

# summer
@0 email | Bring the good dessert | What travels well in the heat | Dessert that survives the drive.
- Yes: Fruit pies, cookies, brownies, pound cake.
- Careful: Anything with cream or buttercream. Keep it cold until you serve.
- Trick: Put the box flat on the car floor, not on a seat.
> Order for the weekend
@6 text
Hi {name}, cookout this weekend? Order dessert ahead: {link}

# fall
@0 email | Pie season starts now | Apple, pumpkin, pecan: choose a side | Pick your pie.
We do not judge, but every family has a pie argument. Order two and stay out of it.
For Thanksgiving, tell us early. Those days fill up first.
> Reserve a pie
@7 text
Hi {name}, need pies for the holiday? Reserve yours: {link}

# reminder
@0 email | Is there a birthday coming up? | You ordered about this time last year | Same cake this year?
You ordered from us around this time last year. If it is that birthday again, tell us the date and the new number of candles.
Same cake or something new, both are easy when we know early.
> Order the cake
@4 text
Hi {name}, birthday coming up again? Tell us the date and we will save it: {link}

# thanks
@0 text
Thanks for stopping in, {name}. Best eaten today. Leftovers: slice and freeze.
@2 email | Was there any left? | Tell us how it tasted | How was it?
If something was too dry, too sweet or not what you ordered, reply. We want to know while we remember that batch.
If you want to tell others in {city}, honest words are welcome.
>rev Leave a review
`;

/* Lines that are only true for some shops: the page asks him to tick them with the client before the campaign counts as ready. */
export const ASK = {
  dentist: { 'welcome': ['First visits include an exam and a written plan with costs'], 'quote': ['The office sends records on request and checks insurance cover'], 'spring': ['The office makes custom mouthguards'], 'summer': ['The office sees children'] },
  hvac: { 'winback': ['You offer a yearly check'], 'fall': ['A visit covers cleaning, safety controls and the exhaust'] },
  barber: { 'welcome': ['You offer a clean-up between cuts'], 'quote': ['You take group bookings'], 'fall': ['You cut kids\u2019 hair'], 'thanks': ['You fix a cut that sits wrong'] },
  auto: { 'welcome': ['You never start a repair without a yes'], 'spring': ['You do alignment checks'], 'reminder': ['Customers can wait at the shop'], 'summer': ['You offer a trip check'] },
  landscaping: { 'winback': ['You do hedges, edges and hauling without mowing'], 'summer': ['You look after yards while people are away'], 'spring': ['You clean, edge, feed and mulch'] },
  cafe: { 'welcome': ['The menu has drip, flat white, espresso, tea and hot chocolate'], 'quote': ['You cater events'], 'winter': ['You sell beans to take home'], 'spring': ['You have outside tables'], 'summer': ['You serve cold brew and iced coffee', 'Customers can order ahead'], 'fall': ['Customers can order ahead'], 'winback': ['Customers can order ahead'], 'reminder': ['You sell beans to take home'] },
  gym: { 'welcome': ['Someone can show new members round'], 'quote': ['You sell single visits, not only memberships'], 'reminder': ['You offer a program check-in'] },
  law: { 'winback': ['You keep closed files and can copy from them'], 'fall': ['You handle business paperwork'], 'winter': ['You handle wills and powers of attorney'], 'spring': ['You review leases and contracts'], 'reminder': ['The client asked for a yearly reminder'], 'thanks': ['Your state bar allows asking for reviews'] },
  contractor: { 'winback': ['You take a day of small jobs'], 'reminder': ['You offer a yearly walk-through'], 'summer': ['You check and repair decks'] },
  grooming: { 'quote': ['Owners may look round before booking'], 'spring': ['You offer a brush-out for shedding coats'], 'reminder': ['Nails are part of the groom'] },
  medspa: { 'welcome': ['Consultations end with the plan and cost in writing'], 'quote': ['Consultations end with the plan and cost in writing'], 'thanks': ['Someone answers the phone in the evening'] },
  bakery: { 'welcome': ['Customers can order ahead'], 'quote': ['You make custom cakes'], 'winter': ['You take holiday orders'], 'fall': ['You bake pies'], 'reminder': ['You keep last year\u2019s order dates'] },
};
