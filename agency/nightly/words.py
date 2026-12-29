"""What a draft website says, per trade. General trade knowledge only: no licence, no years, no reviews, no prices, no promise that
only the owner can make. The line at the top of every draft says the services, towns and pictures are a starting point."""
from __future__ import annotations

import re

# key: (label, the one line for the first screen, services (name, one sentence), questions, calls = what people call about (short, what to do now), photo captions)
TRADES = {
    "roofing": {"one": "Roofer", "looks": ("storm", "poster"), "photos": ("roof-clear", "tile-edge", "street"),
        "head": ("The storm passes. Your roof has to stay.", "A dry house starts at the top."), "ask": "Tell us about the roof",
        "services": [("Leaks and repairs", "Find where the water gets in, fix that spot, and check what is around it."), ("New roofs", "Old layers off, the wood underneath checked, new shingles on."),
                     ("Storm damage", "Missing shingles, bent flashing, branches. We look and show you what we see."), ("Gutters and edges", "Water has to leave the roof somewhere. Make sure it is not your wall.")],
        "calls": [("There is a wet spot on the ceiling", "Put a bucket under it, take a photo, and call. The leak is often higher up than the spot."), ("Shingles are in the yard", "Do not climb up. Take a photo from the ground and call us."),
                  ("The roof is old", "Tell us roughly how old and what kind. We can look before it leaks."), ("The gutter overflows", "Often a clog, sometimes a wrong slope. Both are quick to see.")],
        "faq": [("How do I know if I need a repair or a new roof?", "Someone has to look. One bad spot on a sound roof is a repair. Many bad spots on an old roof usually is not."), ("Can you work in winter?", "Yes on dry days, depending on the material. Urgent leaks can be covered until the weather allows the real repair.")]},
    "hvac": {"one": "Heating and cooling", "looks": ("dial", "asks"), "photos": ("boiler", "hvac-hearth", "loft-window"),
        "head": ("Cold house? Turn it up.", "Warm by tonight starts with a call."), "ask": "Tell us what it is doing",
        "services": [("Heating repair", "No heat, strange noise, or a burner that starts and stops. We find the reason first."), ("Cooling repair", "Warm air, ice on the line, or a unit that never rests."),
                     ("New systems", "The right size for the house, with the choices laid out side by side."), ("Yearly check", "Filters, burner, drain and controls, before the first cold night.")],
        "calls": [("No heat at all", "Check the thermostat batteries and the breaker once. If it still will not start, call."), ("It runs but the house stays cold", "Look at the filter. If it is grey and thick, change it. If that does not help, call."),
                  ("It makes a new noise", "Turn it off if it bangs or smells burnt, and call. A hum can usually wait a day."), ("I smell gas", "Leave the house first. Then call 911 or the gas company from outside. Call us after that.")],
        "faq": [("Repair it or replace it?", "It depends on the age, the part and the cost of the repair. Ask for both numbers before you decide."), ("How often should it be checked?", "Heating once before winter and cooling once before summer is a good habit.")]},
    "plumbing": {"one": "Plumber", "looks": ("asks", "poster"), "photos": ("wrench", "bath", "boiler"),
        "head": ("What is the water doing?", "Water where it should not be?"), "ask": "Tell us what you see",
        "services": [("Leaks and pipes", "Under the sink, behind the wall, in the basement. Find it, stop it, fix it."), ("Drains", "Slow, smelly or fully blocked. Cleared, and the cause looked at."),
                     ("Water heaters", "Repair, or a new one in the right size for the house."), ("Kitchens and baths", "Faucets, toilets, showers and the lines behind them.")],
        "calls": [("Water is running and will not stop", "Turn the main shutoff clockwise. It is usually where the pipe enters the house. Then call."), ("The drain is blocked", "Stop running water. Skip the chemicals, they can harm the pipe. Call."),
                  ("No hot water", "Check the breaker or the pilot light. If the tank is leaking, turn its water off."), ("The toilet keeps running", "Close the small valve behind it until we come.")],
        "faq": [("Where is my main shutoff?", "Most often in the basement or near the water meter, where the pipe enters the house. Find it today, before you need it."), ("Do I need to be home?", "Someone should be there to show us the problem and hear what we found.")]},
    "electrical": {"one": "Electrician", "looks": ("switch", "asks"), "photos": ("old-board", "house-night", "kitchen"),
        "head": ("Every light in the house. On.", "One switch. The whole house."), "ask": "Tell us what is not working",
        "services": [("Repairs", "Dead outlets, breakers that trip, lights that flicker. We look for the cause."), ("Panels", "An old or full panel replaced, with room for what comes next."),
                     ("Lighting", "Inside, outside, under the cabinets, along the path."), ("Car chargers and new lines", "A line of its own for a charger, a range, a hot tub or a workshop.")],
        "calls": [("A breaker keeps tripping", "Unplug what is on that line and reset it once. If it trips again, leave it off and call."), ("An outlet is warm or smells burnt", "Turn that breaker off and do not use the outlet. Call."),
                  ("Half the house is dark", "Look outside first: if the street is dark too, call the power company. If not, call us."), ("I want more light", "Send a photo of the room and tell us what you do there.")],
        "faq": [("Can I keep my old panel?", "Often yes, if it is sound and has room. Someone has to open it and look."), ("Will the power be off during the work?", "For some jobs, part of the day. You should know when before the work starts.")]},
    "remodel": {"one": "Remodeling", "looks": ("pencil", "poster"), "photos": ("kitchen", "shell", "wood-kitchen"),
        "head": ("From the first line to the finished room.", "You draw it in your head. We build it."), "ask": "Tell us about the room",
        "services": [("Kitchens", "Layout, cabinets, counters, light. In that order."), ("Bathrooms", "Dry walls first, then everything you see."),
                     ("Basements and additions", "More room without moving out of the street you like."), ("Repairs and finish work", "Doors, trim, floors and the list that never gets done.")],
        "calls": [("I have an idea and no plan", "Good. Tell us what bothers you about the room now."), ("I have drawings", "Bring them. We tell you what they mean in time and work."),
                  ("Someone started and left", "Take photos of everything open. We look before we promise."), ("Just one small job", "Tell us. Small jobs are how people get to know us.")],
        "faq": [("How long does a kitchen take?", "It depends on the size and on what is ordered. Ask for a plan with dates before the first cabinet comes down."), ("Can we live in the house?", "Usually yes. We agree on the dusty weeks before we start.")]},
    "painting": {"one": "Painter", "looks": ("swatch", "pencil"), "photos": ("green-wall", "sun-room", "street"),
        "head": ("Same room. New color.", "Pick a color. See the room change."), "ask": "Tell us about the rooms",
        "services": [("Rooms and ceilings", "Holes filled, edges taped, floors covered. Then color."), ("Outside walls and trim", "Wash, scrape, prime, paint. In dry weather."),
                     ("Cabinets and doors", "A new color costs less than a new kitchen."), ("Small repairs first", "Cracks, dents and stains fixed before the paint goes on.")],
        "calls": [("One room", "Tell us the size and the color it is now."), ("The whole house", "We walk through it once together and write it down."),
                  ("The outside is peeling", "Take a photo of the worst side. It is usually the one facing the weather."), ("I cannot choose a color", "Paint three big squares and look at them in the evening.")],
        "faq": [("Who moves the furniture?", "Ask before the day. Small things out, big things to the middle and covered is the usual way."), ("How long until I can use the room?", "Often the same evening. Leave the windows open a little.")]},
    "landscaping": {"one": "Landscaping", "looks": ("seasons", "poster"), "photos": ("lawn-beds", "garden-house", "maple"),
        "head": ("A yard for every month of the year.", "Good yards are made in every season."), "ask": "Tell us about the yard",
        "services": [("Mowing and edges", "A clean line where the grass stops."), ("Beds and planting", "Plants that fit your light and your soil, not just the photo."),
                     ("Paths, walls and patios", "Stone that stays where it was put."), ("Clean-ups", "Spring and fall, leaves and storm branches.")],
        "calls": [("I want it looked after", "Tell us the size and how often. We come and see it once."), ("I want it changed", "Tell us what you want to see from the kitchen window."),
                  ("Water stands on the lawn", "Take a photo after rain. That tells us the most."), ("A tree looks bad", "Stay out from under it and call.")],
        "faq": [("When should I plant?", "Early spring and fall are kind to roots here. Summer planting needs a lot of water."), ("Do you come every week?", "In the growing months most lawns want it. We agree on a rhythm that fits yours.")]},
    "auto": {"one": "Auto repair", "looks": ("poster", "asks"), "photos": ("lift", "bay", "shop-door"),
        "head": ("Hear a noise? Bring it in.", "It made that noise again."), "ask": "Tell us what the car is doing",
        "services": [("Brakes", "Pads, rotors, lines. We show you the worn part."), ("Engine lights", "Read the code, then find the reason behind it."),
                     ("Tires and suspension", "Shaking, pulling, uneven wear."), ("Service", "Oil, filters, fluids, belts. On time, written down.")],
        "calls": [("It squeals when I brake", "That is often the pads telling you. Do not wait for grinding."), ("The engine light is on", "Steady: come this week. Blinking: stop driving and call."),
                  ("It will not start", "Do the lights work? Tell us that on the phone. It says a lot."), ("It pulls to one side", "Check tire pressure first. If it still pulls, come by.")],
        "faq": [("Will you call before you do extra work?", "That is how it should be. Say on the first call that you want to approve every step."), ("Can I wait there?", "For small jobs often yes. Ask when you book.")]},
    "decks": {"one": "Deck builder", "looks": ("poster", "asks"), "photos": ("garden-house", "sun-room", "garden-wall"), "head": ("Step outside. Stay there.", "Your yard, with a floor."), "ask": "Tell us about the yard",
        "services": [("New decks", "Drawn to your yard, on footings that stay put."), ("New boards on an old frame", "If the frame is sound, only the top has to change."), ("Steps and railings", "Wide enough to sit on, solid enough to lean on."), ("Repairs", "Soft boards, loose posts, a rail that moves. Better now than at the next party.")],
        "calls": [("A board gave way", "Keep everyone off that spot and look at the ones around it. Then call."), ("The railing moves", "Do not lean on it, and tell your guests. A loose post is a repair, not a new deck."), ("It is grey and rough", "That is the surface. Press a key into the wood: if it stays hard, it may only need care."), ("I want a new one", "Measure from the door to where you want to sit. That is enough for a first talk.")],
        "faq": [("Do I need a permit?", "For most decks joined to a house, yes. The county decides."), ("When is a good time to call?", "Before spring. Everybody else calls in April.")]},
    "detailing": {"one": "Car detailing", "looks": ("poster", "asks"), "photos": ("bay", "shop-door", "lift"), "head": ("Remember the first day you had it?", "Clean is a color too."), "ask": "Tell us about the car",
        "services": [("Hand wash and inside", "Seats, mats, dash, glass, and the places you stopped looking at."), ("Polishing", "Swirls and light scratches leveled out of the clear coat."), ("Protection", "Wax, sealant or a coating, so the next wash is easier."), ("Wheels and trim", "Brake dust off, black plastic black again.")],
        "calls": [("Something was spilled", "Blot it, do not rub. Tell us what it was and when."), ("It smells", "Say of what. Smoke, milk and dog need different work."), ("I am selling it", "Say when the first buyer comes."), ("There is a scratch", "Run a fingernail over it. If the nail catches, polishing alone may not take it out.")],
        "faq": [("How long does it take?", "It depends on the car and the job. Ask when you book, and plan to be without it."), ("Do you come to me?", "Call and ask. Say if there is water and a power outlet.")]},
    # ---- people come to these ("visit"): the words say where to find them, not where they drive
    "dental": {"one": "Dentist", "visit": True, "looks": ("arch",), "photos": (), "head": ("Two minutes. Brush along.", "Brush with us. Two minutes."), "ask": "Tell us which tooth",
        "services": [("Checkups and cleaning", "A look at every tooth, a proper clean, and what to watch until next time."), ("Fillings and crowns", "What is broken, what your choices are, and what each one means."),
                     ("Children", "The first visit is mostly looking around and counting teeth."), ("Toothache", "Call and say where it hurts and since when. We look for the soonest time.")],
        "calls": [("A tooth hurts", "Call, even if it comes and goes. Say which side, since when, and whether cold or biting makes it worse."), ("A tooth got knocked out", "Keep it moist, in milk if you have some, and call right away. Do not scrub it."),
                  ("My face is swollen and I feel sick", "Do not wait for us. Go to the emergency room or call 911, above all if it is hard to breathe or swallow."), ("I have not been in years", "You are not the only one. Say it on the phone, so the first visit gets enough time.")],
        "steps": [("Call", "Say what you need and which days suit you."), ("We look", "The first visit is for looking and talking. Ask everything."), ("You decide", "You get the plan and the price first. Nothing starts before your yes.")],
        "price": "You hear what it costs before anything starts. If there is more than one way to treat a tooth, ask for the price of each, on paper.",
        "faq": [("What should I bring?", "A list of the medicines you take, your insurance card if you have one, and older X-rays if you can get them."), ("Do you take my insurance?", "Have the card in your hand when you call, and ask before the visit. Plans change every year.")]},
    "salon": {"one": "Hair salon", "visit": True, "mode": "color", "looks": ("comb",), "photos": ("mirror-room",), "head": ("Run your fingers through it.", "Touch it. Then change it."), "ask": "Tell us about your hair",
        "services": [("Cut and style", "We talk first, then wash, then cut. You leave knowing how to do it yourself."), ("Color", "Roots, highlights, or something new. We look at what is in your hair now before we mix."),
                     ("Blowouts and updos", "For the day itself, or for no reason at all."), ("Care", "For hair that is dry, tired, or has been through a lot of color.")],
        "calls": [("I want a big change", "Bring three photos: two you love and one you do not want."), ("I colored it at home", "Say so on the phone. It changes the plan and the time we need."),
                  ("I have an event", "Call early with the date and the hour you have to leave."), ("Only a trim", "Good. Say how many inches, and show us with your fingers.")],
        "steps": [("Call", "Say what you have in mind and which days suit you."), ("We talk", "Before the scissors: what you like, what your hair does, how much time you have in the morning."), ("You decide", "You hear the price before we start.")],
        "price": "Length and color change the price, so ask for yours. You hear it before we start, not at the end.",
        "faq": [("How long does color take?", "Often two to three hours, longer for a big change. Ask when you book, so you do not have to rush."), ("Should I wash my hair before I come?", "Come as you are. Tell us what you used in the last weeks."), ("What if I have to cancel?", "Call as soon as you know. Somebody else is waiting for that hour, and we find you a new one.")]},
    "barber": {"one": "Barber", "visit": True, "mode": "length", "looks": ("comb",), "photos": ("mirror-room",), "head": ("How short today?", "How much comes off?"), "ask": "Tell us how short",
        "services": [("Haircuts", "Scissors, clippers, or both. Say the number, or show a photo."), ("Beards", "Shaped, lined up, evened out."),
                     ("Hot towel shaves", "Lean back. It takes as long as it takes."), ("Children", "A quick hand and no rush. Bring something to look at.")],
        "calls": [("I do not know the number", "Show us with your fingers how long the top should be. That is enough."), ("It grew out", "Say how many weeks. We see the old line and find it again."),
                  ("I want something new", "Bring a photo of someone with hair like yours."), ("Today, if you can", "Call before you drive. We tell you honestly how long the wait is.")],
        "steps": [("Call", "Ask for a time, or how long the wait is."), ("Sit down", "Say how short. We ask before we go shorter."), ("Look", "Front, sides, back. We fix what you see before you stand up.")],
        "price": "Ask what a cut costs when you call. If you want the beard or a shave done too, ask for that price as well. You hear it before we start.",
        "faq": [("Do I need an appointment?", "Call and ask how today looks. Early in the week is usually calmer than the end of it."), ("How often should I come?", "A short cut keeps its shape for a few weeks. Longer hair can wait longer."), ("What if I am late?", "Call. A few minutes we can usually move around. If it is more, we find you the next open chair."), ("Can I bring my son and get mine done too?", "Yes. Say so when you call, so there is time for both.")]},
    "restaurant": {"one": "Restaurant", "visit": True, "looks": ("table",), "photos": ("room-day", "room-window"), "head": ("What time are you hungry?", "Your table. Your time."), "ask": "Call and ask for your table",
        "services": [("Lunch and dinner", "Sit down, we bring the menu. Ask what is good today."), ("Takeout", "Call, say what you want, pick it up warm."),
                     ("Groups and parties", "Birthdays, teams, the whole family. Tell us how many and we move the tables."), ("Catering", "Our food at your place. Call early and tell us the date.")],
        "calls": [("Someone has an allergy", "Tell us on the phone, and again at the table. Then the kitchen knows twice."), ("We are a big group", "Call a few days before. A table for twelve does not appear by itself."),
                  ("We are running late", "Call. Then we know you are still coming."), ("It is a birthday", "Say so when you book. The rest is our business.")],
        "steps": [("Call", "Say how many, which day and what time."), ("We write it down", "Your name goes in the book. If the time is full, we tell you the next one."), ("Come hungry", "Your table is ready.")],
        "price": "The menu with prices goes here, as text you can read on a phone, not as a file you have to download.",
        "faq": [("Can we bring children?", "Tell us when you book, and ask for a high chair if you need one."), ("Can I order by phone?", "Call and ask. Have the list ready, say your name, and ask when to pick it up."), ("What if our plans change?", "Call as soon as you know, even an hour before. Then somebody else gets the table, and you get one the next time.")]},
}

STEPS = [("Call", "Say what is wrong or what you want, in your own words."), ("We look", "We come and see it, and tell you what we find."), ("You decide", "You get the price in writing. Nothing starts before your yes.")]
STEPS_SHOP = [("Call", "Say what the car is doing and since when."), ("We look", "Bring it in. We check it and show you what we find."), ("You decide", "You get the price first. Nothing starts before your yes.")]

SUB = [  # what the NAME says wins over the map's category; None = we do not have words for it, so no draft
    (r"automation|parts|overhead|door|truck|septic|storage|duct clean|chimney|pool|sign|supply|supplies|wholesale|rental|school|union|local \d|association|institute|insurance|consult|engineer|architect|inspection|real ?estate|propert(?:y|ies)|"
     r"holding|staffing|training|manufactur|distribut|equipment|crane|excavat|demolition|trucking|towing|tire|glass|solar|alarm|security|appliance|sheet metal|paving|asphalt|welding|steel|insulation|garage door|window|"
     r"floor|carpet|tile|cabinet|granite|marble|counter|fence|fencing|iron|rail|stair|locksmith|disaster|restoration|environmental|elevator|sprinkler|fire|sewer|water treat|well drill|weather ?proof|waterproof|masonry|concrete|brick|stone|"
     r"drywall|plaster|stucco|carpent|handyman|clean|junk|moving|movers|pest", None),
    (r"pets?\b|dogs?\b|groom|nails?\b|lash|tann|denture lab", None), (r"dentist|dental|orthodont", "dental"), (r"barber", "barber"), (r"hair|salon", "salon"), (r"restaurant|diner\b|bistro|pizz|steakhouse|taqueria|trattoria|grill\b", "restaurant"),
    (r"roof", "roofing"), (r"heat|cool|hvac|air cond|furnace|refrigerat", "hvac"), (r"plumb|drain", "plumbing"), (r"electric", "electrical"),
    (r"paint", "painting"), (r"landscap|lawn|garden|yard|turf", "landscaping"), (r"mechanical", None), (r"\bdecks?\b|decking", "decks"), (r"detailing|detailers?\b|ceramic coat", "detailing"), (r"auto|motor|mechanic|car care|garage|transmission|brake", "auto"),
    (r"remodel|renovat|kitchen|bath|home improvement|construction|contract|build|improvement", "remodel"),
]
CATS = [(r"dentist|dental", "dental"), (r"barber", "barber"), (r"hair_?dress|hair_salon", "salon"), (r"restaurant", "restaurant"), (r"roof", "roofing"), (r"hvac|heating|air_condition", "hvac"), (r"plumb", "plumbing"), (r"electrician|electrical", "electrical"), (r"paint", "painting"),
        (r"landscap|lawn", "landscaping"), (r"deck_builder", "decks"), (r"detailing", "detailing"), (r"auto_repair|automotive_repair|car_repair|mechanic", "auto"), (r"remodel|kitchen|bathroom|general_contractor|home_improvement|contractor", "remodel")]


def says_it(name: str) -> bool:
    """does the name itself say the trade? The nightly run only builds for these: a map category alone is too often wrong."""
    return any(k and re.search(r"(?<![a-z])(?:" + rx + ")", str(name or "").lower()) for rx, k in SUB)


def trade_key(name: str, category: str) -> str:
    """'' = no draft. The name must fit: a map category alone puts septic firms under heating."""
    low = str(name or "").lower()
    said = [k for rx, k in SUB if re.search(r"(?<![a-z])(?:" + rx + ")", low)]
    if None in said:
        return ""
    if said:
        return said[0]
    cat = str(category or "").lower().replace(" ", "_")
    return next((k for rx, k in CATS if re.search(rx, cat)), "")


def clean_name(name: str) -> str:
    n = re.sub(r"[^\w\s&'’.,\-/]", "", str(name or ""), flags=re.UNICODE)
    n = re.sub(r"[,\s]+(?:llc|l\.l\.c\.?|inc|inc\.|incorporated|corp|corp\.|co|ltd|contr)\.?$", "", n.strip(), flags=re.I)
    n = re.sub(r"\s+", " ", n).strip(" ,.-")
    if n.isupper() and len(n) > 5 or n.islower():
        n = " ".join(w if len(w) <= 3 and w.isupper() and w not in ("AND", "THE", "AIR", "ALL", "NEW", "SON") else w.capitalize() for w in n.split())
    return n.replace("Hvac", "HVAC").replace(" And ", " and ")
