// IS THAT A LOT, AND THE DEALER (KNOW, 2027-01-02): rows as in ./scenes.js. Usual US ranges, general facts.
export const seventh = ({ big, norm, clean }) => {
  const one = (t) => +((/(\d+(?:\.\d+)?)/.exec(norm(t)) || [])[1] || 0);
  // [words, the name, from, to, what brings it down]
  const USUAL = [
    [/\b(?:car |auto )insurance\b|\binsurance\b(?!.*\b(?:health|life|home|renters?)\b)/, 'car insurance', 120, 220, 'Three offers for exactly the same cover, half an hour. And ask each one for the discount for low miles and for paying at once'],
    [/\bhealth insurance\b/, 'health insurance for one person', 250, 550, 'Look at healthcare.gov with your real income, the help depends on it, and many pay far less than the list price'],
    [/\brenters? insurance\b/, 'renters insurance', 12, 25, 'Put it with the same company as your car, that takes a part off both'],
    [/\bphone\b/, 'a phone plan', 20, 65, 'The small providers run on the same towers for $15 to $30, and you keep your number'],
    [/\b(?:internet|wifi|cable)\b/, 'internet at home', 45, 80, 'Call, say "cancel", and ask what they can do for you'],
    [/\b(?:electric\w*|power bill|light bill|power)\b/, 'electricity for a home', 100, 190, 'Heat two degrees lower at night, water heater to 120, and the second fridge off'],
    [/\bwater\b/, 'water', 40, 90, 'Put a drop of food color in the toilet tank. If it shows up in the bowl, it runs all day'],
    [/\b(?:groceries|grocery|food)\b/, 'food for one person', 300, 450, 'Five planned dinners, one list, one trip, store brands. That is usually a quarter off'],
    [/\bgas\b/, 'gas for one car', 120, 220, '60 instead of 75, right air in the tires, and a warehouse store if one is near'],
    [/\bgym\b/, 'a gym', 15, 60, 'The $10 to $25 chains have the same iron'],
    [/\bcar payment\b|\b(?:car|truck) note\b/, 'a car payment', 350, 650, 'A credit union may take the loan over at a lower rate. All of the car together should stay under 15% of what you bring home'],
    [/\brent\b/, 'rent for a one bedroom', 1100, 1900, 'Two months before the lease ends, offer a longer one for a lower price. It depends a lot on your town'],
  ];
  const lot = (t) => { const c = clean(t), v = one(t), r = USUAL.find((x) => x[0].test(c)); if (!v || !r) return ''; const m = /\ba year\b|\bper year\b|\byearly\b/.test(c) ? v / 12 : /\ba week\b|\bper week\b/.test(c) ? v * 52 / 12 : v, say = `${big(r[2])} to ${big(r[3])} a month is usual for ${r[1]}`; return m > r[3] * 1.05 ? `Yes, that is high: ${say}. ${r[4]}. The difference to the middle is about ${big(Math.round((m - (r[2] + r[3]) / 2) * 12 / 10) * 10)} a year.` : m < r[2] ? `No, that is cheap: ${say}. Only check that it covers what you think it covers.` : `No, that is normal: ${say}. ${r[4]}, if you want it lower.`; };
  return [
    { id: 'alot', sure: 1, open: /^(?!.*\b(?:saved|savings|score|credit|weigh|make|earn)\b)(?:.*\d.*\b(?:is (?:that|it|this) (?:a lot|too much|high|normal|expensive|ok|okay|good|bad|cheap|fair)|am i (?:paying too much|getting ripped off|overpaying))\b|.*\bis \$?\d[\d,.]* (?:a month |a week |a year )?(?:a lot|too much|normal|high|expensive) for\b)/, text: lot, ask: [
      [/\b(?:lower|cheaper|down|what (?:do|should|can) i do|how do i)\b/, 'One call each, this week: "I have been with you for two years and I want to stay, but the price has to come down. What is the best you can do today?" Have another offer on the table while you say it. Then count to five in silence.'],
      [/\b(?:why|so (?:high|much|expensive))\b/, 'With insurance mostly age, town, the car, a ticket, and that you never compared. With everything else mostly the last one: old customers pay more than new ones.']] },
    { id: 'dealer', sure: 1, open: /\b(?:negotiat\w+|haggle|talk down|lower|get a (?:good|better) (?:deal|price) (?:on|for)|beat down) (?:\w+ ){0,3}(?:car|truck|dealer|van)\b|\bcar (?:dealer|salesman) (?:tricks?|tips?)\b/, text: () => 'By mail, before you set a foot in there: write to five dealers for the same car, "What is your price out the door, with every fee, today?" Take the best one to the second best. Talk only about the total price, never about the monthly payment. And go in the last days of the month, they have numbers to make.', ask: [
      [/\bwhat (?:do|should) i say\b|\bscript\b/, '"I have an offer for $[price] out the door. I would rather buy from you. Can you beat it by $300, then I come today." Then silence. If they ask what you can pay a month: "I only look at the total."'],
      [/\b(?:wont|not|dont|doesnt|no)\b.*\b(?:lower|budge|go down|move|deal)\b|\bsaid no\b/, 'Leave, friendly: "Here is my number, if something changes." In half of the cases the phone rings within two days. If not, ask for things that cost them little: the first two services, tires, the second key.'],
      [/\b(?:fees?|add ons?|warranty|extras?)\b/, 'Tax, title, registration and one paperwork fee are normal. Say no to paint protection, nitrogen, window etching and the extended warranty in the back room. That alone is often $1,000 to $3,000.'],
      [/\b(?:trade|my old (?:car|one))\b/, 'Only speak about it once the price is fixed. Have an offer from an online buyer with you, and let them beat it. Otherwise they take with one hand what they gave with the other.'],
      [/\b(?:private|craigslist|marketplace|used)\b/, 'Private: bring the cash and an independent mechanic, about $150. Every fault you find is a number: "The tires are $500, so I am at [price]." Be kind, and be ready to go.']] },
    { id: 'plane', open: /\bhow (?:do|does|can) (?:a |an )?(?:air)?planes? (?:fly|stay (?:up|in the air))\b|\bafraid of flying\b|\bscared (?:of|to) fly\w*\b/, ask: [
      [/\bengines?\b/, 'With one engine gone it flies on with the other, every plane with passengers has to prove that. With both gone it glides, about 100 miles from cruising height. In 2009 one landed like that on the Hudson, and everybody got out.'],
      [/\b(?:turbulence|shak\w+|bumps?)\b/, 'It feels like falling 100 feet and is mostly 10 or 20. Wings are built to bend far more than any storm bends them. The only real danger is standing up, so keep the belt on.'],
      [/\b(?:safe|crash\w*|dangerous)\b/, 'You would have to fly every day for thousands of years before it would be your turn. The drive to the airport is the risky part.'],
      [/\b(?:heavy|weigh\w*|how much)\b/, 'A big one weighs up to about 1.2 million pounds full. The wing only has to push enough air down each second, and at 160 miles an hour it does.'],
      [/\b(?:scared|afraid|nervous|calm)\b/, 'Sit over the wing, it moves least there. Tell the crew, they are good at it. Breathe out longer than in, and look at their faces: bored people are the best news up there.']] },
  ];
};
