/* A HOUSE AND ITS ROOF, IN PLAIN WORDS (owner 2027-01-02): what each part is for, so a contractor's job can be shown to a client. General knowledge, no prices, no promises about anyone's own house.
 * Drawn by ../renaissance/holo3d/house.js, asked for in visuals-light.js. roof: true = also in the picture of the roof alone */
export const PARTS = [
  { id: 'shingles', n: 'Shingles', roof: true, say: 'They shed the water. Each row covers the nails of the row below, so they go on from the bottom up. Asphalt ones last about 20 to 30 years.', also: ['shingle', 'roof shingles', 'tiles', 'roofing'] },
  { id: 'underlayment', n: 'Underlayment', roof: true, say: 'A sheet that keeps water out if a shingle blows off.', also: ['felt', 'tar paper', 'roofing felt', 'roof underlayment', 'sheet'] },
  { id: 'ice', n: 'Ice shield', roof: true, say: 'It sticks to the wood along the edge, where ice pushes melted water back up under the shingles.', also: ['ice and water shield', 'ice barrier', 'ice dam', 'ice dams'] },
  { id: 'deck', n: 'Deck', roof: true, say: 'Sheets of wood nailed to the rafters. A soft spot here means water has been coming through.', also: ['roof deck', 'decking', 'plywood', 'sheathing', 'roof sheathing'] },
  { id: 'rafters', n: 'Rafters', roof: true, say: 'They carry the roof, and the snow on it, down to the walls.', also: ['rafter', 'trusses', 'truss', 'roof frame', 'joists'] },
  { id: 'vent', n: 'Ridge vent', roof: true, say: 'Warm, damp air leaves the attic here. Without a way out it rots the wood from below.', also: ['ridge', 'roof vent', 'attic vent', 'ridge cap', 'vent'] },
  { id: 'flashing', n: 'Flashing', roof: true, say: 'Thin metal that closes the gap where the roof meets the chimney. Many leaks start at a spot like this, not in the open roof.', also: ['roof flashing', 'chimney flashing', 'metal'] },
  { id: 'chimney', n: 'Chimney', roof: true, say: 'Smoke and burnt gas go up and out. The roof has to be sealed all the way around it.', also: ['chimneys', 'flue', 'bricks'] },
  { id: 'gutter', n: 'Gutter', roof: true, say: 'It carries the rain away from the walls. Clogged, it spills right beside the foundation.', also: ['gutters', 'rain gutter', 'rain gutters', 'downspout', 'downspouts'] },
  { id: 'insulation', n: 'Insulation', roof: true, say: 'It slows the heat on its way out. Warm air rises, so the attic floor matters most.', also: ['attic insulation', 'attic', 'fiberglass'] },
  { id: 'siding', n: 'Siding', say: 'Boards that overlap like scales, so the rain runs down the outside.', also: ['walls', 'wall', 'boards', 'cladding', 'vinyl siding'] },
  { id: 'studs', n: 'Studs', say: 'The wood inside the walls. They hold up everything above.', also: ['stud', 'framing', 'frame', 'wall frame', 'wood frame'] },
  { id: 'windows', n: 'Windows', say: 'Two panes with a still layer of gas between them. Fog between the panes means the seal is gone.', also: ['window', 'window panes', 'panes', 'double pane window'] },
  { id: 'door', n: 'Front door', say: 'The strip around its edge keeps the draft out.', also: ['door', 'doors', 'front doors'] },
  { id: 'furnace', n: 'Furnace', say: 'It heats the air and a fan blows it through the ducts. A dirty filter makes it work harder.', also: ['furnaces', 'heating', 'heater', 'gas furnace', 'forced air furnace'] },
  { id: 'ducts', n: 'Ducts', say: 'The warm or cool air travels to the rooms in them. A leaky one heats the attic.', also: ['duct', 'air ducts', 'ductwork', 'vents'] },
  { id: 'ac', n: 'Air conditioner', say: 'It makes no cold. It carries the heat from inside out here and blows it away.', also: ['ac', 'a c', 'ac unit', 'air conditioning', 'cooling', 'condenser', 'central air'] },
  { id: 'foundation', n: 'Foundation', say: 'It spreads the weight of the house over the ground.', also: ['foundations', 'concrete', 'slab', 'base'] },
];
export const ROOF = 'A roof is layers. Sheets of wood lie on the rafters, a sheet that keeps water out on top of them, a sticky strip along the edge against ice, and then the shingles, from the bottom up, each row over the nails of the one below. Metal flashing closes the gaps, a vent at the top lets the attic breathe, and the gutter takes the rain away.';
export const HOUSE = 'The foundation carries the walls and the walls carry the roof. The siding and the shingles keep the water out, the insulation keeps the heat in, and the furnace and the air conditioner push warm or cool air through the same ducts.';
/* words that mean more than one part */
export const TERMS = [[/^(?:hvac|hvac systems?)$/, 'ducts', 'Heating, ventilation and air conditioning. The furnace warms the air, the air conditioner takes the heat out of it, and one fan moves it through the same ducts.'], [/^heat pumps?$/, 'ac', 'A heat pump is an air conditioner that can also run the other way round: in winter it brings heat in from outside.']];
const low = (s) => String(s || '').toLowerCase().replace(/[^a-z0-9 ]+/g, ' ').replace(/\s+/g, ' ').trim();
/** a part by its name or another word for it, or null */
const find = (n) => (n ? PARTS.find((p) => p.id === n || low(p.n) === n || p.also.includes(n)) || null : null);
export const partOf = (s) => find(low(s)) || find(low(s).replace(/^(?:a|an|the|my|your) /, '').replace(/ (?:on|of|in|for) (?:a |the |my |your )?(?:roof|house|home|attic)$/, ''));
