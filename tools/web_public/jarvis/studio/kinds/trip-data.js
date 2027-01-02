// CITIES for the trip maker (PAPERS, 2027-01-02), written from general knowledge: places that have stood there for decades, no restaurants, no prices of anything. Rows by importance.
// name | lat | lng | minutes | when it is best (m morning, a afternoon, e evening, - any) | why | tip (k = book ahead, xTue = usually closed that day, r = good in rain)
const C = (names, country, when, cost, get, stay, eat, out, rows) => ({ names, country, when, cost, get, stay, eat, out, rows });
export const CITIES = {
  Rome: C('rome|roma', 'Italy', 'April, May and October: warm, not hot, long evenings', 150, 'From Fiumicino the Leonardo Express train runs to Termini in about half an hour.', [['Monti', 'small streets, ten minutes on foot to the Colosseum'], ['Trastevere', 'for evenings out, a little louder'], ['Prati', 'calm, next to the Vatican']], ['cacio e pepe', 'supplì from a street counter', 'pizza by the slice', 'carciofi alla romana in spring', 'gelato with flat, dull colors: the bright piles are for show'], [['Ostia Antica', 'a whole Roman harbor town, 40 minutes by train, a tenth of the crowd of Pompeii'], ['Tivoli', 'the fountains of Villa d\'Este, about an hour away']], `Colosseum|41.8902|12.4922|120|m|Two thousand years old and still the biggest thing on the street|k Take the first slot of the day, the sun and the lines come at ten
Roman Forum and Palatine|41.8925|12.4853|110|m|The same ticket, and the view from the Palatine explains the whole city|Enter from the Colosseum side and walk downhill
Vatican Museums and Sistine Chapel|41.9065|12.4536|180|m|The ceiling is worth the walk through every room before it|k xSun Shoulders and knees covered
St Peter's Basilica|41.9022|12.4539|75|m|The largest church in the world, and it is free|Go up to the dome before the line forms
Pantheon|41.8986|12.4769|40|-|A dome with a hole in it that has never been beaten|k r Rain falls in, and that is the best moment
Trevi Fountain|41.9009|12.4833|25|e|Lit at night it looks like a stage|After ten in the evening you can reach the edge
Piazza Navona|41.8992|12.4731|30|e|Three fountains and street painters on an old racetrack|Look, then eat one street further
Borghese Gallery|41.9142|12.4922|120|a|Bernini made marble look like skin|k xMon r Two hour slots that sell out
Trastevere streets|41.8894|12.4699|90|e|Ivy, laundry and dinner outside|Start at Santa Maria in Trastevere
Campo de' Fiori market|41.8955|12.4722|40|m|Fruit and flowers in the morning, drinks at night|xSun
Janiculum hill|41.8916|12.4611|45|e|All domes of the city in one look|Be there 30 minutes before sunset
Capitoline Museums|41.8929|12.4826|100|a|The she-wolf, and the best window over the Forum|r
Aventine keyhole and orange garden|41.8833|12.4786|40|a|A keyhole that frames St Peter's|There is often a short line, it is worth it
Appian Way|41.8570|12.5130|120|m|The original stones, pine trees, bikes|Quietest on Sunday`),
  Paris: C('paris', 'France', 'May, June and September', 185, 'From Charles de Gaulle the RER B train reaches the center in about 35 minutes.', [['Le Marais', 'in the middle, small shops, open on Sundays'], ['Saint-Germain', 'classic and calm, more expensive'], ['Canal Saint-Martin', 'younger, cheaper, good food']], ['a butter croissant before nine', 'steak frites', 'crêpes from a window', 'onion soup', 'cheese and a baguette by the river'], [['Versailles', 'the palace and its gardens, 40 minutes by RER C; go early, not on Monday'], ['Giverny', 'Monet\'s garden, April to October, about 45 minutes by train']], `Louvre|48.8606|2.3376|180|m|The Mona Lisa is the smallest reason to go|k xTue r Pick two wings, nobody sees it all
Eiffel Tower|48.8584|2.2945|100|e|It sparkles for five minutes on the hour after dark|k Best seen from Trocadéro
Notre-Dame and Île de la Cité|48.8530|2.3499|60|m|Open again after the fire, lighter than it has been in centuries|The bridges behind it have no crowd
Musée d'Orsay|48.8600|2.3266|130|a|Impressionists inside an old train station|xMon r Stand behind the big clock
Montmartre and Sacré-Cœur|48.8867|2.3431|110|m|The hill where the painters lived|Come up the back streets from Lamarck
Sainte-Chapelle|48.8554|2.3450|45|m|Walls made almost only of colored glass|k On a sunny morning
Arc de Triomphe|48.8738|2.2950|50|e|The best roof: the tower is in the view|k Walk down the Champs-Élysées after
Le Marais and Place des Vosges|48.8556|2.3655|100|a|Old palaces, falafel, small galleries|Good on a Sunday
Luxembourg Gardens|48.8462|2.3372|50|a|Green chairs, a pond, and nothing to do|Take lunch with you
Seine walk, Pont Neuf to Pont Alexandre III|48.8600|2.3200|70|e|The whole city lines up along the water|Start one hour before sunset
Centre Pompidou area and Rue Montorgueil|48.8641|2.3470|60|a|A street that is only about food|The museum itself is closed for years of work
Musée de l'Orangerie|48.8638|2.3226|60|a|Two round rooms of water lilies|k xTue r
Père Lachaise|48.8614|2.3933|75|m|A quiet city of stone, Chopin and Jim Morrison among the trees|Photograph the map at the gate`),
  London: C('london', 'England', 'May, June and September; December for the lights', 190, 'From Heathrow the Elizabeth line reaches the center in about 35 minutes.', [['South Bank', 'walk to half of the sights'], ['Bloomsbury', 'quiet, near the British Museum'], ['Shoreditch', 'food and nights out']], ['a Sunday roast', 'fish and chips', 'curry on Brick Lane', 'salt beef bagel', 'afternoon tea, once'], [['Windsor', 'the castle, 40 minutes by train'], ['Oxford', 'colleges and pubs, one hour by train']], `Westminster Abbey and Big Ben|51.4993|-0.1273|100|m|A thousand years of kings under one roof|k xSun
Tower of London|51.5081|-0.0759|150|m|Crown jewels, ravens, and the guards tell it best|k Jewels first, tour second
Tower Bridge|51.5055|-0.0754|40|a|The bridge everyone thinks is London Bridge|See from the south bank
British Museum|51.5194|-0.1270|140|a|The Rosetta Stone and two million years, for free|r Open late on Fridays
South Bank walk|51.5055|-0.1160|90|e|Street music, book stalls and the river lights|From Westminster to Tower Bridge
St Paul's Cathedral|51.5138|-0.0984|90|m|Whisper at one side of the dome, hear it at the other|xSun
Tate Modern|51.5076|-0.0994|90|a|A power station full of art, free|r The top floor window
Borough Market|51.5055|-0.0910|60|a|The best lunch walk in the city|xMon Hungriest before one
Hyde Park and Kensington Gardens|51.5073|-0.1657|80|m|Swans, horses and deck chairs|
Covent Garden and Soho|51.5117|-0.1240|100|e|Theater, street shows, late food|Same-day theater tickets at Leicester Square
Camden Market|51.5414|-0.1460|90|a|Loud, painted, and fun|Walk the canal to Little Venice after
Greenwich|51.4769|-0.0005|150|a|Stand on the zero line, then look at the skyline|Go by boat, come back by train
Sky Garden|51.5113|-0.0836|50|e|A garden on the 35th floor, free with a slot|k
Notting Hill and Portobello Road|51.5160|-0.2050|80|m|Painted houses and old silver|Market is biggest on Saturday`),
  'New York': C('new york(?: city)?|nyc|manhattan|brooklyn', 'United States', 'April to June, September to early November', 230, 'From JFK take the AirTrain and then the LIRR or the subway, about an hour.', [['Lower East Side', 'food and bars, good trains'], ['Midtown West', 'close to everything, never quiet'], ['Williamsburg, Brooklyn', 'cheaper, one stop from Manhattan']], ['a slice, folded', 'bagel with cream cheese and lox', 'pastrami on rye', 'dumplings in Flushing or Chinatown', 'a deli breakfast sandwich'], [['Coney Island', 'beach and old rides, about an hour by subway'], ['Beacon', 'big art and the Hudson, 90 minutes by train']], `Statue of Liberty and Ellis Island|40.6892|-74.0445|210|m|Half the country came through this hall|k First boat from Battery Park
Central Park|40.7829|-73.9654|120|m|A lake, a castle and a quiet you did not expect|Enter at 72nd Street
The Met|40.7794|-73.9632|170|a|A whole Egyptian temple inside one room|xWed r
Brooklyn Bridge and DUMBO|40.7061|-73.9969|90|e|Walk toward Manhattan: the skyline grows with every step|Start in Brooklyn before sunset
High Line and Chelsea Market|40.7480|-74.0048|90|a|A park on an old railway, food at the end|From north to south
Top of a tower|40.7587|-73.9787|75|e|From Rockefeller Center the Empire State Building is in the picture|k 40 minutes before sunset
9/11 Memorial|40.7115|-74.0134|90|m|Two black squares of falling water|The museum needs time and a calm head
Times Square|40.7580|-73.9855|25|e|Once, at night, and then never again|Discount theater tickets are sold at the red stairs
Greenwich Village and Washington Square|40.7308|-73.9973|80|a|Chess, music and low houses|
Grand Central and the Public Library|40.7527|-73.9772|50|a|A ceiling full of stars, then a reading room like a palace|r Whisper in the corner arch by the Oyster Bar
MoMA|40.7614|-73.9776|120|a|Starry Night is smaller than you think|r
Lower East Side and Chinatown|40.7180|-73.9900|100|e|Eat your way through four countries in six blocks|Come hungry
Williamsburg waterfront|40.7216|-73.9630|80|e|The skyline from the other side|Take the ferry back
Staten Island Ferry|40.7013|-74.0130|65|a|Passes the Statue, costs nothing|Stand on the right going out`),
  Lisbon: C('lisbon|lisboa', 'Portugal', 'March to June, September and October', 115, 'The metro runs from the airport into the city in about 25 minutes.', [['Chiado', 'flat enough, in the middle'], ['Alfama', 'the old quarter, many steps'], ['Príncipe Real', 'gardens and good food']], ['pastel de nata, warm', 'grilled sardines in June', 'bifana, a pork roll', 'bacalhau à brás', 'ginjinha, sour cherry, from a tiny bar'], [['Sintra', 'palaces in a green hill, 40 minutes by train; leave before nine'], ['Cascais', 'beach town, 40 minutes along the sea']], `Alfama and Miradouro de Santa Luzia|38.7118|-9.1301|100|m|The quarter the earthquake of 1755 left standing|Get lost on purpose
São Jorge Castle|38.7139|-9.1335|80|m|Walls, peacocks, the whole river|k
Jerónimos Monastery|38.6979|-9.2068|75|m|Stone carved like rope and coral|k xMon
Belém Tower and the river walk|38.6916|-9.2160|60|m|Where the ships left for places not on a map|
Tram 28|38.7135|-9.1360|45|m|A yellow tram from the 1930s on streets too narrow for it|Ride before nine, or it is full
Praça do Comércio|38.7075|-9.1364|30|a|A square that opens to the water|
Bairro Alto and Chiado|38.7125|-9.1440|90|e|Quiet by day, the whole street is a bar at night|
Miradouro da Senhora do Monte|38.7190|-9.1327|45|e|The highest view, and the sunset everyone talks about|
LX Factory|38.7036|-9.1787|75|a|An old factory of shops and one great bookstore|
National Tile Museum|38.7247|-9.1138|80|a|Blue tiles, and the city before the earthquake|xMon r Check that it is open, it has been under repair
Gulbenkian Museum|38.7374|-9.1545|100|a|A rich man's perfect taste, in a garden|xTue r
Time Out Market|38.7071|-9.1459|60|a|Many kitchens, one hall|Loud at noon, go at three`),
  Barcelona: C('barcelona', 'Spain', 'May, June, September and early October', 140, 'The Aerobús runs to Plaça de Catalunya in about 35 minutes.', [['El Born', 'old lanes, good evenings'], ['Eixample', 'wide streets, near the Gaudí houses'], ['Gràcia', 'a village inside the city']], ['pa amb tomàquet', 'bombas in Barceloneta', 'vermouth before lunch', 'fideuà', 'crema catalana'], [['Montserrat', 'a monastery in the rocks, about an hour by train'], ['Sitges', 'beach town, 40 minutes by train']], `Sagrada Família|41.4036|2.1744|110|m|The light inside changes color with the hour|k East side glows in the morning
Park Güell|41.4145|2.1527|90|m|Gaudí's mosaic terrace over the city|k First slot
Gothic Quarter|41.3833|2.1763|90|a|Roman walls inside a maze|The cathedral has geese in its courtyard
Casa Batlló|41.3917|2.1649|80|a|A house without a straight line|k r
Santa Maria del Mar and El Born|41.3838|2.1820|70|a|Built by the harbor workers themselves|
La Boqueria and La Rambla|41.3817|2.1716|45|m|A market like a paint box|xSun Watch your pockets
Barceloneta beach|41.3784|2.1925|90|a|Sand ten minutes from the cathedral|
Bunkers del Carmel|41.4193|2.1617|60|e|Every roof of the city in one circle|Bring water
Montjuïc and the Magic Fountain|41.3688|2.1527|120|e|Gardens by day, water and light at night|Check the days of the show
Picasso Museum|41.3852|2.1809|90|a|He could paint like a master at fifteen|k xMon r
Casa Milà|41.3953|2.1619|80|e|The roof of stone soldiers|k
Gràcia squares|41.4020|2.1570|70|e|Where the city has dinner|Plaça del Sol`),
  Amsterdam: C('amsterdam', 'Netherlands', 'April for the tulips, May to September', 170, 'Trains from Schiphol reach Central Station in about 17 minutes.', [['Jordaan', 'the prettiest canals'], ['De Pijp', 'food, market, younger'], ['Oud-West', 'calm, near Vondelpark']], ['stroopwafel, fresh', 'bitterballen', 'raw herring from a cart', 'Indonesian rice table', 'apple pie'], [['Zaanse Schans', 'windmills, 20 minutes by train'], ['Haarlem', 'a smaller Amsterdam, 15 minutes by train']], `Rijksmuseum|52.3600|4.8852|150|m|The Night Watch, and dollhouses that cost as much as houses|k r
Van Gogh Museum|52.3584|4.8811|110|a|His whole life in one line of walls|k r
Anne Frank House|52.3752|4.8840|75|m|Small rooms you do not forget|k Tickets are released weeks before, on a fixed day
Canal boat|52.3740|4.8910|75|e|The city was built to be seen from the water|Take a small open boat
Jordaan|52.3740|4.8800|90|a|Crooked houses and tiny courtyards|
Albert Cuyp Market|52.3558|4.8920|60|a|Hot waffles, cheese, everything|xSun
Vondelpark|52.3580|4.8686|60|a|Where the city lies on the grass|Rent a bike here, not in the center
The Nine Streets|52.3700|4.8850|70|a|Small shops between four canals|
Dam Square and the Old Church|52.3731|4.8926|50|m|The oldest corner|
NDSM wharf|52.4010|4.8930|90|e|A shipyard full of street art, with a free ferry|Ferry from behind the station
Begijnhof|52.3694|4.8901|25|m|A silent courtyard behind a door|
Foam or the Stedelijk|52.3640|4.8930|80|a|Photographs in a canal house|r`),
  Tokyo: C('tokyo', 'Japan', 'Late March to May, October and November', 150, 'From Haneda it is about 30 minutes by train, from Narita 60 to 90.', [['Asakusa', 'old streets, good prices'], ['Shinjuku', 'trains to everywhere, bright nights'], ['Shibuya', 'young and busy']], ['ramen from a ticket machine', 'sushi at a standing counter', 'yakitori under the train tracks', 'tonkatsu', 'convenience store egg sandwich, really'], [['Kamakura', 'the great Buddha and the sea, one hour by train'], ['Nikko', 'shrines in a cedar forest, two hours'], ['Hakone', 'hot springs and, with luck, Mount Fuji']], `Senso-ji in Asakusa|35.7148|139.7967|80|m|The oldest temple of the city, best before the shops open|Before eight you have it almost alone
Meiji Shrine|35.6764|139.6993|70|m|A forest planted by hand, in the middle of the city|Bow once at the gate
Shibuya Crossing|35.6595|139.7005|40|e|Everybody walks at once and nobody touches|Look from above first
Shinjuku and Omoide Yokocho|35.6938|139.6995|120|e|Neon, and an alley of tiny grills|Cash helps
Tsukiji outer market|35.6655|139.7707|80|m|Breakfast standing up: tuna, eggs on a stick|xSun Go before ten
Harajuku and Takeshita Street|35.6702|139.7027|60|a|Where clothes are a sport|
Ueno Park and the National Museum|35.7188|139.7765|130|a|Swords, screens and armor|xMon r
Akihabara|35.6984|139.7731|90|a|Eight floors of games, and then the next building|
Tokyo Skytree|35.7101|139.8107|80|e|The highest view, Fuji on clear days|k
teamLab digital art|35.6491|139.7898|120|a|You walk through the picture, barefoot|k r
Yanaka|35.7270|139.7660|80|a|Low wooden houses the war missed, and cats|
Shimokitazawa|35.6613|139.6680|90|e|Second-hand clothes and small stages|
Imperial Palace East Gardens|35.6852|139.7528|70|m|Giant stones of the old castle|xMon
Golden Gai|35.6940|139.7047|60|e|Two hundred bars, six seats each|Some charge for the seat`),
  Kyoto: C('kyoto', 'Japan', 'Late March to early May, November for the leaves', 130, 'From Tokyo the Shinkansen takes about two hours and fifteen minutes.', [['Gion', 'lantern streets, walk to the temples'], ['Downtown Kawaramachi', 'food and buses'], ['Near Kyoto Station', 'cheaper, easy trains']], ['matcha and a sweet', 'yudofu, hot tofu', 'kaiseki, once', 'okonomiyaki', 'pickles from Nishiki'], [['Nara', 'free-running deer and a giant Buddha, 45 minutes by train'], ['Osaka', 'street food at night, 30 minutes by train']], `Fushimi Inari|34.9671|135.7727|130|m|Thousands of red gates up a mountain|At seven in the morning, or after dark
Kiyomizu-dera|34.9949|135.7850|80|m|A wooden stage over the trees, built without nails|
Kinkaku-ji, the Golden Pavilion|35.0394|135.7292|50|m|It burns in the pond when the sun is low|
Arashiyama bamboo and river|35.0170|135.6716|140|m|The sound more than the sight|First train of the day
Gion and Hanamikoji|35.0037|135.7751|80|e|Around six you may see a geiko hurry to work|No photos in the private lanes
Nishiki Market|35.0050|135.7649|60|a|Four hundred years of snacks|
Ryoan-ji|35.0345|135.7182|50|a|Fifteen stones, and you can never see all|
Nijo Castle|35.0142|135.7481|80|a|Floors that sing when you step on them|xTue
Philosopher's Path|35.0270|135.7944|70|a|A canal under cherry trees|From Ginkaku-ji to the south
Ginkaku-ji|35.0270|135.7982|50|a|The quiet twin, with a garden of sand|
Pontocho|35.0045|135.7710|60|e|A lane as wide as two people, lit by paper|
Tofuku-ji|34.9763|135.7738|60|m|A bridge over a sea of maples|`),
  Athens: C('athens', 'Greece', 'April to June, September and October', 110, 'The metro runs from the airport to Syntagma in about 40 minutes.', [['Koukaki', 'behind the Acropolis, calm'], ['Plaka', 'pretty, in the middle of it'], ['Psyrri', 'nights out']], ['souvlaki in pita', 'koulouri from a cart', 'spanakopita', 'freddo espresso', 'loukoumades with honey'], [['Cape Sounion', 'a temple over the sea at sunset, about 90 minutes by bus'], ['Aegina', 'an island in 40 to 75 minutes by boat']], `Acropolis|37.9715|23.7257|130|m|The reason the city is where it is|k First slot, good shoes, the marble is slippery
Acropolis Museum|37.9685|23.7285|110|a|A glass floor over an older city|r
Ancient Agora|37.9747|23.7222|80|m|Where democracy was an argument in the street|
Plaka and Anafiotika|37.9722|23.7270|80|e|An island village stuck to the rock|
Monastiraki flea market|37.9767|23.7256|60|a|Old keys, sandals, music|Sunday morning is the real one
Lycabettus hill|37.9819|23.7431|70|e|Sunset over the city to the sea|Walk up or take the cable railway
National Archaeological Museum|37.9891|23.7325|130|a|The mask of Agamemnon, and a computer two thousand years old|r
Temple of Olympian Zeus|37.9693|23.7331|40|a|Fifteen columns left of 104|
Panathenaic Stadium|37.9683|23.7411|45|m|All marble. Run the first Olympic track|
Central Market|37.9808|23.7272|45|m|Loud, wet and honest|xSun
Philopappos hill|37.9672|23.7213|50|e|The picture of the Acropolis, for free|
Syntagma and the guards|37.9755|23.7348|25|a|The change on the hour, slow like underwater|`),
  Istanbul: C('istanbul', 'Turkey', 'April to June, September to November', 95, 'From Istanbul Airport the metro or the Havaist bus takes about an hour.', [['Karaköy and Galata', 'between old and new'], ['Sultanahmet', 'next to the big sights, quiet at night'], ['Kadıköy', 'the Asian side, the best food']], ['a full Turkish breakfast', 'simit', 'balık ekmek, fish in bread', 'künefe', 'tea, all day'], [['Princes\' Islands', 'no cars, pine hills, 60 to 90 minutes by ferry']], `Hagia Sophia|41.0086|28.9802|70|m|Church, mosque, museum, mosque: fifteen hundred years|Cover shoulders and hair
Topkapı Palace|41.0115|28.9834|150|m|Where sultans ran half the world from a garden|k xTue
Blue Mosque|41.0054|28.9768|45|m|Twenty thousand blue tiles|Closed to visitors at prayer times
Basilica Cistern|41.0084|28.9779|45|a|A sunken palace of columns under the street|k r
Grand Bazaar|41.0107|28.9680|80|a|Four thousand shops under one roof|xSun r The first price is a greeting
Bosphorus ferry|41.0172|28.9735|100|e|Two continents for the price of a coffee|The public ferry, not a tour
Galata Tower and İstiklal|41.0256|28.9741|90|e|The view, then a street that never ends|
Süleymaniye Mosque|41.0162|28.9640|50|a|The quiet one, with the best terrace|
Spice Bazaar|41.0165|28.9706|40|a|Smell it before you see it|r
Kadıköy market|40.9903|29.0270|120|a|Cross to Asia for lunch|
Balat|41.0290|28.9490|80|a|Steep streets of painted houses|
Dolmabahçe Palace|41.0392|29.0005|100|m|Crystal stairs|xMon`),
  Venice: C('venice|venezia', 'Italy', 'April, May, late September and October', 170, 'From Marco Polo airport a water bus takes about 75 minutes, the bus to Piazzale Roma 20.', [['Cannaregio', 'where people still live'], ['Dorsoduro', 'art and students'], ['Mestre', 'on the mainland, half the price, ten minutes by train']], ['cicchetti standing at a bar', 'sarde in saor', 'squid ink pasta', 'spritz', 'tramezzini'], [['Burano and Murano', 'painted houses and glass, by water bus'], ['Padua', 'Giotto\'s chapel, 30 minutes by train']], `St Mark's Basilica|45.4345|12.3397|60|m|Eight thousand square meters of mosaic|k
Doge's Palace and Bridge of Sighs|45.4337|12.3404|120|m|Power, art, and the prison next door|k
Grand Canal on line 1|45.4410|12.3210|50|e|The best street in the world is water|Sit in front, go at dusk
Rialto Bridge and market|45.4380|12.3359|60|m|Fish and fruit since 1097|xSun xMon The market, not the bridge
Dorsoduro and Zattere|45.4300|12.3270|80|e|Long sunny quay, gelato|
Accademia Gallery|45.4311|12.3282|100|a|Venice painted by Venice|r
Peggy Guggenheim Collection|45.4308|12.3316|80|a|Modern art in her house on the canal|xTue r
San Giorgio Maggiore tower|45.4293|12.3433|50|a|The view of the view|One stop by water bus
Cannaregio and the old Ghetto|45.4453|12.3265|80|a|Laundry over the canals|
Libreria Acqua Alta|45.4379|12.3424|25|a|Books in bathtubs, in case of flood|r
Scuola Grande di San Rocco|45.4366|12.3256|60|a|Tintoretto painted the whole house|r`),
  Florence: C('florence|firenze|tuscany', 'Italy', 'April to June, September and October', 140, 'The tram runs from the airport to the center in about 20 minutes.', [['Santa Croce', 'in the middle, good evenings'], ['Oltrarno', 'workshops, across the river'], ['San Lorenzo', 'near the station, cheaper']], ['schiacciata, filled', 'ribollita', 'bistecca for two', 'lampredotto, if you dare', 'gelato'], [['Siena', 'a striped cathedral, 75 minutes by bus'], ['Pisa and Lucca', 'the tower, then a town with walls you can cycle'], ['Chianti', 'wine hills, half a day']], `Uffizi|43.7678|11.2553|150|m|Botticelli's Venus, and the river through the window|k xMon r
Duomo and Brunelleschi's dome|43.7731|11.2560|120|m|463 steps inside the biggest brick dome ever built|k
David in the Accademia|43.7769|11.2588|60|a|He is taller than you think, five meters|k xMon r
Ponte Vecchio|43.7680|11.2531|25|e|Jewelers over the water since 1593|After the shops close
Piazzale Michelangelo|43.7629|11.2651|60|e|The postcard, at sunset|Walk up through the rose garden
Piazza della Signoria|43.7696|11.2558|40|a|An open-air museum that is just a square|
Pitti Palace and Boboli Gardens|43.7652|11.2500|140|a|How the Medici lived|xMon
Mercato Centrale|43.7766|11.2533|50|a|Downstairs for locals, upstairs for lunch|
Santa Croce|43.7686|11.2624|60|m|Michelangelo and Galileo lie here|
San Miniato al Monte|43.7593|11.2650|45|e|Older and higher than the postcard view|Monks sing in the late afternoon
Oltrarno workshops|43.7665|11.2460|80|a|Frames, shoes, paper, still made here|xSun`),
  Berlin: C('berlin', 'Germany', 'May to September', 125, 'From BER airport the express train needs about 30 minutes.', [['Mitte', 'walk to the sights'], ['Kreuzberg', 'food and nights'], ['Prenzlauer Berg', 'calm, leafy, good breakfast']], ['döner', 'currywurst', 'breakfast until four in the afternoon', 'Vietnamese in the east', 'Berliner, the donut'], [['Potsdam', 'Sanssouci palace and gardens, 40 minutes by train']], `Brandenburg Gate|52.5163|13.3777|25|m|It stood in no man's land for 28 years|
Reichstag dome|52.5186|13.3762|70|e|Walk over the heads of parliament|k Free, with your name on the list
Holocaust Memorial|52.5139|13.3787|50|m|2,711 stones, and the ground drops away|The rooms underneath are closed on Monday
East Side Gallery|52.5050|13.4397|60|a|The longest piece of wall still standing|
Museum Island|52.5169|13.4019|150|a|Nefertiti is in the Neues Museum|k xMon r Parts are closed for repair
Bernauer Straße wall memorial|52.5351|13.3903|75|m|The death strip as it was|
Tempelhofer Feld|52.4730|13.4030|90|a|An airport given back to people on bikes|
Kreuzberg along the canal|52.4960|13.4220|100|e|Where the evening starts|Tuesday and Friday: Turkish market
Alexanderplatz and the TV tower|52.5208|13.4094|50|a|The east wanted to be seen|
Mauerpark|52.5440|13.4020|80|a|Flea market and karaoke on Sunday|
Charlottenburg Palace|52.5208|13.2957|100|a|Mirrors and a long park|xMon
Topography of Terror|52.5065|13.3836|75|a|On the ground where it was planned|r Free`),
  Prague: C('prague|praha', 'Czech Republic', 'April to June, September, December for the markets', 90, 'Bus and metro take about 45 minutes from the airport.', [['Malá Strana', 'under the castle, quiet at night'], ['Vinohrady', 'parks and cafes'], ['Old Town', 'in the middle, louder']], ['svíčková', 'goulash', 'a fresh tank beer', 'fruit dumplings', 'open sandwiches'], [['Kutná Hora', 'the bone church, one hour by train'], ['Karlštejn', 'a castle on a hill, 40 minutes by train']], `Prague Castle and St Vitus|50.0909|14.4005|150|m|The largest old castle complex anywhere|In through the back gate at Hradčany
Charles Bridge|50.0865|14.4114|45|m|Thirty statues and, at sunrise, nobody|Before eight
Old Town Square and the clock|50.0870|14.4208|50|a|The clock has been running since 1410|The show is at every full hour
Malá Strana and Kampa|50.0880|14.4040|80|a|Small palaces by the water|
Jewish Quarter|50.0900|14.4180|100|a|Twelve layers of graves|xSat k
Petřín hill|50.0833|14.3950|80|e|Orchards and a small Eiffel Tower|
Letná beer garden|50.0962|14.4200|70|e|All the bridges in one line|
Vyšehrad|50.0645|14.4180|80|a|The other castle, where people walk their dogs|
Strahov library|50.0861|14.3893|45|m|Two painted halls of books|r
Dancing House and the river|50.0755|14.4141|40|a|Two towers in the middle of a dance|
Žižkov and the TV tower babies|50.0810|14.4510|60|e|More bars than streets|`),
  Vienna: C('vienna|wien', 'Austria', 'April to June, September, December for the markets', 145, 'The train runs from the airport in 16 to 25 minutes.', [['Neubau', 'shops, cafes, museums'], ['Leopoldstadt', 'between canal and Prater'], ['Innere Stadt', 'inside the ring, expensive']], ['Wiener schnitzel', 'Sachertorte, or better, apple strudel', 'Käsekrainer from a stand', 'Melange in a coffee house', 'Kaiserschmarrn'], [['Wachau valley', 'vineyards and the Danube, about an hour by train'], ['Bratislava', 'another country, one hour by train']], `Schönbrunn Palace and garden|48.1845|16.3122|160|m|1,441 rooms, and a garden that is free|k
St Stephen's Cathedral|48.2085|16.3731|60|m|A roof like a carpet|343 steps in the south tower
Kunsthistorisches Museum|48.2038|16.3617|150|a|Bruegel's whole room, and a cafe under the dome|xMon r
Belvedere and The Kiss|48.1915|16.3809|100|a|Klimt's lovers, in the prince's summer house|r
Hofburg and the Ring|48.2065|16.3656|90|a|Six hundred years of emperors|Ride tram 1 or 2 around
Naschmarkt|48.1985|16.3633|60|a|Olives, cheese, lunch|xSun
State Opera|48.2030|16.3690|150|e|Standing places are sold on the day|
Prater and the old wheel|48.2166|16.3959|80|e|The wheel has turned since 1897|
MuseumsQuartier|48.2034|16.3587|70|e|Sit on the big colored blocks with everyone else|
Hundertwasser House|48.2073|16.3942|40|a|No straight floors, trees in the windows|
Kahlenberg|48.2753|16.3360|90|e|Vineyards over the city|Bus 38A, walk down through the vines`),
  Madrid: C('madrid', 'Spain', 'April to June, September and October', 120, 'The metro takes about 40 minutes from Barajas.', [['La Latina', 'tapas streets'], ['Malasaña', 'young, late'], ['Barrio de las Letras', 'next to the museums']], ['churros with chocolate', 'bocadillo de calamares', 'tortilla', 'cocido in winter', 'vermouth on Sunday'], [['Toledo', 'three religions on one hill, 35 minutes by train'], ['Segovia', 'a Roman aqueduct, 30 minutes by fast train']], `Prado|40.4138|-3.6921|150|m|Velázquez, Goya, Bosch|k r Free in the last two hours, with a line
Retiro Park|40.4153|-3.6845|80|a|Row a boat in the middle of the city|
Royal Palace|40.4180|-3.7143|100|m|More rooms than Versailles|k
Plaza Mayor and San Miguel Market|40.4155|-3.7074|60|a|Look at the square, eat next to it|
Reina Sofía|40.4080|-3.6944|110|a|Guernica needs the whole wall|xTue r
Temple of Debod|40.4240|-3.7178|50|e|An Egyptian temple at sunset|
La Latina on a Sunday|40.4110|-3.7090|100|a|El Rastro flea market, then tapas|Market only on Sunday
Gran Vía|40.4200|-3.7040|45|e|Neon and roofs|
Malasaña|40.4265|-3.7040|80|e|Vintage by day, bars by night|
Thyssen Museum|40.4160|-3.6949|90|a|One of everything|r
Puerta del Sol|40.4169|-3.7035|20|a|Every road in Spain is measured from here|`),
  Miami: C('miami|miami beach|south beach', 'United States', 'November to April', 220, 'South Beach is about 25 minutes by car from the airport.', [['South Beach', 'walk to the sand'], ['Wynwood', 'art and food, no beach'], ['Brickell', 'towers, rooftop bars']], ['Cuban sandwich', 'cafecito from a window', 'stone crab from October to May', 'ceviche', 'key lime pie'], [['Everglades', 'alligators from a boat, under an hour by car'], ['Key Largo', 'snorkeling, about 75 minutes by car']], `South Beach and the Art Deco streets|25.7826|-80.1341|120|m|Pastel hotels from the 1930s, and the sea across the street|Swim early
Wynwood Walls|25.8011|-80.1994|80|a|Warehouses painted by the whole world|
Little Havana and Calle Ocho|25.7656|-80.2190|90|a|Dominoes, cigars, and the best coffee window|
Vizcaya Museum and gardens|25.7444|-80.2105|110|m|An Italian villa with mangroves|k xTue
Bayside and a boat on the bay|25.7781|-80.1867|90|e|Skyline and islands from the water|
Key Biscayne and Bill Baggs beach|25.6668|-80.1580|150|m|A lighthouse, clear water, no towers|Rent a bike
Ocean Drive at night|25.7800|-80.1310|60|e|Neon and old cars|Walk it, eat elsewhere
Pérez Art Museum|25.7859|-80.1862|90|a|Hanging gardens over the bay|xTue xWed r
Design District|25.8130|-80.1930|60|a|Shops like sculptures|
Lincoln Road|25.7906|-80.1360|50|e|Everybody walks here in the evening|
South Pointe Park|25.7650|-80.1330|50|e|Cruise ships pass so close you can wave|Sunset`),
  'Los Angeles': C('los angeles|la|l\\.a\\.|hollywood|santa monica|venice beach', 'United States', 'March to May, September to November', 220, 'You need a car or many rides. Plan one side of the city per day.', [['Santa Monica', 'beach, walkable'], ['West Hollywood', 'in the middle, nights out'], ['Silver Lake', 'coffee and hills']], ['tacos from a truck', 'a burger from a drive-in', 'Korean barbecue', 'French dip', 'fresh juice'], [['Malibu', 'beaches and cliffs, 45 minutes up the coast'], ['Joshua Tree', 'desert and stars, over two hours by car']], `Griffith Observatory|34.1184|-118.3004|110|e|The city turns into a carpet of lights|xMon Be parked one hour before sunset
Santa Monica Pier and beach|34.0092|-118.4976|110|a|The end of Route 66|
Venice Beach boardwalk|33.9850|-118.4695|80|m|Skaters, muscles and canals two streets behind|
Getty Center|34.0780|-118.4741|140|m|Van Gogh, and a garden over the whole basin|xMon Free, parking is not
Hollywood Boulevard|34.1016|-118.3267|45|a|The stars on the ground. Thirty minutes is enough|
Runyon Canyon|34.1107|-118.3503|80|m|The Hollywood sign on one side, the sea on the other|Before the heat
The Broad and downtown|34.0544|-118.2506|110|a|Mirrors without end, free|k xMon r
Grand Central Market|34.0508|-118.2490|50|a|Lunch from forty counters|
Malibu and El Matador beach|34.0381|-118.8740|130|e|Rock arches at sunset|Check the tide
LACMA lamps|34.0639|-118.3592|80|e|202 old street lamps|xWed
Mulholland Drive|34.1310|-118.3700|60|e|The road from every film|
Universal Studios or Disneyland|34.1381|-118.3534|420|m|A whole day, choose one|k`),
  'San Francisco': C('san francisco|sf|the bay area', 'United States', 'September and October are the warm months', 230, 'BART runs from the airport to downtown in about 30 minutes.', [['North Beach', 'cafes, walk to the water'], ['Hayes Valley', 'small and good'], ['Mission', 'food and sun']], ['Mission burrito', 'sourdough', 'dim sum in Chinatown', 'cioppino', 'Irish coffee'], [['Muir Woods and Sausalito', 'redwoods and a harbor, half a day'], ['Napa', 'wine, 75 minutes by car']], `Golden Gate Bridge|37.8199|-122.4783|120|m|Cycle across and take the ferry back|Fog usually lifts by noon
Alcatraz|37.8267|-122.4230|170|m|The guards and prisoners tell it in your ear|k Weeks ahead
Cable car from Powell Street|37.7847|-122.4076|45|m|Hang on the outside, really|Before nine there is no line
Chinatown and North Beach|37.7941|-122.4078|100|a|Two worlds on one corner|
Ferry Building|37.7955|-122.3937|60|a|Cheese, oysters, bread|Farmers market on Saturday
Golden Gate Park|37.7694|-122.4862|140|a|Museums, a tea garden and bison|
Mission murals and Dolores Park|37.7596|-122.4269|100|a|Where the sun is|
Lombard Street and Russian Hill|37.8021|-122.4187|35|a|Eight turns in one block|
Lands End|37.7879|-122.5050|90|e|Cliffs, ruins, the bridge from the sea side|
Twin Peaks|37.7544|-122.4477|45|e|The whole grid at once|Windy, bring a layer
SFMOMA|37.7857|-122.4011|110|a|Seven floors|xWed r
Haight-Ashbury|37.7692|-122.4481|60|a|What is left of the summer of 1967|`),
  'Las Vegas': C('las vegas|vegas', 'United States', 'March to May, October and November', 190, 'The Strip is ten to twenty minutes from the airport.', [['Middle of the Strip', 'walk to most things'], ['Downtown', 'cheaper, older, louder'], ['Off the Strip', 'pools without the walk']], ['a late breakfast', 'a real buffet, once', 'tacos', 'Thai food off the Strip', 'steak'], [['Grand Canyon West or South Rim', 'two and a half to four and a half hours by car'], ['Zion', 'red walls, under three hours by car']], `The Strip on foot, south to north|36.1126|-115.1767|120|e|Paris, Venice and New York in two miles|Distances lie: it is an hour
Bellagio fountains and conservatory|36.1129|-115.1765|50|e|Water that dances every 15 to 30 minutes|
Red Rock Canyon|36.1352|-115.4270|180|m|Real red mountains, 30 minutes away|k Timed entry from October to May
Fremont Street|36.1706|-115.1440|90|e|The old Vegas under a roof of light|
Hoover Dam|36.0161|-114.7377|150|m|As thick at the bottom as two football fields are long|
Neon Museum|36.1770|-115.1353|70|e|Where old signs go to rest|k Lit at night
A big show|36.1147|-115.1728|120|e|This is what the city does best|k Cheaper from Sunday to Thursday
Seven Magic Mountains|35.8385|-115.2710|60|m|Painted rocks in the desert|
The High Roller|36.1177|-115.1680|45|e|Half an hour over the lights|
The Mob Museum|36.1728|-115.1412|120|a|How it all started, in a real courthouse|r
A pool morning|36.1100|-115.1720|180|m|It is why people stay a third day|
Valley of Fire|36.4410|-114.5150|240|m|Red stone waves, an hour away|Not in summer heat`),
  Chicago: C('chicago', 'United States', 'May to October', 180, 'The Blue Line from O\'Hare takes about 45 minutes.', [['River North', 'walk to most of it'], ['West Loop', 'the best food'], ['Logan Square', 'cheaper, trees and bars']], ['deep dish, once', 'a hot dog without ketchup', 'Italian beef, dipped', 'tavern-style pizza', 'popcorn, half cheese, half caramel'], [['Indiana Dunes', 'sand hills and a lake like a sea, 90 minutes by train']], `Architecture boat tour|41.8885|-87.6230|90|m|The best hour in the city|k Sit on the right side
Millennium Park and the Bean|41.8827|-87.6233|45|m|Early, when the mirror is empty|
Art Institute|41.8796|-87.6237|150|a|Nighthawks and a Sunday in the park|xTue xWed r
Skydeck or 360 Chicago|41.8789|-87.6359|60|e|Four states on a clear day|k
Lakefront Trail|41.8950|-87.6140|80|m|Eighteen miles of beach and skyline|Rent a bike
Chicago Riverwalk|41.8876|-87.6270|60|e|Drinks at the water level|
Lincoln Park Zoo|41.9212|-87.6336|90|a|Free, and the skyline behind the pond|
Wicker Park|41.9088|-87.6796|90|a|Records, coffee, old houses|
A blues club|41.9000|-87.6290|120|e|It was plugged in here|
Wrigley Field|41.9484|-87.6553|180|a|Ivy on the wall, since 1914|k April to September
Field Museum|41.8663|-87.6170|140|a|The biggest T. rex you can meet|r
Chinatown or Pilsen|41.8525|-87.6560|90|a|Murals and lunch|`),
  'New Orleans': C('new orleans|nola', 'United States', 'February to May, October and November', 165, 'About 30 minutes by car from the airport.', [['French Quarter', 'in it, and loud'], ['Marigny', 'music next door, sleep possible'], ['Garden District', 'oaks and the streetcar']], ['beignets', 'gumbo', 'po\'boy', 'crawfish in spring', 'muffuletta'], [['Swamp tour', 'cypress and alligators, under an hour away'], ['Whitney Plantation', 'told from the side of the enslaved, about an hour away']], `French Quarter on foot|29.9584|-90.0644|120|m|Iron balconies and ferns, best before ten|
Frenchmen Street|29.9637|-90.0577|150|e|Three bands on one block, every night|Go here, not Bourbon Street
Café and Jackson Square|29.9574|-90.0629|60|m|Powdered sugar and a brass band|
Garden District and Lafayette Cemetery area|29.9289|-90.0846|90|a|Porches and oak roots|
St. Charles streetcar|29.9480|-90.0720|60|a|Running since 1835|Window seat
National WWII Museum|29.9430|-90.0701|180|a|Among the best museums in the country|r
Steamboat on the Mississippi|29.9555|-90.0620|120|e|Jazz and a paddle wheel|k
City Park|29.9934|-90.0980|100|m|Oaks older than the city, free sculptures|
Magazine Street|29.9230|-90.0900|90|a|Six miles of small shops|
Preservation Hall|29.9582|-90.0654|60|e|No drinks, no talk, only jazz|k
Tremé|29.9640|-90.0680|60|a|Where the music comes from|`),
  Washington: C('washington(?:,? d\\.?c\\.?)?|d\\.?c\\.?', 'United States', 'Late March to June, September and October', 180, 'The metro runs from Reagan airport to the center in 15 minutes.', [['Dupont Circle', 'food and trains'], ['Capitol Hill', 'brick streets, calm'], ['Penn Quarter', 'next to the Mall']], ['half-smoke', 'Ethiopian food', 'crab cake', 'pupusas', 'a market breakfast'], [['Mount Vernon', 'Washington\'s house on the river, 40 minutes'], ['Old Town Alexandria', 'cobbles and a harbor, by metro']], `Lincoln Memorial|38.8893|-77.0502|50|e|At night he has it to himself|
National Mall walk|38.8895|-77.0353|100|m|Two miles of everything you saw in school|Good shoes
National Air and Space Museum|38.8882|-77.0199|120|a|The plane that flew first|k r Free, with a timed pass
African American History and Culture Museum|38.8911|-77.0327|150|m|Start at the bottom floor|k r Free, with a timed pass
US Capitol|38.8899|-77.0091|90|m|Free tour under the dome|k xSun
Library of Congress|38.8887|-77.0047|60|a|The most beautiful room in the city|xSun xMon r
Vietnam and Korean memorials|38.8913|-77.0477|40|e|Names, and soldiers in the grass|
Georgetown|38.9050|-77.0650|100|a|Row houses and a canal|
Tidal Basin and Jefferson Memorial|38.8814|-77.0365|70|m|Cherry trees around the end of March|
National Gallery of Art|38.8913|-77.0199|110|a|The only Leonardo in the Americas|r Free
The Wharf|38.8780|-77.0240|80|e|Boats, fish market, music|
White House from Lafayette Square|38.8977|-77.0365|25|a|Smaller than on television|`),
  Boston: C('boston', 'United States', 'May to October', 210, 'The Silver Line from the airport is free into the city.', [['Back Bay', 'brick, trees, trains'], ['North End', 'Italian, next to the water'], ['Cambridge', 'students and books']], ['clam chowder', 'lobster roll', 'cannoli', 'Boston cream pie', 'oysters'], [['Salem', 'witches and ships, 30 minutes by train'], ['Cape Cod', 'dunes, 90 minutes by ferry to Provincetown']], `Freedom Trail|42.3554|-71.0640|150|m|A red line through the revolution|Start at Boston Common
North End|42.3647|-71.0542|80|e|Dinner, then the line for cannoli|
Public Garden|42.3541|-71.0700|45|m|Swan boats from April to September|
Harvard and Cambridge|42.3744|-71.1169|110|a|The yard, the bookstores|
Isabella Stewart Gardner Museum|42.3382|-71.0992|100|a|Empty frames where the stolen paintings hung|k xTue r
Fenway Park|42.3467|-71.0972|75|a|The oldest ballpark|k
Beacon Hill and Acorn Street|42.3588|-71.0707|50|a|Gas lamps at noon|
Boston Harborwalk and Seaport|42.3520|-71.0450|80|e|Sunset over the boats|
Museum of Fine Arts|42.3394|-71.0940|130|a|Monet by the wall|xTue r
Boston Tea Party ships|42.3522|-71.0513|70|a|Throw the tea yourself|
Bunker Hill Monument|42.3764|-71.0608|50|m|294 steps|
USS Constitution|42.3725|-71.0566|60|a|Still a navy ship, since 1797|xMon`),
  'San Diego': C('san diego', 'United States', 'All year; May and June are often gray', 190, 'Ten minutes from the airport to downtown.', [['Little Italy', 'food and trains'], ['Pacific Beach', 'sand and bars'], ['North Park', 'coffee and beer']], ['fish tacos', 'California burrito', 'craft beer', 'sushi', 'acai bowl'], [['Tijuana', 'another country by tram; take your passport'], ['Julian', 'apple pie in the mountains, an hour by car']], `Balboa Park|32.7341|-117.1446|150|m|Seventeen museums and a Spanish village|
San Diego Zoo|32.7353|-117.1490|240|m|The one others copy|k
La Jolla Cove|32.8503|-117.2730|100|m|Sea lions sleeping on the steps|
Torrey Pines|32.9200|-117.2530|120|m|Cliffs, pines, and a beach below|Parking fills by ten
USS Midway|32.7137|-117.1751|150|a|An aircraft carrier with veterans as guides|r
Sunset Cliffs|32.7200|-117.2560|60|e|The name is the plan|
Coronado beach and hotel|32.6809|-117.1784|110|a|White sand, red roofs|Go over by ferry
Old Town|32.7549|-117.1977|70|a|Where California began|
Gaslamp Quarter|32.7114|-117.1601|80|e|Old lamps, late dinners|
Mission Beach boardwalk|32.7700|-117.2520|80|a|A wooden roller coaster by the sea|
Cabrillo National Monument|32.6735|-117.2425|80|a|The whole harbor, whales in winter|
Liberty Public Market|32.7410|-117.2110|60|a|Lunch in an old navy base|r`),
  Nashville: C('nashville', 'United States', 'April to June, September and October', 180, 'About 15 minutes by car from the airport.', [['Downtown', 'in the noise'], ['East Nashville', 'food and porches'], ['The Gulch', 'between both']], ['hot chicken', 'meat and three', 'biscuits', 'barbecue', 'goo goo cluster'], [['Franklin', 'an old main street, 30 minutes'], ['Jack Daniel\'s in Lynchburg', 'about 90 minutes']], `Broadway honky tonks|36.1612|-86.7775|120|e|Four floors, four bands, no cover|Best between two and six in the afternoon, too
Ryman Auditorium|36.1612|-86.7785|80|m|The mother church of country|k See a show if you can
Country Music Hall of Fame|36.1583|-86.7761|130|a|Elvis's car is inside|r
Grand Ole Opry|36.2069|-86.6920|150|e|Live on the radio since 1925|k
Centennial Park and the Parthenon|36.1497|-86.8133|70|m|A full copy, with the statue|
East Nashville|36.1770|-86.7500|90|a|Vintage, coffee, murals|
12 South|36.1230|-86.7900|70|a|Short street, good shops|
Bluebird Cafe|36.1021|-86.8166|120|e|The writers sing their own songs|k Sells out in minutes
National Museum of African American Music|36.1615|-86.7790|100|a|Where all of it started|r
Pedestrian bridge|36.1620|-86.7720|30|e|The skyline picture|
Cheekwood|36.0870|-86.8720|110|m|Gardens and a mansion|k xMon`),
  Austin: C('austin', 'United States', 'March to May, October and November', 185, 'About 20 minutes by car from the airport.', [['South Congress', 'walkable and fun'], ['East Austin', 'food and bars'], ['Downtown', 'by the lake']], ['brisket', 'breakfast tacos', 'queso', 'a food truck dinner', 'kolaches on the road'], [['Fredericksburg', 'wine and peaches, 90 minutes'], ['San Antonio', 'the Alamo and the river, 80 minutes']], `Barton Springs Pool|30.2640|-97.7713|120|a|A natural pool, the same cold all year|Closed some Thursdays for cleaning
South Congress Avenue|30.2490|-97.7495|90|a|Boots, hats, murals|
Texas State Capitol|30.2747|-97.7404|60|m|Taller than the one in Washington, and free|
Lady Bird Lake|30.2620|-97.7480|100|m|Rent a kayak|
The bats under Congress Bridge|30.2617|-97.7450|45|e|A million of them fly out at dusk|March to October
Zilker Park|30.2670|-97.7730|80|m|Where the city plays|
Rainey Street|30.2590|-97.7386|90|e|Houses that became bars|
A live show on Red River|30.2670|-97.7360|120|e|Any night of the week|
Mount Bonnell|30.3209|-97.7734|45|e|99 steps to the sunset|
Blanton Museum and Ellsworth Kelly's Austin|30.2809|-97.7374|80|a|A building made of colored light|xMon r
East Austin food trucks|30.2620|-97.7230|80|e|Dinner from three windows|
McKinney Falls|30.1810|-97.7220|120|m|Swim in a creek, 20 minutes away|`),
  Cancun: C('canc[uú]n|tulum|playa del carmen|riviera maya|yucat[aá]n', 'Mexico', 'December to April; hurricanes are possible from August to October', 150, 'Buses run from the airport to the hotel zone and to Playa del Carmen.', [['Hotel Zone', 'the beach is the plan'], ['Playa del Carmen', 'walkable, in the middle'], ['Isla Mujeres', 'golf carts and calm']], ['cochinita pibil', 'tacos al pastor', 'panuchos', 'aguachile', 'marquesitas from a cart'], [['Chichén Itzá', 'the great pyramid, about two and a half hours; be there at opening'], ['Valladolid', 'a colonial town with a cenote in the middle']], `Hotel Zone beach, Playa Delfines|21.0610|-86.7780|150|m|The wide one, with the sign and no hotel in front|
Isla Mujeres|21.2570|-86.7480|300|m|Twenty minutes by ferry, water like glass|Playa Norte
Tulum ruins|20.2145|-87.4290|110|m|The only Maya city on a cliff over the sea|At eight, before the buses
A cenote|20.3050|-87.3800|120|a|A cave full of clear fresh water|Rinse off sunscreen first
Chichén Itzá|20.6843|-88.5678|300|m|The snake of shadow on the stairs|k Leave before seven
Snorkel the reef at Puerto Morelos|20.8530|-86.8750|150|m|The second largest reef in the world|
Playa del Carmen, Quinta Avenida|20.6280|-87.0730|90|e|The evening walk|
Cobá|20.4947|-87.7361|150|m|Cycle between pyramids in the jungle|
Cancún market 28 and Parque de las Palapas|21.1620|-86.8270|90|e|Where the town eats|
MUSA underwater museum|21.1990|-86.7150|120|m|Statues that became a reef|
Xcaret or a day at the pool|20.5800|-87.1190|360|m|One big easy day|k`),
  'Mexico City': C('mexico city|cdmx|ciudad de m[eé]xico', 'Mexico', 'March to May, October and November', 100, 'About 30 to 50 minutes by car from the airport.', [['Roma Norte', 'food, trees, easy walks'], ['Condesa', 'parks and cafes'], ['Centro Histórico', 'in the history, quiet at night']], ['tacos al pastor', 'chilaquiles', 'tlacoyos from a street griddle', 'churros', 'pulque, once'], [['Teotihuacán', 'the pyramids, an hour by bus; at opening'], ['Puebla', 'tiles and mole, two hours by bus']], `Teotihuacán|19.6925|-98.8438|240|m|A city of 100,000 whose name nobody knows|First bus
Anthropology Museum|19.4260|-99.1863|170|a|The Sun Stone, and a roof on one column|xMon r
Zócalo, Cathedral and Templo Mayor|19.4326|-99.1332|120|m|An Aztec temple under a Spanish square|xMon
Frida Kahlo's Blue House|19.3551|-99.1626|80|m|Her bed, her paint, her garden|k xMon
Chapultepec Park and Castle|19.4204|-99.1819|130|a|The only royal castle in North America|xMon
Palacio de Bellas Artes|19.4352|-99.1412|70|a|Rivera's murals|xMon r
Roma and Condesa|19.4150|-99.1650|100|e|Art deco, dogs, dinner|
Coyoacán|19.3500|-99.1620|90|a|A village the city swallowed|
Xochimilco|19.2570|-99.1030|180|a|Painted boats with a band|Go as a group
Lucha libre at Arena México|19.4247|-99.1524|120|e|Masks and flying men|Tuesday, Friday, Sunday
Soumaya Museum|19.4407|-99.2047|70|a|A silver twist, free|r`),
  Honolulu: C('honolulu|hawaii|oahu|waikiki|maui', 'United States', 'April to June, September to November', 260, 'Waikiki is 20 to 40 minutes from the airport.', [['Waikiki', 'beach at the door'], ['Kaimuki', 'food, local'], ['North Shore', 'slow and green']], ['poke by the pound', 'plate lunch', 'shave ice', 'malasadas', 'garlic shrimp'], [['North Shore', 'big waves in winter, turtles in summer'], ['Kualoa', 'the valley from the films']], `Diamond Head|21.2620|-157.8060|120|m|Up through a tunnel to the whole coast|k Gate opens at six
Hanauma Bay|21.2690|-157.6938|180|m|Snorkel inside an old crater|k xMon xTue
Pearl Harbor and the USS Arizona|21.3649|-157.9500|180|m|Oil still rises from the ship|k No bags allowed
Waikiki Beach and a surf lesson|21.2760|-157.8270|120|m|Long soft waves, made for the first time|
North Shore, Haleiwa|21.5930|-158.1030|240|a|Food trucks, turtles, Pipeline|
Lanikai Beach and the Pillbox hike|21.3925|-157.7150|150|m|Two small islands in front of blue|Sunrise
Manoa Falls|21.3330|-157.8010|100|m|Rain forest 15 minutes from the towers|Mud
Nuʻuanu Pali Lookout|21.3670|-157.7930|30|a|Wind you can lean on|
Iolani Palace|21.3067|-157.8588|80|a|The only royal palace in the country|k xSun xMon
Sunset at Ala Moana Beach|21.2900|-157.8480|60|e|Where the locals watch it|
Kualoa Ranch valley|21.5200|-157.8370|180|a|Jurassic Park was filmed here|k`),
  Dubai: C('dubai', 'United Arab Emirates', 'November to March', 190, 'The metro runs from the airport to the center in about 25 minutes.', [['Downtown', 'the tower and the fountain'], ['Marina', 'beach and walks'], ['Deira or Al Fahidi', 'old, cheaper, better food']], ['shawarma', 'karak tea', 'machboos', 'luqaimat', 'Friday brunch'], [['Abu Dhabi', 'the white mosque, 90 minutes'], ['Hatta', 'mountains and a dam, 90 minutes']], `Burj Khalifa|25.1972|55.2744|90|e|The tallest thing people ever built|k Cheaper in the morning, better at sunset
Dubai Fountain|25.1954|55.2748|40|e|Water as high as a tower, to music|Check that it is running
Al Fahidi old quarter|25.2637|55.3000|70|m|Wind towers, the first air conditioning|
Abra across the Creek|25.2650|55.2960|20|m|A wooden boat for a coin|
Gold and spice souks|25.2690|55.2970|80|a|Smell, shine, haggle|
Desert at sunset|24.9860|55.4700|300|e|Dunes, and more stars than lights|k
Jumeirah public beach|25.1410|55.1850|120|m|The sail-shaped hotel behind you|
Dubai Mall aquarium|25.1974|55.2796|70|a|Sharks between the shops|r
Dubai Marina walk|25.0800|55.1400|80|e|Towers and yachts|
The Frame|25.2350|55.3003|60|a|Old city on one side, new on the other|
Museum of the Future|25.2190|55.2820|110|a|A ring without a front|k r`),
  Seattle: C('seattle', 'United States', 'June to September', 195, 'Light rail from the airport takes about 40 minutes.', [['Belltown', 'between market and Needle'], ['Capitol Hill', 'nights and coffee'], ['Ballard', 'boats and beer']], ['salmon', 'oysters', 'a teriyaki plate', 'coffee', 'piroshky from the market'], [['Mount Rainier', 'two hours by car, flowers in July'], ['Bainbridge Island', '35 minutes by ferry']], `Pike Place Market|47.6097|-122.3422|90|m|Flying fish, and the lower floors nobody visits|Before ten
Space Needle|47.6205|-122.3493|60|e|A glass floor that turns|k
Chihuly Garden and Glass|47.6206|-122.3505|70|a|Glass that grows like plants|k r
Kerry Park|47.6295|-122.3600|25|e|The picture, with the mountain on clear days|
Ferry to Bainbridge|47.6026|-122.3393|150|a|The skyline from the water for a few dollars|
Museum of Pop Culture|47.6215|-122.3481|110|a|Guitars, horror, science fiction|r
Ballard Locks|47.6655|-122.3972|60|a|Boats go up, salmon too, in summer|
Discovery Park|47.6573|-122.4066|110|m|Cliffs and a lighthouse|
Pioneer Square underground|47.6020|-122.3340|80|a|The first city is one floor down|k r
Capitol Hill|47.6230|-122.3200|90|e|Books and bars|
Alki Beach|47.5790|-122.4100|70|e|The whole skyline over the bay|Water taxi`),
  Orlando: C('orlando|disney ?world|walt disney world|universal orlando', 'United States', 'January, early February, late April, May, September', 230, 'Most hotels are 20 to 30 minutes by car from the airport.', [['Lake Buena Vista', 'Disney'], ['International Drive', 'Universal, no car needed'], ['Winter Park', 'quiet and green']], ['a giant turkey leg', 'Cuban sandwich', 'key lime pie', 'Vietnamese in Mills 50', 'oranges'], [['Kennedy Space Center', 'real rockets, under an hour'], ['Crystal River', 'swim near manatees in winter, 90 minutes']], `Magic Kingdom|28.4177|-81.5812|540|m|Be there 45 minutes before it opens|k Big rides first, parade later
Universal Islands of Adventure|28.4717|-81.4714|480|m|Hogsmeade, and the best coasters|k
EPCOT|28.3747|-81.5494|480|m|Eat around the world in the evening|k
Kennedy Space Center|28.5233|-80.6819|360|m|A real shuttle, still dusty from space|k
Animal Kingdom|28.3597|-81.5913|420|m|Safari first thing, the animals are awake|k
Disney's Hollywood Studios|28.3575|-81.5583|480|m|Star Wars, and the Tower of Terror|k
Wekiwa Springs|28.7119|-81.4600|180|m|Clear water, 72 degrees all year|Gate closes when full
Winter Park boat tour|28.5980|-81.3480|80|a|Canals, villas, herons|
Disney Springs|28.3710|-81.5190|120|e|Lights and dinner, no ticket|
ICON Park wheel|28.4432|-81.4684|60|e|The fireworks of every park at once|`),
};
