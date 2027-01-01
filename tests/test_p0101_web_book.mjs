// THE WORLD BOOK (tools/web_public/jarvis/web/book.js): questions with the word the answer must hold,
// and sentences that are none of the book's business. Offline, reads the tables from disk:
//   node tests/test_p0101_web_book.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'tools', 'web_public', 'jarvis', 'web');
const { createBook } = await import(path.join(root, 'book.js'));
const opened = [];
const load = async (name) => { opened.push(name); return JSON.parse(fs.readFileSync(path.join(root, 'book', `${name}.json`), 'utf8')); };
const now = () => new Date(2027, 0, 1, 13, 0);
const book = createBook({ load, now });

const ASK = `
who is the pope | Leo XIV
who wrote the hunger games | Suzanne Collins
who is in titanic | Leonardo DiCaprio (and|,) Kate Winslet|Leonardo DiCaprio, Kate Winslet
who invented the iphone | Apple
what is albert einstein known for | relativity
what is vladimir putin known for | President
what countries border japan | No country
what countries border france | 8 neighbors
what countries border china | Laos, Tajikistan, Vietnam
where is japan | Asia
where is greenland | Kingdom of Denmark
who founded netflix | Reed Hastings
when was netflix founded | 1997
where do the texas rangers play | Globe Life Field
where do the bills play | Highmark
where do the nationals play | Nationals Park
where does real madrid play | Bernab
when did covid start | December 2019
how many died in 9/11 | 2,977
when did 9/11 happen | They took place
when was the treaty of versailles signed | June 28, 1919
who won best picture in 1998 | Titanic
who designed the statue of liberty | Bartholdi
who sings levitating | Dua Lipa
who sings respect | Aretha Franklin
who sings dancing queen | ABBA
who sings my heart will go on | Celine Dion
who sings ring of fire | Johnny Cash
who wrote frankenstein | Mary Shelley
who wrote atomic habits | James Clear
who wrote verity | Colleen Hoover
how tall is tom hanks | 6 feet
how tall is the eiffel tower | 1,0\\d\\d feet
how tall is michael jordan | 6 feet 6
how tall is lebron james | 6 feet [89]
how tall is mount everest | 29,0\\d\\d feet
how high is kilimanjaro | 19,3\\d\\d feet
how tall is the burj khalifa | 2,7\\d\\d feet
whats the height of the statue of liberty | (151|305|30[0-9]|15\\d) feet
how high is denver | 5,\\d\\d\\d feet
whats the elevation of denver | 5,\\d\\d\\d feet
how old is tom hanks | is 70
how old was elvis when he died | 42
how old is the eiffel tower | 13\\d years
how old is denzel washington | is 72
how old would marilyn monroe be today | 100
when was albert einstein born | March 14, 1879
when is taylor swifts birthday | December 13, 1989
what year was abraham lincoln born | 1809
where was barack obama born | Honolulu|Hawaii
where is arnold schwarzenegger from | Austria|Thal
when did martin luther king die | April 4, 1968
when was john f kennedy assassinated | November 22, 1963
what year did mozart die | 1791
when did julius caesar die | March 15, 44 BC
is tom hanks still alive | Yes
is elvis dead | Yes
is keanu reeves alive | Yes
whos married to beyonce | Jay-Z
who is tom hanks married to | Rita Wilson
who was john lennon married to | Yoko Ono
how many kids does elon musk have | child
what is lady gagas real name | Germanotta
what is denzel washington known for | known
what does stephen king do for a living | writer|novelist|author
who is tom hanks | actor
who was nikola tesla | inventor|engineer
who is serena williams | tennis
who was cleopatra | Egypt
what nationality is rihanna | Barbados
whats the capital of australia | Canberra.*Sydney
what is the capital of france | Paris
whats the capital of texas | Austin
capital of japan | Tokyo
whats the capital of georgia | Atlanta|Tbilisi
what is the capital of england | London
is sydney the capital of australia | No.*Canberra
is paris the capital of france | Yes
what country is oslo the capital of | Norway
how many people live in tokyo | million
whats the population of the united states | 3[34]\\d million
how many people live in new york city | 8\\.\\d+ million
what is the population of india | 1\\.4\\d+ billion
how many people live in wyoming | 5\\d\\d,000
how big is texas | 26\\d,000 square miles
how big is france | square miles
what is the area of alaska | 66\\d,000
whats the currency of japan | yen
what money do they use in mexico | peso
what currency does england use | pound
what language do they speak in brazil | Portuguese
what languages are spoken in switzerland | German
what continent is egypt in | Africa
is spain in europe | Yes
who is the president of france | Macron.*as of
who is the president of the united states | Trump.*as of
who is the president | Trump
who is the prime minister of canada | Carney
who is the king of england | Charles
who is the chancellor of germany | Merz
who is the king of spain | Felipe
what is the life expectancy in japan | 8\\d years
what is the country code for france | \\+33
what countries border germany | France.*9 neighbors|9 neighbors
what states border texas | Oklahoma
does france border spain | Yes
does texas border california | No
whats the highest point in france | Mont Blanc
whats the biggest city in canada | Toronto
whats the biggest city in the us | New York
what is the largest city in texas | Houston
when did texas become a state | 1845
what number state is hawaii | 50th
whats the nickname of florida | Sunshine
which state is the lone star state | Texas
what was the first state | Delaware
what side of the road do they drive on in japan | left
what is the gdp of germany | trillion
what country is barcelona in | Spain
where is the eiffel tower | Paris
where is machu picchu | Peru
what state is chicago in | Illinois
where is mount rushmore | South Dakota
how long is the nile | 4,1\\d\\d miles
how long is the mississippi river | 2,3\\d\\d miles
where does the danube end | Black Sea
what countries does the danube flow through | Austria|10 countries|countries
how deep is lake superior | 1,3\\d\\d feet
how deep is the pacific ocean | feet deep
how big is greenland | 8\\d\\d,000 square miles
how long is the golden gate bridge | 8,9\\d\\d feet|miles
when was the eiffel tower built | 18[89]\\d
who designed the sagrada familia | Gaud
when was the empire state building built | 193\\d
how many floors does the empire state building have | 10\\d
who directed jaws | Steven Spielberg
who directed titanic | James Cameron
who directed pulp fiction | Tarantino
who is in the godfather | Brando|Pacino
who starred in forrest gump | Tom Hanks
was tom hanks in forrest gump | Yes
when did jaws come out | 1975
what year did the matrix come out | 1999
when was star wars released | 1977
how long is the movie titanic | 3 hours
how much money did avatar make | billion
who wrote hamlet | Shakespeare
who wrote 1984 | Orwell
who wrote to kill a mockingbird | Harper Lee
who wrote harry potter | Rowling
when was moby dick published | 1851
who sang billie jean | Michael Jackson
who sang i will always love you | Dolly Parton|Whitney
who sang bohemian rhapsody | Queen
when did thriller come out | 198[23]
who painted the starry night | van Gogh
who painted the mona lisa | Leonardo
where is the mona lisa | Louvre
who painted guernica | Picasso
how many seasons does breaking bad have | 5 seasons
who created the simpsons | Groening
when did friends start | 1994
when did seinfeld end | 1998
who made minecraft | Mojang|Persson
what movie won best picture in 1998 | Titanic
whats the symbol for gold | Au
what is the chemical symbol for iron | Fe
what is the atomic number of carbon | 6 is
what is the melting point of gold | 1,94\\d degrees
what element is number 79 | Gold
how many elements are there | 118
who invented the telephone | Bell
who invented the light bulb | Edison
who discovered penicillin | Fleming
when was the telephone invented | 1876
who invented basketball | Naismith
how far is mars from the sun | 142 million
how far away is the moon | 238,900
how big is jupiter | 86,\\d\\d\\d miles
how many moons does mars have | 2
how long is a year on mars | 687
how many planets are there | eight
whats the gravity on the moon | 0\\.17
who founded nike | Phil Knight|Bowerman
who founded microsoft | Bill Gates
when was apple founded | 1976
where is google based | Mountain View
who is the ceo of microsoft | Nadella
who owns instagram | Meta
what year did the titanic sink | 1912
when did world war 2 end | 1945
when did ww2 start | 1939
when was the battle of hastings | 1066
how long did the american civil war last | 4 years
when was harvard founded | 1636
where do the lakers play | Crypto
what sport do the yankees play | baseball
how long do elephants live | 60 to 70
how fast is a cheetah | 65
how much does a blue whale weigh | tons
what is the lifespan of a dog | 10 to 13
which is bigger france or texas | Texas
which is bigger russia or canada | Russia
is lebron taller than jordan | Yes
is the eiffel tower taller than the empire state building | No
who is older tom hanks or tom cruise | Tom Hanks
whats longer the nile or the mississippi | Nile
which is farther north paris or new york | Paris
which has more people california or texas | California
is alaska bigger than texas | Yes
how much bigger is texas than florida | times
how far is paris from london | 2\\d\\d miles
how far is it from new york to los angeles | 2,[45]00 miles
whats the longest river in africa | Nile
tallest mountain in the us | Denali
what is the tallest mountain in the world | Everest
whats the biggest country in the world | Russia
what is the smallest country in the world | Vatican
what is the second biggest country in the world | Canada
whats the biggest state | Alaska
whats the smallest state | Rhode Island
what is the most populated country | India
what is the biggest country in africa | Algeria
what is the biggest planet | Jupiter
what is the smallest planet | Mercury
what is the deepest lake in the world | Baikal
what is the biggest island in the world | Greenland
what is the tallest building in the world | Burj Khalifa
what is the fastest animal in the world | falcon
what is the fastest land animal | cheetah
what is the biggest animal | blue whale
what is the highest grossing movie of all time | Avatar
what is the biggest ocean | Pacific
how many countries are there in africa | 54
how many countries are there | 195
how many states are there | 50
who was the first president | Washington
who was the 16th president | Lincoln
who was president in 1963 | Kennedy
who was president after lincoln | Andrew Johnson
when was obama president | 2009
hey jarvis can you tell me how tall tom hanks is | 6 feet
do you know who painted guernica | Picasso
`.trim().split('\n').map((l) => l.split(/ \| /));

const NOT = `
what is atlas
who is the greatest
who coaches the jets
who is the coach of the yankees
who is the ceo of honda
who invented tasmania
does france border brazil
who is the richest man in the world
when was lincoln shot
who sings silent night
how old is my sister
who is nora
what is the plan today
how tall is dave
remind me to call paris
how is the nq doing
who won the capital of france
whats the weather in london
how old is mike
who is dave
where is my phone
what is on my calendar
how much money did i make today
whats my balance
call mom
text john i am late
how are you
what time is it in tokyo
who is calling
play thriller
turn off the lights
what should i eat tonight
when is my flight to rome
how do i get to boston
is it going to rain in chicago
what is the score of the lakers game
who won the game last night
how tall is the guy from work
who is the best president
what did tom hanks say yesterday
why is the sky blue
whats the price of gold
what is the stock price of apple
how old is jordan
when is the next trade
how far is the gym
how long is the meeting
what is the capital of nowhere
who directed the meeting
who is the president of nora
how many people are coming tonight
which is bigger my house or yours
how long does it take to fly to paris
what are the news in france
how do you spell mississippi
set a timer for ten minutes
is dave older than mike
who wrote the email
whats the best restaurant in new york
how many people live in my building
`.trim().split('\n');

let bad = 0;
const t0 = Date.now();
const fail = (m) => { bad++; console.log('FAIL ' + m); };
for (const [q, want] of ASK) {
  const r = await book.ask(q);
  if (!r) { fail(`${q} -> nothing, wanted ${want}`); continue; }
  if (!new RegExp(want, 'i').test(r.text)) fail(`${q} -> ${r.text}   wanted ${want}`);
  if (/\u2014|\u2013|!|undefined|NaN|null|\[object|\bsir\b/i.test(r.text) || / {2}/.test(r.text)) fail(`style: ${q} -> ${r.text}`);
  if (r.kind !== 'book' || !r.say || !/^(World book on this phone, mostly Wikidata, [A-Z][a-z]+ \d+, 20\d\d|General knowledge, not looked up)$/.test(r.from) || !(r.x > 0 && r.x <= 1) || !r.subject) fail(`shape: ${q} -> ${JSON.stringify(r)}`);
  for (const l of r.links) if (!/^https:\/\/www\.wikidata\.org\/wiki\/Q\d+$/.test(l.href) || !l.label) fail(`link: ${q} -> ${JSON.stringify(l)}`);
}
for (const q of NOT) {
  const r = await book.ask(q);
  if (r) fail(`${q} -> should be nothing, got: ${r.text}`);
}
// only the table that is needed is opened
opened.length = 0;
const fresh = createBook({ load, now });
await fresh.ask('whats the capital of peru');
if (opened.join() !== 'places') fail(`one question about a place opened ${opened.join()}`);
opened.length = 0;
await createBook({ load, now }).ask('good morning how did you sleep');
if (opened.length) fail('small talk opened a table');
// the day moves on
const later = createBook({ load, now: () => new Date(2027, 6, 10) });
if (!/is 71/.test((await later.ask('how old is tom hanks')).text)) fail('age does not move with the day');
const hit = await book.find('paris', ['city']);
if (!hit.length || hit[0].n !== 'Paris' || hit[0].c !== 'France') fail('find paris: ' + JSON.stringify(hit[0]));
// what an iPhone with Safari 16 cannot read, and what has no place in the file
const src = fs.readFileSync(path.join(root, 'book.js'), 'utf8');
if (/\(\?<[=!]/.test(src)) fail('a look behind in a pattern');
if (/\bdocument\.|\bwindow\.|localStorage/.test(src)) fail('the reader touches the page');
let total = 0;
for (const f of ['people', 'places', 'works', 'things']) {
  const text = fs.readFileSync(path.join(root, 'book', `${f}.json`), 'utf8');
  total += Buffer.byteLength(text);
  const d = JSON.parse(text);
  if (!/^20\d\d-\d\d-\d\d$/.test(d.read)) fail(`${f}: no day of reading`);
  for (const [k, t] of Object.entries(d.kinds)) if (!t.r.length) fail(`${f}: no ${k}`);
}
if (total > 2900000) fail(`the book is ${total} bytes`);
console.log(`${ASK.length} questions, ${NOT.length} that must be nothing, ${bad} wrong, ${Date.now() - t0} ms, ${(total / 1e6).toFixed(2)} MB`);
process.exit(bad ? 1 : 0);
