/* THE SKY IN FACTS (owner 2027-01-02): the sun, the planets, the moon, for the hologram and for the answer. Offline. findSpace('mars') -> one of SPACE or null (the whole string has to be it); where(id, ms) -> how far round the sun it is, in degrees */
export const SPACE = [
  { id: 'sun', name: 'The Sun', kind: 'Star', label: '864,000 miles wide', say: 'Its light needs about eight minutes to reach us. More than a million Earths would fit inside.', r: 432, also: ['sun', 'our star'] },
  { id: 'mercury', name: 'Mercury', kind: 'Planet', label: '3,032 miles wide', say: 'The smallest planet, and the closest to the Sun. A year there lasts 88 days.', r: 1.52, L: [252.25, 4.09233], tilt: 0 },
  { id: 'venus', name: 'Venus', kind: 'Planet', label: '7,521 miles wide', say: 'The hottest planet, about 870 degrees Fahrenheit under its clouds. Its day is longer than its year.', r: 3.76, L: [181.98, 1.60213], tilt: 3 },
  { id: 'earth', name: 'Earth', kind: 'Planet', label: '7,918 miles wide', say: 'The only place we know of with life. It races round the Sun at about 67,000 miles an hour.', r: 3.96, L: [100.46, .98565], tilt: 23 },
  { id: 'moon', name: 'The Moon', kind: 'Our moon', label: '239,000 miles away', say: 'It always shows us the same side. Twelve people have walked on it.', r: 1.08, tilt: 2, also: ['moon', 'our moon'] },
  { id: 'mars', name: 'Mars', kind: 'Planet', label: '4,212 miles wide', say: 'Cold, dry and dusty. A day there is 24 hours and 37 minutes, and you would weigh about 38 percent of what you weigh here.', r: 2.11, L: [355.43, .52403], tilt: 25, also: ['red planet'] },
  { id: 'jupiter', name: 'Jupiter', kind: 'Planet', label: '86,881 miles wide', say: 'The biggest planet. Its red spot is a storm wider than the Earth, and a day there is only ten hours.', r: 43.4, L: [34.40, .08309], tilt: 3 },
  { id: 'saturn', name: 'Saturn', kind: 'Planet', label: '72,367 miles wide', say: 'Its rings are ice and rock, about 175,000 miles across and in most places only some 30 feet thick.', r: 36.2, L: [49.94, .03346], tilt: 27 },
  { id: 'uranus', name: 'Uranus', kind: 'Planet', label: '31,518 miles wide', say: 'It rolls round the Sun lying on its side. One year there takes 84 of ours.', r: 15.8, L: [313.23, .01173], tilt: 98 },
  { id: 'neptune', name: 'Neptune', kind: 'Planet', label: '30,599 miles wide', say: 'The farthest planet, and the windiest: more than 1,200 miles an hour.', r: 15.3, L: [304.88, .00598], tilt: 28 },
  { id: 'pluto', name: 'Pluto', kind: 'Dwarf planet', label: '1,477 miles wide', say: 'Smaller than our Moon. It has counted as a dwarf planet since 2006, and a year there takes 248 of ours.', r: .74, tilt: 60 },
];
export const findSpace = (q) => { const s = String(q || '').toLowerCase().replace(/^(?:the )?planet |^the |[?.!]+$| planet$/g, '').trim(); return SPACE.find((x) => x.id === s || (x.also || []).includes(s)) || null; };
export const where = (id, ms) => { const x = SPACE.find((q) => q.id === id); return x && x.L ? ((x.L[0] + x.L[1] * (ms / 864e5 - 10957.5)) % 360 + 360) % 360 : 0; };
