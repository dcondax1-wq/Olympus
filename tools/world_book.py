#!/usr/bin/env python3
"""THE WORLD BOOK: a fact table for JARVIS that lives on the phone.

Reads Wikidata (CC0) through its public query service and writes four small
tables to tools/web_public/jarvis/web/book/ (people, places, works, things).
The reader is tools/web_public/jarvis/web/book.js.

    python tools/world_book.py fetch     ask Wikidata (only what is not saved yet)
    python tools/world_book.py build     write the tables from the saved answers
    python tools/world_book.py all       both

Every raw answer is kept in the cache folder (BOOK_CACHE), so a second build
asks nothing again. One question at a time, two seconds between, Retry-After
honoured.
"""
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'tools' / 'web_public' / 'jarvis' / 'web' / 'book'
CACHE = Path(os.environ.get('BOOK_CACHE') or ROOT / '.cache' / 'wdqs')
URL = 'https://query.wikidata.org/sparql?format=json'
PAUSE = 2.0
OFFLINE = False
_last = [0.0]


# ---------------------------------------------------------------- asking

def ask(tag, sparql):
    """One question to the query service; the answer is saved and reused."""
    key = hashlib.sha1(sparql.encode()).hexdigest()[:10]
    path = CACHE / f'{tag}-{key}.json'
    if path.exists():
        return rows(json.loads(path.read_text()))
    if OFFLINE:
        print(f'  not saved yet: {tag}', file=sys.stderr)
        return []
    CACHE.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        wait = PAUSE - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        head = CACHE / '_headers.txt'
        t0 = time.time()
        p = subprocess.run(
            ['curl', '-s', '-m', '100', '-D', str(head), '-w', '%{http_code}', '-o', str(path) + '.part', URL,
             '--data-urlencode', 'query@-'], input=sparql.encode(), capture_output=True)
        _last[0] = time.time()
        code = p.stdout.decode().strip()
        if code == '200':
            try:
                data = json.loads(Path(str(path) + '.part').read_text())
            except ValueError:
                print(f'  {tag}: cut short, once more', flush=True)   # the service timed out in the middle
                continue
            os.replace(str(path) + '.part', path)
            got = rows(data)
            print(f'  {tag}: {len(got)} rows, {time.time() - t0:.1f} s', flush=True)
            return got
        m = re.search(r'(?im)^retry-after:\s*(\d+)', head.read_text() if head.exists() else '')
        rest = int(m.group(1)) + 1 if m else 15 * (attempt + 1)
        print(f'  {tag}: answer {code}, waiting {rest} s', flush=True)
        if code == '500' and attempt >= 1:
            break                                                  # too big a question; asking again does not help
        time.sleep(rest)
    print(f'  {tag}: GIVEN UP', flush=True)
    return []


def rows(data):
    out = []
    for b in data['results']['bindings']:
        r = {}
        for k, v in b.items():
            val = v['value']
            if val.startswith('http://www.wikidata.org/entity/'):
                val = val[31:]
            elif val.startswith('http://www.wikidata.org/prop/'):
                val = val.rsplit('/', 1)[1]
            r[k] = val
        out.append(r)
    return out


def chunks(ids, n):
    ids = sorted(set(ids), key=lambda q: int(q[1:]))
    for i in range(0, len(ids), n):
        yield i // n, ids[i:i + n]


def val(ids):
    return ' '.join('wd:' + i for i in ids)


# ---------------------------------------------------------------- the questions we ask

def popular(tag, where, lo, hi=None):
    """{qid: sitelinks} of everything that fits `where` and is known well enough."""
    top = f' && ?s<{hi}' if hi else ''
    got = ask(tag, 'SELECT DISTINCT ?x ?s WHERE { ?x wikibase:sitelinks ?s . hint:Prior hint:rangeSafe true . '
                   f'FILTER(?s>={lo}{top}) {where} }}')
    return {r['x']: int(r['s']) for r in got if re.fullmatch(r'Q\d+', r['x'])}


def a(*classes):
    return 'VALUES ?c { ' + val(classes) + ' } ?x wdt:P31 ?c .'


def under(cls):
    return f'?x wdt:P31/wdt:P279* wd:{cls} .'


def names(tag, ids, n=1500, desc=True):
    out = {}
    for i, part in chunks(ids, n):
        d = 'OPTIONAL { ?x schema:description ?d FILTER(LANG(?d)="en") }' if desc else ''
        for r in ask(f'{tag}-n{i}', f'SELECT ?x ?l ?d ?s WHERE {{ VALUES ?x {{ {val(part)} }} ?x rdfs:label ?l FILTER(LANG(?l)="en") '
                                    f'?x wikibase:sitelinks ?s . {d} }}'):
            out.setdefault(r['x'], (r['l'], r.get('d', ''), int(r['s'])))
    return out


def aliases(tag, ids, n=1500):
    out = defaultdict(list)
    for i, part in chunks(ids, n):
        for r in ask(f'{tag}-k{i}', f'SELECT ?x ?k WHERE {{ VALUES ?x {{ {val(part)} }} ?x skos:altLabel ?k FILTER(LANG(?k)="en") }}'):
            out[r['x']].append(r['k'])
    return out


def links(tag, ids, props, n=800, pop=False):
    """{qid: {P: [(value qid or literal, label, sitelinks)]}} of the best-rank values."""
    out = defaultdict(lambda: defaultdict(list))
    extra = 'OPTIONAL { ?v wikibase:sitelinks ?n }' if pop else ''
    pv = ' '.join('wdt:' + p for p in props)
    for i, part in chunks(ids, n):
        for r in ask(f'{tag}-l{i}', f'SELECT ?x ?p ?v ?l ?n WHERE {{ VALUES ?x {{ {val(part)} }} VALUES ?p {{ {pv} }} ?x ?p ?v . '
                                    f'OPTIONAL {{ ?v rdfs:label ?l FILTER(LANG(?l)="en") }} {extra} }}'):
            out[r['x']][r['p']].append((r['v'], r.get('l', ''), int(r.get('n', 0))))
    return out


def dates(tag, ids, props, n=1000):
    """{qid: {P: [day]}}; day = [y, m, d] as precise as it is known, in the calendar of its time."""
    out = defaultdict(lambda: defaultdict(list))
    pv = ' '.join(f'(p:{p} psv:{p})' for p in props)
    for i, part in chunks(ids, n):
        for r in ask(f'{tag}-d{i}', f'SELECT ?x ?p ?t ?r ?c WHERE {{ VALUES ?x {{ {val(part)} }} VALUES (?p ?q) {{ {pv} }} ?x ?p ?st . '
                                    '?st a wikibase:BestRank ; ?q ?n . ?n wikibase:timeValue ?t ; wikibase:timePrecision ?r ; '
                                    'wikibase:timeCalendarModel ?c }'):
            day = when(r.get('t'), r.get('r'), r.get('c'))
            if day and day not in out[r['x']][r['p']]:
                out[r['x']][r['p']].append(day)
    return out


def amounts(tag, ids, props, n=1000, si=True):
    """{qid: {P: [(amount, unit, year it was measured)]}}; si = in metres, kilograms, seconds."""
    out = defaultdict(lambda: defaultdict(list))
    k = 'psn' if si else 'psv'
    pv = ' '.join(f'(p:{p} {k}:{p})' for p in props)
    for i, part in chunks(ids, n):
        for r in ask(f'{tag}-{"a" if si else "u"}{i}',
                     f'SELECT ?x ?p ?a ?u ?w WHERE {{ VALUES ?x {{ {val(part)} }} VALUES (?p ?q) {{ {pv} }} ?x ?p ?st . '
                     '?st a wikibase:BestRank ; ?q ?n . ?n wikibase:quantityAmount ?a ; wikibase:quantityUnit ?u . '
                     'OPTIONAL { ?st pq:P585 ?w } }'):
            out[r['x']][r['p']].append((float(r['a']), r['u'], (r.get('w') or '')[:4]))
    return out


def terms(tag, ids, prop, n=800, more=''):
    """Statements that begin and end: [(value, label, begin, end, value's own end)]."""
    out = defaultdict(list)
    for i, part in chunks(ids, n):
        for r in ask(f'{tag}-t{i}', f'SELECT ?x ?v ?l ?b ?e ?z ?rk WHERE {{ VALUES ?x {{ {val(part)} }} ?x p:{prop} ?st . ?st ps:{prop} ?v ; wikibase:rank ?rk . '
                                    'OPTIONAL { ?st pq:P580 ?b } OPTIONAL { ?st pq:P582 ?e } OPTIONAL { ?v wdt:P570 ?z } '
                                    f'OPTIONAL {{ ?v rdfs:label ?l FILTER(LANG(?l)="en") }} {more} }}'):
            if 'Deprecated' in r.get('rk', ''):
                continue
            out[r['x']].append(r)
    return out


def coords(tag, ids, n=1500):
    out = {}
    for i, part in chunks(ids, n):
        for r in ask(f'{tag}-c{i}', f'SELECT ?x ?c WHERE {{ VALUES ?x {{ {val(part)} }} ?x wdt:P625 ?c }}'):
            m = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', r['c'])
            if m:
                out.setdefault(r['x'], (round(float(m.group(2)), 2), round(float(m.group(1)), 2)))
    return out


def when(t, prec, cal):
    """Wikidata's time to [y], [y, m] or [y, m, d]; old dates go back to the calendar of their time."""
    m = re.match(r'(-?)(\d+)-(\d\d)-(\d\d)', t or '')
    if not m:
        return None
    prec = int(prec)
    if prec < 9:
        return None
    y, mo, d = int(m.group(2)), int(m.group(3)), int(m.group(4))
    if m.group(1):
        y = -y                              # year 0 is 1 BC in this format
    if prec >= 11 and cal and cal.endswith('Q1985786'):
        y, mo, d = julian(y, mo, d)
    if y <= 0:
        y -= 1                              # -44 = 44 BC
    return [y] if prec == 9 else [y, mo] if prec == 10 else [y, mo, d]


def julian(y, m, d):
    """Proleptic Gregorian to Julian."""
    k = (14 - m) // 12
    yy, mm = y + 4800 - k, m + 12 * k - 3
    jd = d + (153 * mm + 2) // 5 + 365 * yy + yy // 4 - yy // 100 + yy // 400 - 32045
    c = jd + 32082
    dd = (4 * c + 3) // 1461
    e = c - 1461 * dd // 4
    mm = (5 * e + 2) // 153
    return dd - 4800 + mm // 10, mm + 3 - 12 * (mm // 10), e - (153 * mm + 2) // 5 + 1


# ---------------------------------------------------------------- what goes in

KINDS = {
    # kind: [(where, least sitelinks, ceiling or None), ...]
    'country': [('{ ?x wdt:P31 wd:Q3624078 } UNION { VALUES ?x { wd:Q35 wd:Q55 wd:Q225 } }', 60, None)],
    'state': [(a('Q35657'), 40, None)],
    'mountain': [(under('Q8502'), 30, None), (a('Q8072', 'Q1197120', 'Q332602', 'Q46831'), 45, None)],
    'river': [(under('Q4022'), 35, None)],
    'lake': [(under('Q23397'), 25, None)],
    'island': [(under('Q23442'), 35, None)],
    'desert': [(under('Q8514'), 20, None)],
    'sea': [(a('Q9430', 'Q165', 'Q39594', 'Q37901', 'Q1322134'), 40, None)],
    'continent': [(a('Q5107'), 100, None)],
    'waterfall': [(under('Q34038'), 20, None)],
    'city': [(under('Q515'), 60, None), ('?x wdt:P31 wd:Q1093829 ; wdt:P1082 ?pp . FILTER(?pp>=100000)', 30, 60), ('?x wdt:P31 wd:Q1549591 ; wdt:P1082 ?pp . FILTER(?pp>=700000)', 40, 60)],
    'building': [(a('Q11303', 'Q12518', 'Q1440300', 'Q12280', 'Q12570', 'Q158438', 'Q158555', 'Q483110', 'Q1154710', 'Q33506', 'Q207694',
                    'Q23413', 'Q16560', 'Q4989906', 'Q179700', 'Q2977', 'Q16970', 'Q44539', 'Q32815', 'Q570116', 'Q12323', 'Q839954',
                    'Q12516', 'Q153562', 'Q39715', 'Q1329623', 'Q1021645', 'Q75520', 'Q57821', 'Q57831', 'Q24354', 'Q1244442', 'Q5003624',
                    'Q163687', 'Q56242215', 'Q108325', 'Q1802963', 'Q35112127', 'Q4260475', 'Q7138926', 'Q174782', 'Q2319498', 'Q1081138',
                    'Q16748868', 'Q9259', 'Q194195', 'Q2416723', 'Q867143', 'Q34627', 'Q44613', 'Q381885', 'Q10855061', 'Q811979', 'Q41176'), 42, None)],
    'film': [(a('Q11424', 'Q202866', 'Q29168811', 'Q24869', 'Q157443', 'Q24862'), 30, None)],
    'series': [(a('Q5398426', 'Q581714', 'Q1259759', 'Q117467246', 'Q63952888', 'Q526877', 'Q15416', 'Q21191270'), 33, None)],
    'book': [(a('Q7725634', 'Q571', 'Q8261', 'Q47461344', 'Q49084', 'Q25379', 'Q5185279', 'Q1667921', 'Q277759', 'Q116476516', 'Q149537',
                'Q12799318', 'Q37484', 'Q699', 'Q13136', 'Q80930', 'Q40831', 'Q182659', 'Q856713', 'Q116476516', 'Q725377', 'Q1004', 'Q21198342'), 30, None)],
    'song': [(a('Q7366', 'Q134556', 'Q105543609', 'Q207628', 'Q55850593', 'Q108352648', 'Q55850643', 'Q9734', 'Q1344', 'Q2743'), 24, None)],
    'album': [(a('Q482994', 'Q208569', 'Q209939', 'Q222910', 'Q4176708'), 25, None)],
    'painting': [(a('Q3305213', 'Q860861', 'Q179700', 'Q22669139', 'Q134194', 'Q15727816'), 20, None)],
    'game': [(a('Q7889', 'Q7058673', 'Q131436', 'Q142714', 'Q734698', 'Q11410', 'Q1272194', 'Q865493'), 33, None)],
    'element': [(a('Q11344'), 60, None)],
    'invention': [('?x wdt:P61 ?w .', 50, None), ('?x wdt:P575 ?w .', 70, None)],
    'company': [(a('Q4830453', 'Q6881511', 'Q783794', 'Q891723', 'Q167037', 'Q18388277', 'Q46970', 'Q786820', 'Q2401749', 'Q431289', 'Q658255',
                   'Q161726', 'Q3477363', 'Q219577', 'Q166280', 'Q18127', 'Q1137109', 'Q210167', 'Q507619', 'Q22687', 'Q270791', 'Q35127', 'Q1616075'), 38, None)],
    'event': [(under('Q198'), 50, None), (a('Q178561', 'Q188055', 'Q1261499', 'Q645883', 'Q831663'), 45, None),
              (a('Q10931', 'Q3839081', 'Q7944', 'Q3882219', 'Q2223653', 'Q12184', 'Q44512', 'Q744913', 'Q8068', 'Q7692360', 'Q1190554', 'Q124734',
                 'Q2001676', 'Q6813020', 'Q175331', 'Q168983', 'Q7883019', 'Q1318941', 'Q83267', 'Q2085381', 'Q13418847', 'Q81672', 'Q8065', 'Q7590',
                 'Q2425052', 'Q2133344', 'Q1656682', 'Q273120', 'Q49773', 'Q11514315', 'Q17524420', 'Q40231', 'Q625298', 'Q131569', 'Q45382',
                 'Q11446', 'Q697175', 'Q2811', 'Q1248784', 'Q752783', 'Q148578', 'Q174736', 'Q3186692'), 48, None)],
    'university': [(under('Q3918'), 50, None), (a('Q3918', 'Q875538', 'Q15936437', 'Q902104', 'Q23002039', 'Q23002054', 'Q189004'), 32, 50)],
    'team': [(a('Q476028', 'Q13393265', 'Q13027888', 'Q17156793', 'Q4498974', 'Q12973014', 'Q847017', 'Q20639856', 'Q18558301', 'Q10856991', 'Q51481377'), 38, None)],
    'animal': [('?x wdt:P31 wd:Q16521 ; wdt:P141 ?w .', 85, None), (a('Q55983715', 'Q39367', 'Q38829'), 45, None)],
}

ORDER = ('country state element continent sea desert waterfall city mountain river lake island building event film series company '
         'book song album painting game invention team university animal').split()
CAP = {'film': 2900, 'series': 900, 'book': 1700, 'event': 1000, 'company': 900, 'song': 900, 'album': 500, 'game': 450,
       'river': 750, 'invention': 1100, 'university': 450, 'team': 500, 'animal': 700, 'city': 3200}


def fetch_lists(only=None):
    got = {}
    for kind in only or ORDER:
        asks = KINDS[kind]
        ids = {}
        for i, (where, lo, hi) in enumerate(asks):
            ids.update(popular(f'list-{kind}{i}', where, lo, hi))
        got[kind] = ids
        print(f'{kind}: {len(ids)}', flush=True)
    return got


PEOPLE = [
    ('?x wdt:P31 wd:Q5 .', 100, None), ('?x wdt:P31 wd:Q5 .', 75, 100), ('?x wdt:P31 wd:Q5 .', 60, 75), ('?x wdt:P31 wd:Q5 .', 54, 60),
    ('?x wdt:P31 wd:Q5 ; wdt:P27 wd:Q30 .', 35, 54), ('?x wdt:P31 wd:Q5 ; wdt:P27 wd:Q145 .', 42, 54),
]

# what to read about each kind: item links, dates, amounts in metres and kilograms, plain amounts, statements with a term
DETAIL = {
    'country': ('P36 P37 P38 P30 P47 P610 P122 P474 P1622 P1906 P1313', 'P571', 'P2046', 'P1082 P2250 P2131', 'P35 P6'),
    'state': ('P36 P47 P610', 'P571', 'P2046', 'P1082', 'P6'),
    'city': ('P17 P131', 'P571', 'P2044 P2046', 'P1082', 'P6'),
    'mountain': ('P17 P30 P4552 P131', '', 'P2044 P2660', '', ''),
    'river': ('P17 P30 P403', '', 'P2043', '', ''),
    'lake': ('P17 P30 P131', '', 'P2046 P4511', '', ''),
    'island': ('P17 P30 P131', '', 'P2046', 'P1082', ''),
    'desert': ('P17 P30', '', 'P2046', '', ''),
    'sea': ('', '', 'P2046 P4511', '', ''),
    'continent': ('', '', 'P2046', 'P1082', ''),
    'waterfall': ('P17 P131', '', 'P2048', '', ''),
    'building': ('P17 P131 P84', 'P571 P1619', 'P2048 P2043', 'P1083 P1101', ''),
    'film': ('P57 P161 P31', 'P577', '', 'P2142 P2047', ''),
    'series': ('P170 P449 P161', 'P580 P582 P577', '', 'P2437 P1113', ''),
    'book': ('P50', 'P577 P571', '', '', ''),
    'song': ('P175 P86 P676', 'P577 P571', '', '', ''),
    'album': ('P175', 'P577', '', '', ''),
    'painting': ('P170 P276 P195', 'P571', '', '', ''),
    'game': ('P178 P123 P287', 'P577 P571', '', 'P2664', ''),
    'element': ('P246 P61', 'P575', '', 'P1086 P2067 P2101 P2102', ''),
    'invention': ('P61', 'P575 P571', '', '', ''),
    'company': ('P112 P159 P452 P127 P749 P17', 'P571', '', 'P1128', 'P169'),
    'event': ('P276 P17', 'P580 P582 P585', '', 'P1120', ''),
    'university': ('P17 P131', 'P571', '', 'P2196', ''),
    'team': ('P115 P118 P641 P131 P159', 'P571', '', '', 'P286'),
    'animal': ('P141 P225', '', 'P2067 P2052 P2048', 'P4214', ''),
}
WITH_FAME = {'film', 'series'}              # where it matters how well known the linked people are
WITH_PLACE = {'country', 'state', 'city', 'building', 'mountain', 'island', 'university'}


def fetch_kind(kind, ids, tag=''):
    """Everything about one kind, as one dictionary."""
    d, tag = DETAIL[kind], tag or kind
    out = {'ids': ids, 'names': names(tag, ids), 'alias': aliases(tag, ids)}
    out['links'] = links(tag, ids, d[0].split(), n=500 if kind in WITH_FAME else 900, pop=kind in WITH_FAME) if d[0] else {}
    out['dates'] = dates(tag, ids, d[1].split()) if d[1] else {}
    out['si'] = amounts(tag, ids, d[2].split()) if d[2] else {}
    out['num'] = amounts(tag, ids, d[3].split(), si=False) if d[3] else {}
    out['terms'] = {p: terms(f'{tag}-{p}', ids, p) for p in d[4].split()}
    out['at'] = coords(tag, ids) if kind in WITH_PLACE else {}
    return out


# what people ask for although Wikidata files it under another class or few languages have a page: looked up by its name
WISH = {
    'team': ('wdt:P118 ?w', '''Arizona Cardinals;Atlanta Falcons;Baltimore Ravens;Buffalo Bills;Carolina Panthers;Chicago Bears;Cincinnati Bengals;Cleveland Browns;Dallas Cowboys;Denver Broncos;Detroit Lions;Green Bay Packers;Houston Texans;Indianapolis Colts;Jacksonville Jaguars;Kansas City Chiefs;Las Vegas Raiders;Los Angeles Chargers
Los Angeles Rams;Miami Dolphins;Minnesota Vikings;New England Patriots;New Orleans Saints;New York Giants;New York Jets;Philadelphia Eagles;Pittsburgh Steelers;San Francisco 49ers;Seattle Seahawks;Tampa Bay Buccaneers;Tennessee Titans;Washington Commanders;Atlanta Hawks;Boston Celtics;Brooklyn Nets;Charlotte Hornets;Chicago Bulls
Cleveland Cavaliers;Dallas Mavericks;Denver Nuggets;Detroit Pistons;Golden State Warriors;Houston Rockets;Indiana Pacers;Los Angeles Clippers;Los Angeles Lakers;Memphis Grizzlies;Miami Heat;Milwaukee Bucks;Minnesota Timberwolves;New Orleans Pelicans;New York Knicks;Oklahoma City Thunder;Orlando Magic;Philadelphia 76ers;Phoenix Suns
Portland Trail Blazers;Sacramento Kings;San Antonio Spurs;Toronto Raptors;Utah Jazz;Washington Wizards;Arizona Diamondbacks;Atlanta Braves;Baltimore Orioles;Boston Red Sox;Chicago Cubs;Chicago White Sox;Cincinnati Reds;Cleveland Guardians;Colorado Rockies;Detroit Tigers;Houston Astros;Kansas City Royals;Los Angeles Angels
Los Angeles Dodgers;Miami Marlins;Milwaukee Brewers;Minnesota Twins;New York Mets;New York Yankees;Philadelphia Phillies;Pittsburgh Pirates;San Diego Padres;San Francisco Giants;Seattle Mariners;St. Louis Cardinals;Tampa Bay Rays;Texas Rangers;Toronto Blue Jays;Washington Nationals;Boston Bruins;Buffalo Sabres;Chicago Blackhawks
Colorado Avalanche;Detroit Red Wings;New Jersey Devils;New York Islanders;New York Rangers;Philadelphia Flyers;Pittsburgh Penguins;Tampa Bay Lightning;Toronto Maple Leafs;Vegas Golden Knights;Washington Capitals;Montreal Canadiens;Inter Miami CF;AEK Athens F.C.;Olympiacos F.C.'''),
    'building': ('wdt:P625 ?w', '''Sagrada Família;Great Wall of China;Central Park Tower;Merdeka 118;Michigan Stadium;Danyang–Kunshan Grand Bridge;Madison Square Garden;Yankee Stadium;MetLife Stadium;Fenway Park;Wrigley Field;Rose Bowl;SoFi Stadium
One World Trade Center;Chrysler Building;Flatiron Building;Space Needle;Gateway Arch;Hoover Dam;Hollywood Sign;Mount Rushmore;Mount Rushmore National Memorial;Times Square;Rockefeller Center;Central Park;Brooklyn Bridge;George Washington Bridge;Verrazzano-Narrows Bridge;Buckingham Palace;Big Ben;Tower Bridge;London Eye;Stonehenge
Taj Mahal;Machu Picchu;Petra;Chichen Itza;Angkor Wat;Colosseum;Pantheon;Parthenon;Acropolis of Athens;Hagia Sophia;Blue Mosque;Neuschwanstein Castle;Brandenburg Gate;Burj Al Arab;CN Tower;Petronas Towers;Taipei 101;Sydney Opera House;Christ the Redeemer;Lincoln Memorial;Washington Monument
United States Capitol;White House;The Pentagon;Grand Central Terminal;Golden Gate Bridge;Leaning Tower of Pisa;Tower of Pisa;Louvre;Metropolitan Museum of Art;Vatican Museums;St. Peter's Basilica;Notre-Dame de Paris;Arc de Triomphe;Moai;Great Sphinx of Giza;Trump Tower;Alcatraz Island;Three Gorges Dam;Panama Canal;Suez Canal;Erie Canal;Channel Tunnel'''),
    'event': ('(wdt:P585|wdt:P580) ?w', '''September 11 attacks;attack on Pearl Harbor;Chernobyl disaster;Woodstock;Boston Tea Party;Great Depression;Apollo 11;Normandy landings;Black Death;French Revolution;American Revolution;Industrial Revolution;Renaissance;Cold War;Gulf War;Iraq War;War in Afghanistan;Korean War
Vietnam War;Cuban Missile Crisis;Bay of Pigs Invasion;Watergate scandal;Battle of Gettysburg;Battle of the Bulge;Battle of Thermopylae;Battle of Marathon;Battle of Waterloo;Battle of Stalingrad;Trojan War;Peloponnesian War;Hurricane Katrina;Hurricane Sandy;Spanish flu;COVID-19 pandemic;Wall Street Crash of 1929;Black Monday;2008 financial crisis;fall of the Berlin Wall
Signing of the United States Declaration of Independence;assassination of John F. Kennedy;assassination of Abraham Lincoln;Oklahoma City bombing;Boston Marathon bombing;Space Shuttle Challenger disaster;Space Shuttle Columbia disaster;Hindenburg disaster;Fukushima nuclear accident;Louisiana Purchase;California Gold Rush;Prohibition in the United States;Salem witch trials;War of 1812;Mexican–American War;Spanish–American War'''),
    'city': ('wdt:P17 wd:Q30 ; wdt:P1082 ?w ; wdt:P625 ?g', '''Los Angeles;Philadelphia;Salt Lake City;San Jose;Miami;Jersey City;Hoboken;Wilmington;Burlington;Stamford'''),
    'company': ('wdt:P571 ?w ; wdt:P17 ?g', '''Instagram;WhatsApp;Twitter;LinkedIn;TikTok;Snapchat;Oracle Corporation;Home Depot;Burger King;Starbucks;Adidas;Reddit;Samsung;Zara;Louis Vuitton;Dell;Dell Technologies;Adobe;Adobe Inc.;Chick-fil-A
In-N-Out Burger;Pizza Hut;Krispy Kreme;Tesla;Chipotle Mexican Grill;Trader Joe's;Whole Foods Market;Wells Fargo;Morgan Stanley;Citigroup;Charles Schwab Corporation;Robinhood Markets;Palantir Technologies;Nasdaq, Inc.;CME Group;Lululemon Athletica;Under Armour;New Balance;Puma;Red Bull GmbH;Monster Beverage;Warner Bros.;Hulu;Roblox Corporation;Twitch;Pinterest;Discord;Tinder;Lyft;DoorDash;Coinbase;Binance;Hooters;Taco Bell;Popeyes;Five Guys;Shake Shack;Wawa;CVS Pharmacy;Best Buy'''),
    'series': ('wdt:P495 wd:Q30 ; wdt:P580 ?w', '''Billions;Jeopardy!;Star Trek: The Original Series;Wheel of Fortune;The Price Is Right;Survivor;Shark Tank;Blue Bloods;Chicago P.D.;Chicago Fire;Law & Order: Special Victims Unit;Criminal Minds;Landman;Tulsa King;1883;1923;Power;Ballers;Silicon Valley;Veep;Entourage;Boardwalk Empire;True Detective;Fargo;The Americans;Sons of Anarchy;Mayor of Kingstown;Severance;The Bear;Only Murders in the Building;Impractical Jokers;Pawn Stars;Cops;The Golden Girls;Married... with Children;The King of Queens;Home Improvement;Boy Meets World;That '70s Show;Scrubs;New Girl;Gossip Girl;The O.C.;One Tree Hill;Gilmore Girls;Desperate Housewives;The Good Wife;White Collar;Burn Notice;Monk'''),
    'film': ('wdt:P57 ?w ; wdt:P577 ?g', '''Star Wars: Episode IV – A New Hope;Seven;Step Brothers;Anchorman: The Legend of Ron Burgundy;When Harry Met Sally...;Talladega Nights: The Ballad of Ricky Bobby;Boiler Room;Margin Call;Trading Places;Wall Street;Wall Street: Money Never Sleeps;The Sandlot;Rudy;Miracle;Remember the Titans;Hoosiers;Caddyshack;Happy Gilmore;Billy Madison;The Waterboy;Big Daddy;Dodgeball: A True Underdog Story;Old School;Wedding Crashers;Tommy Boy;Office Space;Ferris Bueller's Day Off;The Breakfast Club;Sixteen Candles;A Bronx Tale;Donnie Brasco;Carlito's Way;My Cousin Vinny;Rounders;The Sting;Cool Hand Luke;My Big Fat Greek Wedding;The Goonies;National Lampoon's Christmas Vacation;A Christmas Story;Animal House;Airplane!;Friday;Creed;The Town;Gone Baby Gone;Prisoners;Sicario;Wind River;Hell or High Water;Tombstone;Unforgiven'''),
    'book': ('wdt:P50 ?w', '''Frankenstein; or, The Modern Prometheus;Frankenstein;Think and Grow Rich;Reminiscences of a Stock Operator;The Intelligent Investor;The 48 Laws of Power;Atomic Habits;Green Eggs and Ham;The Psychology of Money;Liar's Poker;The Big Short;Trading in the Zone;Market Wizards;A Random Walk Down Wall Street;Security Analysis;One Up on Wall Street;When Genius Failed;Flash Boys;Moneyball;Man's Search for Meaning;Can't Hurt Me;12 Rules for Life;The Subtle Art of Not Giving a F*ck;The Power of Now;The 4-Hour Workweek;Zero to One;The Lean Startup;Good to Great;Thinking, Fast and Slow;Outliers;The Tipping Point;Blink;Freakonomics;Sapiens: A Brief History of Humankind;How to Win Friends and Influence People;The 7 Habits of Highly Effective People;The Richest Man in Babylon;Goodnight Moon;The Very Hungry Caterpillar;The Giving Tree;Where the Wild Things Are;Oh, the Places You'll Go!;How the Grinch Stole Christmas!;Into the Wild;Unbroken;American Sniper;Friday Night Lights;The Outsiders;Holes;Hatchet;The Giver;Night;The Diary of a Young Girl;Elon Musk;Steve Jobs;Open;Shoe Dog;The Road;No Country for Old Men;Blood Meridian;The Firm;A Time to Kill;The Pelican Brief;Jurassic Park;Killing Floor;Gone Girl;The Girl on the Train;Where the Crawdads Sing;It Ends with Us;Verity;The Secret;Becoming;Educated;A Promised Land'''),
    'song': ('wdt:P175 ?w', '''Born in the U.S.A.;Sweet Caroline;Piano Man;Respect;Don't Stop Believin';Juicy;Flowers;Tiny Dancer;Sweet Home Alabama;Brown Eyed Girl;Theme from New York, New York;The Sound of Silence;Thunder Road;Born to Run;Dancing in the Dark;Livin' on a Prayer;Wanted Dead or Alive;It's My Life;Fly Me to the Moon;That's Life;Strangers in the Night;My Girl;Ain't No Sunshine;Lean on Me;Stand by Me;Let's Stay Together;Superstition;Isn't She Lovely;September;Le Freak;Stayin' Alive;I Will Survive;Y.M.C.A.;Don't Stop 'Til You Get Enough;Man in the Mirror;Smooth Criminal;Beat It;Bad;Black or White;When Doves Cry;Kiss;Little Red Corvette;1999;Free Fallin';American Girl;Take It Easy;Dream On;I Don't Want to Miss a Thing;Walk This Way;Back in Black;Highway to Hell;Thunderstruck;You Shook Me All Night Long;Paradise City;Welcome to the Jungle;November Rain;Enter Sandman;Nothing Else Matters;Wonderwall;Creep;Under the Bridge;Californication;Come as You Are;Mr. Brightside;Seven Nation Army;In the Air Tonight;Don't You (Forget About Me);Tainted Love;Everybody Wants to Rule the World;Every Breath You Take;Roxanne;With or Without You;Sultans of Swing;Money for Nothing;Gimme Shelter;Paint It Black;Sympathy for the Devil;Start Me Up;Brown Sugar;(I Can't Get No) Satisfaction;Fortunate Son;Bad Moon Rising;Have You Ever Seen the Rain?;Proud Mary;All Along the Watchtower;Purple Haze;Light My Fire;Riders on the Storm;Comfortably Numb;Another Brick in the Wall;Wish You Were Here;Whole Lotta Love;Kashmir;Baba O'Riley;Landslide;Dreams;Go Your Own Way;Jolene;9 to 5;I Walk the Line;Ring of Fire;Hurt;Folsom Prison Blues;Friends in Low Places;Cruise;Take Me Home, Country Roads;Tennessee Whiskey;Forever and Ever, Amen;Jailhouse Rock;Hound Dog;Can't Help Falling in Love;Suspicious Minds;Blue Suede Shoes;Johnny B. Goode;Tutti Frutti;Great Balls of Fire;La Bamba;Twist and Shout;I Want to Hold Your Hand;Come Together;Here Comes the Sun;Blackbird;Help!;Lose Yourself;Without Me;The Real Slim Shady;Stan;Not Afraid;Love the Way You Lie;99 Problems;Empire State of Mind;N.Y. State of Mind;Big Poppa;Hypnotize;California Love;Changes;Dear Mama;Nuthin' but a 'G' Thang;Gin and Juice;Still D.R.E.;In da Club;Candy Shop;Gold Digger;Stronger;Heartless;Hotline Bling;God's Plan;One Dance;Started from the Bottom;HUMBLE.;Not Like Us;Sicko Mode;Rockstar;Sunflower;Circles;Congratulations;Starboy;The Hills;Can't Feel My Face;Hey Ya!;Ms. Jackson;Yeah!;Ice Ice Baby;U Can't Touch This;Baby Got Back;No Diggity;No Scrubs;Waterfalls;Crazy in Love;Halo;Single Ladies (Put a Ring on It);Umbrella;Diamonds;We Found Love;Firework;Roar;Teenage Dream;Bad Romance;Poker Face;Shallow;...Baby One More Time;Toxic;Oops!... I Did It Again;I Want It That Way;Bye Bye Bye;Genie in a Bottle;Wannabe;All I Want for Christmas Is You;Last Christmas;Jingle Bell Rock;White Christmas;Rudolph the Red-Nosed Reindeer;Happy;Get Lucky;Can't Stop the Feeling!;Counting Stars;Viva la Vida;Yellow;Fix You;Clocks;The Scientist;Radioactive;Believer;Thunder;Someone like You;Set Fire to the Rain;Perfect;Thinking Out Loud;Stay with Me;As It Was;Watermelon Sugar;Levitating;drivers license;Anti-Hero;Love Story;Blank Space;Cruel Summer;Espresso;A Bar Song (Tipsy);Lose Control;Beautiful Things;Dynamite;Party in the U.S.A.;We Are the Champions;We Will Rock You;Don't Stop Me Now;Another One Bites the Dust;Somebody to Love;Under Pressure;Heroes;Let's Dance;Crocodile Rock;Candle in the Wind;Goodbye Yellow Brick Road;I'm Still Standing;Uptown Girl;We Didn't Start the Fire;Maggie May;Margaritaville;Cheeseburger in Paradise;Copacabana;Mandy;Time After Time;Girls Just Want to Have Fun;Like a Virgin;Material Girl;Vogue;Total Eclipse of the Heart;The Final Countdown;Jump;Pour Some Sugar on Me;Every Rose Has Its Thorn;More Than a Feeling;Carry On Wayward Son;Dust in the Wind;Smoke on the Water;Iron Man;Paranoid;Crazy Train;Ace of Spades'''),
    'album': ('wdt:P175 ?w ; wdt:P577 ?g', '''Thriller;Back in Black;The Dark Side of the Moon;Abbey Road;Rumours;Hotel California;Born in the U.S.A.;Nevermind;Led Zeppelin IV;The Wall;Purple Rain;Bad;Jagged Little Pill;21;1989;The Chronic;Illmatic;Ready to Die;All Eyez on Me;The Marshall Mathers LP;The Blueprint;Get Rich or Die Tryin';The College Dropout;Graduation;My Beautiful Dark Twisted Fantasy;good kid, m.A.A.d city;To Pimp a Butterfly;Take Care;Lemonade;Folklore;Midnights;The Tortured Poets Department;Blonde;OK Computer;The Joshua Tree;Appetite for Destruction;Metallica;Sgt. Pepper's Lonely Hearts Club Band;Pet Sounds;Exile on Main St.;Blood on the Tracks;Songs in the Key of Life;What's Going On;Kind of Blue'''),
    'painting': ('wdt:P170 ?w', '''The Scream;The Great Wave off Kanagawa;Under the Wave off Kanagawa;Christina's World;Whistler's Mother;Washington Crossing the Delaware;Campbell's Soup Cans;Dogs Playing Poker;Freedom from Want;Nighthawks;Girl with Balloon;Balloon Dog;The Thinker;David;Pietà;The Two Fridas;Sunflowers;Water Lilies'''),
}


def fetch_wish(data):
    """Look the wishes up and add them to the tables, a little ahead of their fame."""
    for kind, (must, text) in WISH.items():
        found = {}
        for i, part in enumerate(chunk_list([x for x in re.split(r'[;\n]', text.replace('Frankenstein; or,', 'Frankenstein~ or,')) if x], 130)):
            part = [x.replace('~', ';') for x in part]
            both = ' '.join(f'{json.dumps(x, ensure_ascii=False)}@en {json.dumps(x, ensure_ascii=False)}@mul' for x in part)
            for r in ask(f'w-{kind}{i}', f'SELECT DISTINCT ?x ?l ?s WHERE {{ VALUES ?l {{ {both} }} ?x rdfs:label ?l ; {must} ; wikibase:sitelinks ?s . FILTER(?s>=4) }}'):
                found.setdefault(r['l'], []).append((int(r['s']), r['x']))
        ids = {}
        for l, hits in found.items():
            hits = sorted(set(hits), reverse=True)
            if len(hits) == 1 or hits[0][0] >= 1.5 * hits[1][0]:
                ids[hits[0][1]] = hits[0][0]
        d = data[kind]
        new = {q: s for q, s in ids.items() if q not in d['ids'] or q not in d['names']}
        more = fetch_kind(kind, new, 'w-' + kind) if new else None
        if more:
            d['ids'] = {**d['ids'], **new}
            for f in ('names', 'alias', 'links', 'dates', 'si', 'num', 'at'):
                if more[f]:
                    d[f] = {**d[f], **more[f]}
            for p, got in more['terms'].items():
                d['terms'][p] = {**d['terms'].get(p, {}), **got}
        d['wish'] = set(ids)
        print(f'-- wish {kind}: {len(ids)} found, {len(new)} new, not clear: {[l for l in found if sorted(found[l], reverse=True)[0][1] not in ids][:30]}', flush=True)


def chunk_list(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]


def fetch_people():
    ids = {}
    for i, (where, lo, hi) in enumerate(PEOPLE):
        ids.update(popular(f'list-people{i}', where, lo, hi))
    print(f'people: {len(ids)}', flush=True)
    best = sorted(ids, key=lambda q: -ids[q])
    return {
        'ids': ids, 'names': names('people', ids), 'alias': aliases('people', best[:4500]),
        'links': links('people', ids, ['P19', 'P27', 'P106', 'P800', 'P21', 'P1477'], n=700),
        'dates': dates('people', ids, ['P569', 'P570'], n=1500),
        'si': amounts('people', ids, ['P2048'], n=2500),
        'num': amounts('people', ids, ['P1971'], n=2500, si=False),
        'terms': {'P26': terms('people-P26', ids, 'P26', n=2000)},
    }


def fetch_extra():
    """Small questions of their own."""
    return {
        'presidents': ask('x-presidents', 'SELECT ?x ?l ?n ?b ?e WHERE { ?x p:P39 ?st . ?st ps:P39 wd:Q11696 ; pq:P580 ?b . OPTIONAL { ?st pq:P582 ?e } '
                          'OPTIONAL { ?st pq:P1545 ?n } ?x wdt:P31 wd:Q5 ; rdfs:label ?l FILTER(LANG(?l)="en") }'),
        'tickers': ask('x-tickers', 'SELECT ?x ?t ?m ?e WHERE { VALUES ?m { wd:Q13677 wd:Q82059 } ?x p:P414 ?st . ?st ps:P414 ?m ; pq:P249 ?t . '
                       'OPTIONAL { ?st pq:P582 ?e } ?x wikibase:sitelinks ?s FILTER(?s>=30) }'),
        'bestpicture': ask('x-bestpicture', 'SELECT ?x ?l ?w ?d WHERE { ?x p:P166 ?st . ?st ps:P166 wd:Q102427 . OPTIONAL { ?st pq:P585 ?w } '
                           'OPTIONAL { ?x wdt:P577 ?d } ?x wdt:P31 wd:Q11424 ; rdfs:label ?l FILTER(LANG(?l)="en") }'),
        'oscars': ask('x-oscars', 'SELECT ?x ?c ?w ?f ?fl WHERE { VALUES ?c { wd:Q103916 wd:Q103618 wd:Q106301 wd:Q106291 wd:Q103360 } '
                      '?x p:P166 ?st . ?st ps:P166 ?c . OPTIONAL { ?st pq:P585 ?w } OPTIONAL { ?st pq:P1686 ?f . ?f rdfs:label ?fl FILTER(LANG(?fl)="en") } ?x wdt:P31 wd:Q5 }'),
        'nobel': ask('x-nobel', 'SELECT DISTINCT ?x ?c ?w ?l ?s WHERE { VALUES ?c { wd:Q35637 wd:Q37922 wd:Q38104 wd:Q44585 wd:Q80061 wd:Q47170 } ?x p:P166 ?st . ?st ps:P166 ?c ; pq:P585 ?w . '
                     '?x wikibase:sitelinks ?s ; rdfs:label ?l FILTER(LANG(?l) IN ("en", "mul")) }'),
        'roles': ask('x-roles', 'SELECT ?f ?v ?r WHERE { ?f wikibase:sitelinks ?s . hint:Prior hint:rangeSafe true . FILTER(?s>=70) ?f wdt:P31 wd:Q11424 ; p:P161 ?st . '
                     '?st ps:P161 ?v ; pq:P453 ?c . ?c rdfs:label ?r FILTER(LANG(?r)="en") }'),
        'grossing': ask('x-grossing', 'SELECT ?x ?s WHERE { ?x p:P2142/psv:P2142 ?n . ?n wikibase:quantityAmount ?a ; wikibase:quantityUnit wd:Q4917 . '
                        'FILTER(?a>=400000000) ?x wdt:P31 wd:Q11424 ; wikibase:sitelinks ?s }'),
    }


def fetch():
    """Everything, as one big dictionary. Saved answers are not asked again."""
    data, extra = {}, {}
    data['people'] = fetch_people()
    lists = fetch_lists()
    extra = fetch_extra()
    for kind in ORDER:
        ids = lists[kind]
        best = sorted(ids, key=lambda q: (-ids[q], int(q[1:])))[:CAP.get(kind, 9999)]
        if kind == 'film':
            add = {r['x']: int(r['s']) for r in extra['grossing']}
            have = set(best)
            best += [q for q in add if q not in have]
            have |= set(add)
            best += sorted({r['x'] for r in extra['bestpicture']} - have)
            ids = {**add, **ids}
        data[kind] = fetch_kind(kind, {q: ids.get(q, 30) for q in best})
        print(f'-- {kind}: {len(best)} read', flush=True)
    fetch_wish(data)
    return data, extra


# ---------------------------------------------------------------- known for certain, by hand

STATES = """Delaware|17871207|First State|Wilmington
Pennsylvania|17871212|Keystone State|Philadelphia
New Jersey|17871218|Garden State|Newark
Georgia|17880102|Peach State|Atlanta
Connecticut|17880109|Constitution State|Bridgeport
Massachusetts|17880206|Bay State|Boston
Maryland|17880428|Old Line State|Baltimore
South Carolina|17880523|Palmetto State|Charleston
New Hampshire|17880621|Granite State|Manchester
Virginia|17880625|Old Dominion State|Virginia Beach
New York|17880726|Empire State|New York City
North Carolina|17891121|Tar Heel State|Charlotte
Rhode Island|17900529|Ocean State|Providence
Vermont|17910304|Green Mountain State|Burlington
Kentucky|17920601|Bluegrass State|Louisville
Tennessee|17960601|Volunteer State|Nashville
Ohio|18030301|Buckeye State|Columbus
Louisiana|18120430|Pelican State|New Orleans
Indiana|18161211|Hoosier State|Indianapolis
Mississippi|18171210|Magnolia State|Jackson
Illinois|18181203|Prairie State|Chicago
Alabama|18191214|Yellowhammer State|Huntsville
Maine|18200315|Pine Tree State|Portland
Missouri|18210810|Show Me State|Kansas City
Arkansas|18360615|Natural State|Little Rock
Michigan|18370126|Great Lakes State|Detroit
Florida|18450303|Sunshine State|Jacksonville
Texas|18451229|Lone Star State|Houston
Iowa|18461228|Hawkeye State|Des Moines
Wisconsin|18480529|Badger State|Milwaukee
California|18500909|Golden State|Los Angeles
Minnesota|18580511|North Star State|Minneapolis
Oregon|18590214|Beaver State|Portland
Kansas|18610129|Sunflower State|Wichita
West Virginia|18630620|Mountain State|Charleston
Nevada|18641031|Silver State|Las Vegas
Nebraska|18670301|Cornhusker State|Omaha
Colorado|18760801|Centennial State|Denver
North Dakota|18891102|Peace Garden State|Fargo
South Dakota|18891102|Mount Rushmore State|Sioux Falls
Montana|18891108|Treasure State|Billings
Washington|18891111|Evergreen State|Seattle
Idaho|18900703|Gem State|Boise
Wyoming|18900710|Equality State|Cheyenne
Utah|18960104|Beehive State|Salt Lake City
Oklahoma|19071116|Sooner State|Oklahoma City
New Mexico|19120106|Land of Enchantment|Albuquerque
Arizona|19120214|Grand Canyon State|Phoenix
Alaska|19590103|Last Frontier|Anchorage
Hawaii|19590821|Aloha State|Honolulu"""

# United Nations estimates for 2024, in millions, where the table of Wikidata runs behind
POP24 = dict(l.rsplit(' ', 1) for l in '''India 1451;Nigeria 232.7;Ethiopia 132.1;Tanzania 68.6;Kenya 56.4;Myanmar 54.5;South Korea 51.7;Thailand 71.7;Iraq 46;Sudan 50.4;Somalia 19
Mozambique 34.6;Niger 27;Vietnam 101;Yemen 40.6;Angola 37.9;Uganda 50;Nicaragua 6.9;Jamaica 2.84;Honduras 10.8;Laos 7.8;Togo 9.5;South Sudan 11.9;Haiti 11.8;Lebanon 5.8;Malawi 21.7
Paraguay 6.9;Oman 5.3;Qatar 3.05;Papua New Guinea 10.6;Guatemala 18.4;Sri Lanka 23.1;Tunisia 12.3;Sierra Leone 8.6;United Kingdom 69.1;Canada 41.3;Afghanistan 42.6;Indonesia 283.5
Ukraine 37.9;United Arab Emirates 11;Kuwait 4.9;Singapore 6.04;Saudi Arabia 34;Iran 91.6;Pakistan 251.3;Brazil 212;Bangladesh 173.6;Ghana 34.4;Peru 34.2'''.replace('\n', ';').split(';'))
# in billions of dollars, International Monetary Fund, for those the table of Wikidata counts in another currency
GDP24 = {'United States': 29180, 'China': 18750, 'Germany': 4660, 'Japan': 4030, 'India': 3910, 'United Kingdom': 3640, 'France': 3160, 'Italy': 2370, 'Canada': 2240, 'Brazil': 2170, 'Russia': 2160, 'Spain': 1720, 'South Korea': 1870, 'Mexico': 1850, 'Australia': 1800, 'Turkey': 1320, 'Indonesia': 1400, 'Netherlands': 1230, 'Switzerland': 940, 'Greece': 257}
# what Wikidata mixes up about a country, set right by hand
LAND = {
    'United States': dict(lang=['English']), 'France': dict(cur=['euro']), 'Netherlands': dict(cur=['euro'], lang=['Dutch'], hp='Vaalserberg', gdp=0), 'Argentina': dict(cur=['Argentine peso']), 'Mexico': dict(cur=['Mexican peso'], lang=['Spanish']),
    'Japan': dict(cur=['Japanese yen']), 'Peru': dict(cur=['Peruvian sol']), 'South Africa': dict(cur=['South African rand']), 'South Korea': dict(cur=['South Korean won'], lang=['Korean']), 'North Korea': dict(lang=['Korean']),
    'Ethiopia': dict(cur=['Ethiopian birr']), 'Vanuatu': dict(cur=['vatu']), 'Venezuela': dict(cur=['bolívar'], lang=['Spanish']), 'El Salvador': dict(cur=['United States dollar']), 'Timor-Leste': dict(cur=['United States dollar']),
    'Marshall Islands': dict(cur=['United States dollar']), 'Zimbabwe': dict(cur=0, lang=0), 'China': dict(cur=['renminbi'], lang=['Mandarin Chinese']), 'Taiwan': dict(lang=['Mandarin Chinese']), 'Norway': dict(lang=['Norwegian', 'Sámi']),
    'Afghanistan': dict(lang=['Pashto', 'Dari']), 'Mali': dict(lang=0), 'Senegal': dict(lang=['French']), 'Burkina Faso': dict(lang=0), 'Niger': dict(lang=0), 'Philippines': dict(lang=['Filipino', 'English']), 'Uruguay': dict(lang=['Spanish']), 'Bangladesh': dict(lang=['Bengali']),
    'Guinea': dict(lang=['French']), 'Somalia': dict(lang=['Somali', 'Arabic']), 'Cyprus': dict(lang=['Greek', 'Turkish'], hor=0, hgr=0), 'Grenada': dict(lang=['English']), 'Ecuador': dict(lang=['Spanish']), 'Vatican City': dict(lang=['Italian', 'Latin']),
    'Antigua and Barbuda': dict(lang=['English']), 'Algeria': dict(lang=['Arabic', 'Berber']), 'Morocco': dict(lang=['Arabic', 'Berber']), 'Brunei': dict(lang=['Malay']), 'Malawi': dict(lang=['English', 'Chichewa']), 'Sierra Leone': dict(lang=['English']),
    'Singapore': dict(lang=['English', 'Malay', 'Mandarin Chinese', 'Tamil']), 'Papua New Guinea': dict(lang=['English', 'Tok Pisin', 'Hiri Motu']), 'Australia': dict(hp='Mount Kosciuszko'), 'Colombia': dict(hp='Pico Cristóbal Colón'), 'Tanzania': dict(hp='Mount Kilimanjaro'),
    'India': dict(hp='Kangchenjunga'), 'Yemen': dict(cap='Sanaa'), 'Palestine': dict(cap=0), 'Bosnia and Herzegovina': dict(area=51197), 'Denmark': dict(hp='Møllehøj'), 'Switzerland': dict(ho=0, hg=0), 'Turkey': dict(call='+90'), 'Dominican Republic': dict(call='+1'),
}
# who leads: only where many eyes keep Wikidata fresh; the rest of the world goes stale or is played with
WATCHED = {'United States', 'Canada', 'Mexico', 'Brazil', 'Argentina', 'Chile', 'Colombia', 'United Kingdom', 'Ireland', 'France', 'Germany', 'Italy', 'Spain', 'Portugal', 'Netherlands', 'Belgium', 'Austria', 'Sweden', 'Norway',
           'Denmark', 'Finland', 'Iceland', 'Poland', 'Czech Republic', 'Hungary', 'Greece', 'Turkey', 'Ukraine', 'Russia', 'Israel', 'Egypt', 'Saudi Arabia', 'Iran', 'India', 'Pakistan', 'China', 'Japan', 'South Korea', 'North Korea', 'Taiwan', 'Australia',
           'New Zealand', 'South Africa', 'Nigeria', 'Kenya', 'Indonesia', 'Philippines', 'Singapore', 'Vatican City'}
GOVERNORS = {'Delaware': 'Matt Meyer', 'Indiana': 'Mike Braun', 'Missouri': 'Mike Kehoe', 'Montana': 'Greg Gianforte', 'North Carolina': 'Josh Stein', 'North Dakota': 'Kelly Armstrong', 'Utah': 'Spencer Cox', 'Washington': 'Bob Ferguson',
             'West Virginia': 'Patrick Morrisey', 'Virginia': 'Abigail Spanberger', 'New Jersey': 'Mikie Sherrill', 'Kentucky': 'Andy Beshear', 'Louisiana': 'Jeff Landry', 'Mississippi': 'Tate Reeves'}
# states that touch only across a lake or at a corner
APART = {('Michigan', 'Illinois'), ('Michigan', 'Minnesota'), ('Arizona', 'Colorado'), ('Utah', 'New Mexico')}

BIGGEST = {
    'United States': 'New York City', 'Canada': 'Toronto', 'Brazil': 'São Paulo', 'Australia': 'Sydney', 'Pakistan': 'Karachi', 'Turkey': 'Istanbul',
    'Nigeria': 'Lagos', 'South Africa': 'Johannesburg', 'Vietnam': 'Ho Chi Minh City', 'Switzerland': 'Zurich', 'Morocco': 'Casablanca', 'Italy': 'Rome',
    'Germany': 'Berlin', 'Spain': 'Madrid', 'France': 'Paris', 'United Kingdom': 'London', 'New Zealand': 'Auckland', 'Israel': 'Jerusalem',
    'United Arab Emirates': 'Dubai', 'Kazakhstan': 'Almaty', 'Tanzania': 'Dar es Salaam', 'Ivory Coast': 'Abidjan', 'Cameroon': 'Douala',
    'China': 'Shanghai', 'Japan': 'Tokyo', 'Mexico': 'Mexico City', 'Russia': 'Moscow', 'South Korea': 'Seoul', 'Egypt': 'Cairo', 'Argentina': 'Buenos Aires',
    'Colombia': 'Bogotá', 'Peru': 'Lima', 'Chile': 'Santiago', 'Poland': 'Warsaw', 'Ukraine': 'Kyiv', 'Sweden': 'Stockholm', 'Norway': 'Oslo', 'Denmark': 'Copenhagen',
    'Finland': 'Helsinki', 'Ireland': 'Dublin', 'Portugal': 'Lisbon', 'Greece': 'Athens', 'Austria': 'Vienna', 'Hungary': 'Budapest', 'Czech Republic': 'Prague',
    'Netherlands': 'Amsterdam', 'Kingdom of the Netherlands': 'Amsterdam', 'Romania': 'Bucharest', 'Iran': 'Tehran', 'Iraq': 'Baghdad', 'Saudi Arabia': 'Riyadh', 'Thailand': 'Bangkok', 'Indonesia': 'Jakarta',
    'Kenya': 'Nairobi', 'Ethiopia': 'Addis Ababa', 'Cuba': 'Havana', 'Jamaica': 'Kingston', 'Afghanistan': 'Kabul', 'Bangladesh': 'Dhaka', 'Myanmar': 'Yangon',
    'Ghana': 'Accra', 'Algeria': 'Algiers', 'Uruguay': 'Montevideo', 'Venezuela': 'Caracas', 'Serbia': 'Belgrade', 'Bulgaria': 'Sofia', 'Croatia': 'Zagreb',
    'Iceland': 'Reykjavík', 'North Korea': 'Pyongyang', 'Singapore': 'Singapore', 'Belarus': 'Minsk', 'Georgia': 'Tbilisi', 'Armenia': 'Yerevan', 'Azerbaijan': 'Baku',
}

# name, Wikidata, planet?, miles are made from km: diameter, million km from the sun, nearest to Earth, year in days, day in hours, moons, gravity, mean temperature C
PLANETS = [
    ('Mercury', 308, 1, 4879, 57.9, 77, 88, 4222.6, 'none', 0.38, 167), ('Venus', 313, 1, 12104, 108.2, 38, 224.7, 2802, 'none', 0.91, 464),
    ('Earth', 2, 1, 12742, 149.6, 0, 365.25, 24, 1, 0, 15), ('Mars', 111, 1, 6779, 227.9, 54.6, 687, 24.66, 2, 0.38, -65),
    ('Jupiter', 319, 1, 139820, 778.5, 588, 4333, 9.93, 95, 2.5, -110), ('Saturn', 193, 1, 116460, 1434, 1195, 10759, 10.7, 274, 1.06, -140),
    ('Uranus', 324, 1, 50724, 2871, 2570, 30687, 17.2, 28, 0.89, -195), ('Neptune', 332, 1, 49244, 4495, 4300, 60190, 16.1, 16, 1.14, -200),
    ('Pluto', 339, 0, 2377, 5906, 4280, 90560, 153.3, 5, 0.06, -225), ('Moon', 405, 0, 3474, 0, 0, 0, 0, 0, 0.17, 0), ('Sun', 525, 0, 1391000, 0, 0, 0, 0, 0, 28, 5500),
    ('Ganymede', 3169, 0, 5268, 0, 0, 0, 0, 0, 0.15, 0), ('Titan', 2565, 0, 5150, 0, 0, 0, 0, 0, 0.14, 0), ('Callisto', 3134, 0, 4821, 0, 0, 0, 0, 0, 0.13, 0),
    ('Io', 3123, 0, 3643, 0, 0, 0, 0, 0, 0.18, 0), ('Europa', 3143, 0, 3122, 0, 0, 0, 0, 0, 0.13, 0), ('Triton', 3359, 0, 2707, 0, 0, 0, 0, 0, 0.08, 0),
]

# animal (other names) | years it usually lives | pounds | top miles an hour. Left empty where I am not sure.
ANIMALS = """lion|10-14|265-420|50
tiger|10-15|220-660|40
leopard|12-17|60-200|36
cheetah|10-12|75-140|65
jaguar|12-15|100-250|50
cougar,mountain lion,puma|8-13|65-220|50
cat,house cat,housecat,domestic cat|12-18|8-11|30
dog,domestic dog|10-13||
wolf,gray wolf,grey wolf|6-8|50-130|37
red fox,fox|2-4|7-30|30
coyote|10-14|20-50|40
hyena,spotted hyena|20-25|90-190|37
brown bear|20-30|200-1500|35
grizzly bear,grizzly|20-25|200-800|35
polar bear|20-30|330-1500|25
black bear,american black bear|15-25|90-600|30
giant panda,panda,panda bear|15-20|155-300|20
red panda|8-10|7-15|
raccoon|2-3|8-20|15
sea otter|10-20|30-100|
african elephant,elephant,african bush elephant|60-70|5000-14000|25
asian elephant|48-60|4500-11000|25
white rhinoceros,rhino,rhinoceros,white rhino|35-50|3100-7900|30
hippopotamus,hippo|40-50|2900-7000|19
giraffe|20-25|1800-4200|35
zebra,plains zebra|20-25|440-850|40
horse|25-30|800-2200|44
donkey|25-35|180-1000|
camel,dromedary,dromedary camel|40-50|660-1500|40
cow,cattle,cows|15-20|1000-2000|
pig,domestic pig|15-20||11
sheep|10-12|100-350|
goat|15-18||
american bison,bison,buffalo|10-20|700-2200|35
african buffalo,cape buffalo|15-25|660-1900|35
moose|15-20|600-1500|35
elk|10-13|325-1100|45
white tailed deer,deer|6-14|90-300|30
reindeer,caribou|10-15|120-700|50
pronghorn|10-15|75-140|55
red kangaroo,kangaroo|12-20|50-200|35
koala,koala bear|13-18|9-30|
wombat|15|44-77|25
platypus|10-15|1.5-5|
tasmanian devil|5-8|9-30|
sloth,three toed sloth|20-30|8-20|0.15
gorilla|35-40|150-440|25
chimpanzee,chimp|40-50|60-150|25
orangutan|35-45|66-200|
baboon|20-30|33-88|
mouse,house mouse|1-2|0.04-0.07|8
rat,brown rat|1-3|0.4-1.1|
hamster,golden hamster|2-3||
guinea pig|5-8|1.5-2.6|
rabbit,european rabbit|8-12|2.6-5.5|
beaver,north american beaver|10-12|35-65|
hedgehog|3-7|0.9-2.6|
squirrel|6-10||
blue whale|80-90|200000-330000|20
humpback whale|45-80|50000-80000|16
sperm whale|60-70|30000-110000|
orca,killer whale|30-60|3000-12000|35
bottlenose dolphin,dolphin,common bottlenose dolphin|40-50|330-1400|22
beluga whale,beluga|35-50|2000-3500|
narwhal|40-50|1700-3500|
walrus|30-40|1300-3700|
great white shark,great white|50-70|1500-5000|35
whale shark|70-100|20000-40000|3
greenland shark|250-400|800-2200|2
tiger shark|25-35|800-1400|
bald eagle,eagle|20-30|6.5-14|
golden eagle|20-30|6.5-15|
peregrine falcon,falcon|7-15|1.5-3.3|200
ostrich,common ostrich|30-40|140-320|43
emperor penguin,penguin|15-20|50-100|6
emu|10-20|66-132|30
flamingo|20-30|4-9|
macaw|30-50|2-4|
raven,common raven|10-15|1.5-4.4|
crow,american crow|7-8|0.7-1.4|
chicken|5-8||9
hummingbird|3-5|0.005-0.05|30
saltwater crocodile,crocodile|65-70|900-2200|
nile crocodile|50-70|500-1650|
american alligator,alligator|30-50|400-1000|
komodo dragon|30|150-300|12
galapagos tortoise,giant tortoise|100-150|400-900|
green sea turtle,sea turtle|70-80|240-420|
leatherback sea turtle|45-50|600-2000|
king cobra|20|11-20|
green anaconda,anaconda|10|65-550|5
ball python|20-30|2-5|
octopus,common octopus|1-2|6-22|25
giant pacific octopus|3-5|22-110|
goldfish|10-15||
atlantic bluefin tuna,bluefin tuna,tuna|15-40|500-1500|43
american lobster,lobster|50|1-9|
llama|15-25|250-450|
warthog|15|110-330|30
meerkat|8-14|1.5-2.2|
honey badger|20-26|13-35|
armadillo,nine banded armadillo|12-15|8-17|
snow leopard|10-12|60-120|
lynx,eurasian lynx|13-17|40-66|
bobcat|10-12|11-30|30
bat,little brown bat|6-20||"""

# The firsts of the world and its parts; every line checked by hand against the usual reference books.
TOPS = {
    'tall mountain|world': [('Mount Everest is the highest mountain in the world, at 29,032 feet (8,849 meters), on the border of Nepal and China.', 'Mount Everest', 'mountain'),
                            ('K2 is the second highest mountain in the world, at 28,251 feet (8,611 meters), on the border of Pakistan and China.', 'K2', 'mountain'),
                            ('Kangchenjunga is the third highest mountain in the world, at 28,169 feet (8,586 meters), on the border of Nepal and India.', 'Kangchenjunga', 'mountain'),
                            ('Lhotse is the fourth highest mountain in the world, at 27,940 feet (8,516 meters), right beside Everest.', 'Lhotse', 'mountain'),
                            ('Makalu is the fifth highest mountain in the world, at 27,838 feet (8,485 meters).', 'Makalu', 'mountain')],
    'tall mountain|Asia': [('Mount Everest is the highest mountain in Asia and the world, at 29,032 feet (8,849 meters).', 'Mount Everest', 'mountain')],
    'tall mountain|Africa': [('Kilimanjaro is the highest mountain in Africa, at 19,341 feet (5,895 meters), in Tanzania.', 'Mount Kilimanjaro', 'mountain'),
                             ('Mount Kenya is the second highest mountain in Africa, at 17,057 feet (5,199 meters).', 'Mount Kenya', 'mountain')],
    'tall mountain|Europe': [('Mount Elbrus is the highest mountain in Europe, at 18,510 feet (5,642 meters), in the Russian Caucasus. Mont Blanc, at 15,774 feet, is the highest in the Alps.', 'Mount Elbrus', 'mountain')],
    'tall mountain|North America': [('Denali is the highest mountain in North America, at 20,310 feet (6,190 meters), in Alaska.', 'Denali', 'mountain'),
                                    ('Mount Logan in Canada is the second highest mountain in North America, at 19,551 feet (5,959 meters).', 'Mount Logan', 'mountain')],
    'tall mountain|South America': [('Aconcagua is the highest mountain in South America, at 22,838 feet (6,961 meters), in Argentina.', 'Aconcagua', 'mountain')],
    'tall mountain|Antarctica': [('Vinson Massif is the highest mountain in Antarctica, at 16,050 feet (4,892 meters).', 'Vinson Massif', 'mountain')],
    'tall mountain|Oceania': [('Puncak Jaya is the highest mountain in Oceania, at 16,024 feet (4,884 meters), in the Indonesian part of New Guinea.', 'Puncak Jaya', 'mountain')],
    'tall volcano|world': [('Ojos del Salado is the highest volcano in the world, at 22,615 feet (6,893 meters), on the border of Argentina and Chile.', 'Ojos del Salado', 'mountain')],
    'big volcano|world': [('Mauna Loa in Hawaii is the biggest active volcano in the world.', 'Mauna Loa', 'mountain')],
    'long river|world': [('The Nile is the longest river in the world by the usual count, at about 4,130 miles (6,650 kilometers). Some measurements put the Amazon ahead.', 'Nile', 'river'),
                         ('The Amazon is the second longest river in the world, at about 4,000 miles (6,400 kilometers), and it carries far more water than any other.', 'Amazon', 'river'),
                         ('The Yangtze in China is the third longest river in the world, at about 3,900 miles (6,300 kilometers).', 'Yangtze', 'river')],
    'long river|Africa': [('The Nile is the longest river in Africa, at about 4,130 miles (6,650 kilometers).', 'Nile', 'river'),
                          ('The Congo is the second longest river in Africa, at about 2,920 miles (4,700 kilometers).', 'Congo', 'river')],
    'long river|South America': [('The Amazon is the longest river in South America, at about 4,000 miles (6,400 kilometers).', 'Amazon', 'river')],
    'long river|Asia': [('The Yangtze is the longest river in Asia, at about 3,900 miles (6,300 kilometers).', 'Yangtze', 'river')],
    'long river|China': [('The Yangtze is the longest river in China, at about 3,900 miles (6,300 kilometers).', 'Yangtze', 'river')],
    'long river|Europe': [('The Volga is the longest river in Europe, at about 2,190 miles (3,530 kilometers), in Russia.', 'Volga', 'river'),
                          ('The Danube is the second longest river in Europe, at about 1,770 miles (2,850 kilometers).', 'Danube', 'river')],
    'long river|North America': [('The Missouri is the longest river in North America, at about 2,341 miles (3,767 kilometers), a hair longer than the Mississippi.', 'Missouri River', 'river'),
                                 ('The Mississippi is the second longest river in North America, at about 2,340 miles (3,766 kilometers).', 'Mississippi River', 'river')],
    'long river|United States': [('The Missouri is the longest river in the United States, at about 2,341 miles (3,767 kilometers), a hair longer than the Mississippi.', 'Missouri River', 'river'),
                                 ('The Mississippi is the second longest river in the United States, at about 2,340 miles (3,766 kilometers).', 'Mississippi River', 'river')],
    'long river|Australia': [('The Murray is the longest river in Australia, at about 1,560 miles (2,508 kilometers).', 'Murray River', 'river')],
    'long river|United Kingdom': [('The Severn is the longest river in the United Kingdom, at about 220 miles (354 kilometers).', 'River Severn', 'river')],
    'long river|France': [('The Loire is the longest river in France, at about 625 miles (1,006 kilometers).', 'Loire', 'river')],
    'long river|Italy': [('The Po is the longest river in Italy, at about 405 miles (652 kilometers).', 'Po', 'river')],
    'long river|Ireland': [('The Shannon is the longest river in Ireland, at about 224 miles (360 kilometers).', 'River Shannon', 'river')],
    'big river|world': [('The Amazon is the biggest river in the world by the water it carries. By length the Nile is usually put first.', 'Amazon', 'river')],
    'big lake|world': [('The Caspian Sea is the biggest lake in the world, at about 143,000 square miles (371,000 square kilometers). It is salty; Lake Superior is the biggest freshwater lake by surface.', 'Caspian Sea', 'lake'),
                       ('Lake Superior is the second biggest lake in the world and the biggest freshwater one by surface, at about 31,700 square miles (82,100 square kilometers).', 'Lake Superior', 'lake')],
    'big lake|North America': [('Lake Superior is the biggest lake in North America, at about 31,700 square miles (82,100 square kilometers).', 'Lake Superior', 'lake')],
    'big lake|United States': [('Lake Superior is the biggest lake in the United States, at about 31,700 square miles (82,100 square kilometers), shared with Canada. Lake Michigan is the biggest that lies wholly inside.', 'Lake Superior', 'lake')],
    'big lake|Africa': [('Lake Victoria is the biggest lake in Africa, at about 26,600 square miles (68,900 square kilometers).', 'Lake Victoria', 'lake')],
    'big lake|Europe': [('Lake Ladoga in Russia is the biggest lake in Europe, at about 6,800 square miles (17,700 square kilometers).', 'Lake Ladoga', 'lake')],
    'deep lake|world': [('Lake Baikal in Russia is the deepest lake in the world, at about 5,387 feet (1,642 meters).', 'Lake Baikal', 'lake'),
                        ('Lake Tanganyika in Africa is the second deepest lake in the world, at about 4,820 feet (1,470 meters).', 'Lake Tanganyika', 'lake')],
    'deep lake|United States': [('Crater Lake in Oregon is the deepest lake in the United States, at about 1,949 feet (594 meters).', 'Crater Lake', 'lake')],
    'deep lake|Africa': [('Lake Tanganyika is the deepest lake in Africa, at about 4,820 feet (1,470 meters).', 'Lake Tanganyika', 'lake')],
    'old lake|world': [('Lake Baikal in Russia is the oldest lake in the world, at about 25 million years.', 'Lake Baikal', 'lake')],
    'big island|world': [('Greenland is the biggest island in the world, at about 836,000 square miles (2.17 million square kilometers). Australia is counted as a continent.', 'Greenland', 'island'),
                         ('New Guinea is the second biggest island in the world, at about 303,000 square miles (786,000 square kilometers).', 'New Guinea', 'island'),
                         ('Borneo is the third biggest island in the world, at about 288,000 square miles (743,000 square kilometers).', 'Borneo', 'island'),
                         ('Madagascar is the fourth biggest island in the world, at about 227,000 square miles (587,000 square kilometers).', 'Madagascar', 'country')],
    'big island|Africa': [('Madagascar is the biggest island of Africa, at about 227,000 square miles (587,000 square kilometers).', 'Madagascar', 'country')],
    'big island|Europe': [('Great Britain is the biggest island in Europe, at about 80,800 square miles (209,000 square kilometers).', 'Great Britain', 'island')],
    'big island|United States': [('Hawaii, the Big Island, is the biggest island in the United States, at about 4,028 square miles (10,400 square kilometers).', 'Hawaii', 'island')],
    'big desert|world': [('Antarctica is the biggest desert in the world, at about 5.5 million square miles, because so little snow falls there. The Sahara, about 3.6 million, is the biggest hot one.', 'Antarctica', 'continent'),],
    'big desert|Africa': [('The Sahara is the biggest desert in Africa, at about 3.6 million square miles (9.2 million square kilometers).', 'Sahara', 'desert')],
    'big ocean|world': [('The Pacific is the biggest ocean, at about 64 million square miles (165 million square kilometers).', 'Pacific Ocean', 'sea'),
                        ('The Atlantic is the second biggest ocean, at about 41 million square miles (106 million square kilometers).', 'Atlantic Ocean', 'sea'),
                        ('The Indian Ocean is the third biggest ocean, at about 27 million square miles (70 million square kilometers).', 'Indian Ocean', 'sea')],
    'small ocean|world': [('The Arctic is the smallest ocean, at about 5.4 million square miles (14 million square kilometers).', 'Arctic Ocean', 'sea')],
    'deep ocean|world': [('The Pacific is the deepest ocean: the Mariana Trench goes down about 36,000 feet (almost 11,000 meters).', 'Pacific Ocean', 'sea')],
    'tall building|world': [('The Burj Khalifa in Dubai is the tallest building in the world, at 2,717 feet (828 meters).', 'Burj Khalifa', 'building'),
                            ('Merdeka 118 in Kuala Lumpur is the second tallest building in the world, at 2,227 feet (679 meters).', 'Merdeka 118', 'building'),
                            ('Shanghai Tower is the third tallest building in the world, at 2,073 feet (632 meters).', 'Shanghai Tower', 'building')],
    'tall building|United States': [('One World Trade Center in New York is the tallest building in the United States, at 1,776 feet (541 meters).', 'One World Trade Center', 'building'),
                                    ('Central Park Tower in New York is the second tallest building in the United States, at 1,550 feet (472 meters).', 'Central Park Tower', 'building')],
    'tall building|New York City': [('One World Trade Center is the tallest building in New York, at 1,776 feet (541 meters).', 'One World Trade Center', 'building')],
    'tall building|Chicago': [('Willis Tower, once the Sears Tower, is the tallest building in Chicago, at 1,451 feet (442 meters).', 'Willis Tower', 'building')],
    'tall building|Europe': [('The Lakhta Center in Saint Petersburg is the tallest building in Europe, at 1,516 feet (462 meters).', 'Lakhta Center', 'building')],
    'tall building|United Kingdom': [('The Shard in London is the tallest building in the United Kingdom, at 1,016 feet (310 meters).', 'The Shard', 'building')],
    'tall waterfall|world': [('Angel Falls in Venezuela is the tallest waterfall in the world, at 3,212 feet (979 meters).', 'Angel Falls', 'waterfall')],
    'tall waterfall|United States': [('Yosemite Falls in California is the tallest waterfall most people count in the United States, at 2,425 feet (739 meters).', 'Yosemite Falls', 'waterfall')],
    'big city|world': [('Jakarta is the biggest city in the world by the UN count of 2025, with about 42 million people in the whole urban area. Tokyo led for decades.', 'Jakarta', 'city')],
    'people city|world': [('Jakarta is the biggest city in the world by the UN count of 2025, with about 42 million people in the whole urban area. Tokyo led for decades.', 'Jakarta', 'city')],
    'big city|South America': [('São Paulo in Brazil is the biggest city in South America, with about 12 million people in the city and over 20 million in the urban area.', 'São Paulo', 'city')],
    'big city|North America': [('Mexico City is the biggest city in North America, with about 9 million people in the city and over 20 million in the urban area.', 'Mexico City', 'city')],
    'old university|world': [('The University of Bologna in Italy, from 1088, is the oldest university in the world by the usual count. Al-Qarawiyyin in Morocco, from 859, claims the title too.', 'University of Bologna', 'university')],
    'old university|United States': [('Harvard is the oldest university in the United States, founded in 1636.', 'Harvard University', 'university')],
    'big animal|world': [('The blue whale is the biggest animal that has ever lived, at up to about 100 feet and 150 tons or more.', 'blue whale', 'animal')],
    'big land animal|world': [('The African elephant is the biggest land animal, at up to about 7 tons.', 'african elephant', 'animal')],
    'big animal|land': [('The African elephant is the biggest land animal, at up to about 7 tons.', 'african elephant', 'animal')],
    'fast animal|world': [('The peregrine falcon is the fastest animal in the world: it dives at over 200 miles an hour. On land it is the cheetah, at about 65.', 'peregrine falcon', 'animal')],
    'fast land animal|world': [('The cheetah is the fastest land animal, at about 65 miles an hour in a short sprint.', 'cheetah', 'animal')],
    'fast bird|world': [('The peregrine falcon is the fastest bird, diving at over 200 miles an hour.', 'peregrine falcon', 'animal')],
    'tall animal|world': [('The giraffe is the tallest animal, at up to about 18 feet (5.5 meters).', 'giraffe', 'animal')],
    'tall land animal|world': [('The giraffe is the tallest land animal, at up to about 18 feet (5.5 meters).', 'giraffe', 'animal')],
    'slow animal|world': [('The three-toed sloth is the slowest mammal, at well under one mile an hour.', 'sloth', 'animal')],
    'big bird|world': [('The ostrich is the biggest bird, at up to about 9 feet and 320 pounds.', 'ostrich', 'animal')],
    'big fish|world': [('The whale shark is the biggest fish, at about 40 feet or more.', 'whale shark', 'animal')],
    'big shark|world': [('The whale shark is the biggest shark and the biggest fish, at about 40 feet or more.', 'whale shark', 'animal')],
    'big cat|world': [('The tiger is the biggest cat, at up to about 660 pounds.', 'tiger', 'animal')],
    'big bear|world': [('The polar bear is the biggest bear, at up to about 1,500 pounds.', 'polar bear', 'animal')],
    'big snake|world': [('The green anaconda is the heaviest snake, at up to about 550 pounds. The reticulated python is the longest, at over 20 feet.', 'green anaconda', 'animal')],
    'long snake|world': [('The reticulated python is the longest snake, at over 20 feet.', 'Reticulated python', 'animal')],
    'long bridge|world': [('The Danyang-Kunshan Grand Bridge in China is the longest bridge in the world, at about 102 miles (165 kilometers). It carries a railway.', 'Danyang-Kunshan Grand Bridge', 'building')],
    'big moon|world': [('Ganymede, a moon of Jupiter, is the biggest moon in the solar system, about 3,270 miles across (5,268 kilometers).', 'Ganymede', 'planet')],
    'gross film|world': [('Avatar, from 2009, is the highest grossing film of all time, at about $2.9 billion.', 'Avatar', 'film'),
                         ('Avengers: Endgame, from 2019, is the second highest grossing film of all time, at about $2.8 billion.', 'Avengers: Endgame', 'film')],
    'tall president|world': [('Abraham Lincoln was the tallest US president, at 6 feet 4 inches (193 cm).', 'Abraham Lincoln', 'person')],
    'young president|world': [('Theodore Roosevelt was the youngest US president, at 42 when he took over in 1901. John F. Kennedy was the youngest elected, at 43.', 'Theodore Roosevelt', 'person')],
    'old president|world': [('Donald Trump was the oldest to take office as US president, at 78 in January 2025. Joe Biden left office at 82.', 'Donald Trump', 'person')],
    'big stadium|United States': [('Michigan Stadium in Ann Arbor is the biggest stadium in the United States, with about 107,600 seats.', 'Michigan Stadium', 'building')],
    'long wall|world': [('The Great Wall of China is the longest wall in the world, about 13,170 miles (21,196 kilometers) with all its sections.', 'Great Wall of China', 'building')],
}
for _a, _b in (('old president', 'United States'), ('young president', 'United States'), ('tall president', 'United States')):
    TOPS[f'{_a}|{_b}'] = TOPS[f'{_a}|world']

COUNTRY_COUNT = {
    'world': ['There are 195 countries in the world by the usual count.', 'That is the 193 members of the United Nations, plus Vatican City and Palestine.'],
    'africa': ['There are 54 countries in Africa.', 'Algeria is the biggest, and Nigeria has the most people.'],
    'europe': ['There are 44 countries in Europe by the list of the United Nations.', 'With those that lie only partly in Europe, such as Turkey, it is closer to 50.'],
    'asia': ['There are 48 countries in Asia by the list of the United Nations.', 'India and China have the most people.'],
    'south america': ['There are 12 countries in South America.', 'Brazil is by far the biggest.'],
    'north america': ['There are 23 countries in North America, with Central America and the Caribbean.', 'Canada is the biggest, and the United States has the most people.'],
    'oceania': ['There are 14 countries in Oceania.', 'Australia is the biggest.'],
}

CONTINENTS = {'Russia': ['Europe', 'Asia'], 'Turkey': ['Asia', 'Europe'], 'Kazakhstan': ['Asia', 'Europe'], 'Egypt': ['Africa', 'Asia'], 'Azerbaijan': ['Asia', 'Europe'],
              'Georgia': ['Asia', 'Europe'], 'United States': ['North America'], 'France': ['Europe'], 'Spain': ['Europe'], 'Portugal': ['Europe'], 'Netherlands': ['Europe'],
              'Kingdom of the Netherlands': ['Europe'], 'Denmark': ['Europe'], 'Kingdom of Denmark': ['Europe'], 'Norway': ['Europe'], 'United Kingdom': ['Europe'], 'Italy': ['Europe'], 'Greece': ['Europe'], 'Chile': ['South America'],
              'Colombia': ['South America'], 'Venezuela': ['South America'], 'Ecuador': ['South America'], 'Brazil': ['South America'], 'Indonesia': ['Asia'], 'Yemen': ['Asia'], 'Armenia': ['Asia'], 'Cyprus': ['Europe'],
              'Panama': ['North America'], 'Trinidad and Tobago': ['North America'], 'Israel': ['Asia'], 'Japan': ['Asia'], 'South Africa': ['Africa'], 'Australia': ['Oceania'], 'East Timor': ['Asia'], 'Timor-Leste': ['Asia'],
              'Malaysia': ['Asia'], 'Philippines': ['Asia'], 'India': ['Asia'], 'China': ['Asia'], "People's Republic of China": ['Asia'], 'Mauritius': ['Africa'], 'Madagascar': ['Africa'], 'New Zealand': ['Oceania'], 'Ireland': ['Europe']}

# one word that means one person to everybody
MONO = {'Elvis': 'Elvis Presley', 'LeBron': 'LeBron James', 'Kobe': 'Kobe Bryant', 'Oprah': 'Oprah Winfrey', 'Shaq': "Shaquille O'Neal", 'Messi': 'Lionel Messi',
        'JFK': 'John F. Kennedy', 'FDR': 'Franklin Delano Roosevelt', 'MLK': 'Martin Luther King Jr.', 'Martin Luther King': 'Martin Luther King Jr.', 'The Rock': 'Dwayne Johnson', 'JLo': 'Jennifer Lopez', 'J Lo': 'Jennifer Lopez',
        'Mozart': 'Wolfgang Amadeus Mozart', 'Beethoven': 'Ludwig van Beethoven', 'Shakespeare': 'William Shakespeare', 'Da Vinci': 'Leonardo da Vinci', 'Ali': '', 'Tupac': 'Tupac Shakur', '2Pac': 'Tupac Shakur', 'Biggie': 'The Notorious B.I.G.',
        'Obama': 'Barack Obama', 'Trump': 'Donald Trump', 'Biden': 'Joe Biden', 'President Trump': 'Donald Trump', 'President Biden': 'Joe Biden', 'Einstein': 'Albert Einstein', 'Arnold Schwarzenegger': 'Arnold Schwarzenegger', 'Schwarzenegger': 'Arnold Schwarzenegger',
        'Teddy Roosevelt': 'Theodore Roosevelt', 'Abe Lincoln': 'Abraham Lincoln', 'Lincoln': 'Abraham Lincoln', 'Bill Gates': 'Bill Gates', 'Elon': 'Elon Musk', 'Queen Elizabeth': 'Elizabeth II', 'Princess Diana': 'Diana, Princess of Wales', 'Lady Diana': 'Diana, Princess of Wales', 'King Charles': 'Charles III', 'Prince William': 'William, Prince of Wales', 'Prince Harry': 'Prince Harry, Duke of Sussex',
        'Mike Tyson': 'Mike Tyson', 'Magic Johnson': 'Magic Johnson', 'Jesus Christ': 'Jesus', 'Napoleon': 'Napoleon', 'Napoleon Bonaparte': 'Napoleon', 'Julius Caesar': 'Julius Caesar', 'Caesar': 'Julius Caesar', 'Kim Kardashian West': 'Kim Kardashian', 'The Weeknd': 'The Weeknd', 'Jay Z': 'Jay-Z', 'Steph Curry': 'Stephen Curry', 'Babe Ruth': 'Babe Ruth', 'Cristiano': 'Cristiano Ronaldo', 'CR7': 'Cristiano Ronaldo', 'Kanye': 'Kanye West', 'Kanye West': 'Kanye West', 'Ye': 'Kanye West', 'Snoop': 'Snoop Dogg', 'Marilyn Monroe': 'Marilyn Monroe', 'Mother Teresa': 'Mother Teresa', 'Saddam': 'Saddam Hussein', 'Gandhi': 'Mahatma Gandhi', 'Hitler': 'Adolf Hitler'}
MORE = {  # other names for things: (kind, label): names
    ('university', 'Massachusetts Institute of Technology'): ['MIT'], ('university', 'New York University'): ['NYU'], ('university', 'University of California, Los Angeles'): ['UCLA'], ('university', 'University of Southern California'): ['USC'],
    ('university', 'University of Pennsylvania'): ['Penn', 'UPenn'], ('university', 'California Institute of Technology'): ['Caltech'], ('game', 'Grand Theft Auto V'): ['GTA V', 'GTA 5', 'Grand Theft Auto 5'], ('game', 'Grand Theft Auto VI'): ['GTA VI', 'GTA 6', 'Grand Theft Auto 6'], ('game', 'Grand Theft Auto: San Andreas'): ['San Andreas', 'GTA San Andreas'],
    ('event', 'COVID-19 pandemic'): ['covid', 'covid 19', 'the pandemic', 'pandemic', 'coronavirus', 'covid pandemic', 'coronavirus pandemic'], ('event', 'Attack on Pearl Harbor'): ['Pearl Harbor', 'bombing of Pearl Harbor', 'Pearl Harbor attack'], ('event', 'Chernobyl disaster'): ['Chernobyl'], ('event', 'fall of the Berlin Wall'): ['Berlin Wall fall'], ('event', 'September 11 attacks'): ['9 11', '911', 'September 11', '9 11 attacks', 'nine eleven'],
    ('company', 'Ford Motor Company'): ['Ford'], ('company', 'General Motors'): ['GM'], ('company', 'The Home Depot'): ['Home Depot'], ('company', 'Mercedes-Benz'): ['Mercedes'], ('company', 'Goldman Sachs'): ['Goldman'], ('company', 'Oracle Corporation'): ['Oracle'], ('company', 'Adobe'): ['Adobe Inc'],
    ('team', 'Real Madrid Club de Fútbol'): ['Real Madrid'], ('team', 'Futbol Club Barcelona'): ['Barcelona', 'FC Barcelona', 'Barca'], ('team', 'FC Barcelona'): ['Barcelona', 'Barca'], ('team', 'Manchester United F.C.'): ['Manchester United', 'Man United'], ('team', 'Manchester City F.C.'): ['Manchester City', 'Man City'],
    ('film', 'Star Wars: Episode IV – A New Hope'): ['Star Wars', 'A New Hope'], ('film', "Harry Potter and the Philosopher's Stone"): ["Harry Potter and the Sorcerer's Stone"], ('film', 'E.T. the Extra-Terrestrial'): ['ET'], ('film', 'Star Wars: Episode V – The Empire Strikes Back'): ['The Empire Strikes Back'],
    ('film', 'Star Wars: Episode VI – Return of the Jedi'): ['Return of the Jedi'], ('film', 'Anchorman: The Legend of Ron Burgundy'): ['Anchorman'], ('film', 'Talladega Nights: The Ballad of Ricky Bobby'): ['Talladega Nights'], ('film', 'Dodgeball: A True Underdog Story'): ['Dodgeball'],
    ('film', "National Lampoon's Christmas Vacation"): ['Christmas Vacation'], ('film', 'Borat: Cultural Learnings of America for Make Benefit Glorious Nation of Kazakhstan'): ['Borat'], ('film', 'Terminator 2: Judgment Day'): ['Terminator 2', 'Terminator Two'], ('film', 'The Godfather Part II'): ['The Godfather 2', 'Godfather Two'],
    ('book', 'Nineteen Eighty-Four'): ['1984'], ('book', 'Frankenstein; or, The Modern Prometheus'): ['Frankenstein'], ('book', "Harry Potter and the Philosopher's Stone"): ["Harry Potter and the Sorcerer's Stone"], ('book', 'Sapiens: A Brief History of Humankind'): ['Sapiens'],
    ('song', "Theme from New York, New York"): ['New York New York'], ('song', '(I Can\'t Get No) Satisfaction'): ['Satisfaction', 'I Cant Get No Satisfaction'], ('song', "Don't You (Forget About Me)"): ['Dont You Forget About Me', 'Dont You'], ('song', 'Single Ladies (Put a Ring on It)'): ['Single Ladies', 'Put a Ring on It'], ('song', 'Take Me Home, Country Roads'): ['Country Roads'],
    ('series', 'Law & Order: Special Victims Unit'): ['SVU', 'Law and Order SVU'], ('series', 'Star Trek: The Original Series'): ['Star Trek'],
    ('country', 'United States'): ['USA', 'US', 'America', 'United States of America', 'the States', 'U.S.'], ('country', 'United Kingdom'): ['UK', 'Britain', 'Great Britain', 'England'][:3],
    ('country', "People's Republic of China"): ['China'], ('country', 'Netherlands'): ['Holland'], ('country', 'Czech Republic'): ['Czechia'], ('country', 'United Arab Emirates'): ['UAE'], ('country', 'Turkey'): ['Türkiye'],
    ('country', 'Ivory Coast'): ["Cote d'Ivoire"], ('country', 'Republic of Ireland'): ['Ireland'], ('country', 'Myanmar'): ['Burma'], ('country', 'Vatican City'): ['Vatican', 'the Vatican'],
    ('city', 'New York City'): ['NYC', 'New York', 'Big Apple'], ('city', 'Los Angeles'): ['LA', 'L.A.'], ('city', 'San Francisco'): ['SF', 'San Fran'], ('city', 'Las Vegas'): ['Vegas'], ('city', 'Washington, D.C.'): ['Washington', 'Washington DC', 'DC', 'D.C.'],
    ('city', 'Philadelphia'): ['Philly'], ('city', 'New Orleans'): ['NOLA'], ('city', 'Saint Petersburg'): ['St Petersburg'], ('city', 'Mexico City'): [], ('city', 'Kyiv'): ['Kiev'],
    ('mountain', 'Mount Everest'): ['Everest'], ('mountain', 'Mount Kilimanjaro'): ['Kilimanjaro'], ('mountain', 'Denali'): ['Mount McKinley', 'McKinley'], ('mountain', 'Mount Fuji'): ['Fuji'],
    ('event', 'World War II'): ['World War 2', 'Second World War', 'WW2', 'WWII'], ('event', 'World War I'): ['World War 1', 'First World War', 'WW1', 'Great War'], ('event', 'American Civil War'): ['Civil War', 'US Civil War'], ('event', 'September 11 attacks'): ['9/11', 'nine eleven', 'September 11', '9 11'],
    ('event', 'American Revolutionary War'): ['Revolutionary War', 'War of Independence', 'American Revolution'], ('event', 'attack on Pearl Harbor'): ['Pearl Harbor', 'Pearl Harbor attack', 'bombing of Pearl Harbor'], ('event', 'Normandy landings'): ['D-Day', 'D Day'], ('event', 'Chernobyl disaster'): ['Chernobyl'], ('event', 'Woodstock'): ['Woodstock festival'],
    ('building', 'Statue of Liberty'): ['Lady Liberty'], ('building', 'Golden Gate Bridge'): ['Golden Gate'], ('building', 'Great Pyramid of Giza'): ['Great Pyramid', 'Pyramid of Giza'], ('building', 'Leaning Tower of Pisa'): ['Tower of Pisa', 'Leaning Tower'], ('building', 'Willis Tower'): ['Sears Tower'], ('building', 'Elizabeth Tower'): ['Big Ben'],
    ('company', 'Apple Inc.'): ['Apple', 'Apple Computer'], ('company', 'Amazon'): ['Amazon.com'], ('company', 'Meta Platforms'): ['Meta', 'Facebook company'], ('company', "McDonald's"): ['Mcdonalds', 'Mickey Ds'], ('company', 'The Coca-Cola Company'): ['Coca Cola', 'Coke', 'Coca-Cola'], ('company', 'Nvidia'): ['Nvidia'], ('company', 'Tesla'): ['Tesla Motors', 'Tesla Inc'], ('company', 'The Walt Disney Company'): ['Disney', 'Walt Disney Company'], ('company', 'JPMorgan Chase'): ['JP Morgan', 'JPMorgan'],
}


# ---------------------------------------------------------------- writing the tables

QID = re.compile(r'^[QLP]\d+$')
US = 'United States'


def squash(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s or '') if not unicodedata.combining(c)).lower().strip()


def good(label):
    return bool(label) and not QID.match(label) and len(label) < 70


def code(day):
    """[y, m, d] as one small number (or text when it is old)."""
    if not day:
        return 0
    if len(day) == 1:
        return day[0]
    if day[0] < 1000:
        return '-'.join(str(x) for x in day)
    return day[0] * 100 + day[1] if len(day) == 2 else day[0] * 10000 + day[1] * 100 + day[2]


def one_day(days):
    """The day all agree on; when they do not, as much of it as they share."""
    if not days:
        return None
    full = max(days, key=len)
    if all(d == full[:len(d)] for d in days):
        return full
    for n in (2, 1):
        if len({tuple(d[:n]) for d in days}) == 1:
            return full[:n]
    return None


def first_day(days):
    return min(days, key=lambda d: (d + [1, 1])[:3]) if days else None


def last_day(days):
    return max(days, key=lambda d: (d + [12, 31])[:3]) if days else None


def iso(text):
    m = re.match(r'(-?\d+)-(\d\d)-(\d\d)', text or '')
    return [int(m.group(1)), int(m.group(2)), int(m.group(3))] if m else None


def newest(vals):
    """(amount, year) of the latest measurement."""
    if not vals:
        return 0, 0
    a = max(vals, key=lambda v: (v[2] or '0', v[0]))
    return a[0], int(a[2]) if a[2].isdigit() else 0


def middle(vals, lo, hi, spread):
    v = sorted({x[0] for x in vals if lo <= x[0] <= hi})
    if not v or v[-1] - v[0] > spread * v[0]:
        return 0
    return v[len(v) // 2]


def num(x, digits=0):
    if not x:
        return 0
    x = round(x, digits)
    return int(x) if x == int(x) else x


def sig(x, n=4):
    if not x:
        return 0
    return num(float(f'{x:.{n}g}'), 3)


class Table:
    """Rows of one file: names of columns, pooled words, short rows."""

    def __init__(self):
        self.pool, self.at, self.kinds, self.lists = [None], {}, {}, {}

    def word(self, w):
        if isinstance(w, (list, tuple)):
            return [self.word(x) for x in w]
        if not w:
            return 0
        if w not in self.at:
            self.at[w] = len(self.pool)
            self.pool.append(w)
        return self.at[w]

    def add(self, kind, fields, items):
        out = []
        for it in sorted(items, key=lambda i: -i.get('s', 0)):
            row = []
            for f in fields:
                v = it.get(f.rstrip('@'), 0)
                if v is None or v == [] or v == '':
                    v = 0
                if f.endswith('@'):
                    v = self.word(v)
                row.append(v)
            while row and row[-1] == 0:
                row.pop()
            out.append(row)
        self.kinds[kind] = {'f': fields, 'r': out}

    def write(self, name, read):
        OUT.mkdir(parents=True, exist_ok=True)
        data = {'v': 1, 'read': read, 'source': 'Wikidata, CC0', 'pool': self.pool, 'lists': self.lists, 'kinds': self.kinds}
        text = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        (OUT / f'{name}.json').write_text(text, encoding='utf-8')
        print(f'{name}.json: {len(text.encode()) / 1000:.0f} KB, ' + ', '.join(f'{k} {len(v["r"])}' for k, v in self.kinds.items()))


def keep_alias(label, names_, most=5):
    """Short other names worth saying; the label's own spelling needs no second row."""
    out, seen = [], {squash(label)}
    for k in names_:
        s = squash(k)
        if s in seen or not good(k) or len(k) > 32 or len(k) < 2 or not re.search(r'[a-z0-9]', s) or not s.isascii() and not re.match(r'^[\w .\'’&-]+$', s):
            continue
        seen.add(s)
        out.append(k)
    out.sort(key=len)
    return out[:most]


def labels(vals, most=9):
    out = []
    for v in vals:
        if good(v[1]) and v[1] not in out:
            out.append(v[1])
    return out[:most]


class Kind:
    """The raw answers about one kind, ready to be asked."""

    def __init__(self, d):
        self.d = d

    def base(self, q, desc=False, aliases_=5, extra=()):
        l, d, s = self.d['names'][q]
        if q in self.d.get('wish', ()):
            s += 40                                # asked for by name: never cut away
        it = {'q': int(q[1:]), 'n': l, 's': s, 'al': keep_alias(l, list(extra) + self.d['alias'].get(q, [])[:30], aliases_ + len(extra))}
        if desc and d:
            it['d'] = d[:90]
        return it

    def lk(self, q, p):
        return self.d['links'].get(q, {}).get(p, []) if self.d['links'] else []

    def ls(self, q, p, most=9):
        return labels(self.lk(q, p), most)

    def dt(self, q, p):
        return self.d['dates'].get(q, {}).get(p, []) if self.d['dates'] else []

    def si(self, q, p):
        return self.d['si'].get(q, {}).get(p, []) if self.d['si'] else []

    def nu(self, q, p):
        return self.d['num'].get(q, {}).get(p, []) if self.d['num'] else []

    def now(self, q, p):
        """Who holds it today: no end, latest begin."""
        rows_ = [r for r in self.d['terms'].get(p, {}).get(q, []) if not r.get('e') and not r.get('z') and good(r.get('l', ''))]
        best = [r for r in rows_ if 'Preferred' in r.get('rk', '')] or rows_
        return sorted(best, key=lambda r: r.get('b', ''), reverse=True)

    def qs(self):
        return [q for q in self.d['ids'] if q in self.d['names'] and good(self.d['names'][q][0])]


def fetch_states(data):
    """Which US state a place is in, and what country and state birthplaces lie in."""
    want = set()
    for kind in ('city', 'building', 'mountain', 'university', 'lake', 'island', 'waterfall'):
        k = Kind(data[kind])
        want |= {q for q in k.qs() if US in k.ls(q, 'P17') or any(v[0] == 'Q30' for v in k.lk(q, 'P17'))}
    out = defaultdict(list)
    for i, part in chunks(want, 400):
        for r in ask(f'x-state{i}', f'SELECT DISTINCT ?x ?l WHERE {{ VALUES ?x {{ {val(part)} }} ?x wdt:P131+ ?st . ?st wdt:P31 wd:Q35657 ; rdfs:label ?l FILTER(LANG(?l)="en") }}'):
            out[r['x']].append(r['l'])
    born = {v[0] for q in data['people']['ids'] for v in data['people']['links'].get(q, {}).get('P19', []) if re.match(r'Q\d+$', v[0])}
    land, state = {}, {}
    for i, part in chunks(born, 1200):
        for r in ask(f'x-born{i}', f'SELECT ?x ?c ?l WHERE {{ VALUES ?x {{ {val(part)} }} ?x wdt:P17 ?c . ?c rdfs:label ?l FILTER(LANG(?l)="en") }}'):
            land.setdefault(r['x'], []).append(r['l'])
    usa = {q for q in born if US in land.get(q, [])}
    for i, part in chunks(usa, 400):
        for r in ask(f'x-bornstate{i}', f'SELECT DISTINCT ?x ?l WHERE {{ VALUES ?x {{ {val(part)} }} ?x wdt:P131+ ?st . ?st wdt:P31 wd:Q35657 ; rdfs:label ?l FILTER(LANG(?l)="en") }}'):
            state.setdefault(r['x'], r['l'])
    inside = {v[0] for q in data['people']['ids'] for v in data['people']['links'].get(q, {}).get('P19', [])
              if re.search(r'hospital|medical|clinic|maternity|infirmary|nursing|farm|plantation|house|building|apartment', v[1], re.I) and re.match(r'Q\d+$', v[0])}
    town = {}
    for i, part in chunks(inside, 900):
        for r in ask(f'x-town{i}', f'SELECT ?x ?l WHERE {{ VALUES ?x {{ {val(part)} }} ?x wdt:P131 ?t . ?t wdt:P31/wdt:P279* wd:Q486972 ; rdfs:label ?l FILTER(LANG(?l)="en") }}'):
            town.setdefault(r['x'], r['l'])
    return out, land, state, town


def mend(data):
    """Many names carry one label for all languages (mul) and no English one: fetch those too."""
    lost, things = set(), set()
    for d in data.values():
        things |= {q for q in d['ids'] if q not in d['names']}
        for one in (d['links'] or {}).values():
            for vals in one.values():
                lost |= {v[0] for v in vals if not v[1] and re.match(r'Q\d+$', v[0])}
        for rows_ in d['terms'].values():
            for rs in rows_.values():
                lost |= {r['v'] for r in rs if not r.get('l') and re.match(r'Q\d+$', r['v'])}
    name = {}
    for i, part in chunks(lost | things, 1500):
        for r in ask(f'x-mul{i}', f'SELECT ?x ?l WHERE {{ VALUES ?x {{ {val(part)} }} ?x rdfs:label ?l FILTER(LANG(?l)="mul") }}'):
            name.setdefault(r['x'], r['l'])
    about = {}
    for i, part in chunks({q for q in things if q in name}, 1500):
        for r in ask(f'x-muld{i}', f'SELECT ?x ?d ?s WHERE {{ VALUES ?x {{ {val(part)} }} ?x wikibase:sitelinks ?s . OPTIONAL {{ ?x schema:description ?d FILTER(LANG(?d)="en") }} }}'):
            about.setdefault(r['x'], (r.get('d', ''), int(r['s'])))
    for d in data.values():
        for q in list(d['ids']):
            if q not in d['names'] and q in name and q in about:
                d['names'][q] = (name[q], *about[q])
        for one in (d['links'] or {}).values():
            for p, vals in one.items():
                one[p] = [(v[0], name.get(v[0], ''), v[2]) if not v[1] else v for v in vals]
        for rows_ in d['terms'].values():
            for rs in rows_.values():
                for r in rs:
                    if not r.get('l') and r['v'] in name:
                        r['l'] = name[r['v']]
    print(f'  {len(name)} names came from the label for all languages', flush=True)


HOMES = {'John F. Kennedy': 'Brookline, Massachusetts', 'George Washington': 'Westmoreland County, Virginia', 'Franklin Delano Roosevelt': 'Hyde Park, New York', 'Dwight D. Eisenhower': 'Denison, Texas', 'Herbert Hoover': 'West Branch, Iowa',
         'Harry S. Truman': 'Lamar, Missouri', 'Nikola Tesla': 'Smiljan, Croatia', 'George Harrison': 'Liverpool, United Kingdom', 'Margaret Thatcher': 'Grantham, United Kingdom'}


def build_people(d, films, land, state, town, extra, cut):
    k, t = Kind(d), Table()
    everyone = []
    for q in k.qs():
        s = d['names'][q][2]
        nat = [v[0] for v in k.lk(q, 'P27')]
        everyone.append((s * (1.5 if 'Q30' in nat else 1.2 if 'Q145' in nat else 1), q))
    everyone.sort(reverse=True)
    must = {r['x'] for r in extra['presidents']} | {r['x'] for r in extra['oscars']}
    chosen = [q for i, (_, q) in enumerate(everyone) if i < cut or q in must]
    freq = Counter(l for q in chosen for l in k.ls(q, 'P106'))
    nick = defaultdict(list)
    nick['MrBeast'] += ['Mr Beast', 'Mister Beast']
    for a_, n in MONO.items():
        if n and a_ != n:
            nick[n].append(a_)
    given = Counter(d['names'][q][0].split(' ')[0] for q in chosen)
    items = []
    for q in chosen:
        name, desc, s = d['names'][q]
        fame = s
        it = k.base(q, aliases_=3 if fame >= 120 else 2 if fame >= 75 else 1, extra=nick.get(name, []))
        # a single first name is nobody in particular
        it['al'] = [x for x in it['al'] if x in nick.get(name, []) or ' ' in x or given[x] < 3]
        it['al'] = [x for x in it['al'] if x in nick.get(name, []) or len(x) < 26]
        desc = re.sub(r'\s*\((?:born|b\.|c\.|\d|-|–|died|active|fl\.|BC|AD)[^)]*\)', '', desc or '').strip()
        it['d'] = desc if len(desc) <= 66 else desc[:66].rsplit(',', 1)[0].rsplit(' and ', 1)[0] if re.search(r',| and ', desc[:66]) else desc[:90]
        b, e = one_day(k.dt(q, 'P569')), one_day(k.dt(q, 'P570'))
        if k.dt(q, 'P570') and not e:
            e = None
            it['gone'] = 1                         # dead, but the day is in doubt: say nothing about age
        it['b'], it['e'] = code(b), code(e)
        if it.get('gone'):
            it['b'] = 0
        places = [v for v in k.lk(q, 'P19') if good(v[1])]
        if len(places) == 1:
            pq, pl, _ = places[0]
            if re.search(r'hospital|medical|clinic|maternity|infirmary|nursing|\bfarm\b|plantation|\bhouse\b|building|apartment', pl, re.I):
                pl = town.get(pq, '')
            more = state.get(pq) or ('' if len(land.get(pq, [])) != 1 else land[pq][0])
            more = {"People's Republic of China": 'China', 'Republic of Ireland': 'Ireland'}.get(more, more)
            pl = re.sub(r'^(former )?\d+(st|nd|rd|th) arrondissement of ', '', pl)
            if re.search(r'^\d|National (Historic|Monument)|Historic Site|Birthplace|Memorial|Farmhouse|Cottage$|Estate$', pl):
                pl, more = HOMES.get(name, more), ''
            it['bp'] = '' if not pl else pl if not more or more in pl or pl == 'Washington, D.C.' else f'{pl}, {more}'
        nat = k.ls(q, 'P27')
        it['c'] = nat[0] if len(nat) == 1 else US if US in nat and re.search(r'\bAmerican\b', desc) else 0
        h = middle(k.si(q, 'P2048'), 1.3, 2.5, 0.03)
        it['h'] = num(h * 100) if h else 0
        ch = {v[0] for v in k.nu(q, 'P1971')}
        it['ch'] = int(ch.pop()) if len(ch) == 1 else 0
        x = {v[0] for v in k.lk(q, 'P21')}
        it['x'] = 1 if x & {'Q6581072', 'Q1052281'} else 2 if x & {'Q6581097', 'Q2449503'} else 0
        sp, seen = [], set()
        for r in sorted(d['terms']['P26'].get(q, []), key=lambda r: r.get('b', '9')):
            if not good(r.get('l', '')) or (r['v'], r.get('b', '')[:4]) in seen:
                continue
            seen.add((r['v'], r.get('b', '')[:4]))
            end = iso(r.get('e')) or iso(r.get('z'))
            one = [r['l'], (iso(r.get('b')) or [0])[0], end[0] if end else 0]
            while one[-1] == 0:
                one.pop()
            sp.append(one)
        it['sp'] = sp[:8] if fame >= 75 or 'Q30' in [v[0] for v in k.lk(q, 'P27')] else 0
        occ = sorted(k.ls(q, 'P106', 30), key=lambda o: (squash(o) not in squash(desc), -freq[o]))
        it['occ'] = occ[:3]
        w = [x_ for x_ in k.ls(q, 'P800', 30) if len(x_) < 45]
        w = sorted(dict.fromkeys(w + films['by'].get(name, [])[:3]), key=lambda x_: -films['fame'].get(x_, 0))
        acts = films['cast'].get(name, [])
        dirs = films['dir'].get(name, [])
        if re.search(r'\b(actor|actress)\b', desc) and len(acts) >= 2:
            w = acts
        elif re.search(r'\bfilm ?maker|film director\b', desc) and len(dirs) >= 2:
            w = dirs
        elif not w and len(acts) >= 2:
            w = acts
        it['w'] = w[:3 if fame >= 80 else 2]
        if re.search(r'politician|president|prime minister|chancellor|dictator|monarch|emperor|empress|\bking\b|\bqueen\b|supreme leader|\bpope\b|statesman|revolutionary', desc, re.I) and not re.search(r'philosoph|writer|author|novelist|poet|playwright|actor|scientist|polymath', desc, re.I) and name not in ('Winston Churchill', 'Karl Marx', 'Che Guevara', 'Marcus Aurelius', 'Adolf Hitler'):
            it['w'] = 0                            # a book signed by a president is not what he is known for
        elif re.search(r'singer|rapper|musician|guitarist|songwriter|pianist|record producer', desc) and it['w'] and not k.ls(q, 'P800', 30):
            it['w'] = 0                            # small film parts of singers
        if name in KNOWN_FOR:
            it['w'] = KNOWN_FOR[name]
        if name in ('Donald Trump Jr.', 'Michael Bloomberg'):
            it['sp'] = 0                           # a wedding without any source
        if name == 'Pavel Durov':
            it['ch'] = 0
        if name in ('Victoria', 'Queen Victoria'):
            it['h'] = 0
        rn = [v[0] for v in k.lk(q, 'P1477') if good(v[0]) and re.match(r"^[\w .,'’\"“”()-]+$", v[0])]
        if rn and squash(rn[0]).split(' ')[-1] != squash(name).split(' ')[-1] and len(rn) == 1:
            it['rn'] = rn[0]
        items.append(it)
    t.add('person', ['q', 'n', 's', 'd', 'b', 'e', 'bp@', 'x', 'c@', 'occ@', 'al', 'h', 'w', 'sp', 'ch', 'rn'], items)
    pres = {}
    for r in extra['presidents']:
        b = iso(r['b'])
        if b:
            pres[tuple(b)] = (r['l'], r.get('e'))
    order_ = sorted(pres.items())
    t.lists['presidents'] = [[i + 1, n, code(list(b)), code(iso(e)) if e else 0] for i, (b, (n, e)) in enumerate(order_)]
    return t, items


# sights whose page leaves out what everyone asks
SIGHTS = {'Notre-Dame de Paris': dict(y=1345, city='Paris'), 'Flatiron Building': dict(y=1902, city='New York City'), 'London Eye': dict(y=2000, arch=0, city='London'), 'United States Capitol': dict(y=1800, arch=['William Thornton']), 'Petronas Towers': dict(y=1998), 'Buckingham Palace': dict(y=1703, arch=0),
          'Forbidden City': dict(y=1420), 'Brandenburg Gate': dict(arch=['Carl Gotthard Langhans'], city='Berlin'), 'British Museum': dict(y=1753), 'CN Tower': dict(h=553, y=1976, city='Toronto'), 'Burj Khalifa': dict(arch=['Adrian Smith'], h=828, y=2010, city='Dubai'), 'Pantheon': dict(y=126, arch=0, city='Rome'),
          "St. Peter's Basilica": dict(y=1626, arch=0), 'Space Needle': dict(h=184, y=1962, city='Seattle', arch=0), 'Colosseum': dict(city='Rome', y=80), 'Chrysler Building': dict(h=319, y=1930, city='New York City', fl=77), 'Elizabeth Tower': dict(city='London', y=1859), 'Big Ben': dict(city='London', y=1859), 'Taj Mahal': dict(city='Agra', y=1653), 'Washington Monument': dict(city='Washington, D.C.', y=1884), 'Empire State Building': dict(arch=['William F. Lamb'], fl=102, h=443, city='New York City'), 'Mount Rushmore': dict(city='Keystone', st='South Dakota', y=1941), 'Statue of Liberty': dict(h=46, y=1886, arch=['Frédéric Auguste Bartholdi']), 'Sagrada Família': dict(y=1882, arch=['Antoni Gaudí'], city='Barcelona'),
          'Golden Gate Bridge': dict(city='San Francisco', st='California', y=1937), 'Hoover Dam': dict(st=['Nevada', 'Arizona'], y=1936), 'White House': dict(city='Washington, D.C.', y=1800, arch=['James Hoban'])}


def build_places(D, statemap):
    t = Table()
    alias = lambda kind, n: MORE.get((kind, n), [])
    # ---- cities first: countries look their biggest up here
    k = Kind(D['city'])
    today = {D['country']['names'][q][0] for q in Kind(D['country']).qs()} - {'Russian Empire', 'Kingdom of Great Britain', 'Kingdom of Romania', 'Polish–Lithuanian Commonwealth'}
    cities = []
    for q in k.qs():
        n = D['city']['names'][q][0]
        pop, popy = newest(k.nu(q, 'P1082'))
        c = [x for x in k.ls(q, 'P17') if x in today] or k.ls(q, 'P17')
        if not pop or not c:
            continue
        it = k.base(q, aliases_=2, extra=alias('city', n))
        it['al'] = [x for x in it['al'] if x in alias('city', n) or len(x) > 3]
        it.update(pop=int(pop), popy=popy, c=c[0] if len(c) == 1 else 0)
        if n == 'Canberra' and popy < 2020:
            it.update(pop=473000, popy=2024, kp=1)
        el = middle(k.si(q, 'P2044'), -60, 5300, 0.2)
        it['el'] = num(el) if el > 0 else 0
        it['la'], it['lo'] = D['city']['at'].get(q, (0, 0))
        st = statemap.get(q, [])
        it['st'] = st[0] if len(set(st)) == 1 else 0
        if US in c and not it['st'] and n != 'Washington, D.C.':
            continue
        may = k.now(q, 'P6') if D['city']['terms'].get('P6') else []
        it['may'] = may[0]['l'] if may and US in c and it['s'] > 80 and may[0].get('b', '') >= '2025-06' else 0
        if not it['c']:
            continue
        cities.append(it)
    cities.sort(key=lambda i: -i['s'])
    capitals = {v for kk in ('country', 'state') for q in D[kk]['ids'] for v in Kind(D[kk]).ls(q, 'P36')}
    cities = [c for i, c in enumerate(cities) if i < 1350 or c['c'] == US or c['n'] in capitals]
    # ---- countries
    k = Kind(D['country'])
    lands = []
    short = {"People's Republic of China": 'China', 'Kingdom of the Netherlands': 'Netherlands', 'Kingdom of Denmark': 'Denmark', 'Republic of Ireland': 'Ireland', 'The Bahamas': 'Bahamas', 'The Gambia': 'Gambia', 'Georgia (country)': 'Georgia'}
    tidy_ = lambda n: short.get(n, n)
    for q in k.qs():
        n = tidy_(D['country']['names'][q][0])
        if q in ('Q29999', 'Q756617', 'Q172107', 'Q161885', 'Q34266', 'Q203493'):
            continue                              # kingdoms of old, and two that stand twice
        pop, popy = newest(k.nu(q, 'P1082'))
        byhand = 0
        if n in POP24 and popy < 2024:
            pop, popy, byhand = float(POP24[n]) * 1e6, 2024, 1
        area = middle(k.si(q, 'P2046'), 1e5, 2e13, 0.35) or LAND.get(n, {}).get('area', 0) * 1e6
        if not pop or not area:
            print('  country without numbers:', n, pop, area)
            continue
        it = k.base(q, aliases_=3, extra=alias('country', n) + alias('country', D['country']['names'][q][0]))
        it['n'] = n
        cap_ = k.ls(q, 'P36')
        it.update(pop=int(pop), popy=popy, kp=byhand, area=sig(area / 1e6, 5), cap=cap_[0] if len(cap_) == 1 else cap_)
        it['cur'] = [x[:1].lower() + x[1:] if x in ('Euro',) else x for x in k.ls(q, 'P38', 3)]
        it['lang'] = [x for x in k.ls(q, 'P37', 14) if 'Sign Language' not in x]
        cont = CONTINENTS.get(n) or [{'Insular Oceania': 'Oceania', 'Australian continent': 'Oceania', 'Australia': 'Oceania', 'Americas': 'North America', 'Eurasia': 'Asia', 'Central America': 'North America'}.get(x, x) for x in k.ls(q, 'P30')]
        it['cont'] = list(dict.fromkeys(cont))
        ho, hg = k.now(q, 'P35'), k.now(q, 'P6')
        it['ho'], it['hg'] = ho[0]['l'] if ho and n in WATCHED else 0, hg[0]['l'] if hg and n in WATCHED else 0
        role = lambda p: next(iter(k.ls(q, p)), 0)
        it['hor'], it['hgr'] = role('P1906') if it['ho'] else 0, role('P1313') if it['hg'] else 0
        if it['hor'] and it['hor'] == it['hgr'] and it['ho'] != it['hg']:
            it['hg'] = it['hgr'] = 0
        life, lifey = newest(k.nu(q, 'P2250'))
        it['life'], it['lifey'] = num(life, 1) if 40 < life < 95 else 0, lifey
        call = [v[0] for v in k.lk(q, 'P474')]
        it['call'] = call[0] if len(call) == 1 else 0
        hp = k.ls(q, 'P610')
        it['hp'] = hp[0] if len(hp) == 1 else 0
        it['nb'] = [tidy_(x) for x in k.ls(q, 'P47', 30)]
        gdp, gdpy = newest([v for v in k.nu(q, 'P2131') if v[1] == 'Q4917'])
        it['gdp'], it['gdpy'] = sig(gdp / 1e9, 4), gdpy
        if n in GDP24 and not (gdp and gdpy >= 2023):
            it['gdp'], it['gdpy'], it['kg'] = GDP24[n], 2024, 1
        dr = {v[0] for v in k.lk(q, 'P1622')}
        it['dr'] = 1 if dr and dr <= {'Q13196750', 'Q11920728'} else 2 if dr == {'Q14565199'} else 0
        it['la'], it['lo'] = D['country']['at'].get(q, (0, 0))
        it.update(LAND.get(n, {}))
        lands.append(it)
    have = {c['n'] for c in lands}
    full = {D['country']['names'][q][0]: tidy_(D['country']['names'][q][0]) for q in k.qs()}
    land_ = {frozenset((a.strip(), b.strip())) for part in re.split(r'[;\n]', BORDERS) for a, bs in [part.split(':')] for b in bs.split(',')}
    print('  borders with an unknown name:', sorted({x for p_ in land_ for x in p_} - have))
    for c in lands:
        mine = sorted(x for p_ in land_ if c['n'] in p_ for x in p_ if x != c['n'] and x in have)
        more = [x for x in mine if x not in c['nb']]
        if more:
            print('  border not on the page:', c['n'], more)
        c['nb'] = [x for x in c['nb'] if x in mine] + more
    for c in cities:
        c['c'] = full.get(c['c'], c['c'])
    for c in lands:                              # the biggest city: by hand, or plainly the biggest of the table
        own = sorted([x for x in cities if x['c'] == c['n']], key=lambda x: -x['pop'])
        b = BIGGEST.get(c['n'])
        if b and any(x['n'] == b for x in own):
            c['big'] = b
        elif b:
            print('  biggest city not in the table:', c['n'], b)
        elif len(own) > 1 and own[0]['pop'] > own[1]['pop'] * 1.6 and own[0]['n'] == c['cap']:
            c['big'] = own[0]['n']
    # ---- states
    k = Kind(D['state'])
    by = {r.split('|')[0]: (i + 1, *r.split('|')[1:]) for i, r in enumerate(STATES.split('\n'))}
    states = []
    for q in k.qs():
        n = D['state']['names'][q][0]
        if n not in by:
            print('  state?', n)
            continue
        ord_, join, nick, big_ = by[n]
        pop, popy = newest(k.nu(q, 'P1082'))
        it = k.base(q, aliases_=0)
        it['al'] = []
        cap_ = k.ls(q, 'P36')
        it.update(pop=int(pop), popy=popy, area=sig(middle(k.si(q, 'P2046'), 1e8, 2e13, 0.2) / 1e6, 5), cap=cap_[0] if cap_ else print('  no capital', n, k.lk(q, 'P36')), ord=ord_, join=int(join), nick=nick)
        it['big'] = big_ if any(c['n'] == big_ and c['st'] == n for c in cities) else 0
        if not it['big']:
            print('  state city not in the table:', n, big_)
        it['hp'] = next(iter(k.ls(q, 'P610')), 0)
        it['nb'] = [x for x in k.ls(q, 'P47', 30) if x in by and x != n]
        it['la'], it['lo'] = D['state']['at'].get(q, (0, 0))
        gov = {g['l'] for g in k.now(q, 'P6')}    # only the states that did not vote in November 2026, and only where the page and our own list agree
        it['gov'] = GOVERNORS[n] if GOVERNORS.get(n) in gov else 0
        it['nb'] = [x for x in it['nb'] if (n, x) not in APART and (x, n) not in APART]
        states.append(it)
    parts = [  # the four parts of the United Kingdom count as countries in every pub, not in a ranking
        dict(q=21, n='England', s=150, pop=57700000, popy=2023, area=130310, cap='London', cur=['pound sterling'], lang=['English'], cont=['Europe'], nb=['Scotland', 'Wales'], big='London', ho='Charles III', hor='king of the United Kingdom', part=1, hp='Scafell Pike'),
        dict(q=22, n='Scotland', s=150, pop=5490000, popy=2023, area=77910, cap='Edinburgh', cur=['pound sterling'], lang=['English', 'Scots', 'Scottish Gaelic'], cont=['Europe'], nb=['England'], part=1, hp='Ben Nevis'),
        dict(q=25, n='Wales', s=140, pop=3160000, popy=2023, area=20780, cap='Cardiff', cur=['pound sterling'], lang=['Welsh', 'English'], cont=['Europe'], nb=['England'], part=1),
        dict(q=26, n='Northern Ireland', s=130, pop=1920000, popy=2023, area=14130, cap='Belfast', cur=['pound sterling'], cont=['Europe'], nb=['Ireland'], part=1),
    ]
    t.add('country', ['q', 'n', 's', 'al', 'cap', 'pop', 'popy', 'kp', 'area', 'cont@', 'c@', 'cur@', 'lang@', 'ho', 'hor', 'hg', 'hgr', 'life', 'lifey', 'call', 'hp', 'nb@', 'big', 'gdp', 'gdpy', 'kg', 'dr', 'la', 'lo', 'part'], lands + parts)
    t.add('state', ['q', 'n', 's', 'al', 'cap', 'pop', 'popy', 'area', 'ord', 'join', 'nick', 'big', 'hp', 'nb@', 'gov', 'la', 'lo'], states)
    t.add('city', ['q', 'n', 's', 'al', 'c@', 'st@', 'pop', 'popy', 'kp', 'el', 'la', 'lo', 'may'], cities)

    def where(k_, q, it, state_=True):
        c = [short.get(full.get(x, x), full.get(x, x)) for x in k_.ls(q, 'P17', 12)]
        it['c'] = c[0] if len(c) == 1 else c
        st = sorted(set(statemap.get(q, []))) if state_ else []
        it['st'] = st[0] if len(st) == 1 and c == [US] else 0
        return it

    def simple(kind, least, make, fields, cut=9999):
        k_ = Kind(D[kind])
        items = []
        for q in k_.qs():
            it = k_.base(q, aliases_=3, extra=alias(kind, D[kind]['names'][q][0]))
            it = make(k_, q, it)
            if it and sum(1 for f in least if it.get(f)) == len(least):
                items.append(it)
        items.sort(key=lambda i: -i['s'])
        t.add(kind, fields, items[:cut])
        return items[:cut]

    def mountain(k_, q, it):
        it['el'] = num(middle(k_.si(q, 'P2044'), 20, 8900, 0.02))
        return where(k_, q, it)

    def river(k_, q, it):
        ln = middle(k_.si(q, 'P2043'), 2e3, 7.2e6, 0.12)
        it['len'] = sig(ln / 1000, 4)
        m = k_.ls(q, 'P403')
        it['mouth'] = m[0] if len(m) == 1 else 0
        it['n'] = re.sub(r' \(river\)$', '', it['n'])
        return where(k_, q, it)

    def lake(k_, q, it):
        it['area'] = sig(middle(k_.si(q, 'P2046'), 1e4, 4.5e11, 0.2) / 1e6, 4)
        it['dep'] = num(middle(k_.si(q, 'P4511'), 1, 1700, 0.1))
        return where(k_, q, it) if it['area'] or it['dep'] else None

    def island(k_, q, it):
        it['area'] = sig(middle(k_.si(q, 'P2046'), 1e4, 2.3e12, 0.1) / 1e6, 4)
        p, y = newest(k_.nu(q, 'P1082'))
        it['pop'], it['popy'] = int(p), y
        return where(k_, q, it)

    def desert(k_, q, it):
        it['area'] = sig(middle(k_.si(q, 'P2046'), 1e8, 1.5e13, 0.15) / 1e6, 3)
        return where(k_, q, it)

    def sea(k_, q, it):
        it['area'] = sig(middle(k_.si(q, 'P2046'), 1e8, 2e14, 0.15) / 1e6, 4)
        it['dep'] = num(max([v[0] for v in k_.si(q, 'P4511')] or [0]) if it['n'].endswith(' Ocean') else middle(k_.si(q, 'P4511'), 1, 11100, 0.08))
        return it if it['area'] or it['dep'] else None

    def fall(k_, q, it):
        it['h'] = num(middle(k_.si(q, 'P2048'), 2, 1000, 0.05), 1)
        return where(k_, q, it)

    def continent(k_, q, it):
        if it['n'] not in ('Africa', 'Asia', 'Europe', 'North America', 'South America', 'Antarctica', 'Oceania'):
            return None
        p, y = newest(k_.nu(q, 'P1082'))
        it['area'] = {'Africa': 30370000, 'Asia': 44580000, 'Europe': 10180000, 'North America': 24710000, 'South America': 17840000, 'Antarctica': 14200000, 'Oceania': 8530000}[it['n']]
        it['pop'] = {'Africa': 1550000000, 'Asia': 4835000000, 'Europe': 744000000, 'North America': 617000000, 'South America': 438000000, 'Oceania': 46600000}.get(it['n'], 0)
        it['popy'] = 2025 if it['pop'] else 0
        it['al'] = []
        return it

    def building(k_, q, it):
        h = middle(k_.si(q, 'P2048'), 3, 840, 0.06)
        it['h'] = num(h, 0 if h > 60 else 1)
        y = first_day(k_.dt(q, 'P1619')) or first_day(k_.dt(q, 'P571'))
        it['y'] = y[0] if y else 0
        it['arch'] = k_.ls(q, 'P84', 3)
        ln = middle(k_.si(q, 'P2043'), 30, 2.2e7, 0.06)
        it['len'] = num(ln) if re.search(r'bridge|causeway|viaduct|tunnel|wall|canal|dam', it['n'], re.I) else 0
        seats = [v[0] for v in k_.nu(q, 'P1083')]
        it['seats'] = int(max(seats)) if seats and max(seats) >= 1000 and min(seats) > 0.9 * max(seats) else 0
        fl = [v[0] for v in k_.nu(q, 'P1101')]
        it['fl'] = int(fl[0]) if len(fl) == 1 and 3 < fl[0] < 200 else 0
        where(k_, q, it)
        loc = [re.sub(r'^\d+(st|nd|rd|th) arrondissement of ', '', x) for x in k_.ls(q, 'P131')]
        loc = [{'Roma Capitale': 'Rome', 'City of Westminster': 'London', 'City of London': 'London'}.get(x, x) for x in loc]
        loc = ['New York City' if x in ('Manhattan', 'Brooklyn', 'Queens', 'The Bronx', 'Staten Island') else x for x in loc]
        if len(loc) == 1 and loc[0] not in (it['c'], it.get('st')) and not re.search(r'County|arrondissement|Province|Region|district|District|Governorate|Municipality', loc[0]):
            it['city'] = loc[0]
        it['d'] = D['building']['names'][q][1][:80]
        if it['n'] in ('barn', 'Aktobe', 'Bastille', 'David', 'Golan Heights', 'Lake Baikal', 'Mount Damavand', 'Tibetan Plateau', 'Deccan Plateau', 'Wrangel Island', 'Venus de Milo', 'Kremlin', 'Al-Masjid Al-Haram', 'Samarra'):
            return None
        if it['n'] in SIGHTS:
            it.update(SIGHTS[it['n']], k=1)
        return it

    base = ['q', 'n', 's', 'al']
    simple('mountain', ['el'], mountain, base + ['el', 'c@', 'st@'])
    simple('river', ['len'], river, base + ['len', 'c@', 'mouth'], 520)
    simple('lake', [], lake, base + ['area', 'dep', 'c@', 'st@'], 330)
    simple('island', ['area'], island, base + ['area', 'c@', 'st@', 'pop', 'popy'], 420)
    simple('desert', ['area'], desert, base + ['area', 'c@'])
    simple('sea', [], sea, base + ['area', 'dep'])
    simple('continent', [], continent, base + ['area', 'pop', 'popy'])
    simple('waterfall', ['h'], fall, base + ['h', 'c@', 'st@'])
    simple('building', [], building, base + ['d', 'h', 'y', 'city@', 'c@', 'st@', 'arch@', 'len', 'fl', 'seats', 'k'], 780)
    t.lists['countries'] = COUNTRY_COUNT
    return t


PLAYS = re.compile(r'\b(actor|actress|comedian|performer|entertainer|rapper|singer|musician|wrestler|dancer|model|filmmaker|bodybuilder|martial artist|magician|television|presenter|drag queen)\b', re.I)


def fetch_cast(data):
    """Who has a part with a name in it, and who counts the film among his best work."""
    part, pride = defaultdict(set), defaultdict(set)
    for kind in ('film', 'series'):
        for i, ids in chunks(data[kind]['ids'], 600):
            for r in ask(f'x-part-{kind}{i}', f'SELECT DISTINCT ?f ?v WHERE {{ VALUES ?f {{ {val(ids)} }} ?f p:P161 ?st . ?st ps:P161 ?v ; pq:P453 ?c }}'):
                part[r['f']].add(r['v'])
            for r in ask(f'x-pride-{kind}{i}', f'SELECT DISTINCT ?f ?v WHERE {{ VALUES ?f {{ {val(ids)} }} ?v wdt:P800 ?f }}'):
                pride[r['f']].add(r['v'])
    return part, pride


def leads(q_, title, vals, people, cast, died, year_, most=5, strict=False, by=()):
    """The best known players, the best known first; people who only passed by are left out."""
    part, pride = cast[0].get(q_, set()), cast[1].get(q_, set())
    named = sum(1 for v in vals if v[0] in part) >= 3
    got = []
    for q, l, n in vals:
        d = people.get(q)
        if not good(l) or (d and not PLAYS.search(d[1])) or (l in by and not (d and re.search(r'actor|actress|comedian|comic', d[1]))):
            continue
        if died.get(q, 9999) < year_ - 2 or (strict and q not in pride):
            continue                               # old footage is no part; in a series only those who count it among their best work
        got.append((min(n, 110) * (1.3 if q in part else 0.6 if named else 1) * (2 if q in pride else 1), n, l))
    got = sorted(got, reverse=True)[:most]
    out = list(dict.fromkeys(l for _, n, l in sorted(got, key=lambda g: (-(g[0] >= 0.6 * got[0][0]), -g[1]))))
    want, known = LEADS.get(title, ''), {l for _, l, _ in vals}
    want = [l for l in want.split('/') if l in known]
    if len(want) >= 2:                             # the order is ours, the names are from the page
        return (want + ([] if strict else [l for l in out if l not in want]))[:most]
    return [] if strict and len(out) < 3 else out


def hand_songs():
    out = []
    for l in '''Africa|Toto|1982;Piano Man|Billy Joel|1973;Sunflower|Post Malone/Swae Lee|2018;Flowers|Miley Cyrus|2023;Juicy|The Notorious B.I.G.|1994;Highway to Hell|AC/DC|1979;Bad Moon Rising|Creedence Clearwater Revival|1969;Like a Virgin|Madonna|1984
Maggie May|Rod Stewart|1971;Ace of Spades|Motörhead|1980;Jump|Van Halen|1983;Paranoid|Black Sabbath|1970;Starboy|The Weeknd|2016;Yeah!|Usher|2004;Heroes|David Bowie|1977;Circles|Post Malone|2019;Congratulations|Post Malone|2016;The Final Countdown|Europe|1986'''.replace('\n', ';').split(';'):
        n, by, y = l.split('|')
        out.append(dict(n=n, by=by.split('/') if by != 'AC/DC' else [by], y=int(y), s=190, k=1))
    return out


HAND = {'song': hand_songs(), 'painting': [dict(n='Sistine Chapel ceiling', al=['Sistine Chapel', 'ceiling of the Sistine Chapel'], by=['Michelangelo'], y=1512, s=90, k=1)]}
# songs best known from someone else than the first to record them
FAMOUS = {'Hound Dog': 'Elvis Presley', 'Respect': 'Aretha Franklin', 'Twist and Shout': 'The Beatles', 'Tainted Love': 'Soft Cell', 'Fly Me to the Moon': 'Frank Sinatra', 'Suspicious Minds': 'Elvis Presley', 'I Will Always Love You': 'Whitney Houston',
          'Girls Just Want to Have Fun': 'Cyndi Lauper', 'Unchained Melody': 'The Righteous Brothers', 'Theme from New York, New York': 'Frank Sinatra', 'La Bamba': 'Ritchie Valens', 'Rudolph the Red-Nosed Reindeer': 'Gene Autry'}
DROP = {('film', 'The Lord of the Rings'), ('song', 'Kiss'), ('song', 'Hypnotize'), ('song', 'Without You'), ('song', 'God Save the Queen')}          # never what is meant
# bands and singers of cover versions the pages name beside, or instead of, the one who made the song known
COVERS = set('''Black Ingvars;Thorleifs;Drifters;Anne Sofie von Otter;Åsa Jinder;Leif Bloms;Jill Johnson;Sanna Nielsen;Magnus Carlsson;Susan Boyle;A-Teens;Simons;Louise Plowright;Pierce Brosnan;Amanda Seyfried;Kevin MacLeod;Christer Sjögren;Arvingarna;Jan Malmsjö;Charlotte Perrelli;Smith & Thell;The Playtones;Shirley Clamp;Familjen Sigfridsson;Trombo Combo;Werner och Werner;Lena Maria Vendelius;Carola Häggkvist;Fast Food Rockers;Darren Criss;group of humans;Eumir Deodato;Geneviève Racette;Mohammed Ramadan;Sukriti Kakar;Ingmar Nordström;Mia Marianne och Per Filip;Malena Ernman;Tito Beltrán;Elisa's;Zara Larsson;Dave Matthews Band'''.split(';'))
# read and put right by hand: song = who made it known = year
SONGS = {t_: (['AC/DC'] if w == 'AC/DC' else w.split('/'), int(y)) for t_, w, y in (x.split('=') for x in '''Levitating=Dua Lipa=2020
Everybody Wants to Rule the World=Tears for Fears=1985
Oops!... I Did It Again=Britney Spears=2000
Ring of Fire=Johnny Cash=1963
I Walk the Line=Johnny Cash=1956
Folsom Prison Blues=Johnny Cash=1955
Mandy=Barry Manilow=1974
Forever and Ever, Amen=Randy Travis=1987
Thunder Road=Bruce Springsteen=1975
The House of the Rising Sun=The Animals=1964
Party in the U.S.A.=Miley Cyrus=2009
You Shook Me All Night Long=AC/DC=1980
Under Pressure=Queen/David Bowie=1981
My Heart Will Go On=Celine Dion=1997
Dancing Queen=ABBA=1976
Gimme! Gimme! Gimme! (A Man After Midnight)=ABBA=1979
If I Were a Boy=Beyoncé=2008
Hit the Road Jack=Ray Charles=1961
Moon River=Audrey Hepburn=1961
Fairytale=Alexander Rybak=2009
Believe=Cher=1998
Bad Guy=Billie Eilish=2019
Happy Xmas (War Is Over)=John Lennon/Yoko Ono=1971
Don't Stop 'Til You Get Enough=Michael Jackson=1979
Tennessee Whiskey=Chris Stapleton=2015
Free as a Bird=The Beatles=1995
Somebody That I Used to Know=Gotye/Kimbra=2011
Strange Fruit=Billie Holiday=1939
Over the Rainbow=Judy Garland=1939
La Bamba=Ritchie Valens=1958
Girls Just Want to Have Fun=Cyndi Lauper=1983
Rudolph the Red-Nosed Reindeer=Gene Autry=1949
Shallow=Lady Gaga/Bradley Cooper=2018
Crazy in Love=Beyoncé/Jay-Z=2003
Despacito=Luis Fonsi/Daddy Yankee=2017
Gold Digger=Kanye West/Jamie Foxx=2005
Candy Shop=50 Cent/Olivia=2005
Sicko Mode=Travis Scott/Drake=2018
No Diggity=Blackstreet/Dr. Dre=1996
California Gurls=Katy Perry/Snoop Dogg=2010
Girlfriend=Avril Lavigne=2007
Bring Me to Life=Evanescence=2003
Just Dance=Lady Gaga=2008
Uptown Funk=Mark Ronson/Bruno Mars=2014
I Wanna Dance with Somebody=Whitney Houston=1987
Do They Know It's Christmas?=Band Aid=1984
Bad Blood=Taylor Swift=2015
E.T.=Katy Perry/Kanye West=2011
Still D.R.E.=Dr. Dre/Snoop Dogg=1999
Smells Like Teen Spirit=Nirvana=1991
Killer Queen=Queen=1974
Proud Mary=Creedence Clearwater Revival=1969
Santa Claus Is Coming to Town=Bruce Springsteen=1975'''.split('\n'))}
BOOKS = {'Mein Kampf': (['Adolf Hitler'], 1925), 'Verity': (['Colleen Hoover'], 2018), 'Atomic Habits': (['James Clear'], 2018), 'Encyclopédie': (['Denis Diderot', "Jean le Rond d'Alembert"], 1751), 'The Master and Margarita': (['Mikhail Bulgakov'], 1967), "King Solomon's Mines": (['H. Rider Haggard'], 1885),
         'The Last of the Mohicans': (['James Fenimore Cooper'], 1826), 'A Portrait of the Artist as a Young Man': (['James Joyce'], 1916), 'The 4-Hour Workweek': (['Tim Ferriss'], 2007), 'A Scandal in Bohemia': (['Arthur Conan Doyle'], 1891), 'The Mousetrap': (['Agatha Christie'], 1952), 'Matilda': (['Roald Dahl'], 1988),
         "The Hitchhiker's Guide to the Galaxy": (['Douglas Adams'], 1979), 'The Island of Dr Moreau': (['H. G. Wells'], 1896), 'Principia Mathematica': (['Bertrand Russell', 'Alfred North Whitehead'], 1910), 'The Comedy of Errors': (['William Shakespeare'], 0), 'Anabasis': (['Xenophon'], 0), 'Bhagavata Purana': (['Vyasa'], 0),
         'The Gold-Bug': (['Edgar Allan Poe'], 1843), 'Federalist Papers': (['Alexander Hamilton', 'James Madison', 'John Jay'], 1788), "Grimms' fairy tales": (['Jacob Grimm', 'Wilhelm Grimm'], 1812), 'The Heart of a Dog': (['Mikhail Bulgakov'], 0), 'Mother Courage and Her Children': (['Bertolt Brecht'], 0)}


TOWN = {'Harvard University': 'Cambridge', 'Massachusetts Institute of Technology': 'Cambridge', 'Stanford University': 'Stanford', 'University of Cambridge': 'Cambridge', 'Columbia University': 'New York City', 'New York University': 'New York City', 'Johns Hopkins University': 'Baltimore', 'Boston University': 'Boston',
        'University of Toronto': 'Toronto', 'University of Virginia': 'Charlottesville', 'University of Notre Dame': 'Notre Dame', 'University of Wisconsin–Madison': 'Madison', 'University of Edinburgh': 'Edinburgh', 'University of London': 'London', 'University of Glasgow': 'Glasgow', 'Imperial College London': 'London',
        "King's College London": 'London', 'London School of Economics and Political Science': 'London', 'University of Sydney': 'Sydney', 'University of California': 0, 'Uppsala University': 'Uppsala', 'Lund University': 'Lund', 'University of Copenhagen': 'Copenhagen', 'Istanbul University': 'Istanbul', 'University of Manchester': 'Manchester'}
RIJKS = 'Rijksmuseum'
ART = {'Manneken Pis': dict(at=0), "Christina's World": dict(at='Museum of Modern Art'), 'Water Lilies': dict(at=0), 'Balloon Dog': dict(at=0), 'The Night Watch': dict(at=RIJKS), 'The Milkmaid': dict(at=RIJKS), 'The Birth of Venus': dict(at='Uffizi Gallery'), 'Salvator Mundi': dict(at=0, by=['Leonardo da Vinci']),
       'Statue of Liberty': dict(by=['Frédéric Auguste Bartholdi']), 'Christ the Redeemer': dict(by=['Paul Landowski'], y=1931), 'Bal du moulin de la Galette': dict(at="Musée d'Orsay"), 'Bust of Queen Nefertiti': dict(at='Neues Museum'), 'The Great Wave off Kanagawa': dict(at=0, y=1831), 'Sunflowers': dict(at=0),
       'The Scream': dict(at='National Museum of Norway'), 'The Motherland Calls': dict(y=1967), 'The Two Fridas': dict(at='Museo de Arte Moderno'), 'The Thinker': dict(by=['Auguste Rodin'], y=1904)}


READ_YEAR = 2026


def put_right(kind, it):
    """The hand corrections for songs, books and games; None = better without it."""
    n = it['n']
    if kind == 'song' and not it.get('k'):
        if n in SONGS:
            it['by'], it['y'] = SONGS[n]
            it.update(k=1, fam=0)
        else:
            it['by'] = [x for x in it['by'] or [] if x not in COVERS]
            if len(it['by']) > 3 or not it['y'] or it['y'] < 1940:
                it['by'] = []                      # old songs belong to nobody who sang them later
            if not it['by'] and not it['wr']:
                return None
    if kind == 'book':
        if n == 'Frankenstein' and 'Mary Shelley' not in it['by']:
            return None
        if n in BOOKS:
            it['by'], it['y'] = BOOKS[n]
            it['k'] = 1
    if kind == 'painting':
        if n == 'caryatid':
            return None
        it.update(ART.get(n, {}))
    if kind == 'album' and n in ('Led Zeppelin IV', 'Yellow Submarine'):
        it['by'] = ['Led Zeppelin' if n[0] == 'L' else 'The Beatles']
    if it.get('y') and it['y'] > READ_YEAR or n == 'Grand Theft Auto VI':
        return None                                # announced, or a date that was moved more than once
    if kind == 'game' and n == 'Monopoly':
        it['y'] = 1935
    if kind == 'series':
        it['net'] = [x for x in it['net'] or [] if x not in ('ARB Günəş', 'Adrian150 TV', 'Paramount Comedy', 'Nicktoons')]
        if n == 'Teletubbies':
            it['net'] = ['BBC Two']
    return it


# who leads the best known films: names taken from the page, in this order
LEADS = dict(l.split('=') for l in '''Parasite=Song Kang-ho/Lee Sun-kyun/Cho Yeo-jeong;Interstellar=Matthew McConaughey/Anne Hathaway/Jessica Chastain;Oppenheimer=Cillian Murphy/Emily Blunt/Robert Downey Jr.;Barbie=Margot Robbie/Ryan Gosling;The Avengers=Robert Downey Jr./Chris Evans/Scarlett Johansson;Avengers: Endgame=Robert Downey Jr./Chris Evans/Scarlett Johansson
Avengers: Infinity War=Robert Downey Jr./Chris Hemsworth/Josh Brolin;Wedding Crashers=Owen Wilson/Vince Vaughn/Rachel McAdams;Goodfellas=Robert De Niro/Ray Liotta/Joe Pesci;Black Panther=Chadwick Boseman/Michael B. Jordan/Lupita Nyong'o;Thor=Chris Hemsworth/Natalie Portman/Tom Hiddleston;Dune=Timothée Chalamet/Zendaya/Rebecca Ferguson
12 Years a Slave=Chiwetel Ejiofor/Michael Fassbender/Lupita Nyong'o;The Prestige=Hugh Jackman/Christian Bale/Scarlett Johansson;Batman Begins=Christian Bale/Michael Caine/Liam Neeson;The Dark Knight=Christian Bale/Heath Ledger/Aaron Eckhart;The Dark Knight Rises=Christian Bale/Tom Hardy/Anne Hathaway
Talladega Nights: The Ballad of Ricky Bobby=Will Ferrell/John C. Reilly;National Lampoon's Christmas Vacation=Chevy Chase/Beverly D'Angelo;Memento=Guy Pearce/Carrie-Anne Moss;The Big Short=Christian Bale/Steve Carell/Ryan Gosling/Brad Pitt;Prisoners=Hugh Jackman/Jake Gyllenhaal;Gone Baby Gone=Casey Affleck/Michelle Monaghan/Morgan Freeman
Apocalypse Now=Martin Sheen/Marlon Brando/Robert Duvall;Creed=Michael B. Jordan/Sylvester Stallone/Tessa Thompson;Inglourious Basterds=Brad Pitt/Christoph Waltz/Mélanie Laurent;Django Unchained=Jamie Foxx/Christoph Waltz/Leonardo DiCaprio;Reservoir Dogs=Harvey Keitel/Tim Roth/Steve Buscemi;Star Wars: Episode VII – The Force Awakens=Daisy Ridley/John Boyega/Harrison Ford
The Lord of the Rings: The Fellowship of the Ring=Elijah Wood/Ian McKellen/Viggo Mortensen;The Lord of the Rings: The Two Towers=Elijah Wood/Ian McKellen/Viggo Mortensen;The Lord of the Rings: The Return of the King=Elijah Wood/Ian McKellen/Viggo Mortensen;The Hobbit: An Unexpected Journey=Martin Freeman/Ian McKellen/Richard Armitage
Man of Steel=Henry Cavill/Amy Adams/Michael Shannon;Spider-Man: Homecoming=Tom Holland/Michael Keaton/Robert Downey Jr.;Wall Street=Michael Douglas/Charlie Sheen/Daryl Hannah;Tombstone=Kurt Russell/Val Kilmer/Sam Elliott;Anchorman: The Legend of Ron Burgundy=Will Ferrell/Christina Applegate/Paul Rudd;Iron Man=Robert Downey Jr./Gwyneth Paltrow/Jeff Bridges
Iron Man 2=Robert Downey Jr./Gwyneth Paltrow/Don Cheadle;Iron Man 3=Robert Downey Jr./Gwyneth Paltrow/Don Cheadle;Star Wars: Episode IV – A New Hope=Mark Hamill/Harrison Ford/Carrie Fisher;Star Wars: Episode V – The Empire Strikes Back=Mark Hamill/Harrison Ford/Carrie Fisher;Star Wars: Episode VI – Return of the Jedi=Mark Hamill/Harrison Ford/Carrie Fisher
Star Wars: Episode I – The Phantom Menace=Liam Neeson/Ewan McGregor/Natalie Portman;Star Wars: Episode II – Attack of the Clones=Hayden Christensen/Ewan McGregor/Natalie Portman;Star Wars: Episode III – Revenge of the Sith=Hayden Christensen/Ewan McGregor/Natalie Portman;Doctor Strange=Benedict Cumberbatch/Chiwetel Ejiofor/Rachel McAdams
Guardians of the Galaxy=Chris Pratt/Zoe Saldaña/Dave Bautista;300=Gerard Butler/Lena Headey;Home Alone=Macaulay Culkin/Joe Pesci/Daniel Stern;Catch Me If You Can=Leonardo DiCaprio/Tom Hanks/Christopher Walken;Pulp Fiction=John Travolta/Samuel L. Jackson/Uma Thurman/Bruce Willis;Avatar=Sam Worthington/Zoe Saldaña/Sigourney Weaver
Avatar: The Way of Water=Sam Worthington/Zoe Saldaña/Sigourney Weaver;The Odyssey=Matt Damon/Tom Holland/Anne Hathaway;The Godfather Part II=Al Pacino/Robert De Niro/Robert Duvall;Forrest Gump=Tom Hanks/Robin Wright/Gary Sinise;Seven=Brad Pitt/Morgan Freeman/Gwyneth Paltrow;Inception=Leonardo DiCaprio/Joseph Gordon-Levitt/Elliot Page/Tom Hardy
The Matrix=Keanu Reeves/Laurence Fishburne/Carrie-Anne Moss;Gladiator=Russell Crowe/Joaquin Phoenix/Connie Nielsen;Fight Club=Brad Pitt/Edward Norton/Helena Bonham Carter;The Departed=Leonardo DiCaprio/Matt Damon/Jack Nicholson;The Shawshank Redemption=Tim Robbins/Morgan Freeman;Margin Call=Kevin Spacey/Jeremy Irons/Zachary Quinto;The Sopranos=James Gandolfini/Lorraine Bracco/Edie Falco/Michael Imperioli
Friends=Jennifer Aniston/Courteney Cox/Lisa Kudrow/Matt LeBlanc/Matthew Perry/David Schwimmer;The Office=Steve Carell/Rainn Wilson/John Krasinski/Jenna Fischer;Seinfeld=Jerry Seinfeld/Julia Louis-Dreyfus/Jason Alexander/Michael Richards;Breaking Bad=Bryan Cranston/Aaron Paul/Anna Gunn/Dean Norris;Better Call Saul=Bob Odenkirk/Jonathan Banks/Rhea Seehorn
Suits=Gabriel Macht/Patrick J. Adams/Meghan Markle;Mad Men=Jon Hamm/Elisabeth Moss/January Jones/Christina Hendricks;How I Met Your Mother=Josh Radnor/Jason Segel/Cobie Smulders/Neil Patrick Harris/Alyson Hannigan;Succession=Brian Cox/Jeremy Strong/Sarah Snook/Kieran Culkin;Yellowstone=Kevin Costner/Luke Grimes/Kelly Reilly/Cole Hauser
Game of Thrones=Peter Dinklage/Emilia Clarke/Kit Harington/Lena Headey;Stranger Things=Winona Ryder/David Harbour/Millie Bobby Brown/Finn Wolfhard;Peaky Blinders=Cillian Murphy/Paul Anderson/Helen McCrory;The Wire=Dominic West/Idris Elba/Michael K. Williams;Billions=Paul Giamatti/Damian Lewis/Maggie Siff;Two and a Half Men=Charlie Sheen/Jon Cryer/Angus T. Jones
The Big Bang Theory=Johnny Galecki/Jim Parsons/Kaley Cuoco/Simon Helberg;Modern Family=Ed O'Neill/Sofía Vergara/Julie Bowen/Ty Burrell;Grey's Anatomy=Ellen Pompeo/Sandra Oh/Patrick Dempsey;The Crown=Claire Foy/Olivia Colman/Imelda Staunton;Squid Game=Lee Jung-jae/Park Hae-soo/Wi Ha-joon;House M.D.=Hugh Laurie/Lisa Edelstein/Omar Epps;Lost=Matthew Fox/Evangeline Lilly/Josh Holloway
Entourage=Adrian Grenier/Kevin Connolly/Kevin Dillon/Jerry Ferrara/Jeremy Piven;Cheers=Ted Danson/Shelley Long/Kirstie Alley;Full House=John Stamos/Bob Saget/Dave Coulier;Dexter=Michael C. Hall/Jennifer Carpenter;Homeland=Claire Danes/Damian Lewis/Mandy Patinkin;Curb Your Enthusiasm=Larry David/Jeff Garlin/Cheryl Hines;The Fresh Prince of Bel-Air=Will Smith/James Avery/Alfonso Ribeiro'''.replace('\n', ';').split(';'))

# best picture by the year of the ceremony (the dates at Wikidata mix the year of the film and of the evening)
BEST = ('1929 Wings;1932 Grand Hotel;1934 Cavalcade;1935 It Happened One Night;1936 Mutiny on the Bounty;1937 The Great Ziegfeld;1938 The Life of Emile Zola;1939 You Can\'t Take It with You;1940 Gone with the Wind;1941 Rebecca;'
        '1942 How Green Was My Valley;1943 Mrs. Miniver;1944 Casablanca;1945 Going My Way;1946 The Lost Weekend;1947 The Best Years of Our Lives;1948 Gentleman\'s Agreement;1949 Hamlet;1950 All the King\'s Men;1951 All About Eve;'
        '1952 An American in Paris;1953 The Greatest Show on Earth;1954 From Here to Eternity;1955 On the Waterfront;1956 Marty;1957 Around the World in 80 Days;1958 The Bridge on the River Kwai;1959 Gigi;1960 Ben-Hur;1961 The Apartment;'
        '1962 West Side Story;1963 Lawrence of Arabia;1964 Tom Jones;1965 My Fair Lady;1966 The Sound of Music;1967 A Man for All Seasons;1968 In the Heat of the Night;1969 Oliver!;1970 Midnight Cowboy;1971 Patton;1972 The French Connection;'
        '1973 The Godfather;1974 The Sting;1975 The Godfather Part II;1976 One Flew Over the Cuckoo\'s Nest;1977 Rocky;1978 Annie Hall;1979 The Deer Hunter;1980 Kramer vs. Kramer;1981 Ordinary People;1982 Chariots of Fire;1983 Gandhi;'
        '1984 Terms of Endearment;1985 Amadeus;1986 Out of Africa;1987 Platoon;1988 The Last Emperor;1989 Rain Man;1990 Driving Miss Daisy;1991 Dances with Wolves;1992 The Silence of the Lambs;1993 Unforgiven;1994 Schindler\'s List;'
        '1995 Forrest Gump;1996 Braveheart;1997 The English Patient;1998 Titanic;1999 Shakespeare in Love;2000 American Beauty;2001 Gladiator;2002 A Beautiful Mind;2003 Chicago;2004 The Lord of the Rings: The Return of the King;'
        '2005 Million Dollar Baby;2006 Crash;2007 The Departed;2008 No Country for Old Men;2009 Slumdog Millionaire;2010 The Hurt Locker;2011 The King\'s Speech;2012 The Artist;2013 Argo;2014 12 Years a Slave;2015 Birdman;2016 Spotlight;'
        '2017 Moonlight;2018 The Shape of Water;2019 Green Book;2020 Parasite;2021 Nomadland;2022 CODA;2023 Everything Everywhere All at Once;2024 Oppenheimer;2025 Anora;2026 One Battle After Another')


def build_works(D, extra, cast):
    t = Table()
    people = D['people']['names']
    gone_ = Kind(D['people'])
    died = {q: max(x[0] for x in gone_.dt(q, 'P570')) for q in D['people']['ids'] if gone_.dt(q, 'P570')}
    roles = defaultdict(dict)
    for r in extra['roles']:
        if good(r['r']) and len(r['r']) < 32:
            roles[r['f']].setdefault(r['v'], r['r'])
    cast_of, dir_of = defaultdict(list), defaultdict(list)
    t.by = []
    k = Kind(D['film'])
    films = []
    for q in k.qs():
        if ('film', D['film']['names'][q][0]) in DROP:
            continue
        it = k.base(q, aliases_=2, extra=MORE.get(('film', D['film']['names'][q][0]), []))
        it['n'] = it['n'].replace(' – ', ', ')
        y = first_day(k.dt(q, 'P577'))
        it['y'] = y[0] if y else 0
        it['dir'] = k.ls(q, 'P57', 3)
        it['cast'] = leads(q, D['film']['names'][q][0], k.lk(q, 'P161'), people, cast, died, it['y'] or 0, by=it['dir'])
        box = [v[0] for v in k.nu(q, 'P2142') if v[1] == 'Q4917' and 1e5 < v[0] < 4e9]
        it['box'] = num(max(box) / 1e6, 1) if box else 0
        mins = [v for v in k.nu(q, 'P2047') if v[1] == 'Q7727']
        it['min'] = int(middle(mins, 40, 600, 0.1))
        who = {v[0]: v[1] for v in k.lk(q, 'P161')}
        it['role'] = [[c, who[a_]] for a_, c in roles.get(q, {}).items() if who.get(a_) in it['cast']] if it['s'] >= 75 else 0
        if it['y'] and (it['dir'] or it['cast']):
            films.append(it)
    films.sort(key=lambda i: -i['s'])
    films = films[:2500] + [f for f in films[2500:] if f['box'] > 500 or any(r['x'] == f"Q{f['q']}" for r in extra['bestpicture'])]
    for f in films:
        for c in f['cast']:
            cast_of[c].append(f['n'])
        for c in f['dir']:
            dir_of[c].append(f['n'])
    t.add('film', ['q', 'n', 's', 'y', 'dir@', 'cast@', 'min', 'box', 'al', 'role'], films)

    def simple(kind, make, fields, cut, aliases_=2):
        k_ = Kind(D[kind])
        items = [x for x in (make(k_, q, k_.base(q, aliases_=aliases_, extra=MORE.get((kind, D[kind]['names'][q][0]), []))) for q in k_.qs()) if x]
        items = [x for x in (put_right(kind, x) for x in items) if x]
        items.sort(key=lambda i: -i['s'])
        first = {}
        for it in items:                           # a book and the series named after it, by the same hand, are one answer
            key = (squash(it['n']), str(it.get('by')) if kind != 'game' else '')
            if key in first and it.get('by' if kind != 'game' else 'n'):
                if kind == 'game':                 # the game and the series of games: the first one is meant
                    a, b = first[key], it
                    if a.get('y') and b.get('y') and b['y'] < a['y']:
                        a['y'] = b['y']
                it['gone'] = 1
                continue
            first[key] = it
        items = [x for x in items if not x.get('gone')] + HAND.get(kind, [])
        items.sort(key=lambda i: -i['s'])
        if kind in ('book', 'painting'):
            t.by += [(kind, w_, x['n']) for x in items[:cut] for w_ in x['by'] or []]
        t.add(kind, fields, items[:cut])

    def series(k_, q, it):
        b = first_day(k_.dt(q, 'P580') or k_.dt(q, 'P577'))
        z = last_day(k_.dt(q, 'P582'))
        it['b'], it['z'] = code(b), code(z)
        sea = [v[0] for v in k_.nu(q, 'P2437')]
        ep = [v[0] for v in k_.nu(q, 'P1113')]
        it['sea'], it['ep'] = int(max(sea)) if sea else 0, int(max(ep)) if ep else 0
        it['by'], it['net'] = k_.ls(q, 'P170', 4), k_.ls(q, 'P449', 2)
        it['cast'] = leads(q, D['series']['names'][q][0], k_.lk(q, 'P161'), people, cast, died, b[0] if b else 0, strict=True)
        if z and b and it['sea'] > 2 and z[0] - b[0] < it['sea'] * 0.45:
            it['z'] = 0                            # an end that does not fit the seasons
        return it if b else None

    def book(k_, q, it):
        it['by'] = k_.ls(q, 'P50', 4)
        y = first_day(k_.dt(q, 'P577')) or first_day(k_.dt(q, 'P571'))
        it['y'] = y[0] if y else 0
        return it if it['by'] else None

    def song(k_, q, it):
        it['by'] = k_.ls(q, 'P175', 4)
        it['wr'] = list(dict.fromkeys(k_.ls(q, 'P676', 4) + k_.ls(q, 'P86', 4)))[:5]
        y = first_day(k_.dt(q, 'P577')) or first_day(k_.dt(q, 'P571'))
        it['y'] = y[0] if y else 0
        it['fam'] = FAMOUS.get(D['song']['names'][q][0], 0)
        return it if (it['by'] or it['wr']) and ('song', it['n']) not in DROP else None

    def album(k_, q, it):
        it['by'] = k_.ls(q, 'P175', 3)
        y = first_day(k_.dt(q, 'P577'))
        it['y'] = y[0] if y else 0
        return it if it['by'] else None

    def painting(k_, q, it):
        d = D['painting']['names'][q][1]
        it['by'] = k_.ls(q, 'P170', 3)
        ys = {x[0] for x in k_.dt(q, 'P571')}
        it['y'] = min(ys) if ys and max(ys) - min(ys) < 12 else 0
        at = k_.ls(q, 'P276') + k_.ls(q, 'P195')
        house = [x for x in at if re.search(r'mus[eé]|galler|louvre|uffizi|prado|hermitage|institut|collection|church|chapel|basilica|cathedral|palace|vatican|library|plaza|square|park|piazza|mauritshuis|kunst|orangerie|tate|smithsonian|barberini|galerie|pinakothek|belvedere|convent|accademia', x, re.I)]
        it['at'] = 'Louvre' if any('Louvre' in x for x in at) else (house or at or [0])[0]
        if it['n'] == 'David':
            it['at'] = 0                           # the page names the copy on the square
        if re.search(r'sculpt|statue', d, re.I):
            it['d'] = 'sculpture'
        return it if it['by'] and not re.match(r'Q?\d', it['by'][0]) else None

    def game(k_, q, it):
        it['dev'], it['pub'] = k_.ls(q, 'P178', 2) or k_.ls(q, 'P287', 2), k_.ls(q, 'P123', 2)
        y = first_day(k_.dt(q, 'P577')) or first_day(k_.dt(q, 'P571'))
        it['y'] = y[0] if y else 0
        return it if it['dev'] or it['pub'] or it['y'] else None

    simple('series', series, ['q', 'n', 's', 'b', 'z', 'sea', 'ep', 'by@', 'net@', 'cast@', 'al'], 700)
    simple('book', book, ['q', 'n', 's', 'by@', 'y', 'al', 'k'], 1400)
    simple('song', song, ['q', 'n', 's', 'by@', 'y', 'wr@', 'al', 'fam', 'k'], 800)
    simple('album', album, ['q', 'n', 's', 'by@', 'y', 'al'], 400)
    simple('painting', painting, ['q', 'n', 's', 'by@', 'y', 'at@', 'al', 'd', 'k'], 450)
    simple('game', game, ['q', 'n', 's', 'dev@', 'pub@', 'y', 'al'], 350)
    t.lists['bestpicture'] = [[int(x[:4]), x[5:]] for x in BEST.split(';')]
    by_of, fame = defaultdict(list), {}
    for kind in ('film', 'series', 'book', 'song', 'album', 'painting', 'game'):
        tab = t.kinds[kind]
        n_, s_ = tab['f'].index('n'), tab['f'].index('s')
        for row in tab['r']:
            fame[row[n_]] = max(fame.get(row[n_], 0), row[s_])
    for kind, who, title in t.by:
        by_of[who].append(title)
    return t, {'cast': cast_of, 'dir': dir_of, 'by': by_of, 'fame': fame}


# companies whose page is kept up to date; elsewhere the chief executive is often years old
BOSSES = {'Apple Inc.', 'Microsoft', 'Google', 'Alphabet Inc.', 'Amazon', 'Meta Platforms', 'Tesla', 'Nvidia', 'SpaceX', 'OpenAI', 'Anthropic', 'The Walt Disney Company', "McDonald's", 'Starbucks', 'Nike', 'Walmart', 'Ford Motor Company', 'General Motors', 'Boeing', 'IBM', 'AMD',
          'JPMorgan Chase', 'Goldman Sachs', 'Morgan Stanley', 'Wells Fargo', 'Citigroup', 'Bank of America', 'BlackRock', 'Berkshire Hathaway', 'Costco', 'PepsiCo', 'Uber', 'Airbnb', 'Spotify', 'Palantir Technologies', 'Coinbase', 'Reddit', 'Toyota', 'United Airlines', 'eBay', 'Nintendo'}
# what the most asked about people are known for, where the page lists oddities
KNOWN_FOR = {n: w.split('/') for n, w in (x.split('=', 1) for x in '''Albert Einstein=the theory of relativity/E = mc²/the photoelectric effect
Isaac Newton=the laws of motion/the law of gravity/calculus
Galileo Galilei=improving the telescope/finding four moons of Jupiter/defending that the Earth goes around the Sun
Marie Curie=her work on radioactivity/finding polonium and radium/two Nobel Prizes
Charles Darwin=the theory of evolution by natural selection/On the Origin of Species
Nikola Tesla=alternating current/the induction motor/the Tesla coil
Thomas Edison=the light bulb/the phonograph
Alexander Graham Bell=the telephone
Steve Jobs=Apple/the Macintosh/the iPhone
Bill Gates=Microsoft/Windows/his foundation
Elon Musk=Tesla/SpaceX
Jeff Bezos=Amazon/Blue Origin
Mark Zuckerberg=Facebook
Christopher Columbus=his four voyages to the Americas, the first in 1492
Nicolaus Copernicus=showing that the Earth goes around the Sun
Pythagoras=the Pythagorean theorem
Johannes Kepler=the laws of planetary motion
Louis Pasteur=pasteurization/the rabies vaccine
Niels Bohr=the Bohr model of the atom
Blaise Pascal=Pascal's law/an early calculator
Enrico Fermi=the first nuclear reactor
Stephen Hawking=his work on black holes/A Brief History of Time
Leonhard Euler=Euler's identity/graph theory
Democritus=the idea of atoms
Martin Luther King Jr.=the civil rights movement/his I Have a Dream speech
Abraham Lincoln=leading the Union in the Civil War/ending slavery/the Gettysburg Address
George Washington=leading the army in the Revolutionary War/being the first president
Nelson Mandela=ending apartheid in South Africa
Mahatma Gandhi=leading India to independence without violence
Neil Armstrong=being the first person on the Moon
Yuri Gagarin=being the first person in space
Amelia Earhart=being the first woman to fly alone across the Atlantic
Rosa Parks=refusing to give up her bus seat in Montgomery in 1955
Anne Frank=her diary
Helen Keller=The Story of My Life
Muhammad Ali=three heavyweight titles/his fights with Joe Frazier and George Foreman
Michael Jordan=six NBA titles with the Chicago Bulls
Babe Ruth=714 home runs/seven World Series titles
Tom Brady=seven Super Bowl titles
Michael Phelps=23 Olympic gold medals
Usain Bolt=the world records in the 100 and 200 meters/eight Olympic gold medals
Michael Jackson=Thriller/Billie Jean/Beat It
Taylor Swift=1989/Fearless/The Eras Tour
Beyoncé=Crazy in Love/Single Ladies/Lemonade
Rihanna=Umbrella/Diamonds/We Found Love
Lady Gaga=Poker Face/Bad Romance/A Star Is Born
Madonna=Like a Virgin/Like a Prayer/Vogue
Elvis Presley=Hound Dog/Jailhouse Rock/Heartbreak Hotel
Frank Sinatra=My Way/New York, New York/Fly Me to the Moon
Louis Armstrong=What a Wonderful World/Hello, Dolly!
Freddie Mercury=singing for Queen/Bohemian Rhapsody/We Are the Champions
John Lennon=the Beatles/Imagine
Paul McCartney=the Beatles/Wings
Bob Dylan=Blowin' in the Wind/Like a Rolling Stone/The Times They Are a-Changin'
Eminem=Lose Yourself/The Real Slim Shady/Without Me
Snoop Dogg=Drop It Like It's Hot/Gin and Juice/Doggystyle
Jay-Z=Empire State of Mind/99 Problems/The Blueprint
Kanye West=Stronger/Gold Digger/Heartless
Drake=Hotline Bling/God's Plan/One Dance
Adele=Hello/Rolling in the Deep/Someone Like You
Ed Sheeran=Shape of You/Perfect/Thinking Out Loud
Shakira=Hips Don't Lie/Whenever, Wherever/Waka Waka
Britney Spears=...Baby One More Time/Toxic/Oops!... I Did It Again
Whitney Houston=I Will Always Love You/The Bodyguard
Mariah Carey=All I Want for Christmas Is You/Hero/We Belong Together
Justin Bieber=Baby/Sorry/Love Yourself
Ariana Grande=Thank U, Next/7 Rings/Wicked
Bruno Mars=Uptown Funk/Just the Way You Are/24K Magic
Bob Marley=No Woman, No Cry/One Love/Three Little Birds
Prince=Purple Rain/When Doves Cry/Kiss
Dolly Parton=Jolene/I Will Always Love You/9 to 5
Johnny Cash=Ring of Fire/I Walk the Line/Folsom Prison Blues
Elton John=Your Song/Rocket Man/Tiny Dancer
Billy Joel=Piano Man/Uptown Girl/We Didn't Start the Fire
Bruce Springsteen=Born to Run/Born in the U.S.A./Dancing in the Dark
Jon Bon Jovi=Livin' on a Prayer/You Give Love a Bad Name
David Bowie=Space Oddity/Heroes/Let's Dance
Jimi Hendrix=Purple Haze/All Along the Watchtower/Voodoo Child
Kurt Cobain=Nirvana/Smells Like Teen Spirit
Tupac Shakur=California Love/Dear Mama/Changes
The Notorious B.I.G.=Juicy/Big Poppa/Hypnotize
Selena Gomez=Lose You to Love Me/Only Murders in the Building
Jennifer Lopez=On the Floor/Jenny from the Block/Hustlers
Cher=Believe/If I Could Turn Back Time/Moonstruck
Celine Dion=My Heart Will Go On/The Power of Love
Stevie Wonder=Superstition/Isn't She Lovely/Signed, Sealed, Delivered
Lana Del Rey=Summertime Sadness/Video Games/Born to Die'''.split('\n'))}
# land borders; the page also lists neighbors across the sea
BORDERS = '''Afghanistan:Pakistan,Iran,Turkmenistan,Uzbekistan,Tajikistan,China;Albania:Montenegro,Kosovo,North Macedonia,Greece;Algeria:Morocco,Tunisia,Libya,Niger,Mali,Mauritania;Andorra:France,Spain;Angola:Democratic Republic of the Congo,Republic of the Congo,Zambia,Namibia
Argentina:Chile,Bolivia,Paraguay,Brazil,Uruguay;Armenia:Georgia,Azerbaijan,Iran,Turkey;Austria:Germany,Czech Republic,Slovakia,Hungary,Slovenia,Italy,Switzerland,Liechtenstein;Azerbaijan:Russia,Georgia,Iran,Turkey;Bangladesh:India,Myanmar
Belarus:Russia,Ukraine,Poland,Lithuania,Latvia;Belgium:France,Luxembourg,Germany,Netherlands;Belize:Mexico,Guatemala;Benin:Togo,Burkina Faso,Niger,Nigeria;Bhutan:China,India;Bolivia:Brazil,Paraguay,Chile,Peru;Bosnia and Herzegovina:Croatia,Serbia,Montenegro
Botswana:South Africa,Namibia,Zimbabwe,Zambia;Brazil:Uruguay,Paraguay,Peru,Colombia,Venezuela,Guyana,Suriname;Brunei:Malaysia;Bulgaria:Romania,Serbia,North Macedonia,Greece,Turkey;Burkina Faso:Mali,Niger,Togo,Ghana,Ivory Coast;Burundi:Rwanda,Tanzania,Democratic Republic of the Congo
Cambodia:Thailand,Laos,Vietnam;Cameroon:Nigeria,Chad,Central African Republic,Republic of the Congo,Gabon,Equatorial Guinea;Canada:United States;Central African Republic:Chad,Sudan,South Sudan,Democratic Republic of the Congo,Republic of the Congo;Chad:Libya,Sudan,Nigeria,Niger;Chile:Peru
China:Russia,Mongolia,North Korea,Vietnam,Laos,Myanmar,India,Nepal,Pakistan,Tajikistan,Kyrgyzstan,Kazakhstan;Colombia:Venezuela,Peru,Ecuador,Panama;Costa Rica:Nicaragua,Panama;Croatia:Slovenia,Hungary,Serbia,Montenegro;Czech Republic:Germany,Poland,Slovakia
Democratic Republic of the Congo:Republic of the Congo,South Sudan,Uganda,Rwanda,Tanzania,Zambia;Denmark:Germany;Djibouti:Eritrea,Ethiopia,Somalia;Dominican Republic:Haiti;Ecuador:Peru;Egypt:Libya,Sudan,Israel;El Salvador:Guatemala,Honduras;Equatorial Guinea:Gabon;Eritrea:Ethiopia,Sudan
Estonia:Russia,Latvia;Eswatini:South Africa,Mozambique;Ethiopia:Somalia,Kenya,South Sudan,Sudan;Finland:Sweden,Norway,Russia;France:Germany,Luxembourg,Switzerland,Italy,Monaco,Spain;Gabon:Republic of the Congo;Gambia:Senegal;Georgia:Russia,Turkey;Germany:Poland,Switzerland,Luxembourg,Netherlands
Ghana:Ivory Coast,Togo;Greece:North Macedonia,Turkey;Guatemala:Mexico,Honduras;Guinea:Guinea-Bissau,Senegal,Mali,Ivory Coast,Liberia,Sierra Leone;Guinea-Bissau:Senegal;Guyana:Venezuela,Suriname;Honduras:Nicaragua;Hungary:Slovakia,Ukraine,Romania,Serbia,Slovenia
India:Pakistan,Nepal,Myanmar;Indonesia:Malaysia,Papua New Guinea,Timor-Leste;Iran:Turkmenistan,Pakistan,Iraq,Turkey;Iraq:Turkey,Syria,Jordan,Saudi Arabia,Kuwait;Ireland:United Kingdom;Israel:Lebanon,Syria,Jordan;Italy:Switzerland,Slovenia,San Marino,Vatican City;Ivory Coast:Liberia,Mali
Jordan:Syria,Saudi Arabia;Kazakhstan:Russia,Kyrgyzstan,Uzbekistan,Turkmenistan;Kenya:Uganda,Tanzania,Somalia,South Sudan;Kosovo:Serbia,Montenegro,North Macedonia;Kuwait:Saudi Arabia;Kyrgyzstan:Tajikistan,Uzbekistan;Laos:Vietnam,Thailand,Myanmar;Latvia:Lithuania,Russia;Lebanon:Syria;Lesotho:South Africa
Liberia:Sierra Leone;Libya:Tunisia,Niger,Sudan;Liechtenstein:Switzerland;Lithuania:Poland,Russia;Malawi:Tanzania,Mozambique,Zambia;Malaysia:Thailand;Mali:Niger,Senegal,Mauritania;Mauritania:Senegal;Mexico:United States;Moldova:Romania,Ukraine;Mongolia:Russia;Montenegro:Serbia
Morocco:Spain;Mozambique:Tanzania,Zambia,Zimbabwe,South Africa;Myanmar:Thailand;Namibia:South Africa,Zambia;Niger:Nigeria;North Korea:South Korea,Russia;North Macedonia:Serbia;Norway:Sweden,Russia;Oman:Yemen,Saudi Arabia,United Arab Emirates;Poland:Slovakia,Ukraine,Russia,Lithuania;Portugal:Spain
Qatar:Saudi Arabia;Romania:Serbia,Ukraine;Russia:Ukraine;Rwanda:Uganda,Tanzania;Saudi Arabia:United Arab Emirates,Yemen;Slovakia:Ukraine;South Africa:Zimbabwe;South Sudan:Sudan,Uganda;Syria:Turkey;Tajikistan:Uzbekistan;Tanzania:Uganda,Zambia;Turkmenistan:Uzbekistan;Zambia:Zimbabwe'''
# founding years and founders the page has wrong, or gives for another company of the same name
FIRMS = {'Netflix': dict(y=1997, f=['Reed Hastings', 'Marc Randolph']), 'OpenAI': dict(f=['Sam Altman', 'Elon Musk', 'Greg Brockman', 'Ilya Sutskever']), 'Billboard': dict(f=['William Donaldson', 'James Hennegan']), 'AT&T': dict(y=1885, f=0), 'Citigroup': dict(f=0),
         'Bank of America': dict(y=1904, f=['Amadeo Giannini']), 'Rolls-Royce Motor Cars': dict(y=1904, f=['Charles Rolls', 'Henry Royce']), 'Bugatti Automobiles S.A.S.': dict(y=1909, f=['Ettore Bugatti']), 'PepsiCo': dict(y=1965, f=0), 'Chanel': dict(y=1910), 'Lyft': dict(y=2012),
         'GitHub': dict(y=2008), 'Duolingo': dict(y=2011, f=['Luis von Ahn', 'Severin Hacker']), 'Hulu': dict(f=0), 'WWE': dict(y=1953), 'Lamborghini': dict(y=1963), 'Morgan Stanley': dict(y=1935, f=['Henry Morgan', 'Harold Stanley']), 'AB Volvo': dict(f=0), 'Shell': dict(y=1907, f=0), 'IBM': dict(f=['Charles Flint'])}
NO_FIRM = {'Star Wars', 'ChatGPT', 'Barbie', "Rubik's Cube", 'St. Augustine', 'White Rose', 'Juventus FC', 'Google Translate'}
# homes the page has from years ago (0 = not sure, left out), and the teams it did not give
ARENAS = {'Buffalo Bills': 'Highmark Stadium', 'Jacksonville Jaguars': 'EverBank Stadium', 'Houston Texans': 0, 'Texas Rangers': 'Globe Life Field', 'Kansas City Chiefs': 'Arrowhead Stadium', 'Los Angeles Clippers': 'Intuit Dome', 'Dallas Mavericks': 'American Airlines Center', 'Inter Miami CF': 0,
          'Los Angeles Angels': 'Angel Stadium', 'Real Madrid Club de Fútbol': 'the Santiago Bernabéu Stadium', 'Real Madrid': 'the Santiago Bernabéu Stadium', 'AC Milan': 'San Siro', 'Inter Milan': 'San Siro', 'Juventus FC': 'the Allianz Stadium in Turin'}
NHL, MLB = 'National Hockey League', 'Major League Baseball'
TEAMS = [('Washington Nationals', MLB, 'baseball', 'Nationals Park', 1969), ('St. Louis Blues', NHL, 'ice hockey', 'Enterprise Center', 1967), ('Nashville Predators', NHL, 'ice hockey', 'Bridgestone Arena', 1998), ('Dallas Stars', NHL, 'ice hockey', 'American Airlines Center', 1967),
         ('Winnipeg Jets', NHL, 'ice hockey', 'Canada Life Centre', 1999), ('Seattle Kraken', NHL, 'ice hockey', 'Climate Pledge Arena', 2018), ('Utah Mammoth', NHL, 'ice hockey', 'Delta Center', 2024)]
OWNER = {'YouTube': 'Google', 'WhatsApp': 'Meta Platforms', 'Instagram': 'Meta Platforms', 'Twitter': 'X Corp.', 'LinkedIn': 'Microsoft', 'TikTok': 'ByteDance', 'Twitch': 'Amazon', 'Hulu': 'The Walt Disney Company', 'Pixar': 'The Walt Disney Company', 'Whole Foods Market': 'Amazon'}

# where the page names a strange inventor, or the thing was never invented by one person
NOT_MADE = set('''Newton's law of universal gravitation;gravity;gunpowder;Tasmania;apartheid;Isaac Asimov;Ronald Fisher;radar;internal combustion engine;thermometer;trumpet;pencil;hydrochloric acid;Machu Picchu;Hammurabi;Caucasian;Silk Road;genocide;Neolithic;cuneiform;cesarean section;magnifying glass;Impressionism
animation;conservatism;microscope;ukulele;acceleration;velocity;infrared radiation;Delaware River;moon of Pluto;sonnet;blood pressure;distillation;Ayurveda;cartridge;mate;phoneme;grapheme;fingerprint;headphone;Panama Papers;ballpoint pen;shower;deep learning;BIOS;light-emitting diode;telescope;typewriter;computer;G/g
deductive reasoning;food chain;hydroponics;Hello world;semicolon;trumpet;Persepolis;Harappa;Mohenjo-daro;Mycenaean Greece;Theobroma cacao;Wi-Fi;airship;electric chair;still camera;photography;helicopter;geocentric model;aspirin;gunpowder;sextant;speed of light in vacuum;capacitor;diode;transformer;perspective;zero;paper;glass;bread;soap;beer;wine;cheese;pizza;chess;football'''.replace('\n', ';').split(';'))

# who made it, for sure: the ones people ask about
MADE = """telephone,phone|Alexander Graham Bell|1876|first practical telephone; Antonio Meucci had built an earlier voice device
light bulb,lightbulb,incandescent light bulb,electric light bulb|Thomas Edison|1879|first practical bulb; Joseph Swan made one in England at the same time
airplane,aeroplane,plane,first airplane,aircraft|Wright brothers|1903|first powered, controlled flight, at Kitty Hawk, North Carolina
internet|Vint Cerf,Bob Kahn|1974|authors of TCP/IP, the rules the network runs on; it grew out of ARPANET of 1969
world wide web,web,www|Tim Berners-Lee|1989|built at CERN in Switzerland
printing press|Johannes Gutenberg|1440|movable type printing in Europe, around 1440
car,automobile,first car|Karl Benz|1886|first car with a gasoline engine
dynamite|Alfred Nobel|1867|he later founded the Nobel prizes
penicillin|Alexander Fleming|1928|first widely used antibiotic
basketball|James Naismith|1891|made up in Springfield, Massachusetts
polio vaccine|Jonas Salk|1955|Albert Sabin followed with the oral one
smallpox vaccine,vaccine,vaccination|Edward Jenner|1796|first vaccine, against smallpox
phonograph,record player|Thomas Edison|1877|first machine to play back sound
television,tv|Philo Farnsworth|1927|first fully electronic television; John Logie Baird showed a mechanical one in 1926
x ray,x rays,xray|Wilhelm Röntgen|1895|it won him the first Nobel prize in physics
radioactivity|Henri Becquerel|1896|Marie and Pierre Curie took it further
electron|J. J. Thomson|1897|first particle smaller than an atom
telegraph|Samuel Morse|1837|his first message between cities followed in 1844
cotton gin|Eli Whitney|1793|it pulled cotton seeds from the fiber
theory of relativity,relativity|Albert Einstein|1905|the general theory followed in 1915
theory of evolution,evolution|Charles Darwin|1859|published in On the Origin of Species; Alfred Russel Wallace reached it too
ferris wheel|George Washington Gale Ferris Jr.|1893|built for the fair in Chicago
zipper|Gideon Sundback|1913|the modern form
barbed wire|Joseph Glidden|1874|the kind that took over the American plains
pacemaker|Wilson Greatbatch|1958|the implantable one
post it note,post it notes,post it|Spencer Silver,Arthur Fry|1974|made at 3M
rubiks cube|Ernő Rubik|1974|a Hungarian architecture professor
bitcoin|Satoshi Nakamoto|2008|nobody knows who that really is
python programming language|Guido van Rossum|1991|named after Monty Python
linux|Linus Torvalds|1991|he was a student in Helsinki
javascript|Brendan Eich|1995|written in ten days at Netscape
steam engine|Thomas Newcomen|1712|James Watt made it far better in 1769
seat belt,three point seat belt|Nils Bohlin|1959|an engineer at Volvo
velcro|George de Mestral|1955|a Swiss engineer who studied burrs on his dog
tesla coil|Nikola Tesla|1891|it makes high voltage
braille|Louis Braille|1824|he was 15
morse code|Samuel Morse,Alfred Vail|1838|made for the telegraph
insulin|Frederick Banting,Charles Best|1921|found in Toronto
dna structure,structure of dna,double helix|James Watson,Francis Crick|1953|with data from Rosalind Franklin and Maurice Wilkins
microwave oven,microwave|Percy Spencer|1945|a candy bar melted in his pocket beside a radar tube
safety razor|King C. Gillette|1901|with a blade to throw away
sewing machine|Elias Howe|1846|Isaac Singer made it a success
revolver|Samuel Colt|1836|patented that year
machine gun|Hiram Maxim|1884|the first fully automatic one
elevator brake,safety elevator|Elisha Otis|1852|it made tall buildings possible
assembly line,moving assembly line|Henry Ford|1913|for the Model T
lightning rod|Benjamin Franklin|1752|he also made bifocals
bifocals|Benjamin Franklin|1784|around that year
kevlar|Stephanie Kwolek|1965|a chemist at DuPont
monopoly|Lizzie Magie|1904|her Landlord's Game; Charles Darrow sold it as Monopoly in 1935
ballpoint pen,pen|László Bíró|1938|first one that worked well
telescope|Hans Lipperhey|1608|Galileo built a better one the next year
radar|Robert Watson-Watt|1935|shown in England that year
thermometer,mercury thermometer|Daniel Gabriel Fahrenheit|1714|the mercury one
law of gravity,newtons law of universal gravitation,gravity,law of gravitation|Isaac Newton|1687|published in his Principia
typewriter|Christopher Latham Sholes|1868|his machine also gave us the QWERTY keyboard
atomic bomb,atom bomb,nuclear bomb|J. Robert Oppenheimer|1945|he led the laboratory of the Manhattan Project at Los Alamos
air conditioning,air conditioner,ac|Willis Carrier|1902|made for a printing plant in Brooklyn
helicopter|Igor Sikorsky|1939|the first practical one in America
camera,photography|Nicéphore Niépce|1826|the oldest photograph that still exists is his
iphone,i phone|Apple|2007|Steve Jobs showed it that January
american football|Walter Camp|1880|he wrote the rules that set it apart from rugby
stock ticker,ticker tape|Edward Calahan|1867|made for the New York Stock Exchange
computer|Charles Babbage|1837|he designed a general computer that was never finished; the electronic ENIAC followed in 1945
volleyball|William G. Morgan|1895|in Holyoke, Massachusetts"""

NATURE = re.compile(r'element|planet|asteroid|moon|galaxy|comet|\bstar\b|chemical|compound|\blaw\b|theorem|equation|effect|disease|virus|bacteri|particle|vitamin|hormone|antibiotic|nebula|island|fossil|species|syndrome|mineral|radiation|constant|cell|molecule|satellite of|gas|acid|number|isotope|cluster|phenomen', re.I)
EVENTS = {'COVID-19 pandemic': ([2019, 12], None), 'assassination of Abraham Lincoln': ([1865, 4, 14], None), 'Treaty of Versailles': ([1919, 6, 28], None), 'Eastern Front': ([1941, 6, 22], [1945, 5, 9]), 'World War II': ([1939, 9, 1], [1945, 9, 2]), 'World War I': ([1914, 7, 28], [1918, 11, 11]), 'American Civil War': ([1861, 4, 12], [1865, 4, 9]), 'Korean War': ([1950, 6, 25], [1953, 7, 27]),
          'American Revolutionary War': ([1775, 4, 19], [1783, 9, 3]), 'Vietnam War': ([1955, 11, 1], [1975, 4, 30])}
DEAD = {'Attack on Pearl Harbor': 2403, 'September 11 attacks': 2977, 'attack on Pearl Harbor': 2403, 'American Civil War': 0, 'World War II': 0, 'World War I': 0, 'Chernobyl disaster': 0}


def build_things(D, extra, statemap):
    t = Table()
    alias = lambda kind, n: MORE.get((kind, n), [])
    # ---- elements
    k = Kind(D['element'])
    el = []
    heat = lambda v: v[0] if v[1] == 'Q25267' else v[0] - 273.15 if v[1] == 'Q11579' else (v[0] - 32) / 1.8 if v[1] == 'Q42289' else None
    for q in k.qs():
        n_ = [v[0] for v in k.nu(q, 'P1086')]
        sym = [v[0] for v in k.lk(q, 'P246')]
        if len(set(n_)) != 1 or not sym or n_[0] > 118:
            continue
        it = k.base(q, aliases_=3)
        mass = [v[0] for v in k.nu(q, 'P2067') if v[0] < 330]
        it.update(sym=sym[0], num=int(n_[0]), mass=num(mass[0], 3) if len(mass) == 1 else 0, who=k.ls(q, 'P61', 3))
        y = first_day(k.dt(q, 'P575'))
        it['y'] = y[0] if y and y[0] > 1200 else 0
        for f, p in (('me', 'P2101'), ('bo', 'P2102')):
            c = sorted(x for x in (heat(v) for v in k.nu(q, p)) if x is not None)
            it[f] = num(c[len(c) // 2], 1) if c and c[-1] - c[0] < 30 else 0
        it['al'] = [x for x in it['al'] if len(x) > 3 and not re.search(r'\d', x)]
        el.append(it)
    t.add('element', ['q', 'n', 's', 'sym', 'num', 'mass', 'me', 'bo', 'who@', 'y', 'al'], el)
    print('  elements:', len(el), 'missing numbers:', sorted(set(range(1, 119)) - {e['num'] for e in el}))
    # ---- planets
    t.add('planet', ['q', 'n', 'pl', 'dia', 'sun', 'near', 'yd', 'dh', 'mo', 'g', 'tc', 's'],
          [dict(zip(['n', 'q', 'pl', 'dia', 'sun', 'near', 'yd', 'dh', 'mo', 'g', 'tc', 's'], (*p, 250 - i))) for i, p in enumerate(PLANETS)])
    # ---- inventions and discoveries
    k = Kind(D['invention'])
    inv, els = [], {e['n'] for e in el}
    hand = {}
    for row in MADE.split('\n'):
        ns, who, y, d = row.split('|')
        ns = ns.split(',')
        hand[ns[0]] = dict(n=ns[0], al=ns[1:], who=who.split(','), y=int(y), d=d, k=1, s=200)
    taken = {squash(x).replace("'", '') for h in hand.values() for x in [h['n'], *h['al']]}
    for q in k.qs():
        n, d, s = D['invention']['names'][q]
        if squash(n) in els:
            continue
        who = k.ls(q, 'P61', 4)
        y = first_day(k.dt(q, 'P575'))             # the day of the find; the other date is often the thing's own age
        if n in NOT_MADE or re.search(r'constellation|asteroid|galaxy|nebula|star cluster|minor planet|language|ideology|syndrome|human settlement|archaeolog|scientist|statistician|writer|king of', d or '', re.I):
            continue
        key = next((h for h in hand.values() if squash(n).replace("'", '').replace('-', ' ') in [squash(x) for x in [h['n'], *h['al']]]), None)
        if key:
            key.update(q=int(q[1:]), s=max(s, 120), found=1 if NATURE.search(d or '') else 0)
            continue
        if not who or squash(n).replace("'", '') in taken:
            continue
        it = k.base(q, desc=True, aliases_=3)
        it['al'] = [x for x in it['al'] if squash(x).replace("'", '').replace('-', ' ') not in taken]
        it['d'] = it.get('d', '')[:70]
        it.update(who=who, y=y[0] if y else 0, found=1 if NATURE.search((d or '') + ' ' + n) else 0)
        inv.append(it)
    inv.sort(key=lambda i: -i['s'])
    for h in hand.values():
        h['n'] = {'law of gravity': 'the law of gravity', 'iphone': 'iPhone', 'x ray': 'X-ray', 'dna structure': 'structure of DNA', 'post it note': 'Post-it note', 'rubiks cube': "Rubik's Cube", 'python programming language': 'Python programming language', 'linux': 'Linux', 'javascript': 'JavaScript', 'bitcoin': 'Bitcoin', 'world wide web': 'World Wide Web', 'monopoly': 'Monopoly', 'kevlar': 'Kevlar', 'velcro': 'Velcro', 'braille': 'Braille', 'ferris wheel': 'Ferris wheel', 'morse code': 'Morse code', 'tesla coil': 'Tesla coil'}.get(h['n'], h['n'])
    t.add('invention', ['q', 'n', 's', 'who@', 'y', 'd', 'al', 'found', 'k'], list(hand.values()) + inv[:420])
    # ---- companies
    tick = {}
    for r in extra['tickers']:
        if not r.get('e') and re.fullmatch(r'[A-Z]{1,5}(\.[AB])?', r['t']):
            tick.setdefault(r['x'], set()).add(r['t'])
    k = Kind(D['company'])
    firms = []
    towns = {v[0] for v in D['city']['names'].values()} | {'Mountain View', 'Menlo Park', 'Los Gatos', 'Cupertino', 'Palo Alto', 'Redmond'}
    fund = re.compile(r'vanguard|blackrock|state street|fidelity|capital group|berkshire|shareholder|public|investor|trust|pension|temasek|institution', re.I)
    for q in k.qs():
        n = D['company']['names'][q][0]
        it = k.base(q, desc=True, aliases_=3, extra=alias('company', n))
        y = first_day(k.dt(q, 'P571'))
        hqs = k.ls(q, 'P159')
        if len(hqs) > 1:                           # the building and the town are both given: the town
            hqs = [x for x in hqs if x in towns]
        ceo = k.now(q, 'P169')
        own = k.ls(q, 'P749') or ([] if q in tick else [x for x in k.ls(q, 'P127') if not fund.search(x)])
        emp, empy = newest(k.nu(q, 'P1128'))
        tk = tick.get(q, set())
        if n in ('Alphabet Inc.', 'Google'):
            tk = {'GOOGL'} if n == 'Alphabet Inc.' else set()
        own = [OWNER[n]] if OWNER.get(n) in k.ls(q, 'P749') + k.ls(q, 'P127') else own
        it.update(y=y[0] if y else 0, hq=hqs[0] if len(hqs) == 1 else 0, f=[x for x in k.ls(q, 'P112', 5) if (n, x) != ("McDonald's", 'Ray Kroc')], ceo=ceo[0]['l'] if ceo and n in BOSSES and len({c['l'] for c in ceo}) == 1 else 0,
                  own=own[0] if len(own) == 1 and own[0] != n else 0, emp=int(emp), empy=empy, tk=next(iter(tk)) if len(tk) == 1 else 0)
        it.update(FIRMS.get(n, {}))
        if (it['y'] or it['hq'] or it['f']) and n not in NO_FIRM:
            firms.append(it)
    firms.sort(key=lambda i: -i['s'] - (25 if i['tk'] else 0))
    t.add('company', ['q', 'n', 's', 'd', 'y', 'hq@', 'f@', 'ceo@', 'own@', 'tk', 'emp', 'empy', 'al'], firms[:640])
    # ---- events
    k = Kind(D['event'])
    ev = []
    for q in k.qs():
        n = D['event']['names'][q][0]
        if re.match(r'^(AD )?\d+s?( BC)?$', n) or n in ('HIV/AIDS', 'Middle Ages', 'Trojan War', 'Nativity of Jesus', 'Billboard', 'Vikings', 'Three Kingdoms of Korea', 'Mannerism', 'Age of Discovery', 'Migration Period') or 'century' in n:
            continue                               # a bare year is no event
        it = k.base(q, desc=True, aliases_=3, extra=alias('event', n))
        b = first_day(k.dt(q, 'P580')) or first_day(k.dt(q, 'P585'))
        e = last_day(k.dt(q, 'P582')) if k.dt(q, 'P580') else None
        if n in EVENTS:
            b, e = EVENTS[n]
        if not b or (len(k.dt(q, 'P585')) > 1 and not k.dt(q, 'P580')):
            continue
        dead = [v[0] for v in k.nu(q, 'P1120')]
        it.update(b=code(b), e=code(e), at={'Battle of Gettysburg': ['Gettysburg, Pennsylvania'], 'Treaty of Versailles': ['Versailles, France']}.get(n) or [x for x in k.ls(q, 'P276', 3) if x not in n], c=k.ls(q, 'P17', 3), dead=DEAD[n] if n in DEAD else int(dead[0]) if len(dead) == 1 and 2 < dead[0] < 3e6 else 0)
        it['n'] = n
        if n == 'attack on Pearl Harbor':
            it['n'] = 'attack on Pearl Harbor'
        ev.append(it)
    ev.sort(key=lambda i: -i['s'])
    t.add('event', ['q', 'n', 's', 'd', 'b', 'e', 'at@', 'c@', 'dead', 'al'], ev[:600])
    # ---- universities
    k = Kind(D['university'])
    un = []
    for q in k.qs():
        n = D['university']['names'][q][0]
        it = k.base(q, aliases_=3, extra=MORE.get(('university', n), []))
        y = first_day(k.dt(q, 'P571'))
        c, st = k.ls(q, 'P17'), sorted(set(statemap.get(q, [])))
        it.update(y=y[0] if y else 0, c=c[0] if len(c) == 1 else 0, st=st[0] if len(st) == 1 and c == [US] else 0)
        if n in ('Al-Azhar University', 'University of Paris', 'University of Cologne'):
            it['y'] = 0                            # the year of a new start, not of the founding
        loc = [x for x in k.ls(q, 'P131') if not re.search(r'County|arrondissement|Province|Region|district|District', x)]
        it['city'] = TOWN.get(n, loc[0] if len(loc) == 1 and loc[0] != it['st'] else 0)
        m = re.match(r'^(.*) (University|College)$', n)
        if m and len(m.group(1)) > 3 and m.group(1) not in by_state():
            it['al'] = [*it['al'], m.group(1)]
        if it['y'] or it['city']:
            un.append(it)
    un.sort(key=lambda i: -i['s'])
    t.add('university', ['q', 'n', 's', 'y', 'city@', 'c@', 'st@', 'al'], un[:260])
    # ---- teams
    k = Kind(D['team'])
    tm = []
    two = ('Red Sox', 'White Sox', 'Blue Jays', 'Maple Leafs', 'Trail Blazers', 'Golden Knights', 'Blue Jackets', 'Red Wings')
    for q in k.qs():
        n = D['team']['names'][q][0]
        if re.search(r'\bnational\b|women|under-', n, re.I) or n in ('Arizona Coyotes', 'Washington Nationals', 'Oakland Athletics', 'Athletics'):
            continue
        it = k.base(q, desc=True, aliases_=3, extra=MORE.get(('team', n), []) + [x for x in [re.sub(r' (F\.C\.|A\.F\.C\.|C\.F\.|FC|CF|Football Club|Club de Fútbol)$', '', n)] if x != n])
        y = first_day(k.dt(q, 'P571'))
        lg, ven, sp = k.ls(q, 'P118'), k.ls(q, 'P115'), k.ls(q, 'P641')
        it.update(y=y[0] if y else 0, lg=lg[0] if len(lg) == 1 else 0, ven=ven[0] if len(ven) == 1 else 0, sp=sp[0] if len(sp) == 1 else 0)   # the coaches are often years old on the page: left out
        it['n'] = re.sub(r' (F\.C\.|A\.F\.C\.|C\.F\.|Football Club|Club de Fútbol)$', '', it['n'])
        if it['sp'] == 'association football':
            it['sp'] = 'soccer'
        if it['lg'] in ('National Basketball Association', 'National Football League', 'Major League Baseball', 'National Hockey League', 'American League', 'National League'):
            tail = next((w for w in two if n.endswith(w)), n.split(' ')[-1])
            it['al'] = [*[x for x in it['al'] if x != tail], tail]
            it['s'] += 40
        if 'Major League Baseball' in (it['d'] or '') or it['lg'] in ('American League', 'National League'):
            it['lg'] = 'Major League Baseball'
        it['ven'] = ARENAS.get(n, it['ven'])
        tm.append(it)
    for name, lg, sp, ven, y in TEAMS:
        tm.append(dict(q=0, n=name, s=90, d=0, sp=sp, lg=lg, ven=ven, y=y, k=1, al=[name.split(' ')[-1]]))
    tm.sort(key=lambda i: (not i.get('k'), -i['s']))
    t.add('team', ['q', 'n', 's', 'd', 'sp@', 'lg@', 'ven', 'y', 'k', 'al'], tm[:420])
    # ---- animals
    k = Kind(D['animal'])
    wild = {}
    for q in k.qs():
        n, d, s = D['animal']['names'][q]
        sci = [v[0] for v in k.lk(q, 'P225')]
        it = k.base(q, aliases_=4)
        it.update(sci={'dog': 'Canis familiaris', 'cat': 'Felis catus'}.get(n, sci[0] if len(sci) == 1 and 'domesticus' not in sci[0] else 0), st=next(iter(k.ls(q, 'P141')), 0), d=d or '')
        if re.search(r'plant|tree|shrub|flower|herb|grass|fung|algae|cactus|palm|orchid|fern|conifer', d or '', re.I) or (sci and squash(n) == squash(sci[0])):
            continue
        wild[q] = it
    by_name = defaultdict(list)
    for q, it in wild.items():
        by_name[squash(it['n'])].append((it['s'], q))
    for q, it in wild.items():
        for x in it['al']:
            by_name[squash(x)].append((it['s'] * 0.5, q))
    beasts, used = [], set()
    for row in ANIMALS.split('\n'):
        ns, li, lb, sp = row.split('|')
        ns = ns.split(',')
        q = next((max(by_name[x])[1] for x in ns if by_name.get(x) and max(by_name[x])[1] not in used), None)
        it = dict(wild[q]) if q else {'s': 90, 'al': []}
        if q:
            used.add(q)
        span_ = lambda v: [num(float(x), 3) for x in v.split('-')] if v else 0
        big_ = lambda x: re.sub(r'^(african|asian|american|european|north|nile|komodo|tasmanian|galapagos|greenland|atlantic|eurasian)\b', lambda m: m.group(0).capitalize(), x)
        it.update(n=big_(ns[0]), al=ns[1:], li=span_(li), lb=span_(lb), sp=num(float(sp), 2) if sp else 0, k=1, s=max(it['s'], 130), d='')
        beasts.append(it)
    names_ = {squash(x) for b in beasts for x in [b['n'], *b['al']]}
    rest = [it for q, it in wild.items() if q not in used and squash(it['n']) not in names_ and it['st']]
    for it in rest:
        it['al'] = [x for x in it['al'] if squash(x) not in names_ and squash(x) != squash(it['sci'] or '')]
        it['d'] = ''
    rest.sort(key=lambda i: -i['s'])
    t.add('animal', ['q', 'n', 's', 'li', 'lb', 'sp', 'st@', 'sci', 'al', 'k'], beasts + rest[:500])
    return t


def by_state():
    return {r.split('|')[0] for r in STATES.split('\n')} | {'Boston', 'New York', 'Washington', 'Columbia', 'Cambridge', 'Oxford'} - {'Columbia', 'Cambridge', 'Oxford'}


def fill_tops(tables):
    """The list of firsts, each with the number of its page at Wikidata."""
    look = {}
    for t in tables:
        for kind, tab in t.kinds.items():
            for r in tab['r']:
                look.setdefault((kind, squash(r[tab['f'].index('n')])), r[tab['f'].index('q')] if 'q' in tab['f'] else 0)
    out, lost = {}, []
    also = {'Amazon': 'Amazon River', 'Congo': 'Congo River', 'Yangtze': 'Yangtze River', 'Kangchenjunga': 'Kanchenjunga', 'Lakhta Center': 'Lakhta Centre', 'Danyang-Kunshan Grand Bridge': 'Danyang–Kunshan Grand Bridge'}
    for key, rows_ in TOPS.items():
        out[key] = []
        for line, name, kind in rows_:
            q = look.get((kind, squash(name)), 0) or look.get((kind, squash(also.get(name, name))), 0)
            if not q:
                lost.append(name)
            out[key].append([line, name, q, kind])
    if lost:
        print('  firsts without a page:', ', '.join(sorted(set(lost))))
    return out


def build(cut=6800):
    data, extra = fetch()
    mend(data)
    if not OFFLINE or any(CACHE.glob('x-born0-*')):
        statemap, land, state, town = fetch_states(data)
    else:
        statemap, land, state, town = {}, {}, {}, {}
    saved = sorted(CACHE.glob('list-people0-*.json'))
    read = dt.datetime.fromtimestamp(saved[0].stat().st_mtime).strftime('%Y-%m-%d') if saved else dt.date.today().isoformat()
    works, films = build_works(data, extra, fetch_cast(data))
    places = build_places(data, statemap)
    things = build_things(data, extra, statemap)
    people, _ = build_people(data['people'], films, land, state, town, extra, cut)
    places.lists['tops'] = fill_tops([people, places, works, things])
    for t, n in ((people, 'people'), (places, 'places'), (works, 'works'), (things, 'things')):
        t.write(n, read)


def main():
    global OFFLINE
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what == 'fetch':
        data, _ = fetch()
        mend(data)
        fetch_states(data)
        fetch_cast(data)
    elif what == 'build':
        OFFLINE = True
        build()
    elif what == 'all':
        build()
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
