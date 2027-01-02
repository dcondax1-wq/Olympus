"""Bakes the offline Earth data of the JARVIS holograms. Two outputs:

  tools/web_public/jarvis/places.js              only the block between the GENERATED marks (the lookup code around it is hand-written)
  tools/web_public/renaissance/holo3d/earth-data.js   the whole file (coast, country borders, country and state outlines)

Source: Natural Earth 1:50m and 1:10m vectors, PUBLIC DOMAIN (naturalearthdata.com; GeoJSON from github.com/nvkelso/natural-earth-vector,
branch master, read 2027-01-02). Time zone names are checked against zone.tab of the IANA tz database (public domain).
State populations: US Census 2020 counts (public domain); they add up to the published national total, which is checked here.
A few well-known towns Natural Earth leaves out are in EXTRA (positions written by hand). Nothing is fetched at run time.

Re-run:  mkdir -p <dl>; for f in ne_50m_admin_0_countries ne_50m_admin_0_map_subunits ne_50m_admin_1_states_provinces ne_50m_lakes ne_10m_populated_places; do
           curl -sSf -o <dl>/$f.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/$f.geojson; done
         python tools/make_holo_places.py <dl>        (needs numpy and scipy, only for the build)

Places under dispute follow ISO 3166 / UN naming: Crimea in Ukraine, Somaliland in Somalia, the north of Cyprus in Cyprus, Western Sahara on its own.
"""
import collections
import difflib
import json
import math
import os
import re
import sys
import unicodedata

import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLACES = os.path.join(ROOT, 'tools/web_public/jarvis/places.js')
EARTH = os.path.join(ROOT, 'tools/web_public/renaissance/holo3d/earth-data.js')
DATE = '2027-01-02'
TOL_LINE, TOL_LAND = 0.06, 0.10     # Douglas-Peucker, degrees (lon scaled by cos lat)
MIN_COAST, MIN_LAND = 0.28, 0.45    # islands smaller than this (degrees across) are left out, never the biggest one of a country
AL = ''.join(chr(c) for c in range(33, 127) if chr(c) not in '"\\,;|=')   # 88 letters, the same string is in places.js


def load(d, n):
    with open(os.path.join(d, n + '.geojson'), encoding='utf-8') as f:
        return json.load(f)['features']


def polys(f):
    g = f['geometry']
    return [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']


def fold(s):
    s = (s or '').lower().replace('ø', 'o').replace('ł', 'l').replace('đ', 'd').replace('ß', 'ss').replace('ı', 'i').replace('æ', 'ae').replace('ð', 'd')
    s = ''.join(c for c in unicodedata.normalize('NFD', s) if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9]+", ' ', s.replace("'", '').replace('’', ''))).strip()


# ---------------------------------------------------------------- units: which country (ISO a2) a Natural Earth map subunit belongs to
OVER = {'GUF': 'GF', 'GLP': 'GP', 'MTQ': 'MQ', 'REU': 'RE', 'MYT': 'YT', 'NSV': 'SJ', 'NJM': 'SJ', 'NLY': 'BQ', 'TKL': 'TK', 'CXR': 'CX', 'CCK': 'CC',
        'RUC': 'UA', 'SOL': 'SO', 'CYN': 'CY', 'KAS': ''}
NATION = {'SCT': 'GB-SCT', 'ENG': 'GB-ENG', 'WLS': 'GB-WLS', 'NIR': 'GB-NIR'}
LONG = {'GF': 'French Guiana', 'GP': 'Guadeloupe', 'MQ': 'Martinique', 'RE': 'Réunion', 'YT': 'Mayotte', 'SJ': 'Svalbard', 'BQ': 'Caribbean Netherlands', 'TK': 'Tokelau',
        'CX': 'Christmas Island', 'CC': 'Cocos Islands'}
SUBREG = {'GF': 'South America', 'GP': 'Caribbean', 'MQ': 'Caribbean', 'RE': 'Eastern Africa', 'YT': 'Eastern Africa', 'SJ': 'Northern Europe', 'BQ': 'Caribbean', 'TK': 'Polynesia',
          'CX': 'South-Eastern Asia', 'CC': 'South-Eastern Asia', 'IR': 'Western Asia', 'TW': 'Eastern Asia', 'AQ': 'Antarctica', 'GS': 'South Atlantic', 'SH': 'South Atlantic',
          'IO': 'Indian Ocean', 'TF': 'Indian Ocean', 'HM': 'Indian Ocean', 'MV': 'Southern Asia', 'MU': 'Eastern Africa', 'SC': 'Eastern Africa', 'UM': 'Oceania', 'CY': 'Southern Europe'}
CNAME = {'US': 'United States', 'CZ': 'Czech Republic', 'CI': 'Ivory Coast', 'CD': 'DR Congo', 'CG': 'Republic of the Congo', 'RS': 'Serbia', 'TZ': 'Tanzania', 'FM': 'Micronesia', 'SZ': 'Eswatini',
         'VA': 'Vatican City', 'BS': 'Bahamas', 'GM': 'Gambia', 'MO': 'Macau', 'HK': 'Hong Kong', 'ST': 'São Tomé and Príncipe', 'BL': 'Saint Barthélemy', 'AX': 'Åland', 'CV': 'Cape Verde',
         'VI': 'US Virgin Islands', 'GS': 'South Georgia', 'SX': 'Sint Maarten', 'HM': 'Heard Island', 'TF': 'French Southern Lands'}
# capitals: where Natural Earth names two, or has an old one
CAP = {'MM': 'Naypyidaw', 'ZA': 'Pretoria', 'BO': 'Sucre', 'BJ': 'Porto-Novo', 'CI': 'Yamoussoukro', 'TZ': 'Dodoma', 'LK': 'Sri Jayawardenepura Kotte', 'BI': 'Gitega', 'KZ': 'Astana', 'NL': 'Amsterdam', 'GB': 'London',
       'EH': 'Laayoune', 'HK': '', 'MO': '', 'AQ': '', 'IL': 'Jerusalem', 'PS': 'Ramallah', 'MY': 'Kuala Lumpur', 'SZ': 'Mbabane', 'CL': 'Santiago', 'XK': 'Pristina', 'PR': 'San Juan', 'GU': 'Hagåtña', 'GI': 'Gibraltar',
       'GL': 'Nuuk', 'BM': 'Hamilton', 'KY': 'George Town', 'FK': 'Stanley', 'NC': 'Nouméa', 'PF': 'Papeete', 'AS': 'Pago Pago', 'TC': 'Grand Turk', 'AW': 'Oranjestad', 'CW': 'Willemstad', 'IM': 'Douglas',
       'AX': 'Mariehamn', 'GF': 'Cayenne', 'GP': 'Basse-Terre', 'MQ': 'Fort-de-France', 'RE': 'Saint-Denis', 'YT': 'Mamoudzou', 'SJ': 'Longyearbyen', 'FO': 'Tórshavn', 'GG': 'Saint Peter Port', 'JE': 'Saint Helier', 'AI': 'The Valley', 'VG': 'Road Town', 'SH': 'Jamestown', 'NR': '', 'SX': 'Philipsburg',
       'MF': 'Marigot', 'BL': 'Gustavia', 'NU': 'Alofi', 'BQ': 'Kralendijk', 'PW': 'Ngerulmud', 'VI': 'Charlotte Amalie', 'CK': 'Avarua', 'MP': 'Saipan'}
RENAME = {('GP', 'Basse-terre'): 'Basse-Terre', ('US', 'Barlett'): 'Bartlett', ('AD', 'Andorra'): 'Andorra la Vella', ('KI', 'Tarawa'): 'South Tarawa', ('DK', 'København'): 'Copenhagen', ('SA', 'Makkah'): 'Mecca', ('SE', 'Göteborg'): 'Gothenburg', ('BE', 'Antwerpen'): 'Antwerp', ('DE', 'Nürnberg'): 'Nuremberg', ('BE', 'Gent'): 'Ghent',
          ('BE', 'Brugge'): 'Bruges', ('CA', 'Québec'): 'Quebec City', ('KZ', 'Nur-Sultan'): 'Astana', ('CO', 'Bogota'): 'Bogotá', ('IQ', 'Irbil'): 'Erbil', ('EG', 'Bur Said'): 'Port Said',
          ('CN', 'Shenyeng'): 'Shenyang', ('CN', 'Xiangtai'): 'Xingtai', ('CN', 'Mudangiang'): 'Mudanjiang', ('CN', 'Yingkow'): 'Yingkou', ('CN', 'Zhaotang'): 'Zhaotong', ('IN', 'Jullundur'): 'Jalandhar',
          ('IN', 'Nasik'): 'Nashik', ('IN', 'Vishakhapatnam'): 'Visakhapatnam', ('PK', 'Sialkote'): 'Sialkot', ('IN', 'Raurkela'): 'Rourkela', ('MY', 'Kelang'): 'Klang', ('KR', 'Songnam'): 'Seongnam',
          ('TR', 'Icel'): 'Mersin', ('FR', 'Poitier'): 'Poitiers', ('RU', 'Rostov'): 'Rostov-on-Don', ('LB', 'Ṭarābulus'): 'Tripoli', ('RU', 'Archangel'): 'Arkhangelsk', ('SD', 'Medani'): 'Wad Madani',
          ('LY', 'Banghazi'): 'Benghazi', ('IN', 'Haora'): 'Howrah', ('CN', 'Huaiyin'): "Huai'an", ('US', 'Washington, D.C.'): 'Washington, D.C.', ('GU', 'Agana'): 'Hagåtña', ('UZ', 'Fargona'): 'Fergana',
          ('SA', 'At Taif'): 'Taif', ('IQ', 'As Sulaymaniyah'): 'Sulaymaniyah', ('JO', 'Az Zarqa'): 'Zarqa', ('UA', 'Kryvyy Rih'): 'Kryvyi Rih', ('UA', 'Zaporizhzhya'): 'Zaporizhzhia', ('UA', 'Mykolayiv'): 'Mykolaiv',
          ('AE', 'Al Ayn'): 'Al Ain', ('ES', 'La Coruña'): 'A Coruña', ('AR', 'Tucumán'): 'Tucumán', ('GB', 'Londonderry/Derry'): 'Derry', ('LB', 'Saida'): 'Sidon', ('IQ', 'Ar Ramadi'): 'Ramadi',
          ('IN', 'Simla'): 'Shimla', ('SA', 'Az Zahran'): 'Dhahran', ('GB', 'Stoke'): 'Stoke-on-Trent', ('ES', 'Vitoria'): 'Vitoria-Gasteiz', ('BY', 'Homyel'): 'Gomel', ('CN', 'Shache'): 'Yarkant',
          ('UA', 'Kyiv'): 'Kyiv', ('EG', 'El Mansura'): 'Mansoura', ('IQ', 'Al Hillah'): 'Hillah', ('ID', 'Bandjarmasin'): 'Banjarmasin', ('SY', 'Hamah'): 'Hama', ('VN', 'Buon Me Thuot'): 'Buôn Ma Thuột',
          ('IQ', 'An Nasiriyah'): 'Nasiriyah', ('UA', 'Khmelnytskyy'): 'Khmelnytskyi', ('UA', 'Vinnytsya'): 'Vinnytsia'}
STATEPOP = '''AL 5024279 AK 733391 AZ 7151502 AR 3011524 CA 39538223 CO 5773714 CT 3605944 DE 989948 DC 689545 FL 21538187 GA 10711908 HI 1455271 ID 1839106 IL 12812508 IN 6785528 IA 3190369 KS 2937880
KY 4505836 LA 4657757 ME 1362359 MD 6177224 MA 7029917 MI 10077331 MN 5706494 MS 2961279 MO 6154913 MT 1084225 NE 1961504 NV 3104614 NH 1377529 NJ 9288994 NM 2117522 NY 20201249 NC 10439388 ND 779094
OH 11799448 OK 3959353 OR 4237256 PA 13002700 RI 1097379 SC 5118425 SD 886667 TN 6910840 TX 29145505 UT 3271616 VT 643077 VA 8631393 WA 7705281 WV 1793716 WI 5893718 WY 576851'''.split()
# towns people ask for that Natural Earth has no point for: name, cc, admin-1, lat, lon, people (the town itself, rounded)
EXTRA = [
    ('Paris', 'US', 'Texas', 33.66, -95.56, 24500), ('Cambridge', 'US', 'Massachusetts', 42.37, -71.11, 118000), ('Beverly Hills', 'US', 'California', 34.07, -118.40, 32700),
    ('Hollywood', 'US', 'California', 34.10, -118.33, 0), ('Santa Monica', 'US', 'California', 34.02, -118.49, 93000), ('Malibu', 'US', 'California', 34.03, -118.68, 10700),
    ('Palo Alto', 'US', 'California', 37.44, -122.14, 68600), ('Cupertino', 'US', 'California', 37.32, -122.03, 60400), ('Mountain View', 'US', 'California', 37.39, -122.08, 82400),
    ('Anaheim', 'US', 'California', 33.84, -117.91, 347000), ('Aspen', 'US', 'Colorado', 39.19, -106.82, 7000), ('Brooklyn', 'US', 'New York', 40.65, -73.95, 2736000), ('Queens', 'US', 'New York', 40.73, -73.79, 2405000),
    ('Manhattan', 'US', 'New York', 40.78, -73.97, 1694000), ('The Bronx', 'US', 'New York', 40.85, -73.87, 1473000), ('Staten Island', 'US', 'New York', 40.58, -74.15, 496000),
    ('Sedona', 'US', 'Arizona', 34.87, -111.76, 9700), ('Jersey City', 'US', 'New Jersey', 40.72, -74.05, 292000), ('Hoboken', 'US', 'New Jersey', 40.74, -74.03, 60400),
    ('Princeton', 'US', 'New Jersey', 40.35, -74.66, 30700), ('Camden', 'US', 'New Jersey', 39.94, -75.12, 71800), ('Cherry Hill', 'US', 'New Jersey', 39.93, -75.03, 74600), ('Boca Raton', 'US', 'Florida', 26.37, -80.10, 97400),
    ('Ocean City', 'US', 'Maryland', 38.34, -75.08, 6800), ('Gettysburg', 'US', 'Pennsylvania', 39.83, -77.23, 7100), ('Hershey', 'US', 'Pennsylvania', 40.29, -76.65, 13900), ('Greenwich', 'US', 'Connecticut', 41.03, -73.63, 63500),
    ('Yonkers', 'US', 'New York', 40.93, -73.90, 212000), ('White Plains', 'US', 'New York', 41.03, -73.77, 59600), ('Nantucket', 'US', 'Massachusetts', 41.28, -70.10, 14300),
    ('Canterbury', 'GB', 'England', 51.28, 1.08, 55000), ('Stratford-upon-Avon', 'GB', 'England', 52.19, -1.71, 30500), ('Cannes', 'FR', '', 43.55, 7.01, 74000), ('Ibiza', 'ES', '', 38.91, 1.43, 50000),
    ('Interlaken', 'CH', '', 46.69, 7.86, 5700), ('Zermatt', 'CH', '', 46.02, 7.75, 5800), ('Davos', 'CH', '', 46.80, 9.84, 10900), ('Ubud', 'ID', '', -8.51, 115.26, 0), ('Pattaya', 'TH', '', 12.93, 100.88, 120000),
    ('Tulum', 'MX', '', 20.21, -87.46, 33000), ('Playa del Carmen', 'MX', '', 20.63, -87.08, 304000), ('Whistler', 'CA', 'British Columbia', 50.12, -122.95, 13900), ('Sorrento', 'IT', '', 40.63, 14.37, 16000),
    ('Amalfi', 'IT', '', 40.63, 14.60, 5000), ('Ngerulmud', 'PW', '', 7.50, 134.62, 0),
    ('Saint Peter Port', 'GG', '', 49.46, -2.54, 18900), ('Saint Helier', 'JE', '', 49.19, -2.11, 35800), ('Mamoudzou', 'YT', '', -12.78, 45.23, 71000), ('Basse-Terre', 'GP', '', 16.00, -61.73, 10000),
    ('The Valley', 'AI', '', 18.22, -63.06, 1100), ('Road Town', 'VG', '', 18.43, -64.62, 12600), ('Jamestown', 'SH', '', -15.93, -5.72, 630), ('Yaren', 'NR', '', -0.55, 166.92, 750),
    ('Philipsburg', 'SX', '', 18.03, -63.05, 1300), ('Marigot', 'MF', '', 18.07, -63.08, 3200), ('Gustavia', 'BL', '', 17.90, -62.85, 2600), ('Alofi', 'NU', '', -19.06, -169.92, 600), ('Kralendijk', 'BQ', '', 12.15, -68.27, 12500),
    ('Charlotte Amalie', 'VI', '', 18.34, -64.93, 14500), ('Avarua', 'CK', '', -21.21, -159.78, 4900), ('Saipan', 'MP', '', 15.19, 145.75, 43000), ('Bethlehem', 'PS', '', 31.70, 35.20, 28000)]
ADM = {'US', 'CA', 'AU', 'GB', 'MX', 'BR', 'IN', 'DE', 'ES', 'IT', 'CN', 'AR', 'RU', 'ZA', 'CH', 'FR', 'NL', 'JP', 'PL', 'CO', 'AT', 'BE', 'UA', 'PH', 'ID', 'NG', 'MY', 'PK', 'TR', 'SE', 'PT', 'NZ', 'CL', 'VE', 'PE', 'EG', 'VN', 'TH', 'KR', 'IE'}


def unit(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)


def inside(x, y, rs):
    c = False
    for r in rs:
        for (x1, y1), (x2, y2) in zip(r, r[1:]):
            if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
                c = not c
    return c


def area(r):
    a = np.asarray(r)
    k = math.cos(math.radians(a[:, 1].mean()))
    return 0.5 * k * float(np.sum(a[:-1, 0] * a[1:, 1] - a[1:, 0] * a[:-1, 1]))


def cap_of(pts):
    """smallest circle on the globe around the points: centre lon, lat and the width in degrees"""
    v = unit(pts[:, 0], pts[:, 1])
    c = v.mean(0)
    for i in range(1, 400):
        c = c / np.linalg.norm(c)
        far = v[np.argmin(v @ c)]
        c = c + (far - c) / (i + 1)
    c = c / np.linalg.norm(c)
    return math.degrees(math.atan2(c[1], c[0])), math.degrees(math.asin(c[2])), 2 * math.degrees(math.acos(max(-1, min(1, float((v @ c).min())))))


def centre(rs, label=None, take=None):
    """lon, lat, span of the main part of a country or state (far small islands do not count)"""
    outer = sorted([r for r in rs if len(r) > 3], key=lambda r: -abs(area(r)))
    big = abs(area(outer[0]))
    main = [r for r in outer if abs(area(r)) >= 0.04 * big] if take is None else take(outer)
    p = np.concatenate([np.asarray(r) for r in main])
    lon, lat, span = cap_of(p)
    pin = (label[0], label[1]) if label and not inside(lon, lat, rs) else None     # the middle of the view is not on its own land (Norway, Chile): a point that is
    return lon, lat, span, pin


# ---------------------------------------------------------------- lines: one topology, every shared line simplified once
def dp(pts, eps):
    if len(pts) < 3:
        return pts
    a = np.asarray(pts, float)
    k = math.cos(math.radians(max(-85, min(85, a[:, 1].mean()))))
    q = a * [k, 1]
    keep = np.zeros(len(a), bool)
    keep[0] = keep[-1] = True
    st = [(0, len(a) - 1)]
    if (a[0] == a[-1]).all():
        m = int(np.argmax(((q - q[0]) ** 2).sum(1)))
        keep[m] = True
        st = [(0, m), (m, len(a) - 1)]
    while st:
        i, j = st.pop()
        if j - i < 2:
            continue
        d = q[j] - q[i]
        n = math.hypot(*d)
        s = q[i + 1:j] - q[i]
        if n < 1e-12:
            e = np.hypot(s[:, 0], s[:, 1])
        else:
            t = np.clip((s @ d) / (n * n), 0, 1)
            e = np.hypot(*(s - t[:, None] * d).T)
        m = int(np.argmax(e))
        if e[m] > eps:
            m += i + 1
            keep[m] = True
            st += [(i, m), (m, j)]
    return [pts[i] for i in np.nonzero(keep)[0]]


class Topo:
    def __init__(self):
        self.E = collections.defaultdict(set)

    def add(self, r, *labels):
        for a, b in zip(r, r[1:]):
            if a != b:
                self.E[(a, b) if a < b else (b, a)] ^= set(labels)

    def arcs(self):
        E = {e: frozenset(s | ({'cut'} if (abs(e[0][0]) == 180 and e[0][0] == e[1][0]) or (e[0][1] < -89.9 and e[1][1] < -89.9) else set())) for e, s in self.E.items() if s}
        adj = collections.defaultdict(list)
        for (a, b), s in E.items():
            adj[a].append((b, s))
            adj[b].append((a, s))
        node = {p for p, n in adj.items() if len(n) != 2 or n[0][1] != n[1][1]}
        seen, out = set(), []

        def walk(a, b, s):
            line = [a, b]
            seen.add((a, b) if a < b else (b, a))
            while b not in node and b != line[0]:
                c = next(x for x, _ in adj[b] if x != a) if len({x for x, _ in adj[b]}) == 2 else a
                seen.add((b, c) if b < c else (c, b))
                line.append(c)
                a, b = b, c
            out.append((line, s))
        for p in sorted(node):
            for q, s in adj[p]:
                if ((p, q) if p < q else (q, p)) not in seen:
                    walk(p, q, s)
        for (a, b), s in sorted(E.items()):
            if (a, b) not in seen:
                walk(a, b, s)
        return out


def stitch(lines):
    """closed rings out of lines that meet at their ends"""
    lines = [list(x) for x in lines if len(x) > 1]
    rings = [x for x in lines if x[0] == x[-1]]
    op = [x for x in lines if x[0] != x[-1]]
    ends = collections.defaultdict(list)
    for i, x in enumerate(op):
        ends[x[0]].append(i)
        ends[x[-1]].append(i)
    used = set()
    for i, x in enumerate(op):
        if i in used:
            continue
        used.add(i)
        cur = list(x)
        while cur[0] != cur[-1]:
            nx = [j for j in ends[cur[-1]] if j not in used]
            if not nx:
                break
            j = nx[0]
            used.add(j)
            y = op[j] if op[j][0] == cur[-1] else op[j][::-1]
            cur += y[1:]
        if cur[0] == cur[-1]:
            rings.append(cur)
        else:
            print('   open ring left out', cur[0], cur[-1], len(cur))
    return rings


def code(r, closed=False):
    """'x0,y0,dx,dy,...' in hundredths of a degree"""
    q = []
    for x, y in r:
        p = (round(x * 100), round(y * 100))
        if q and q[-1] != p and -8900 < p[1]:      # a straight line over many degrees (the 49th parallel) gets points on the way, or it would cut through the globe
            a, n = q[-1], math.ceil(max(abs(p[0] - q[-1][0]), abs(p[1] - q[-1][1])) / 400)
            q += [(round(a[0] + (p[0] - a[0]) * i / n), round(a[1] + (p[1] - a[1]) * i / n)) for i in range(1, n)]
        if not q or q[-1] != p:
            q.append(p)
    if len(q) < (4 if closed else 2) or (closed and len(set(q)) < 3):
        return ''
    out = [q[0][0], q[0][1]]
    for a, b in zip(q, q[1:]):
        out += [b[0] - a[0], b[1] - a[1]]
    return ','.join(map(str, out))


def width(r):
    a = np.asarray(r)
    k = math.cos(math.radians(a[:, 1].mean()))
    return max((a[:, 0].max() - a[:, 0].min()) * k, a[:, 1].max() - a[:, 1].min())


def orient(rs):
    """outer rings run counter-clockwise, holes (Lesotho in South Africa) clockwise"""
    out = []
    for i, r in enumerate(rs):
        x, y = (r[0][0] + r[1][0]) / 2, (r[0][1] + r[1][1]) / 2
        deep = sum(inside(x, y, [o]) for j, o in enumerate(rs) if j != i and abs(area(o)) > abs(area(r)))
        out.append(r if (area(r) > 0) == (deep % 2 == 0) else r[::-1])
    return out


def main(dl):
    countries, subs = load(dl, 'ne_50m_admin_0_countries'), load(dl, 'ne_50m_admin_0_map_subunits')
    admin1, towns = load(dl, 'ne_50m_admin_1_states_provinces'), load(dl, 'ne_10m_populated_places')
    iso = {}
    prop = {}
    for f in countries:
        p = f['properties']
        a2 = p['ISO_A2_EH']
        a2 = {'Somaliland': 'SO', 'Northern Cyprus': 'CY', 'Siachen Glacier': ''}.get(p['ADMIN'], a2)
        iso[p['ADM0_A3']] = a2
        if p['ADMIN'] not in ('Somaliland', 'Northern Cyprus', 'Siachen Glacier', 'Indian Ocean Territories', 'Ashmore and Cartier Islands'):
            prop[a2] = p
    R6 = lambda r: [(math.copysign(180.0, x) if abs(x) > 179.999 else round(x, 6), round(y, 6)) for x, y in r]
    topo, full, st_full, uspts = Topo(), collections.defaultdict(list), collections.defaultdict(list), []
    for f in subs:
        p = f['properties']
        k = OVER.get(p['SU_A3'], OVER.get(p['ADM0_A3'], iso.get(p['ADM0_A3'], '')))
        for poly in polys(f):
            for r in poly:
                r = R6(r)
                n = NATION.get(p['SU_A3'])
                topo.add(r, 'C:' + (k or '?'), *(['S:' + n] if n else []))
                if k:
                    full[k].append(r)
                if n:
                    st_full[n].append(r)
                if k == 'US':
                    uspts += r
    tree = cKDTree(np.asarray(uspts))
    snapped = 0
    for f in admin1:
        p = f['properties']
        if p['iso_a2'] != 'US':
            continue
        for poly in polys(f):
            for r in poly:
                d, i = tree.query(np.asarray(r))
                r = [uspts[j] if e < 0.004 else (round(x, 6), round(y, 6)) for (x, y), e, j in zip(r, d, i)]
                snapped += int((d < 0.004).sum())
                topo.add(r, 'S:' + p['iso_3166_2'])
                st_full[p['iso_3166_2']].append(r)
    arcs = topo.arcs()
    print('arcs', len(arcs), 'state points on the US outline', snapped)
    wide = {}     # label -> how wide its biggest ring is
    for lab, rs in [('C:' + k, v) for k, v in full.items()] + [('S:' + k, v) for k, v in st_full.items()]:
        wide[lab] = max(width(r) for r in rs)
    small = lambda labs: min([wide.get(x, 99) for x in labs if x != 'cut'] or [99])
    line, land = [], []
    for pts, labs in arcs:
        w = small(labs)
        line.append(pts if 'cut' in labs else dp(pts, min(TOL_LINE, w * 0.02)))
        land.append([pts[0], pts[-1]] if 'cut' in labs and pts[0] != pts[-1] else dp(pts, min(TOL_LAND, w * 0.035)))
    nb, snb = collections.defaultdict(set), collections.defaultdict(set)
    coast, borders = [], []
    by_label = collections.defaultdict(list)
    for i, (pts, labs) in enumerate(arcs):
        cs = sorted(x[2:] for x in labs if x[0] == 'C')
        ss = sorted(x[2:] for x in labs if x[0] == 'S')
        for x in labs:
            if x != 'cut':
                by_label[x].append(i)
        if len(cs) == 2:
            borders.append(i)
            if '?' not in cs:
                nb[cs[0]].add(cs[1])
                nb[cs[1]].add(cs[0])
        elif len(cs) == 1 and 'cut' not in labs:
            coast.append(i)
        if len(ss) == 2:
            snb[ss[0]].add(ss[1])
            snb[ss[1]].add(ss[0])
    # coast: join the pieces back into long lines (they are cut where a border or a state line meets the sea)
    joined, pool = [], [line[i] for i in coast]
    closed = [x for x in pool if x[0] == x[-1]]
    keepbig = set()
    for lab, ids in by_label.items():
        if lab[0] == 'C':
            big = max((i for i in ids), key=lambda i: width(arcs[i][0]))
            if arcs[big][0][0] == arcs[big][0][-1]:
                keepbig.add(tuple(line[big]))
    joined = [x for x in closed if width(x) >= MIN_COAST or tuple(x) in keepbig]
    op = [x for x in pool if x[0] != x[-1]]
    ends = collections.defaultdict(list)
    for i, x in enumerate(op):
        ends[x[0]].append(i)
        ends[x[-1]].append(i)
    used = set()
    for i in range(len(op)):
        if i in used:
            continue
        used.add(i)
        cur = list(op[i])
        for _ in (0, 1):
            while cur[0] != cur[-1]:
                nx = [j for j in ends[cur[-1]] if j not in used]
                if not nx:
                    break
                used.add(nx[0])
                y = op[nx[0]]
                cur += (y if y[0] == cur[-1] else y[::-1])[1:]
            cur = cur[::-1]
        joined.append(cur)
    joined.sort(key=lambda x: -width(x))
    COAST = ';'.join(filter(None, (code(x, x[0] == x[-1]) for x in joined)))
    BORDERS = ';'.join(filter(None, (code(line[i]) for i in borders)))

    lakes = []
    for f in load(dl, 'ne_50m_lakes'):
        for poly in polys(f):
            r = [tuple(c[:2]) for c in poly[0]]
            if f['properties']['featurecla'] != 'Reservoir' and abs(area(r)) > 0.55:
                lakes.append((-abs(area(r)), f['properties']['name'], dp(r, 0.08)))
    lakes.sort()
    print('lakes', [x[1] for x in lakes])
    LAKES = ';'.join(code(x[2], True) for x in lakes)

    def outline(lab):
        rs = stitch([land[i] for i in by_label[lab]])
        rs.sort(key=lambda r: -width(r))
        rs = orient([r for r in rs if len(r) > 3])
        return ';'.join(filter(None, (code(r, True) for j, r in enumerate(rs) if j == 0 or area(r) < 0 or width(r) >= MIN_LAND)))
    LANDS = {k: outline('C:' + k) for k in sorted(full)}
    STATES = {k: outline('S:' + k) for k in sorted(st_full)}
    gone = [k for k, v in list(LANDS.items()) + list(STATES.items()) if not v]
    LANDS = {k: v for k, v in LANDS.items() if v}
    js = f'''// GENERATED by tools/make_holo_places.py from Natural Earth 1:50m (public domain), {DATE}. Do not edit by hand.
// Lines split by ';', each "x0,y0,dx,dy,..." in HUNDREDTHS of a degree (lon, lat). rings(s) gives them back in degrees.
// COAST: shore lines (open where the map is cut at 180 degrees). BORDERS: land borders, each shared one once.
// LAKES: the {len(lakes)} biggest lakes, closed (LANDS and STATES run through them).
// LANDS[iso a2], STATES[id]: closed outlines, outer rings counter-clockwise, holes clockwise; a shared line has the same points on both sides.
export const COAST = '{COAST}';
export const BORDERS = '{BORDERS}';
export const LAKES = '{LAKES}';
export const LANDS = {{
''' + ',\n'.join(f"{k}:'{v}'" for k, v in LANDS.items()) + '''
};
export const STATES = {
''' + ',\n'.join(f"'{k}':'{v}'" for k, v in STATES.items()) + '''
};
export function rings(s) {
  const out = [];
  for (const part of s ? s.split(';') : []) {
    const a = part.split(','), r = new Float32Array(a.length); let x = 0, y = 0;
    for (let i = 0; i + 1 < a.length; i += 2) { x += +a[i]; y += +a[i + 1]; r[i] = x / 100; r[i + 1] = y / 100; }
    out.push(r);
  }
  return out;
}
'''
    os.makedirs(os.path.dirname(EARTH), exist_ok=True)
    with open(EARTH, 'w', encoding='utf-8', newline='\n') as f:
        f.write(js)
    print(f'earth-data.js {len(js.encode()) / 1000:.0f} KB: coast {len(COAST) / 1000:.0f} ({len(joined)} lines), borders {len(BORDERS) / 1000:.0f} ({len(borders)}), lands {sum(map(len, LANDS.values())) / 1000:.0f} ({len(LANDS)}), states {sum(map(len, STATES.values())) / 1000:.0f} ({len(STATES)}); too small to draw: {gone}')
    places(dl, prop, full, st_full, nb, snb, admin1, towns)


# ---------------------------------------------------------------- places.js
def zones():
    z = collections.defaultdict(list)
    with open('/usr/share/zoneinfo/zone.tab', encoding='utf-8') as f:
        for ln in f:
            if ln[0] != '#':
                cc, pos, tz = ln.rstrip('\n').split('\t')[:3]
                m = re.match(r'([+-])(\d{4,6})([+-])(\d{5,7})$', pos)
                g = lambda s, d, n: (1 if s == '+' else -1) * (int(d[:n]) + int(d[n:n + 2]) / 60)
                z[cc].append((tz, g(m[1], m[2], 2), g(m[3], m[4], 3)))
    return z


def enc(n, k):
    s = ''
    for _ in range(k):
        s = AL[n % len(AL)] + s
        n //= len(AL)
    assert n == 0
    return s


def owner(cc, p):
    """the country a territory belongs to"""
    if p is None:
        return {'BQ': 'NL', 'CC': 'AU', 'CX': 'AU', 'SJ': 'NO', 'TK': 'NZ'}.get(cc, 'FR')
    if cc in ('JE', 'GG', 'IM'):
        return ''
    o = {'US1': 'US', 'GB1': 'GB', 'FR1': 'FR', 'NL1': 'NL', 'AU1': 'AU', 'NZ1': 'NZ', 'DN1': 'DK', 'FI1': 'FI', 'CH1': 'CN'}.get(p['SOV_A3'], '')
    return '' if o == cc else o


def places(dl, prop, full, st_full, nb, snb, admin1, towns):
    Z = zones()
    Z['XK'] = [('Europe/Belgrade', 42.7, 21.2)]
    Z['CN'] = [z for z in Z['CN'] if z[0] == 'Asia/Shanghai']
    old = {'Europe/Kyiv': 'Europe/Kiev'}
    Z = {k: [(old.get(t, t), a, b) for t, a, b in v] for k, v in Z.items()}
    for k in ('UM', 'HM'):
        Z.pop(k, None)
    Z['UA'] = [('Europe/Kiev', 50.43, 30.5)]
    Z['BQ'] = [('America/Kralendijk', 12.15, -68.27)]
    nat = {k: v for k, v in st_full.items() if k.startswith('GB-')}
    natname = {'GB-SCT': 'Scotland', 'GB-ENG': 'England', 'GB-WLS': 'Wales', 'GB-NIR': 'Northern Ireland'}
    cities = []
    for f in towns:
        p = f['properties']
        cc = p['ISO_A2']
        cc = {'Kosovo': 'XK', 'Somaliland': 'SO', 'Northern Cyprus': 'CY'}.get(p['ADM0NAME'], cc)
        if p['ADM1NAME'] == 'Crimea' and cc == 'RU':
            cc = 'UA'
        if p['NAME'] == 'Laayoune':
            cc = 'EH'
        name = re.sub(r'\s+', ' ', p['NAME'].replace('\u200e', '').replace('–', '-')).strip()
        adm = re.sub(r'\s+', ' ', (p['ADM1NAME'] or '').replace('\u200e', '').replace('–', '-')).strip()
        adm = '' if '?' in adm or len(adm) > 30 else re.sub(r'[,;|="\\]', ' ', adm)
        lat, lon = p['LATITUDE'], p['LONGITUDE']
        if cc == 'GB':
            best = [k for k, rs in nat.items() if inside(lon, lat, rs)]
            if not best:
                best = [min(nat, key=lambda k: min(((np.asarray(r) - [lon, lat]) ** 2).sum(1).min() for r in nat[k]))]
            adm = natname[best[0]]
        if (cc, name, adm) in DROP or (cc == 'NE' and name == 'Niamey' and lon > 5):
            continue
        show = (name if adm == "Yaroslavl'" else RENAME.get((cc, name), name)).replace(', D.C.', ' D.C.')
        show = re.sub(r'^Ft\. ', 'Fort ', re.sub(r'^Mt\. ', 'Mount ', re.sub(r'^St\.-', 'Saint-', show)))
        alts = []
        for a in [name, p['NAMEASCII'], p['NAME_EN']] + re.split(r'[,|]', (p['NAMEALT'] or '') + ',' + (p['NAMEPAR'] or '')):
            a = re.sub(r'[;|="\\,]', ' ', (a or '')).strip()
            if fold(a) and fold(a) not in {fold(show)} | {fold(x) for x in alts} and re.sub(r' city$', '', fold(a)) != fold(show):
                if a == name or difflib.SequenceMatcher(None, fold(a), fold(show)).ratio() >= 0.62:
                    alts.append(fold(a))
        cities.append(dict(n=show, a=alts, cc=cc, adm=adm, lat=lat, lon=lon, pop=0 if (cc, name) in NOPOP else max(0, int(p['POP_MAX'] or 0)), tz=p['TIMEZONE'], cls=p['FEATURECLA']))
    for n, cc, adm, lat, lon, pop in EXTRA:
        if not any(c['cc'] == cc and fold(c['n']) == fold(n) and abs(c['lat'] - lat) + abs(c['lon'] - lon) < 0.6 for c in cities):
            cities.append(dict(n=n, a=[], cc=cc, adm=adm, lat=lat, lon=lon, pop=pop, tz=None, cls='extra'))
    # the same town twice: keep the bigger one
    cities.sort(key=lambda c: -c['pop'])
    seen, keep = collections.defaultdict(list), []
    for c in cities:
        if any(abs(c['lat'] - o['lat']) + abs(c['lon'] - o['lon']) < 0.5 for o in seen[(c['cc'], fold(c['n']))]):
            continue
        seen[(c['cc'], fold(c['n']))].append(c)
        keep.append(c)
    print('towns', len(cities), 'kept', len(keep))
    cities = keep
    # an alternative name that is the real name of another town of the same country is no help
    real = {(c['cc'], fold(c['n'])) for c in cities}
    for c in cities:
        c['a'] = [a for a in c['a'] if (c['cc'], a) not in real]
    # time zones: only names the tz database lists for that country; the rest from the nearest town that has one
    bad = 0
    for c in cities:
        ok = [z[0] for z in Z.get(c['cc'], [])]
        t = old.get(c['tz'], c['tz'])
        c['tz'] = ok[0] if len(ok) == 1 else t if t in ok else None
    for cc in {c['cc'] for c in cities}:
        mine = [c for c in cities if c['cc'] == cc]
        good = [c for c in mine if c['tz']]
        for c in mine:
            if c['tz']:
                continue
            bad += 1
            d = lambda o: (o[0] - c['lat']) ** 2 + ((o[1] - c['lon']) * math.cos(math.radians(c['lat']))) ** 2
            same = [o for o in good if c['adm'] and o['adm'] == c['adm']]
            if same or good:
                c['tz'] = min(same or good, key=lambda o: d((o['lat'], o['lon'])))['tz']
            elif Z.get(cc):
                c['tz'] = min(Z[cc], key=lambda z: d((z[1], z[2])))[0]
            else:
                c['tz'] = ''
    print('time zones filled in', bad)
    for c in cities:
        c['tz'] = tzfix(c)

    byc = collections.defaultdict(list)
    for c in cities:
        byc[c['cc']].append(c)
    TZ = sorted({c['tz'] for c in cities} | {z[0] for v in Z.values() for z in v[:1]} | {''})
    REG = []
    rows = []
    for cc in sorted(full):
        p = prop.get(cc)
        name = CNAME.get(cc) or LONG.get(cc) or p['ADMIN']
        reg = SUBREG.get(cc) or p['SUBREGION']
        reg = {'Northern America': 'North America', 'South-Eastern Asia': 'Southeast Asia', 'Middle Africa': 'Central Africa'}.get(reg, reg)
        if reg not in REG:
            REG.append(reg)
        label = (p['LABEL_X'], p['LABEL_Y']) if p else None
        take = None
        if cc == 'US':
            take = lambda o: o[:1] if abs(np.asarray(o[0])[:, 1].mean()) < 50 else [max((r for r in o if np.asarray(r)[:, 1].max() < 50), key=lambda r: abs(area(r)))]
        if cc in ('KI', 'PF', 'AQ', 'BQ', 'SH'):
            take = lambda o: o[:1]
        lon, lat, span, pin = centre(full[cc], label, take)
        if cc == 'AQ':
            lon, lat, span, pin = 0, -85, 50, None
        if cc == 'KI':
            lon, lat, span, pin = 172.98, 1.4, 2, None
        cap = CAP.get(cc)
        if cap is None:
            m = [c for c in byc[cc] if c['cls'] == 'Admin-0 capital'] or [c for c in byc[cc] if c['cls'] in ('Admin-0 capital alt', 'Admin-0 region capital')]
            cap = m[0]['n'] if m else ''
        hit = [c for c in byc[cc] if c['n'] == cap]
        if cap and not hit:
            print('   capital without a town point:', cc, cap)
        tz = hit[0]['tz'] if hit else (Z.get(cc) or [('',)])[0][0]
        pop = int(p['POP_EST']) if p and p['POP_EST'] and p['POP_EST'] > 0 else 0
        rows.append('|'.join([cc, name, f'{lat:.1f}', f'{lon:.1f}', f'{max(0.8, span):.1f}', str(REG.index(reg)), cap, str(pop), str(p['POP_YEAR'] if pop else ''), str(TZ.index(tz)), ''.join(sorted(nb[cc])), owner(cc, p), f'{pin[1]:.1f},{pin[0]:.1f}' if pin else '']))
        if cc not in prop:
            print('   no country sheet:', cc, name)
    spop = {STATEPOP[i]: int(STATEPOP[i + 1]) for i in range(0, len(STATEPOP), 2)}
    assert sum(spop.values()) == 331449281 and len(spop) == 51, sum(spop.values())
    srows = []
    sname = {'BR-DF': 'Federal District', 'CA-QC': 'Quebec', 'CN-XZ': 'Tibet', 'CN-NM': 'Inner Mongolia', 'UA-43': 'Crimea', 'ID-JK': 'Jakarta Region'}
    scap = {'GB-SCT': 'Edinburgh', 'GB-ENG': 'London', 'GB-WLS': 'Cardiff', 'GB-NIR': 'Belfast', 'CA-QC': 'Quebec City', 'US-DC': ''}
    for f in admin1 + [None] * 4:
        if f is None:
            sid = ['GB-SCT', 'GB-ENG', 'GB-WLS', 'GB-NIR'][sum(r.startswith('GB-') for r in srows)]
            nm, rs, label = natname[sid], st_full[sid], None
        else:
            p = f['properties']
            sid = p['iso_3166_2']
            if '~' in sid or sid in ('UA-40',) or sid[:2] == 'RU' and not p['name_en']:
                continue
            nm = sname.get(sid) or (p['name'] if sid[:2] in ('US', 'CA', 'AU', 'IN', 'ZA', 'BR', 'CN') else re.sub(r' (Oblast|Krai)$', lambda m: m[0], p['name_en'] or p['name']))
            rs = [r for poly in polys(f) for r in poly]
            label = (p['longitude'], p['latitude'])
        cc = sid[:2]
        lon, lat, span, pin = centre(rs, label)
        if sid == 'US-HI':
            lon, lat, span = -157.5, 20.6, 6.5
        if sid == 'US-AK':
            lon, lat, span = -152.5, 64.0, 26
        caps = [c for c in byc[cc] if c['cls'] in ('Admin-1 capital', 'Admin-0 capital', 'Admin-0 region capital', 'Admin-0 capital alt') and fold(c['adm']) in (fold(nm), fold(p['name'] if f else nm))]
        cap = scap.get(sid, caps[0]['n'] if caps and cc in ('US', 'CA', 'AU', 'GB') else '')
        near = sorted([c for c in byc[cc] if c['n'] == cap and (fold(c['adm']) == fold(nm) or cc in 'GB')] or [c for c in byc[cc] if fold(c['adm']) in (fold(nm), fold(p['name'] if f else nm))] or byc[cc], key=lambda c: -c['pop'])
        srows.append('|'.join([sid, nm, f'{lat:.1f}', f'{lon:.1f}', f'{max(0.8, span):.1f}', cap, str(spop.get(sid[3:], '') if cc == 'US' else ''), str(TZ.index(near[0]['tz'])), ','.join(sorted(x[3:] for x in snb[sid]))]))
        if cc in ('US', 'CA', 'AU', 'GB') and not cap:
            print('   no capital found for', sid, nm)
    blocks = []
    for cc in sorted(k for k in byc if byc[k]):
        groups = collections.defaultdict(list)
        for c in byc[cc]:
            groups[(c['adm'] if cc in ADM else '', c['tz'])].append(c)
        gs = []
        for (adm, tz), cs in sorted(groups.items()):
            row = []
            for c in cs:
                pop = c['pop']
                lv = max(1, min(7999, round(math.log10(pop) / 8 * 7999))) if pop > 1 else 0
                la, lo = round((c['lat'] + 90) * 100), round((c['lon'] + 180) * 100) % 36000
                row.append('='.join([re.sub(r'[,;|="\\]', ' ', c['n'])] + c['a']) + enc((la * 36000 + lo) * 8000 + lv, 7))
            gs.append(','.join([adm, enc(TZ.index(tz), 2)] + row))
        blocks.append(cc + ';'.join(gs))
    CITY = '|'.join(blocks)
    gen = '\n'.join([
        f'// Natural Earth (public domain), baked {DATE} by tools/make_holo_places.py: {len(cities)} towns, {len(rows)} countries and territories, {len(srows)} states and provinces.',
        f"const AL = '{AL}'.replace('~~', '');" if "'" not in AL else f'const AL = {json.dumps(AL)};',
        f'const TZ = {json.dumps(",".join(TZ))}.split(\',\');',
        f'const REG = {json.dumps(",".join(REG))}.split(\',\');',
        f'const CTRY = {json.dumps(";".join(rows), ensure_ascii=False)};',
        f'const STAT = {json.dumps(";".join(srows), ensure_ascii=False)};',
        f'const CITY = {json.dumps(CITY, ensure_ascii=False)};'])
    with open(PLACES, encoding='utf-8') as f:
        s = f.read()
    a, b = s.index('// <GENERATED>') + len('// <GENERATED>'), s.index('// </GENERATED>')
    s = s[:a] + '\n' + gen + '\n' + s[b:]
    with open(PLACES, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    print(f'places.js {len(s.encode()) / 1000:.0f} KB (towns {len(CITY.encode()) / 1000:.0f})')
    return cities


def tzfix(c):
    """the zones Natural Earth does not know yet or has wrong, by region; only names every browser of the last years knows"""
    cc, a, n = c['cc'], c['adm'], c['n']
    by = {'RU': {'Altay': 'Asia/Barnaul', 'Gorno-Altay': 'Asia/Barnaul', 'Saratov': 'Europe/Saratov', "Astrakhan'": 'Europe/Astrakhan', "Ul'yanovsk": 'Europe/Ulyanovsk'},
          'BR': {'Acre': 'America/Rio_Branco'}, 'AU': {'New South Wales': 'Australia/Sydney', 'Queensland': 'Australia/Brisbane'}, 'ID': {'Kalimantan Selatan': 'Asia/Makassar'},
          'CL': {'Magallanes y Antartica Chilena': 'America/Punta_Arenas', 'Magallanes y Antártica Chilena': 'America/Punta_Arenas'}, 'CA': {'Manitoba': 'America/Winnipeg', 'Québec': 'America/Toronto'}}
    one = {('CA', 'Kenora'): 'America/Winnipeg', ('CA', 'Dryden'): 'America/Winnipeg', ('CA', 'Sioux Lookout'): 'America/Winnipeg', ('CA', 'Creston'): 'America/Phoenix', ('CA', 'Blanc-Sablon'): 'America/Blanc-Sablon',
           ('BR', 'Eirunepé'): 'America/Rio_Branco', ('MX', 'Ciudad Juárez'): 'America/Denver', ('MX', 'Ascensión'): 'America/Denver', ('MX', 'Ojinaga'): 'America/Chicago', ('NZ', 'Waitangi'): 'Pacific/Chatham',
           ('PS', 'Ramallah'): 'Asia/Hebron', ('GL', 'Qaanaaq'): 'America/Thule', ('GL', 'Savissivik'): 'America/Thule', ('PG', 'Arawa'): 'Pacific/Bougainville', ('PG', 'Kieta'): 'Pacific/Bougainville',
           ('AU', 'Broken Hill'): 'Australia/Broken_Hill'}
    for x in ('Matamoros', 'Reynosa', 'Nuevo Laredo', 'Piedras Negras', 'Ciudad Acuña'):
        one[('MX', x)] = 'America/Matamoros'
    for x in ('Ulaangom', 'Olgiy', 'Altai', 'Dund-Us', 'Uliastay', 'Hodrogo'):
        one[('MN', x)] = 'Asia/Hovd'
    if a == 'Crimea' and n != 'Kherson':
        return 'Europe/Simferopol'          # the clock there; the place stays in Ukraine
    return one.get((cc, n)) or by.get(cc, {}).get(a) or ('America/Nuuk' if cc == 'GL' else c['tz'])


# points that are wrong in Natural Earth (a small place carrying the people of its big namesake)
DROP = {('BR', 'Vila Velha', 'Amapi'), ('BR', 'Natal', 'Amazonas'), ('BR', 'Crato', 'Amazonas'), ('MX', 'Mazatlán', 'Sonora'), ('RU', 'Noginsk', 'Evenk'), ('RU', 'Nakhodka', 'Yamal-Nenets')}
NOPOP = {('GP', 'Basse-terre'), ('DZ', 'Arak'), ('SA', 'Al Hillah')}


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1])
