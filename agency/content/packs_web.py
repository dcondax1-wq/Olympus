"""The social studio's words (tools/web_public/agency/social/packs/*.json), one small file per trade.

    python -m agency.content.packs_web          writes the files
    python -m agency.content.packs_web --check  exit 1 when a file is stale

Eight trades come straight from packs.py (the PC post machine), six more are written here. One shape for all of them:
{"k": kind, "h": "headline with one *loud* word", "b": "body", "ask": "yes / no question for the client" (only when the post assumes
something), "m": [months], "s": season, "z": [climates], "shot": "the photo that would beat the drawing"}.
Nothing here states a price, a star count, years in business, a result or a customer's words: a post that assumes a service asks first.
"""
from __future__ import annotations

import json
import os
import re
import sys

from . import packs

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "web_public", "agency", "social", "packs")

LABEL = {"barber": "Barbershop", "salon": "Hair salon", "restaurant": "Restaurant", "plumber": "Plumbing & HVAC", "landscaper": "Landscaping",
         "auto": "Auto repair", "gym": "Gym", "dentist": "Dentist"}


def S(h, b, ask=""):
    return {"k": "service", "h": h, "b": b, "ask": ask}


def T(h, b, **kw):
    return dict({"k": "tip", "h": h, "b": b}, **kw)


def F(h, b, ask=""):
    return {"k": "faq", "h": h, "b": b, "ask": ask}


def O(h, b, ask, m=None):
    return {"k": "offer", "h": h, "b": b, "ask": ask, "m": m}


def C(h, li, **kw):
    return dict({"k": "check", "h": h, "li": li}, **kw)


def P(h, b, shot):
    return {"k": "photo", "h": h, "b": b, "shot": shot}


def E(h, b):
    return {"k": "engage", "h": h, "b": b}


def N(h, b, s, z=None):
    return {"k": "season", "h": h, "b": b, "s": s, "z": z}


EVENING = {"0": "12:00", "1": "18:00", "2": "12:00", "3": "18:00", "4": "12:00", "5": "10:00"}

MORE = {
    "roofer": {
        "label": "Roofing", "pro": "roofer", "pros": "roofers", "visit": "roof check", "tag": "Roofing",
        "tags": ["#roofing", "#roofrepair", "#roofer", "#homerepair", "#newroof", "#gutters"],
        "cta": ["Ask for a roof check: {phone}", "Send us a photo of the spot: {site}", "Call {phone} or write to us at {site}."],
        "times": {"0": "07:30", "1": "18:00", "2": "12:00", "3": "18:00", "4": "07:30", "5": "09:00"},
        "items": [
            S("Roof *repair*", "A few lifted shingles or a worn seal can let water in. Small repairs done early keep the whole roof going longer."),
            S("Full roof *replacement*", "We walk you through materials, colors and the plan for the day, in plain words, before anything starts."),
            S("Storm *damage* check", "After high wind or hail, have someone look before you decide anything. We take photos so you see what we see.", "Do you do storm checks with photos?"),
            S("Gutters that *drain*", "Water should leave your house, not sit against it. We clean, repair and replace gutters.", "Do you do gutters?"),
            S("Flashing and *vents*", "Many leaks start at the chimney, a skylight or a vent pipe, not in the middle of the roof. We check those spots first."),
            S("Skylight *leaks*", "A drip near a skylight is often the seal around it. Let us look before you replace the whole thing.", "Do you repair skylights?"),
            T("Look up after a *storm*", "From the ground, look for missing shingles, bent metal and granules by the downspouts. Never climb a wet roof. Take photos from the yard."),
            T("Check the *attic*", "Take a flashlight up on a rainy day. Dark stains on the wood or damp insulation are the first signs of a leak."),
            T("Trim those *branches*", "Branches that touch the roof scrape shingles in the wind and give squirrels a bridge. Keep them well clear."),
            T("Stains on the *ceiling*", "A brown ring means water has been there. Mark its edge with a pencil: if it grows after rain, the leak is active."),
            T("Granules in the *gutter*", "A few are normal. A lot of them, on an older roof, means the shingles are wearing out."),
            T("Moss holds *water*", "It keeps the roof wet and lifts the shingle edges. Do not pressure wash it: that strips the shingles too."),
            T("Get it in *writing*", "Any roofer you hire should give you a written scope, proof of insurance and the materials by name. Ask for all three. Ask us too."),
            T("Who pulls the *permit*?", "Many towns need one for a new roof. Ask before work starts. It protects you when you sell the house."),
            C("Roof check from the *ground*", ["Missing or curled shingles", "Sagging lines", "Rust around the metal", "Gutters pulling away"]),
            C("Ask any roofer *this*", ["Are you insured?", "What exactly is replaced?", "Who cleans up the nails?", "What does the warranty cover?"]),
            O("Free roof *estimate*", "Not sure if it is a repair or a replacement? We look, take photos and tell you straight.", "Do you give free estimates?"),
            O("Ask about *financing*", "A new roof is a big step. Ask us what payment options we have.", "Do you offer financing? With whom?"),
            O("Know a neighbor with a *leak*?", "Send them our way, and ask us about our thank-you for referrals.", "Do you want a referral thank-you? What is it?"),
            P("On the *roof* today", "Sun up, tools out. This is where the work happens.", "the crew on a roof, wide, from the side"),
            P("Before and *after*", "Same house, new roof. Swipe and see the lines.", "one finished job, before and after from the same spot"),
            P("Clean *finish*", "The job is done when the yard is clean: we sweep for nails before we leave.", "the clean yard after a job"),
            F("Repair or *replace*?", "It depends on the age, how many spots are worn and what is under the shingles. We look first, then show you photos of why."),
            F("How long does a new roof *take*?", "The size, the pitch and the weather decide. We give you a day-by-day plan before we start."),
            F("Do I need to be *home*?", "Not for the whole job. We agree on access, pets and parking before the day.", "Can customers be away during the work?"),
            E("Guess the *age*", "How old do you think your roof is? Comment your guess, then check your house papers."),
            N("Ice at the *edge*?", "Icicles look pretty and can mean heat is escaping through the attic. Water backs up under the shingles. Ask us what to do.", "winter", ["cold"]),
            N("Winter roof *look*", "Short dry days are a good time to fix small spots before the next heavy rain.", "winter", ["mild", "warm", "rainy"]),
            N("Spring roof *check*", "Winter is hard on shingles and seals. A look now finds the small things while they are still small.", "spring"),
            N("Roof work *season*", "Long dry days are the easiest time for bigger roof jobs. Plan yours early.", "summer"),
            N("Before the leaves *fall*", "Clear gutters and a quick roof check now save trouble when the weather turns.", "fall"),
            {"k": "book", "h": "Plan it *early*", "b": "Thinking about roof work this season? Ask now, so you can pick the week instead of the other way round."},
        ]},
    "cafe": {
        "label": "Cafe", "pro": "coffee shop", "pros": "coffee shops", "visit": "coffee", "tag": "Coffee",
        "tags": ["#coffee", "#coffeeshop", "#latteart", "#cafe", "#espresso", "#morningcoffee"],
        "cta": ["See the menu: {site}", "Stop by, or order ahead at {site}.", "Questions? {phone}"],
        "times": {"0": "07:15", "1": "07:15", "2": "07:15", "3": "14:00", "4": "07:15", "5": "09:00", "6": "09:30"},
        "items": [
            S("The *morning* cup", "Hot, quick and made the way you like it. Tell us your usual and we will remember it."),
            S("Iced *anything*", "Cold brew, iced latte, iced tea. Cold hands, happy face.", "Do you serve cold brew?"),
            S("Something *sweet*", "Coffee is better with a friend. Ask what came out of the oven this morning.", "Do you sell pastries? Baked by whom?"),
            S("Beans to take *home*", "Same beans, your kitchen. We grind them for the machine you have.", "Do you sell beans? Do you grind them?"),
            S("Oat, almond or *whole*", "Pick your milk. Ask us which one foams best (we have opinions).", "Which milks do you have?"),
            S("Coffee for the *office*", "Big meeting? Ask us about boxes of coffee and a tray of pastries.", "Do you do catering or coffee boxes?"),
            T("Fresh beans *win*", "Buy small bags and use them within a few weeks of the roast date. Air and light are what make coffee taste flat."),
            T("Do not *freeze* them", "Taking beans in and out of the freezer adds moisture. A closed jar in a dark cupboard is better."),
            T("Water *matters*", "A cup of coffee is almost all water. If your tap water tastes off, so will your coffee. Try filtered."),
            T("Grind just *before*", "Ground coffee loses its smell fast. Grind right before you brew and you will taste it."),
            T("Too bitter? Go *coarser*", "Bitter means too much came out of the beans. Grind a bit coarser or brew a bit shorter. Sour? Do the opposite."),
            T("Off the *boil*", "Let the kettle rest about half a minute before you pour. Water just under boiling is kinder to coffee."),
            T("Clean *machine*, clean cup", "Old coffee oil tastes stale. Rinse the basket daily and wash it with soap once a week."),
            T("Latte or *flat white*?", "Same espresso, same milk. A flat white is smaller with thinner foam, so you taste more coffee."),
            C("Better coffee at *home*", ["Fresh beans", "Filtered water", "Grind before you brew", "A clean machine"]),
            C("What is *your* order?", ["Black, no talking", "Latte with art", "Iced, all year", "Tea (we see you)"]),
            O("Buy some, get *one*", "Ask for our punch card at the counter. Your regular habit just got a reward.", "Do you have a punch card? How does it work?"),
            O("Gift a *coffee*", "Gift cards at the counter: the easiest yes there is.", "Do you sell gift cards?"),
            O("Afternoon *pick-up*", "Ask what is on in the slow hours. Quiet tables, good light, fresh cup.", "Do you want an afternoon special? What is it?"),
            P("The first *pour*", "Before the door opens, this is what our counter looks like.", "the first espresso of the day, close up"),
            P("Hands behind the *cup*", "Say hi next time. They probably know your order already.", "a barista at the machine"),
            P("The *corner* seat", "Every regular has a favorite spot. Which one is yours?", "the best table in morning light"),
            F("Do you have *wifi*?", "Yes. Ask for the password with your coffee.", "Do you have wifi for guests?"),
            F("Can I bring my *dog*?", "Ask us about our outside tables. We keep a water bowl out.", "Are dogs welcome? Where?"),
            F("Which one has the most *caffeine*?", "Often the big filter coffee, not the espresso. The espresso is stronger by the sip, not by the cup."),
            E("Coffee order, no *context*", "Leave your exact order below. We will try not to judge."),
            E("Window or *corner*?", "Where do you sit? One word answers only."),
            N("Warm *hands*", "Cold outside, hot in here. Come in, stay a while.", "winter", ["cold", "mild", "rainy"]),
            N("Winter *sun*, iced cup", "It is iced coffee weather all year here. We are not complaining.", "winter", ["warm"]),
            N("Doors *open*", "First warm days, tables outside. You know where to find us.", "spring"),
            N("Cold cup *season*", "Ice in, straw in, back outside.", "summer"),
            N("Cinnamon *weather*", "Sweaters out, warm spices in. Ask what is new on the board.", "fall"),
        ]},
    "bakery": {
        "label": "Bakery", "pro": "bakery", "pros": "bakeries", "visit": "box", "tag": "Bakery",
        "tags": ["#bakery", "#freshbread", "#homemade", "#pastry", "#cakes", "#baking"],
        "cta": ["Order ahead: {phone}", "See what we bake at {site}", "Order at {site} or call {phone}."],
        "times": {"1": "07:00", "2": "07:00", "3": "15:00", "4": "07:00", "5": "08:00", "6": "08:30"},
        "items": [
            S("Bread, *today*", "Crust that cracks, a soft middle. Come early for the best pick."),
            S("Birthday *cakes*", "Tell us the name, the date and one thing they love. We take it from there.", "Do you make custom cakes? How much notice?"),
            S("Butter, *folded*", "Layer after layer, by hand and with patience. That is what makes a croissant flake.", "Do you make your own croissants?"),
            S("A box for the *office*", "One box on the table and suddenly everyone is on time.", "Do you do office boxes? How many pieces?"),
            S("Cookies by the *dozen*", "For school, for the team, for no reason at all.", "Do you sell cookies by the dozen?"),
            S("Wedding *cakes*", "Let us talk about the day, the flavors and the size. Tasting first, deciding after.", "Do you do wedding cakes and tastings?"),
            T("Keep bread *happy*", "Cut side down on a board, or in a paper bag. The fridge makes bread go stale faster."),
            T("Freeze it *sliced*", "Slice the loaf, freeze it, toast from frozen. Fresh toast any day of the week."),
            T("Wake up a *croissant*", "A few minutes in a warm oven, never the microwave. The layers come back."),
            T("Cake tastes better *warm-ish*", "Take a buttercream cake out of the fridge about an hour before you serve it."),
            T("Clean cake *slices*", "Dip the knife in hot water, wipe it, cut. Repeat. Every slice looks like the photo."),
            T("Order cake *early*", "Holidays and graduation weeks fill first. The earlier you ask, the more we can do."),
            T("Allergies? *Ask*", "Always tell us before you order. We will tell you honestly what our kitchen can and cannot promise."),
            T("Why sourdough *cracks*", "The baker cuts the top so steam gets out where they want it. The pattern is a signature."),
            C("Cake order *checklist*", ["Date and time", "How many people", "Flavor and allergies", "The words on top"]),
            C("Build your *box*", ["Something flaky", "Something with chocolate", "Something with fruit", "One for the driver"]),
            O("Last hour *box*", "Ask what is left near closing time. Good for you, and nothing goes to waste.", "Do you want an end-of-day box? What price?"),
            O("Gift a *treat*", "A gift card and a cookie. Nobody returns that.", "Do you sell gift cards?"),
            O("Pre-order *holiday* pies", "Get your name on the list before the rush. Tell us the day and the size.", "Do you take holiday pre-orders? Until when?", [11, 12]),
            P("Up before the *sun*", "While the town sleeps, the ovens are on.", "the first tray coming out of the oven"),
            P("Flour *everywhere*", "This is what a good morning looks like from our side.", "hands shaping dough, close up"),
            P("Finishing *touch*", "The last minute of a cake is the quietest one in the kitchen.", "a cake being decorated"),
            F("When is it *freshest*?", "Morning. Bread and pastry first, cakes a little later. Come early for the full shelf."),
            F("How much notice for a *cake*?", "It depends on the size and the week. Ask us as soon as you know the date.", "How many days notice do you need for a cake?"),
            F("Anything without *gluten*?", "Ask us at the counter. We will tell you what we have and how it is made.", "Do you sell gluten-free items? Is the kitchen shared?"),
            E("Corner or *middle*?", "Which piece of the brownie is yours? Defend your answer."),
            E("One pastry for *life*", "You can only keep one. Which one stays?"),
            N("Soup needs *bread*", "Cold day, hot bowl, something to dip. We have the last part.", "winter", ["cold", "mild", "rainy"]),
            N("Picnic *box*", "Winter sun is made for a box of pastries and a bench.", "winter", ["warm"]),
            N("Berries are *back*", "Fruit season, short and sweet. Ask what is on the tarts this week.", "spring"),
            N("Too hot to *bake*?", "We already did. Leave your oven off.", "summer"),
            N("Apple *everything*", "Cool mornings, warm apples, cinnamon. You know what to do.", "fall"),
        ]},
    "groomer": {
        "label": "Pet groomer", "pro": "groomer", "pros": "groomers", "visit": "groom", "tag": "DogGroomer",
        "tags": ["#doggrooming", "#petgroomer", "#dogsofinstagram", "#cleandog", "#puppylove", "#dogspa"],
        "cta": ["Book a groom: {phone}", "Pick a time at {site}", "Call {phone} or book at {site}."],
        "times": {"0": "12:00", "1": "18:30", "2": "12:00", "3": "18:30", "4": "12:00", "5": "10:00"},
        "items": [
            S("Bath and *brush*", "Clean, dry, combed out and ready for the sofa again."),
            S("The full *groom*", "Bath, haircut, nails and ears. Tell us how you like it and how your dog likes it."),
            S("Nail *trim*", "If you hear clicking on the floor, it is time. Quick and calm.", "Do you take walk-ins for nails?"),
            S("First *puppy* visit", "Short, gentle and mostly about making a friend. A good first time makes every next one easier.", "Do you offer a puppy visit?"),
            S("Shedding *season* help", "A proper brush-out takes off loose coat before it lands on your black pants."),
            S("Cats *too*", "Some cats love it, some need patience. We have patience.", "Do you groom cats?"),
            T("Brush to the *skin*", "Brushing only the top leaves mats underneath. Part the coat and work in small sections."),
            T("Never bathe a *mat*", "Water makes knots tighter. Brush them out first, or let us do it."),
            T("Ears after a *swim*", "Dry the outside of the ears after water. If they smell or your dog scratches a lot, see your vet."),
            T("Nails: little and *often*", "A tiny trim every few weeks is easier than a big one twice a year."),
            T("Hot *pavement*", "Put the back of your hand on the ground. If you cannot hold it there, it is too hot for paws."),
            T("Practice *paws*", "Touch your puppy's paws every day while they relax. Grooming day gets much easier."),
            T("Salt and *paws*", "Rinse and dry paws after a winter walk. Road salt stings.", m=[12, 1, 2]),
            T("Do not shave a *double coat*", "That undercoat helps with heat and cold. Brush it out instead. Not sure? Ask us before summer."),
            C("Before the *groom*", ["A good walk", "A toilet stop", "Vaccine papers if asked", "Tell us what scares them"]),
            C("Time for a *groom*?", ["Hair over the eyes", "Clicking nails", "Knots behind the ears", "That smell"]),
            O("Bring a *friend*", "Know a dog who needs a good day? Send them our way and ask about our thank-you.", "Do you want a referral thank-you? What is it?"),
            O("Keep the *rhythm*", "Book the next visit before you leave and the coat never gets out of hand. Ask about our regulars plan.", "Do you have a plan for regular visits?"),
            O("Gift a *groom*", "For the friend whose dog rolls in everything.", "Do you sell gift cards?"),
            P("Before and *after*", "Same dog. We promise.", "one dog before and after, same spot, same light (ask the owner first)"),
            P("Good dog of the *week*", "Sat still, got a treat, left like a movie star.", "a happy finished dog looking at the camera (ask the owner first)"),
            P("The *setup*", "Clean table, soft towels, calm hands.", "the grooming table before the first dog"),
            F("How often should I *book*?", "It depends on the coat. Curly and long coats need it most often. Ask us and we will set a rhythm for yours."),
            F("My dog is *nervous*", "Tell us when you book. We plan more time and take breaks.", "Do you take nervous dogs? What do you do for them?"),
            F("How long does it *take*?", "Size and coat decide. We give you a time at drop-off and call when your dog is ready.", "Do you call or text when the dog is ready?"),
            E("Name, breed, *crime*", "What is the worst thing your dog ever rolled in? We have heard it all."),
            E("Show us the *face*", "Post your dog's bath face in the comments."),
            N("Winter *coat*, happy coat", "Sweaters and snow make knots. Brush after every wet walk.", "winter", ["cold", "mild", "rainy"]),
            N("Beach *paws*", "Sand and salt water dry the skin. Rinse after every beach day.", "winter", ["warm"]),
            N("The big *shed*", "It is that time. Come in for a brush-out before your sofa becomes a dog.", "spring"),
            N("Summer *trim*", "Lighter, tidier, easier to rinse after the lake.", "summer"),
            N("Mud *season*", "Wet leaves, muddy bellies. We are ready when you are.", "fall"),
        ]},
    "medspa": {
        "label": "Med spa", "pro": "med spa", "pros": "med spas", "visit": "visit", "tag": "MedSpa",
        "tags": ["#medspa", "#skincare", "#skinhealth", "#facial", "#selfcare", "#spf"],
        "cta": ["Book a consultation: {phone}", "Ask us anything at {site}", "Call {phone} or book at {site}."],
        "times": {"0": "12:00", "1": "19:00", "2": "12:00", "3": "19:00", "4": "12:00", "6": "18:00"},
        "note": "Health posts: no before / after pictures without written consent, no promised result, no drug names. The client's medical lead reads every post first.",
        "items": [
            S("Start with a *conversation*", "Your skin, your history, your questions. A good plan starts with listening.", "Do you offer a consultation? Is it free?"),
            S("The *facial*", "Cleanse, treat, calm. Ask which one suits your skin right now.", "Which facials do you offer?"),
            S("Skin *check-in*", "Skin changes with the season. Bring the products you use and we will look at them together.", "Do you review a client's own products?"),
            S("Quiet *hour*", "Phone off, lights low. You are allowed to do nothing for a while."),
            S("Ask who *treats* you", "You should always know who does your treatment and what training they have. Ask us. We like the question."),
            T("SPF, every *day*", "Clouds and windows let UV through. A broad-spectrum SPF 30 or higher, every morning, is the simplest habit for your skin."),
            T("How much *sunscreen*?", "More than you think. For face and neck, two finger-lengths is an easy measure. Again every two hours outside."),
            T("One new *thing* at a time", "Start one product, wait a couple of weeks, then add the next. If your skin reacts, you will know why."),
            T("Patch *test* first", "A little on the inner arm, a day of waiting, then the face."),
            T("Lukewarm, not *hot*", "Hot water strips the skin. Lukewarm water, a soft towel, and pat dry."),
            T("Moisturize *damp* skin", "Put it on within a minute or two of washing. It holds the water in."),
            T("Hands and *neck* count", "Take whatever you put on your face down to the neck and the backs of your hands."),
            T("Clean your *phone*", "It touches your face all day. So does your pillowcase. Wash both more often."),
            T("A changing *spot*?", "A mole that grows, changes color or bleeds belongs with a dermatologist first. Book that visit before any treatment."),
            C("Bring to your first *visit*", ["Medicines you take", "Allergies", "The products you use", "Your questions, written down"]),
            C("A simple *routine*", ["Gentle cleanser", "Moisturizer", "SPF in the morning", "Patience"]),
            O("Gift an *hour*", "A gift card for the person who never stops.", "Do you sell gift cards?"),
            O("Members' *list*", "Ask how our membership works and whether it fits how often you come.", "Do you have a membership? What is in it?"),
            O("Bring a *friend*", "Two chairs, one good afternoon. Ask how to book together.", "Can two people book together?"),
            P("The *room*", "Soft light, warm towels, nobody in a hurry.", "the treatment room, empty, in soft light"),
            P("Meet your *provider*", "The person who listens first. Ask them anything.", "a portrait of a provider with name and title"),
            P("On the *shelf*", "The few products we use the most, and why.", "three products on a clean shelf"),
            F("Will it *hurt*?", "Most people ask. We tell you what each step feels like before it starts, and you can stop at any time."),
            F("How long until I see a *change*?", "It depends on the person and the treatment. We will tell you what is realistic, and what is not."),
            F("Is it right for *me*?", "Maybe, maybe not. That is what a consultation is for, and no is a fine answer."),
            E("Your one *product*", "You can only keep one. Which one?"),
            N("Dry air, tight *skin*", "Heating dries the skin out. A richer cream and shorter showers help.", "winter", ["cold", "mild", "rainy"]),
            N("Winter *sun* counts", "It still reaches your skin. Keep the SPF by your toothbrush.", "winter", ["warm"]),
            N("Fresh *start*", "New season, lighter textures. Bring your shelf, we will help you sort it.", "spring"),
            N("Hat, shade, *SPF*", "The three best things you can do for your skin this summer. All of them easy.", "summer"),
            N("Repair *season*", "After months of sun, skin likes calm. Ask us where to start.", "fall"),
        ]},
    "law": {
        "label": "Law office", "pro": "lawyer", "pros": "lawyers", "visit": "consultation", "tag": "Attorney",
        "tags": ["#attorney", "#lawoffice", "#legaltips", "#estateplanning", "#smallbusiness", "#knowyourrights"],
        "cta": ["Ask for a consultation: {phone}", "Write to us at {site}", "Call {phone} or write to us at {site}."],
        "times": {"0": "08:00", "1": "12:00", "2": "08:00", "3": "12:00", "4": "08:00"},
        "note": "Lawyer posts: general information, not legal advice. Many states have rules for lawyer ads: the attorney reads every post first and adds the line their bar asks for.",
        "tail": "General information, not legal advice.",
        "items": [
            S("Wills, in plain *words*", "Who gets what, who takes care of the children, who decides. We help you write it down clearly.", "Do you do wills and estates?"),
            S("Before you *sign*", "A lease, a partnership, a big contract. An hour of reading now can save a year of arguing.", "Do you review contracts?"),
            S("Starting a *business*?", "LLC, partners, first contracts. Set it up right at the start and sleep better later.", "Do you do business formation?"),
            S("Buying a *home*", "The largest paper you will ever sign deserves a second pair of eyes.", "Do you do real estate closings?"),
            S("Family *matters*", "Hard conversations go better with a calm person at the table.", "Do you do family law?"),
            T("Write it *down*", "Dates, names, what was said. Notes made the same day are worth more than memory a year later."),
            T("Deadlines are *real*", "Many claims have a time limit, and it differs by state and case. If something happened, ask early."),
            T("Do not *ignore* a letter", "A court paper with a date on it does not go away. Call someone the same week."),
            T("Keep every *email*", "Save messages, photos and receipts in one folder. Do not edit them."),
            T("Check your *beneficiaries*", "Accounts and insurance usually go to the person named on the form, whatever the will says. Look at them once a year."),
            T("Handshake *deals*", "Good for friends, risky for money. A one-page agreement keeps the friendship."),
            T("Who decides if you *cannot*?", "Powers of attorney for money and health name the person you trust. Adults of any age can have them."),
            T("Read the *renewal* line", "Many contracts renew on their own unless you cancel in time. Put the date in your calendar today."),
            C("First meeting: *bring*", ["The papers you have", "Names and dates", "Any deadline", "Your three questions"]),
            C("Life changed? *Update*", ["Marriage or divorce", "A new child", "A new home", "A move to another state"]),
            O("Ask for a first *talk*", "Tell us what happened. We will tell you if we can help, and who can if we cannot.", "Is a first call free? How long is it?"),
            O("Paper *check-up*", "Bring your will, your contracts or your company papers. We read them with you and tell you what is out of date.", "Do you offer a document review as a fixed service?"),
            O("Flat fee? *Ask*", "Some work has one clear price. Ask us which, before anything starts.", "Do you offer flat fees? For what?"),
            P("Our *front door*", "This is where you ring. Coffee is on, and nobody speaks Latin.", "the front door or the meeting room"),
            P("Meet your *attorney*", "A name and a face before the first call. That already helps.", "a portrait of the attorney"),
            F("What will it *cost*?", "Ask at the first meeting: hourly, flat or something else, and what is included. You should get it in writing."),
            F("Do I even need a *lawyer*?", "Sometimes not. Ask. An honest answer costs you a phone call."),
            F("Is it *private*?", "Talks with a lawyer about your case are generally confidential, even a first one. Ask us how it works before you share details."),
            E("Ask us *anything* general", "Which legal word would you like in plain English? We will pick one for next week."),
            N("New year, clean *papers*", "Will, insurance, beneficiaries, contracts. One quiet hour a year.", "winter"),
            N("Spring *folder* day", "Put every important paper in one place, and tell one person where it is.", "spring"),
            N("Before you *travel*", "Leaving the kids with family? Ask about a short permission letter for school and doctors.", "summer"),
            N("Year end is *close*", "Business owners: look at your contracts and company papers before December.", "fall"),
            {"k": "book", "h": "One quiet *hour*", "b": "Bring the question you keep pushing to next month. Most first steps are smaller than they look."},
        ]},
}

# more checklists: each one is also a swipe post in the studio (one point per slide)
LISTS = {
    "barber": [("Tell your *barber*", ["When your last cut was", "What bugs you about it", "How you style it", "How short is too short"]), ("Beard *basics*", ["Wash it twice a week", "Oil it every day", "Brush it down", "Trim the neckline"]),
               ("Time for a *cut*?", ["It sticks out over the ears", "The neckline is gone", "Hats fit better than hair", "You have a photo coming up"])],
    "salon": [("Before your *color*", ["Bring two photos", "Tell us your last color", "Skip heavy oils that day", "Wear a dark top"]), ("Save your *ends*", ["Cooler water", "Detangle from the bottom", "Heat protectant first", "A soft hair tie"]),
              ("Ask your *stylist*", ["Will this suit my hair?", "How often will I be back?", "What do I need at home?", "What does it cost to keep?"])],
    "restaurant": [("Order like a *regular*", ["Ask what is fresh today", "Share the first plate", "Try one new thing", "Leave room for dessert"]), ("Planning a *dinner*?", ["The date and time", "How many people", "Allergies", "Quiet table or lively one"]),
                   ("Leftovers, *done right*", ["In the fridge within two hours", "Shallow containers", "Eat within three to four days", "Reheat until steaming"])],
    "plumber": [("Before you *call*", ["Where is the water coming from?", "Is the shut-off closed?", "Take a photo", "Clear the space"]), ("Never down the *drain*", ["Cooking grease", "Wipes, even flushable ones", "Coffee grounds", "Paint"]),
                ("Know your *home*", ["Main water shut-off", "Water heater age", "Filter size", "Breaker for the furnace"])],
    "landscaper": [("Before we *start*", ["Mark the sprinkler heads", "Unlock the gate", "Pets inside", "Tell us what to keep"]), ("New plant, *first weeks*", ["Water deep, not daily", "Mulch, off the stem", "No fertilizer yet", "Look at it every day"]),
                   ("A yard that *sells*", ["Clean edges", "Fresh mulch", "Trimmed shrubs", "A clear path to the door"])],
    "auto": [("Before you *book*", ["When does it happen?", "What does it sound like?", "Which light is on?", "What was done last?"]), ("Keep it in the *trunk*", ["Jumper cables", "Flashlight", "Tire gauge", "Blanket and water"]),
             ("Buying *used*?", ["Service records", "A cold start", "Even tire wear", "An inspection first"])],
    "gym": [("Your first *week*", ["Two or three short visits", "Learn five moves", "Leave some in the tank", "Book the next one"]), ("A simple *warm-up*", ["Five easy minutes", "Hips and shoulders", "The move, no weight", "Then add a little"]),
            ("Progress is *more than* weight", ["One more rep", "Better sleep", "Stairs feel easy", "You came back"])],
    "dentist": [("First visit: *bring*", ["Insurance card", "List of medicines", "Your last X-rays", "Your questions"]), ("Call us *soon* if", ["Pain that wakes you", "Swelling", "A broken tooth", "Gums that keep bleeding"]),
                ("Kids and *teeth*", ["First visit by age one", "A smear of paste, then a pea", "You help until about seven", "Water at bedtime"])],
    "roofer": [("After a *storm*", ["Stay off the roof", "Photos from the ground", "Look in the attic", "Call before you sign"])],
    "cafe": [("Beans, *read the bag*", ["Roast date", "Where it grew", "Light or dark", "Whole or ground"])],
    "bakery": [("How to eat a *croissant*", ["Over a plate", "Better: over the bag", "No knife", "No regrets"])],
    "groomer": [("Tools for *home*", ["A slicker brush", "A metal comb", "Dog shampoo, not yours", "Treats, many"])],
    "medspa": [("Before you *book* anywhere", ["Who does the treatment?", "What are the risks?", "What if I do nothing?", "Who do I call after?"])],
    "law": [("Before you sign a *lease*", ["How does it end?", "Who fixes what?", "Can the rent go up?", "Is it all in writing?"])],
}

SURE = re.compile(r"fills? up|filling up|good times left|taken|booked", re.I)          # "we are nearly full" is a claim: the client says if it is true
CLOSED = {"law": ("book",)}


def from_pack(key: str) -> dict:
    p, it = packs.PACKS[key], []
    for t in p["services"]:
        it.append(S(t[0], t[1], t[2] if len(t) > 2 else ""))
    for when, tips in (p.get("tips") or {}).items():
        for t in tips:
            x = T(t[0], t[1])
            if len(t) > 2 and t[2]:
                x["ask"] = t[2]
            if when != "any":
                x["s"] = when
            it.append(x)
    for t in p.get("checklists") or []:
        it.append(C(t[0], list(t[1]), m=t[2] if len(t) > 2 else None, z=t[3] if len(t) > 3 else None))
    for t in p.get("offers") or []:
        it.append(O(t[0], t[1], t[2], t[3] if len(t) > 3 else None))
    for t in p.get("bts") or []:
        it.append(P(t[0], t[1], t[2]))
    for t in p.get("faq") or []:
        it.append(F(t[0], t[1], t[2] if len(t) > 2 else ""))
    for t in p.get("engage") or []:
        it.append(E(t[0], t[1]))
    for t in p.get("booking") or []:
        it.append({"k": "book", "h": t[0], "b": t[1], "m": t[2] if len(t) > 2 else None})
    for s, rows in (p.get("season") or {}).items():
        for t in rows:
            it.append(N(t[0], t[1], s, t[2] if len(t) > 2 else None))
    return {"label": LABEL[key], "pro": p["pro"], "pros": p["pros"], "visit": p["visit"], "tag": p["city_tag"], "tags": p["tags"], "cta": p["cta"],
            "times": p["times"], "items": it, "holiday": {k: [list(t[:2]) for t in v] for k, v in (p.get("holiday") or {}).items()}}


def tidy(pack: dict) -> dict:
    pack["items"] += [C(h, li) for h, li in LISTS.get(pack.get("_key"), [])]
    pack.pop("_key", None)
    for i, x in enumerate(pack["items"]):
        if x["k"] == "book" and SURE.search(x["h"] + x["b"]) and not x.get("ask"):
            x["ask"] = "Is your calendar really filling up? (this post says so)"
        pack["items"][i] = {k: v for k, v in x.items() if v not in (None, "", [])}
    return pack


def common() -> dict:
    items = []
    for k, rows in (("book", packs.BOOKING), ("engage", packs.ENGAGE), ("local", packs.LOCAL), ("team", packs.TEAM), ("review", packs.REVIEW_ASK)):
        for t in rows:
            items.append({"k": k, "h": t[0], "b": t[1]})
    out = tidy({"items": items})
    out["weather"] = {"%s.%s" % (k if isinstance(k, tuple) else (k, "")): v for k, v in packs.WEATHER.items()}
    out["holiday"] = {k: [list(t[:2]) for t in v] for k, v in packs.HOLIDAY.items()}
    return out


def build() -> dict:
    files = {"common": common()}
    for k in packs.PACKS:
        files[k] = tidy(dict(from_pack(k), _key=k))
    for k, p in MORE.items():
        files[k] = tidy(dict(json.loads(json.dumps(p)), _key=k))
    return {k + ".json": json.dumps(dict(v, id=k), ensure_ascii=False, separators=(",", ":"), default=sorted) + "\n" for k, v in files.items()}


def main(argv=None) -> int:
    check, bad = "--check" in (sys.argv[1:] if argv is None else argv), []
    os.makedirs(OUT, exist_ok=True)
    for name, text in build().items():
        p = os.path.join(OUT, name)
        old = open(p, encoding="utf-8").read() if os.path.isfile(p) else None
        if old != text:
            bad.append(name)
            if not check:
                with open(p, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
    print("%s: %s" % ("stale" if check else "written", ", ".join(bad) or "nothing"))
    return 1 if check and bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
