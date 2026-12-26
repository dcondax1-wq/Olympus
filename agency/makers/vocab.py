"""Words per kind of trade: what a visit is called, what people search, what to photograph, what to say in each season.

Only general trade knowledge lives here, never a fact about one client: a fact (price, license, warranty, years) comes from the intake.
"""
from __future__ import annotations

import re

from agency import categories as C

# group: job = what the customer buys; ask = the button; quote = the thing they wait for; team = who comes / who is there
GROUPS = {
    "home": {"job": "job", "ask": "Ask for a quote", "quote": "quote", "place": "comes to you", "accent": "#c2410c", "art": "pro", "every": 12,
             "emergency": True, "again": "a yearly check",
             "photos": ["The van, parked, name readable", "The person who comes to the door", "A finished job, wide shot", "The same job before", "Tools laid out clean", "Hands at work, close up",
                        "The most common part you replace", "The team together", "Your sign or your shirt", "A tidy room after the work"],
             "spring": ["Spring check", "The frost is over. It is a good time to look for small problems winter left behind."],
             "summer": ["Before the summer trips", "Going away? A quick look before you leave is cheaper than a surprise when you come back."],
             "fall": ["Ready for the first freeze", "The first cold night finds every weak spot. A visit now takes less time than a repair in January."],
             "winter": ["When it gets really cold", "Very cold weeks fill the calendar fast. If something already looks wrong, tell us early."],
             "not": ["jobs", "salary", "training", "school", "course", "diy", "how to", "free", "wholesale", "used", "manual", "youtube", "license exam", "apprenticeship"]},
    "outdoor": {"job": "job", "ask": "Ask for a quote", "quote": "quote", "place": "comes to you", "accent": "#2e6b34", "art": "fresh", "every": 12, "emergency": False, "again": "a season plan",
                "photos": ["A yard before", "The same yard after, same spot", "The crew at work", "The truck, name readable", "Edges and corners, close up", "One plant or stone detail", "The widest view you have", "The owner's face"],
                "spring": ["Spring list", "Beds, edges and the first cut. The early weeks fill first."], "summer": ["Keeping it green", "Heat is hard on a lawn. Cut higher, water early, and call before brown spots spread."],
                "fall": ["Leaves and last work", "Now is the time for clean-up, seed and planting that wants cool soil."], "winter": ["Plan it now", "Winter is when next year's big projects are drawn. Tell us what you want to see from the kitchen window."],
                "not": ["jobs", "salary", "diy", "how to", "free", "course", "software", "used equipment", "wholesale"]},
    "auto": {"job": "repair", "ask": "Book a time", "quote": "estimate", "place": "at the shop", "accent": "#b3261e", "art": "garage", "every": 6, "emergency": False, "again": "the next service",
             "photos": ["The front of the shop and the sign", "The bay with a car on the lift", "The person at the desk", "Hands on an engine", "A worn part next to a new one", "The waiting area", "Where to park", "The team"],
             "spring": ["After the potholes", "Winter roads are hard on tires, brakes and alignment. A quick check tells you."], "summer": ["Before the long drive", "Tires, coolant, brakes, battery: four things to look at before a road trip."],
             "fall": ["Before it gets cold", "Old batteries give up on the first cold morning. We can test yours in minutes."], "winter": ["Cold start?", "Slow to start is a warning, not a mood. Come by before it leaves you stuck."],
             "not": ["jobs", "salary", "school", "diy", "how to", "free", "junkyard", "used parts", "manual", "video", "wholesale"]},
    "health": {"job": "visit", "ask": "Ask for an appointment", "quote": "treatment plan", "place": "at the practice", "accent": "#0f766e", "art": "clinic", "every": 6, "emergency": False, "again": "the next check-up",
               "photos": ["The front door", "The front desk, with a person", "A treatment room, empty and clean", "The team", "The doctor, looking at the camera", "Parking and the ramp", "The waiting area", "One detail that feels calm"],
               "spring": ["A calm start to spring", "If it has been a while since your last visit, this is a quiet time to come in."], "summer": ["Before school starts", "Summer weeks are the easiest time for family appointments."],
               "fall": ["Use this year's benefits", "Many insurance plans start over in January. If yours does, look at what is left."], "winter": ["New year, one easy step", "One appointment, and it is off your list."],
               "not": ["jobs", "salary", "school", "degree", "course", "free", "home remedy", "lawsuit", "software", "supplies", "wholesale"]},
    "beauty": {"job": "visit", "ask": "Book a chair", "quote": "booking", "place": "at the shop", "accent": "#a63d62", "art": "bloom", "every": 2, "emergency": False, "again": "the next visit",
               "photos": ["The shop from the street", "The chairs, empty, good light", "Hands at work", "A finished look (they said yes)", "The person behind the chair", "The shelf of products", "The front desk", "One close detail"],
               "spring": ["Something lighter", "New season, small change. Ask what would suit you."], "summer": ["Before the trip", "Book the week before you leave, not the day before."],
               "fall": ["Back to a routine", "Pick a day that works and keep it."], "winter": ["Holiday weeks", "December fills early. Choose your time now."],
               "not": ["jobs", "salary", "school", "license", "course", "diy", "at home", "free", "supplies", "wholesale", "wig"]},
    "food": {"job": "visit", "ask": "Call to order or book", "quote": "booking", "place": "at the table", "accent": "#a8261d", "art": "table", "every": 1, "emergency": False, "again": "the next meal",
             "photos": ["The best-selling plate, from above", "The same plate from the side", "The room with people in it", "The front door at night", "The cook", "The menu board", "One ingredient, close up", "A full table"],
             "spring": ["New on the menu", "Tell people one new thing, and which day it starts."], "summer": ["Eat outside", "If you have tables outside, say so, and say when."], "fall": ["Warm plates", "The first cold week is the week for soup."],
             "winter": ["Holiday tables", "Groups book early. Say how many seats you can hold."],
             "not": ["jobs", "salary", "recipe", "how to", "calories", "equipment", "for sale", "wholesale", "franchise"]},
    "fitness": {"job": "session", "ask": "Ask for a first visit", "quote": "membership offer", "place": "at the gym", "accent": "#ff5233", "art": "pulse", "every": 1, "emergency": False, "again": "the next session",
                "photos": ["The floor, wide, lights on", "A coach helping someone", "A class in the middle of it", "The front desk", "The equipment people ask about", "The changing room", "A member who said yes", "The door"],
                "spring": ["Start small", "Two sessions a week is a real start."], "summer": ["Short sessions", "Thirty minutes before the heat is enough."], "fall": ["Back to a routine", "Pick two days and keep them."],
                "winter": ["January, without the crowd", "Come in before the first and learn the room in peace."],
                "not": ["jobs", "salary", "certification", "diy", "at home", "free", "equipment for sale", "used", "youtube"]},
    "office": {"job": "matter", "ask": "Ask for a first call", "quote": "fee letter", "place": "at the office", "accent": "#27408b", "art": "clinic", "every": 12, "emergency": False, "again": "a yearly review",
               "photos": ["The building and the sign", "The person who answers the phone", "The meeting room", "Each professional, same light", "The entrance and parking", "The bookshelf or desk", "The team"],
               "spring": ["A yearly look", "Papers go out of date quietly. Once a year is enough to catch it."], "summer": ["Before the vacation", "Settle the one thing you keep putting off."], "fall": ["Before the year ends", "Some decisions only count when they are made by December 31. Ask which are yours."],
               "winter": ["New year, clean desk", "Start with a list: what changed last year?"],
               "not": ["jobs", "salary", "school", "degree", "free", "template", "form download", "definition", "course", "software"]},
    "general": {"job": "job", "ask": "Get in touch", "quote": "quote", "place": "near you", "accent": "#0b5cad", "art": "pro", "every": 12, "emergency": False, "again": "the next time",
                "photos": ["The front, sign readable", "The person people deal with", "The work, wide", "The work, close", "The team", "One detail you are proud of", "Where to park"],
                "spring": ["Spring hours", "New season: tell people what is new and when you are open."], "summer": ["Summer plans", "Say when you are away and when you are back."], "fall": ["Back to normal", "Remind people what you do and how to reach you."],
                "winter": ["Holiday hours", "Tell people your holiday hours before they have to ask."], "not": ["jobs", "salary", "free", "diy", "how to", "course", "wholesale", "used"]},
}
GROUP_OF = {"plumber": "home", "hvac": "home", "electrician": "home", "roofer": "home", "painter": "home", "builder": "home", "locksmith": "home", "cleaner": "home", "landscaper": "outdoor",
            "auto_repair": "auto", "car_wash": "auto", "dentist": "health", "chiropractor": "health", "physio": "health", "vet": "health", "massage": "health",
            "barber": "beauty", "salon": "beauty", "beauty": "beauty", "tattoo": "beauty", "pet_grooming": "beauty", "restaurant": "food", "cafe": "food", "bakery": "food", "gym": "fitness", "florist": "general"}
# trades the category list does not have: (words, group, label, schema.org type, Google's category name)
EXTRA = [(r"\b(law|lawyer|attorney|legal)", "office", "Law office", "LegalService", "Law firm"), (r"\b(accountant|accounting|cpa|bookkeep|tax)", "office", "Accountant", "AccountingService", "Accountant"),
         (r"\b(insurance)", "office", "Insurance agency", "InsuranceAgency", "Insurance agency"), (r"\b(real ?estate|realtor)", "office", "Real estate office", "RealEstateAgent", "Real estate agency"),
         (r"\b(med(ical)? ?spa|aesthetic)", "beauty", "Med spa", "HealthAndBeautyBusiness", "Medical spa"), (r"\b(yoga|pilates|martial|dance)", "fitness", "Studio", "SportsActivityLocation", "Fitness center"),
         (r"\b(flooring|tile|kitchen|bath|remodel|contractor|fenc|concrete|masonry|window|garage door|pool)", "home", "Contractor", "GeneralContractor", "Contractor")]
GOOGLE_CAT = {"plumber": "Plumber", "hvac": "HVAC contractor", "electrician": "Electrician", "roofer": "Roofing contractor", "painter": "Painter", "builder": "General contractor", "locksmith": "Locksmith",
              "landscaper": "Landscaper", "cleaner": "House cleaning service", "auto_repair": "Auto repair shop", "car_wash": "Car wash", "dentist": "Dentist", "chiropractor": "Chiropractor", "physio": "Physical therapist",
              "vet": "Veterinarian", "massage": "Massage therapist", "barber": "Barber shop", "salon": "Hair salon", "beauty": "Beauty salon", "tattoo": "Tattoo shop", "pet_grooming": "Pet groomer",
              "restaurant": "Restaurant", "cafe": "Coffee shop", "bakery": "Bakery", "gym": "Gym", "florist": "Florist"}


def look_up(trade: str) -> dict:
    """'plumber', 'Plumbing', 'law office' -> {key, group, label, schema, google, words + everything of the group}. Never raises: an unknown trade is 'general'."""
    t = re.sub(r"[^a-z0-9]+", " ", str(trade or "").lower()).strip()
    u = t.replace(" ", "_")
    key = u if u in C.BY_KEY else C.ALIASES.get(u) or C.ALIASES.get(t)
    extra = next((e for e in EXTRA if re.search(e[0], t)), None)
    if not key and not extra:
        for w in t.split():
            key = key or (w if w in C.BY_KEY else C.ALIASES.get(w))
        if not key:
            key = next((k for k, c in C.BY_KEY.items() if c.label.lower() in t or any(x in t for x in c.words if len(x) > 5)), None)
    if key and key in C.BY_KEY:
        c = C.BY_KEY[key]
        g = GROUP_OF.get(key, "general")
        out = {"key": key, "group": g, "label": c.label, "schema": c.schema, "google": GOOGLE_CAT.get(key, c.label), "words": list(c.words), "known": True}
    elif extra:
        out = {"key": "", "group": extra[1], "label": extra[2], "schema": extra[3], "google": extra[4], "words": [t], "known": True}
        g = extra[1]
    else:
        g = "general"
        out = {"key": "", "group": g, "label": str(trade).strip()[:1].upper() + str(trade).strip()[1:], "schema": "LocalBusiness", "google": "", "words": [t], "known": False}
    if key in ("barber", "tattoo"):
        out["accent"] = "#b23a2e"
    return {**GROUPS[g], **out}
