/* ADS SERVICE · the words and the published prices per trade (lane a-ads, 2026-12-26).
   Rule: nothing here is a claim about a business (no "licensed", "24/7", "best", "free"): those only come from facts the client ticks.
   Service row: [id, name (20 characters or fewer), the customer's problem, what the business does, search words, two headlines (30 or fewer)]. */

/* Published averages. LocaliQ says its home-services figures are medians. CPC $ a click, CTR and CVR as shares, CPL $ a lead. */
export const SOURCES = {
  home: {t: 'LocaliQ, home services search ads: 3,211 US campaigns, April 2024 to March 2025, medians', u: 'https://localiq.com/blog/home-services-search-advertising-benchmarks/'},
  all: {t: 'LocaliQ, search ads by industry, 2026 edition (page updated June 1, 2026)', u: 'https://localiq.com/blog/search-advertising-benchmarks/'},
  social: {t: 'LocaliQ, Facebook ads by industry (page updated September 23, 2026)', u: 'https://localiq.com/blog/facebook-advertising-benchmarks/'},
  budget: {t: 'Google Ads Help: a month never costs more than 30.4 times the daily budget, a day never more than 2 times', u: 'https://support.google.com/google-ads/answer/6385083'},
  rsa: {t: 'Google Ads Help: 15 headlines of 30 characters, 4 descriptions of 90', u: 'https://support.google.com/google-ads/answer/7684791'},
};
const S = (src, row, cpc, ctr, cvr, cpl) => ({src, row, cpc, ctr, cvr, cpl});
export const SEARCH = {
  plumbing: S('home', 'Plumbing', 10.49, .0497, .0763, 129.02),
  ac: S('home', 'Air conditioning installation and repair', 9.68, .0643, .0656, 127.74),
  electric: S('home', 'Electricians', 12.18, .0515, .0908, 93.69),
  roofing: S('home', 'Roofing and gutters', 10.70, .0566, .0370, 228.15),
  paint: S('home', 'Painting', 13.74, .0629, .1080, 138.38),
  landscape: S('home', 'Landscaping', 8.76, .0469, .0642, 117.92),
  build: S('home', 'Construction and contractors', 5.31, .0648, .0261, 165.67),
  clean: S('home', 'Cleaning and maid services', 8.50, .0901, .1765, 46.99),
  auto: S('all', 'Automotive repair, service and parts', 4.35, .0556, .1551, 29.96),
  dental: S('all', 'Dentists and dental services', 8.00, .0566, .1067, 72.97),
  fitness: S('all', 'Health and fitness', 6.17, .0581, .0694, 67.36),
  beauty: S('all', 'Beauty and personal care', 4.62, .0675, .1035, 39.25),
  pets: S('all', 'Animals and pets', 4.06, .0749, .1622, 31.50),
  legal: S('all', 'Attorneys and legal services', 9.87, .0587, .0555, 131.63),
  any: S('all', 'All industries', 5.42, .0664, .0818, 66.69),
  food: S('all', 'Restaurants and food', 2.05, .0683, .0805, 30.57),
};
/* Facebook and Instagram: only trades LocaliQ publishes. null = not published, the page says so and asks for the client's own number. */
const F = (row, ctr, cpc, cvr, cpl) => ({src: 'social', row, ctr, cpc, cvr, cpl});
export const SOCIAL = {
  home: F('Home and home improvement', .0214, 2.18, .0532, 42.95),
  dental: F('Dentists and dental services', .0162, 5.70, .0607, 61.56),
  fitness: F('Health and fitness', .0309, 1.84, .0798, 27.11),
  beauty: F('Beauty and personal care', .0135, 2.97, .0563, 50.91),
  none: null,
};

export const NEG_ALL = ['jobs', 'job', 'hiring', 'career', 'salary', 'training', 'school', 'classes', 'course', 'certification', 'apprentice', 'how to', 'diy', 'youtube', 'reddit', 'free', 'wholesale', 'used', 'for sale', 'rental', 'parts', 'tools', 'manual', 'template', 'clipart', 'game'];

const T = (id, name, noun, who, search, social, ex, pal, neg, services) => ({id, name, noun, who, search, social,
  ex: {job: ex[0], margin: ex[1], close: ex[2], visits: ex[3] || 1}, pal: {bg: pal[0], ink: pal[1], hot: pal[2], soft: pal[3]}, neg,
  services: services.map(([sid, n, say, does, kw, h]) => ({id: sid, n, say, does, kw, h}))});

/* ex = [average job $, % kept after the cost of the work, % of leads that become customers, jobs per customer in the first year]: EXAMPLES to type over, never shown as facts.
   pal = the client's ad colours: background, text on it, the one hot colour, a quiet tone of the background. */
export const TRADES = [
  T('plumber', 'Plumber', 'Plumber', 'homeowners', 'plumbing', 'home', [450, 55, 40], ['#0B3B5A', '#F3F8FB', '#4FD0F2', '#145274'], ['supply', 'code', 'snake rental', 'crossword'], [
    ['drain', 'Drain Cleaning', 'The sink will not drain', 'Slow sinks, blocked drains and sewer lines, cleared.', ['drain cleaning', 'clogged drain', 'blocked drain', 'sewer line cleaning', 'drain unclogging service'], ['Clogged Drain? Call a Plumber', 'Slow Sink? Get It Moving']],
    ['leak', 'Leak Repair', 'Water where it should not be', 'Dripping taps, burst pipes and running toilets, fixed.', ['leak repair', 'burst pipe repair', 'leaking pipe', 'toilet repair', 'faucet repair'], ['Leaking Pipe? Turn Off, Call', 'Pipes, Taps and Toilets']],
    ['heater', 'Water Heater Repair', 'The shower runs cold', 'Water heaters repaired or replaced, tank or tankless.', ['water heater repair', 'water heater replacement', 'no hot water', 'tankless water heater installation', 'hot water heater repair'], ['No Hot Water? Call Us', 'Tank or Tankless']],
    ['bath', 'Bathroom Plumbing', 'The new bathroom needs pipes', 'New plumbing for bathrooms and kitchens, start to finish.', ['bathroom plumbing', 'shower installation', 'toilet installation', 'kitchen plumbing', 'bathroom plumber'], ['New Shower, Sink or Toilet', 'Plumbing for Your Remodel']]]),
  T('hvac', 'Heating and cooling', 'HVAC', 'homeowners', 'ac', 'home', [650, 50, 40], ['#12263F', '#F1F6FC', '#FF6B4A', '#1D3A5F'], ['filter size', 'epa 608', 'units for sale', 'window unit'], [
    ['ac', 'AC Repair', 'The AC blows warm air', 'Warm air, strange noises or no cooling, looked at and fixed.', ['ac repair', 'air conditioning repair', 'ac not cooling', 'central air repair', 'ac service'], ['AC Blowing Warm Air?', 'Cooling Fixed at Home']],
    ['furnace', 'Furnace Repair', 'The heat stopped', 'When the heat stops, a technician comes and looks.', ['furnace repair', 'heating repair', 'no heat in house', 'heater repair', 'furnace not working'], ['No Heat Tonight? Call', 'Furnace Not Starting?']],
    ['install', 'HVAC Installation', 'The old unit is done', 'New furnaces, AC units and heat pumps, sized for the house.', ['hvac installation', 'ac installation', 'furnace replacement', 'heat pump installation', 'new ac unit cost'], ['Old Unit? Compare New Ones', 'Heat Pumps and AC Units']],
    ['tune', 'HVAC Tune-Up', 'Before the season starts', 'A seasonal check, so it runs right when it matters.', ['hvac tune up', 'ac tune up', 'furnace tune up', 'hvac maintenance', 'hvac service'], ['Book It Before the Season', 'One Visit, Whole System']]]),
  T('electrician', 'Electrician', 'Electrician', 'homeowners', 'electric', 'home', [500, 55, 40], ['#101820', '#F4F7F9', '#3FE0C5', '#1D2B38'], ['wire gauge', 'license exam', 'union', 'supply'], [
    ['repair', 'Electrical Repair', 'The breaker keeps tripping', 'Dead outlets, tripping breakers and flickering lights, traced and fixed.', ['electrical repair', 'outlet not working', 'breaker keeps tripping', 'electrician near me', 'light switch repair'], ['Breaker Keeps Tripping?', 'Dead Outlet? Call Us']],
    ['panel', 'Panel Upgrade', 'The old panel is full', 'More power for a modern home, with a new electrical panel.', ['electrical panel upgrade', 'breaker box replacement', '200 amp panel upgrade', 'electrical panel replacement', 'fuse box replacement'], ['Old Fuse Box? Upgrade It', 'More Power for Your Home']],
    ['ev', 'EV Charger Install', 'Charge at home tonight', 'A car charger installed in the garage or on the drive.', ['ev charger installation', 'home ev charger installer', 'level 2 charger installation', 'car charger installation', 'tesla charger electrician'], ['Charge Your Car at Home', 'Level 2 Chargers Installed']],
    ['light', 'Lighting Install', 'The kitchen is too dark', 'Indoor, outdoor and recessed lighting, put in neatly.', ['lighting installation', 'recessed lighting installation', 'ceiling fan installation', 'outdoor lighting electrician', 'light fixture installation'], ['Recessed Lights, Done Neatly', 'Ceiling Fans and Fixtures']]]),
  T('roofer', 'Roofer', 'Roofer', 'homeowners', 'roofing', 'home', [9000, 30, 25], ['#26303B', '#F3F6F8', '#F0523D', '#37444F'], ['shingles for sale', 'tar', 'calculator', 'metal sheets'], [
    ['repair', 'Roof Repair', 'A stain on the ceiling', 'Leaks, missing shingles and flashing, found and repaired.', ['roof repair', 'roof leak repair', 'missing shingles', 'leaking roof', 'flashing repair'], ['Roof Leaking? Start Here', 'Missing Shingles Replaced']],
    ['replace', 'Roof Replacement', 'The roof is at its end', 'A new roof, start to finish, with the old one taken away.', ['roof replacement', 'new roof cost', 'roof installation', 'reroofing', 'asphalt shingle roof replacement'], ['A New Roof, Start to Finish', 'Know the Price First']],
    ['storm', 'Storm Damage Repair', 'After last night\'s wind', 'Hail and wind damage checked, photographed and repaired.', ['storm damage roof repair', 'hail damage roof', 'wind damage roof', 'emergency roof tarp', 'roof damage inspection'], ['Hail or Wind Damage?', 'Storm Hit Your Roof?']],
    ['gutter', 'Gutter Installation', 'Water pours past the gutter', 'Gutters cleaned, repaired or replaced.', ['gutter installation', 'gutter repair', 'gutter replacement', 'seamless gutters', 'gutter guards'], ['Gutters Overflowing?', 'Seamless Gutters, Fitted']]]),
  T('painter', 'Painter', 'Painter', 'homeowners', 'paint', 'home', [3200, 40, 30], ['#F2F5F7', '#13202B', '#E4442F', '#DCE4E9'], ['by numbers', 'face', 'spray can', 'colors list', 'sprayer'], [
    ['inside', 'Interior Painting', 'The walls look tired', 'Walls, ceilings and trim, with the furniture covered.', ['interior painting', 'interior painters', 'house painters inside', 'room painting service', 'wall painting service'], ['Fresh Walls, Tidy Work', 'Walls, Ceilings and Trim']],
    ['outside', 'Exterior Painting', 'The siding is peeling', 'Siding, decks and fences, prepared and painted.', ['exterior painting', 'exterior house painters', 'house painting', 'siding painting', 'deck staining'], ['Peeling Siding? Repaint It', 'Siding, Decks and Fences']],
    ['cabinet', 'Cabinet Painting', 'Same kitchen, new color', 'A fresh finish for kitchen cabinets, without a new kitchen.', ['cabinet painting', 'kitchen cabinet painting', 'cabinet refinishing', 'painting kitchen cabinets cost', 'cabinet painters'], ['New Look, Same Cabinets', 'Kitchen Cabinets Repainted']],
    ['shop', 'Commercial Painting', 'Paint without closing up', 'Offices and shops, painted around the opening hours.', ['commercial painting', 'commercial painters', 'office painting', 'store painting', 'commercial painting contractor'], ['Offices and Shops Painted', 'Plan It Around Your Hours']]]),
  T('landscaper', 'Landscaper', 'Landscaper', 'homeowners', 'landscape', 'home', [1200, 45, 35, 1], ['#123A2B', '#F1F7F3', '#9BE564', '#1D5340'], ['mower', 'simulator', 'software', 'design app', 'rocks'], [
    ['lawn', 'Lawn Care', 'The grass got away from you', 'Mowing, edging and feeding, on a day that suits.', ['lawn care', 'lawn mowing service', 'lawn care service', 'grass cutting service', 'lawn maintenance'], ['Take Back Your Saturday', 'Mowing, Edging, Feeding']],
    ['patio', 'Patio Installation', 'A yard you sit in', 'Paths, patios and walls, planned and built.', ['patio installation', 'paver patio', 'patio contractors', 'retaining wall installation', 'hardscaping'], ['Patios, Paths and Walls', 'A Yard You Will Sit In']],
    ['clean', 'Yard Cleanup', 'Leaves everywhere', 'Spring and fall clean-ups, hauled away.', ['yard cleanup', 'leaf removal', 'fall cleanup service', 'spring yard cleanup', 'brush removal'], ['Leaves? We Haul Them Away', 'One Visit, Clear Yard']],
    ['design', 'Landscape Design', 'The yard has no plan', 'Beds, borders and planting plans that fit the house.', ['landscape design', 'landscape designer', 'garden design', 'front yard landscaping', 'backyard landscaping'], ['A Plan for Your Yard', 'Front Yard or Back']]]),
  T('contractor', 'Contractor', 'Contractor', 'homeowners', 'build', 'home', [18000, 25, 20], ['#1E2A32', '#F4F6F7', '#FF7A45', '#2F3F4A'], ['license lookup', 'insurance cost', 'software', 'loan'], [
    ['kitchen', 'Kitchen Remodel', 'The kitchen fights you', 'Kitchens planned, built and finished by one team.', ['kitchen remodel', 'kitchen remodeling', 'kitchen renovation contractor', 'kitchen remodel cost', 'kitchen contractors'], ['Plan Your New Kitchen', 'One Team, Start to Finish']],
    ['bath', 'Bathroom Remodel', 'The bathroom from 1987', 'Bathrooms taken back to the studs and built again.', ['bathroom remodel', 'bathroom remodeling', 'bathroom renovation', 'shower remodel', 'bathroom contractors'], ['Old Bathroom? Rebuild It', 'Showers, Tile and Vanities']],
    ['deck', 'Deck Building', 'A deck by summer', 'New decks and repairs in wood or composite.', ['deck builder', 'deck building', 'composite deck installation', 'deck repair', 'deck contractors'], ['Wood or Composite Decks', 'Build the Deck This Year']],
    ['base', 'Basement Finishing', 'A whole floor, unused', 'Basements turned into rooms you live in.', ['basement finishing', 'finish basement cost', 'basement remodel', 'basement contractors', 'basement renovation'], ['Use Your Whole House', 'Turn the Basement Into Rooms']]]),
  T('cleaning', 'House cleaning', 'Cleaner', 'busy households', 'clean', 'home', [170, 45, 45, 12], ['#E9F4F6', '#0D2A33', '#0B7F95', '#CFE6EA'], ['products', 'supplies', 'checklist', 'vacuum', 'dry cleaning'], [
    ['house', 'House Cleaning', 'Come home to a clean house', 'Regular cleaning, weekly or every two weeks.', ['house cleaning', 'house cleaning service', 'maid service', 'home cleaning service', 'cleaning lady'], ['Come Home to a Clean House', 'Weekly or Every Two Weeks']],
    ['deep', 'Deep Cleaning', 'The jobs that never get done', 'Ovens, baseboards and behind things, all in one visit.', ['deep cleaning service', 'deep house cleaning', 'one time house cleaning', 'spring cleaning service', 'deep clean house'], ['Ovens, Baseboards, All of It', 'One Visit, Every Corner']],
    ['move', 'Move-Out Cleaning', 'Keys back on Friday', 'An empty home cleaned before you hand back the keys.', ['move out cleaning', 'move in cleaning', 'end of lease cleaning', 'apartment move out cleaning', 'moving cleaning service'], ['Moving? Leave It Clean', 'Before You Return the Keys']],
    ['office', 'Office Cleaning', 'Clean before Monday', 'Small offices and shops, cleaned after hours.', ['office cleaning', 'commercial cleaning', 'office cleaning service', 'janitorial services', 'small office cleaning'], ['Clean Before Monday', 'Small Offices and Shops']]]),
  T('auto', 'Auto repair', 'Mechanic', 'drivers', 'auto', 'none', [420, 50, 60, 2], ['#17191D', '#F5F6F7', '#FF4B33', '#2B2F36'], ['autozone', 'torque specs', 'diagram', 'auction', 'junkyard'], [
    ['brake', 'Brake Repair', 'That squeal is the pads', 'Pads, rotors and brake fluid, checked and replaced.', ['brake repair', 'brake pad replacement', 'brakes squeaking', 'brake shop', 'brake and rotor replacement'], ['Brakes Squeal? Get a Look', 'Pads, Rotors and Fluid']],
    ['engine', 'Check Engine Light', 'The light came on', 'The code read, and explained in plain words.', ['check engine light', 'check engine light diagnosis', 'car diagnostic', 'engine repair', 'mechanic near me'], ['Check Engine Light On?', 'Find Out What It Means']],
    ['oil', 'Oil Change', 'Due 600 miles ago', 'Oil, filter and a quick look over the car.', ['oil change', 'oil change near me', 'synthetic oil change', 'oil and filter change', 'car service'], ['Oil, Filter, Quick Look Over', 'Due for an Oil Change?']],
    ['tire', 'Tire Service', 'One tire keeps going soft', 'New tires, rotation, balancing and flats.', ['tire shop', 'tire replacement', 'flat tire repair', 'tire rotation', 'wheel balancing'], ['Flat or Worn Tires?', 'New Tires, Fitted Here']]]),
  T('dentist', 'Dentist', 'Dentist', 'families', 'dental', 'dental', [650, 60, 45, 1], ['#E8F1FA', '#0C2340', '#1668C7', '#CFE0F2'], ['school', 'assistant', 'hygienist', 'insurance provider login', 'veterinary'], [
    ['check', 'Dental Check-Up', 'It has been a while', 'Check-ups and cleanings. No lecture about the last one.', ['dentist near me', 'dental check up', 'teeth cleaning', 'family dentist', 'dentist accepting new patients'], ['Been a While? Come In', 'Check-Up and Cleaning']],
    ['urgent', 'Emergency Dentist', 'A toothache at 7 am', 'Call about pain, a broken tooth or a lost filling.', ['emergency dentist', 'toothache', 'broken tooth repair', 'urgent dental care', 'lost filling'], ['Toothache? Call This Morning', 'Broken Tooth or Filling']],
    ['white', 'Teeth Whitening', 'A brighter smile for the day', 'Whitening at the practice, after a short talk.', ['teeth whitening', 'professional teeth whitening', 'teeth whitening dentist', 'teeth whitening cost', 'cosmetic dentist'], ['Whitening at the Practice', 'Ask About Whitening']],
    ['crown', 'Dental Crowns', 'A tooth worth saving', 'Crowns and bridges for damaged or missing teeth.', ['dental crown', 'tooth crown cost', 'dental bridge', 'crown replacement', 'dental implants'], ['Crowns and Bridges', 'Save the Tooth You Have']]]),
  T('gym', 'Gym', 'Gym', 'adults nearby', 'fitness', 'fitness', [540, 70, 30], ['#0F1113', '#F6F7F8', '#C6FF3D', '#23272C'], ['equipment', 'clothes', 'shark', 'mats', 'login', 'cancel'], [
    ['join', 'Gym Membership', 'A gym five minutes away', 'Weights, machines and room to train.', ['gym near me', 'gym membership', 'local gym', 'fitness center', '24 hour gym'], ['Your Gym, Minutes Away', 'See the Gym Before You Join']],
    ['pt', 'Personal Training', 'A plan with your name on it', 'One coach, one plan, made for one person.', ['personal trainer', 'personal training', 'personal trainer near me', 'fitness coach', 'strength coach'], ['One Coach, One Plan', 'Start With a Conversation']],
    ['class', 'Fitness Classes', 'It is easier together', 'Small groups with a coach who knows the room.', ['fitness classes', 'group fitness', 'strength classes', 'bootcamp classes', 'hiit classes'], ['Train Together With a Coach', 'Pick a Class, Bring Water']],
    ['begin', 'Beginner Strength', 'Never lifted before', 'The basic lifts, taught slowly and safely.', ['beginner weight training', 'learn to lift weights', 'strength training for beginners', 'beginner gym program', 'weightlifting coach'], ['Never Lifted? Start Here', 'Learn the Basic Lifts']]]),
  T('barber', 'Barber', 'Barber', 'people nearby', 'beauty', 'beauty', [38, 60, 75, 8], ['#101A2B', '#F4F6FA', '#F2453D', '#1E2D47'], ['chair', 'clippers', 'pole', 'license', 'shears'], [
    ['fade', 'Skin Fade', 'Sharp by Friday', 'Smooth blends, low to high, finished clean.', ['skin fade', 'fade haircut', 'barber near me', 'mens haircut', 'barbershop'], ['Low, Mid or High Fade', 'Sharp by Friday']],
    ['cut', 'Classic Cut', 'The cut you always want', 'Scissor or clipper work, clean at the neck.', ['mens haircut near me', 'classic haircut', 'scissor cut barber', 'haircut walk in', 'barber shop'], ['Scissor or Clipper Cuts', 'Pick a Time, Take a Seat']],
    ['beard', 'Beard Trim', 'The beard needs a line', 'Shape, line-up and a warm towel.', ['beard trim', 'beard trim barber', 'beard shaping', 'beard line up', 'hot towel shave'], ['Shape, Line-Up, Warm Towel', 'Tidy the Beard']],
    ['kid', 'Kids Haircut', 'First haircut, no tears', 'A patient cut for the little ones.', ['kids haircut', 'childrens haircut', 'boys haircut', 'first haircut', 'toddler haircut'], ['A Patient Cut for Kids', 'First Haircut? Come In']]]),
  T('groomer', 'Pet groomer', 'Groomer', 'pet owners', 'pets', 'none', [80, 55, 60, 5], ['#E6F3EE', '#10312A', '#E8503A', '#CBE5DB'], ['clippers', 'table', 'school', 'simulator', 'shelter'], [
    ['dog', 'Dog Grooming', 'Somebody rolled in something', 'Bath, brush, cut and nails in one visit.', ['dog grooming', 'dog groomer', 'pet grooming', 'dog groomer near me', 'dog haircut'], ['Bath, Brush, Cut and Nails', 'Muddy Dog? Book a Bath']],
    ['shed', 'De-Shedding', 'Fur on every couch', 'A deep brush-out, so less of it ends up on the couch.', ['dog deshedding', 'deshedding treatment', 'dog brushing service', 'husky grooming', 'undercoat removal dog'], ['Less Fur on the Couch', 'A Deep Brush-Out']],
    ['nail', 'Dog Nail Trim', 'Click, click, click', 'Nails trimmed, quick and calm.', ['dog nail trim', 'dog nail trimming', 'pet nail trimming', 'dog nail grinding', 'cat nail trim'], ['Quick and Calm Nail Trims', 'Hear Nails on the Floor?']],
    ['pup', 'Puppy Grooming', 'A good first visit', 'A short, gentle first groom.', ['puppy grooming', 'first puppy groom', 'puppy bath', 'puppy haircut', 'puppy groomer'], ['A Gentle First Groom', 'New Puppy? Start Easy']]]),
  T('law', 'Law office', 'Lawyer', 'people who need advice', 'legal', 'none', [2800, 50, 25], ['#14212E', '#F2F5F8', '#5CB3FF', '#22364A'], ['law school', 'pro bono', 'definition', 'paralegal', 'bar exam', 'movie'], [
    ['family', 'Family Law', 'Two homes, one plan', 'Divorce, custody and support, explained in plain words.', ['family law attorney', 'divorce lawyer', 'custody lawyer', 'child support lawyer', 'separation agreement lawyer'], ['Divorce and Custody Help', 'Plain Words, Clear Steps']],
    ['will', 'Wills and Estates', 'The paper nobody writes', 'Wills, powers of attorney and estates.', ['estate planning attorney', 'will lawyer', 'power of attorney lawyer', 'probate lawyer', 'living trust attorney'], ['Write the Will This Month', 'Wills, Trusts and Probate']],
    ['injury', 'Injury Claims', 'After the accident', 'What happened, what it cost, and what comes next.', ['personal injury lawyer', 'car accident lawyer', 'injury attorney', 'slip and fall lawyer', 'accident attorney'], ['Hurt in an Accident?', 'Ask What Comes Next']],
    ['biz', 'Small Business Law', 'Before you sign it', 'Contracts, leases and company papers, read before you sign.', ['small business lawyer', 'business attorney', 'contract lawyer', 'llc lawyer', 'commercial lease lawyer'], ['Read It Before You Sign', 'Contracts and Leases']]]),
  T('medspa', 'Med spa', 'Med Spa', 'adults nearby', 'beauty', 'beauty', [380, 55, 40, 2], ['#EAF1F1', '#18302F', '#C8406B', '#D3E2E1'], ['training', 'wholesale', 'at home kit', 'device', 'side effects lawsuit'], [
    ['laser', 'Laser Hair Removal', 'Put the razor away', 'A course of visits, planned with a consultation first.', ['laser hair removal', 'laser hair removal cost', 'laser hair removal near me', 'bikini laser hair removal', 'underarm laser hair removal'], ['Put the Razor Away', 'Start With a Consultation']],
    ['facial', 'Facials', 'An hour with the phone off', 'Facials chosen for your skin after a short talk.', ['facial near me', 'hydrating facial', 'deep cleansing facial', 'skin care clinic', 'facial spa'], ['An Hour With the Phone Off', 'Chosen for Your Skin']],
    ['peel', 'Chemical Peels', 'Fresh skin, planned', 'Light to medium peels, with aftercare explained.', ['chemical peel', 'chemical peel near me', 'chemical peel cost', 'light chemical peel', 'face peel'], ['Light to Medium Peels', 'Aftercare Explained First']],
    ['consult', 'Skin Consultation', 'Not sure what you need', 'A conversation about your skin before any treatment.', ['skin consultation', 'med spa', 'med spa near me', 'skin clinic', 'aesthetic clinic'], ['Not Sure? Ask First', 'Talk First, Decide Later']]]),
  T('cafe', 'Cafe and bakery', 'Cafe', 'people nearby', 'food', 'none', [14, 65, 85, 12], ['#15302E', '#F2F7F6', '#FF8A5C', '#214643'], ['recipe', 'mix', 'franchise', 'games', 'near airport', 'wholesale'], [
    ['cake', 'Custom Cakes', 'The cake they will remember', 'Birthday and wedding cakes, made to order.', ['custom cakes', 'birthday cake bakery', 'wedding cakes', 'cake shop', 'custom birthday cake'], ['Birthday and Wedding Cakes', 'Tell Us the Date']],
    ['cater', 'Office Catering', 'The meeting needs coffee', 'Coffee, pastries and lunch boxes for a group.', ['office catering', 'breakfast catering', 'coffee catering', 'pastry catering', 'lunch catering'], ['Coffee and Pastries for 10+', 'Breakfast for the Meeting']],
    ['coffee', 'Coffee and Pastry', 'Before the first meeting', 'Coffee made properly, and something still warm.', ['coffee shop near me', 'cafe near me', 'bakery near me', 'breakfast near me', 'fresh pastries'], ['Coffee and Something Warm', 'On Your Way to Work']],
    ['bread', 'Fresh Bread', 'Still warm at eight', 'Loaves baked in the morning, gone by the afternoon.', ['fresh bread bakery', 'sourdough bread near me', 'artisan bread', 'bread bakery', 'local bakery'], ['Baked This Morning', 'Come Early for the Loaves']]]),
  T('salon', 'Hair and nail salon', 'Salon', 'people nearby', 'beauty', 'beauty', [95, 55, 65, 5], ['#F3EEF1', '#2B1723', '#C22F5D', '#E3D6DD'], ['chair rental', 'supplies', 'license', 'names', 'at home', 'virtual'], [
    ['cut', 'Haircut and Style', 'Three months since the last cut', 'A cut that suits you, finished with a blow-dry.', ['hair salon', 'hair salon near me', 'womens haircut', 'haircut and blow dry', 'hairdresser'], ['Three Months Overdue?', 'Cut, Wash and Blow-Dry']],
    ['color', 'Hair Color', 'The roots are showing', 'All-over color, roots and gloss.', ['hair color salon', 'root touch up', 'hair coloring', 'hair colorist', 'gray coverage salon'], ['Roots Showing? Book Color', 'Roots, Gloss, All Over']],
    ['light', 'Highlights', 'Lighter, but not striped', 'Foils, balayage and soft blends.', ['highlights hair salon', 'balayage', 'balayage near me', 'partial highlights', 'blonde specialist'], ['Balayage and Foils', 'Soft, Blended Highlights']],
    ['nail', 'Manicure and Pedicure', 'Hands you want to show', 'Manicures and pedicures, regular or gel.', ['nail salon', 'manicure near me', 'pedicure near me', 'gel nails', 'nail salon near me'], ['Regular or Gel Nails', 'Book Your Manicure']]]),
  T('restaurant', 'Restaurant', 'Restaurant', 'people nearby', 'food', 'none', [48, 60, 85, 4], ['#1C2A24', '#F3F7F4', '#F25C3B', '#2D4138'], ['recipe', 'franchise', 'depot', 'equipment', 'for lease', 'health inspection'], [
    ['dinner', 'Dinner Tonight', 'Nobody wants to cook', 'A table, a proper meal and no dishes.', ['restaurants near me', 'dinner near me', 'places to eat near me', 'dinner restaurants', 'family restaurant'], ['Nobody Wants to Cook?', 'Book a Table for Tonight']],
    ['out', 'Takeout', 'Dinner on the way home', 'Call ahead and pick it up on the way home.', ['takeout near me', 'food to go', 'pick up food near me', 'takeout restaurants', 'order food pickup'], ['Call Ahead, Pick It Up', 'Dinner on the Way Home']],
    ['cater', 'Catering', 'Feeding thirty on Saturday', 'Trays and full meals for families, offices and events.', ['catering near me', 'party catering', 'office lunch catering', 'food catering', 'event catering'], ['Feeding a Crowd?', 'Trays for Office or Family']],
    ['group', 'Private Parties', 'A birthday without the cleanup', 'Room for birthdays, rehearsals and work dinners.', ['private dining', 'birthday dinner restaurants', 'group dining', 'private party room', 'rehearsal dinner venue'], ['Birthdays and Rehearsals', 'Your Party, Our Kitchen']]]),
  T('detailer', 'Car detailer', 'Detailer', 'drivers', 'auto', 'none', [220, 60, 55, 2], ['#0E2233', '#F2F7FA', '#35D0BA', '#1C3A52'], ['supplies', 'spray bottle', 'kit', 'vacuum', 'car wash near me'], [
    ['full', 'Full Car Detail', 'The car you bought, again', 'Inside and out, washed, clayed and finished by hand.', ['car detailing', 'auto detailing', 'full car detail', 'car detailing near me', 'car detailer'], ['Inside and Out, by Hand', 'Like the Day You Bought It']],
    ['inside', 'Interior Detailing', 'Three years of road trips', 'Seats, carpets, vents and the places crumbs go.', ['interior car detailing', 'car interior cleaning', 'car seat cleaning', 'car upholstery cleaning', 'pet hair removal car'], ['Seats, Carpets and Vents', 'Crumbs, Coffee, Dog Hair']],
    ['coat', 'Ceramic Coating', 'Water should run off it', 'Paint prepared, corrected and coated.', ['ceramic coating', 'ceramic coating near me', 'paint protection car', 'paint correction', 'car paint sealant'], ['Paint Prepared and Coated', 'Water Beads and Rolls Off']],
    ['mobile', 'Mobile Detailing', 'It gets done in the driveway', 'We come to your home or work with everything we need.', ['mobile car detailing', 'mobile detailing', 'mobile auto detailing', 'mobile detailing near me', 'car detailing at home'], ['Detailed in Your Driveway', 'At Your Home or Work']]]),
  T('other', 'Something else', 'Local Service', 'people nearby', 'any', 'none', [300, 50, 40, 1], ['#13233A', '#F2F6FB', '#48C78E', '#22395A'], [], []),
];
/* the trade's own services plus the ones typed by hand (clean() has already checked those) */
export const services = i => [...trade(i.trade).services, ...(i.own || [])];
const ALIAS = {landscaping: 'landscaper', 'house cleaning': 'cleaning', cleaner: 'cleaning', 'auto repair': 'auto', mechanic: 'auto', 'med spa': 'medspa', 'law office': 'law', lawyer: 'law', 'pet groomer': 'groomer', 'pet grooming': 'groomer', bakery: 'cafe', 'heating and cooling': 'hvac', roofing: 'roofer', plumbing: 'plumber', painting: 'painter', electrical: 'electrician', 'gym or studio': 'gym', 'hair or nail salon': 'salon', builder: 'contractor', dental: 'dentist'};
export const tradeId = v => { const k = String(v ?? '').trim().toLowerCase(); return !k ? TRADES[0].id : TRADES.find(t => t.id === k || t.name.toLowerCase() === k || t.noun.toLowerCase() === k)?.id || ALIAS[k] || ALIAS[k.replace(/_/g, ' ')] || 'other'; };
export const trade = id => TRADES.find(t => t.id === id) || TRADES.at(-1);

/* What a client may tick. Only a ticked fact is ever printed. {x} takes what they typed. h = headline (30), c = callout (25), s = sentence. */
export const FACTS = [
  {id: 'quote', q: 'Quotes cost nothing', h: 'Quotes Cost Nothing', c: 'Quotes cost nothing', s: 'A quote costs nothing.'},
  {id: 'licensed', q: 'Licensed and insured', x: 'License number', h: 'Licensed and Insured', c: 'Licensed and insured', s: 'Licensed and insured{x}.'},
  {id: 'sameday', q: 'Same-day visits when there is a slot', h: 'Ask About a Visit Today', c: 'Same-day slots', s: 'Same-day visits when there is a slot.'},
  {id: 'weekend', q: 'Open on Saturday', h: 'Open on Saturday', c: 'Open on Saturday', s: 'Open on Saturday.'},
  {id: 'evening', q: 'Evening appointments', h: 'Evening Appointments', c: 'Evening appointments', s: 'Evening appointments.'},
  {id: 'family', q: 'Family owned', h: 'Family Owned', c: 'Family owned', s: 'Family owned.'},
  {id: 'price', q: 'Price told before work starts', h: 'The Price Before We Start', c: 'Price before work', s: 'You hear the price before work starts.'},
  {id: 'since', q: 'In business since', x: 'Year', need: true, h: 'In Business Since {x}', c: 'Since {x}', s: 'In business since {x}.'},
];
