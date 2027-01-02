"""Bakes tools/web_public/jarvis/molecules.js (only the block between the GENERATED marks): the molecules of the JARVIS holograms.

Structures: written here as SMILES (facts of chemistry), 3D shapes computed with RDKit (BSD-3-Clause, a build tool, nothing of it ships):
hydrogens added, ETKDGv3 with a fixed seed, MMFF94 relaxed, centred, turned so the molecule lies widest in the x-y plane.
Very small molecules use measured bond lengths and angles. C60, graphene, diamond and table salt are computed from their geometry. No downloads.
Left out on purpose: explosives, nerve agents, illegal drugs.

Re-run:  python tools/make_holo_molecules.py     (needs rdkit and numpy; built 2027-01-02 with RDKit 2026.9.3)
"""
import json
import math
import os
import re

import numpy as np
from rdkit import Chem
from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools/web_public/jarvis/molecules.js')

# id | name | SMILES | what it is (at most 180 letters) | other names, folded, comma-separated
MOLS = '''
water|Water|O|Two hydrogens on one oxygen, bent at about 104.5 degrees. That bend is why water sticks together and ice floats.|h2o,dihydrogen monoxide
oxygen|Oxygen|O=O|Two oxygen atoms with a double bond. About 21 percent of the air is this, and you breathe it in to burn your food.|o2,dioxygen,oxygen gas
nitrogen|Nitrogen|N#N|Two nitrogens held by a triple bond, one of the strongest there is. It makes up 78 percent of the air.|n2,dinitrogen,nitrogen gas
hydrogen|Hydrogen|[H][H]|The smallest molecule there is: two hydrogen atoms. It is also the lightest gas.|h2,dihydrogen,hydrogen gas
carbon-dioxide|Carbon dioxide|O=C=O|A straight line: oxygen, carbon, oxygen. You breathe it out, plants take it in, and it holds heat in the air.|co2,dry ice
carbon-monoxide|Carbon monoxide|[C-]#[O+]|One carbon and one oxygen. It has no smell and is poisonous, because it takes the place of oxygen in the blood.|co gas
ozone|Ozone|[O-][O+]=O|Three oxygen atoms in a bent line. High up it shields us from ultraviolet light, near the ground it is smog.|o3
ammonia|Ammonia|N|One nitrogen with three hydrogens, shaped like a low pyramid. Most of it is made into fertilizer.|nh3
methane|Methane|C|One carbon with four hydrogens, a perfect tetrahedron. It is the main part of natural gas.|ch4,natural gas
ethane|Ethane|CC|Two carbons and six hydrogens. The second most common part of natural gas.|c2h6
propane|Propane|CCC|A chain of three carbons. It turns liquid under light pressure, so it fits in the tank of a gas grill.|c3h8
butane|Butane|CCCC|A chain of four carbons. It is the fuel in most lighters.|c4h10
octane|Octane|CCCCCCCC|A chain of eight carbons, one of the many parts of gasoline. The number at the pump uses a branched form of it.|c8h18,n octane
ethylene|Ethylene|C=C|Two carbons with a double bond, flat. Fruit gives it off to ripen, and most plastic starts with it.|ethene,c2h4
acetylene|Acetylene|C#C|Two carbons with a triple bond, in a straight line. Burned with oxygen it gives a flame hot enough to weld steel.|ethyne,c2h2
ethanol|Ethanol|CCO|The alcohol in beer and wine, made when yeast eats sugar. Two carbons and one OH group.|alcohol,ethyl alcohol,drinking alcohol,grain alcohol,c2h5oh,c2h6o
methanol|Methanol|CO|The simplest alcohol, one carbon. It is a fuel and a solvent, and it is poisonous to drink.|wood alcohol,methyl alcohol,ch3oh
isopropanol|Isopropyl alcohol|CC(O)C|Rubbing alcohol. It kills germs on the skin and dries without leaving water behind.|rubbing alcohol,isopropanol,2 propanol,ipa
acetic-acid|Acetic acid|CC(=O)O|The sour part of vinegar. Table vinegar is about 5 percent of it in water.|vinegar,ethanoic acid,ch3cooh
acetone|Acetone|CC(=O)C|The smell of nail polish remover. It dissolves many plastics and mixes with water.|propanone
formaldehyde|Formaldehyde|C=O|One carbon, one oxygen, two hydrogens, flat. In water it was long used to keep specimens.|methanal,ch2o
hydrogen-peroxide|Hydrogen peroxide|OO|Water with one oxygen more. The extra oxygen comes off easily, which is why it bleaches and cleans.|peroxide,h2o2
hydrochloric-acid|Hydrogen chloride|Cl|In water this is hydrochloric acid, the acid in your stomach.|hydrochloric acid,hcl,stomach acid,muriatic acid
sulfuric-acid|Sulfuric acid|OS(=O)(=O)O|The acid in car batteries, and one of the most made chemicals in the world.|battery acid,sulphuric acid,h2so4
nitric-acid|Nitric acid|O[N+](=O)[O-]|A strong acid, used mostly to make fertilizer.|hno3
nitrous-oxide|Nitrous oxide|[N-]=[N+]=O|Laughing gas. Dentists use it to calm people, and it also makes whipped cream rise.|laughing gas,n2o
hydrogen-sulfide|Hydrogen sulfide|S|The smell of rotten eggs. It is shaped like water, with sulfur in the middle.|h2s,rotten egg gas
sulfur-dioxide|Sulfur dioxide|O=S=O|A sharp-smelling gas from volcanoes and from burning coal. It also keeps dried fruit from going brown.|so2
bicarbonate|Baking soda|[Na+].OC(=O)[O-]|Sodium bicarbonate. With an acid it gives off carbon dioxide, and that is what makes dough rise.|sodium bicarbonate,bicarbonate of soda,nahco3,bicarb
benzene|Benzene|c1ccccc1|Six carbons in a flat ring that share their electrons evenly. It is the base of a great many other chemicals.|c6h6,benzene ring
toluene|Toluene|Cc1ccccc1|A benzene ring with one extra carbon. A common solvent in paint thinner.|methylbenzene
phenol|Phenol|Oc1ccccc1|A benzene ring with an OH group. Surgeons used it against germs from the 1860s on.|carbolic acid
glucose|Glucose|OC[C@H]1O[C@@H](O)[C@H](O)[C@@H](O)[C@@H]1O|Blood sugar, the fuel of every cell in your body. Plants make it from light, water and carbon dioxide.|blood sugar,dextrose,c6h12o6,grape sugar
fructose|Fructose|OC[C@@]1(O)OC[C@@H](O)[C@@H](O)[C@@H]1O|Fruit sugar, the sweetest natural sugar. It has the same atoms as glucose, put together another way.|fruit sugar
sucrose|Sucrose|OC[C@H]1O[C@H](O[C@]2(CO)O[C@H](CO)[C@@H](O)[C@@H]2O)[C@H](O)[C@@H](O)[C@@H]1O|Table sugar: one glucose and one fructose joined together. Your body splits them again.|sugar,table sugar,cane sugar,c12h22o11
lactose|Lactose|OC[C@H]1O[C@@H](O[C@H]2[C@H](O)[C@@H](O)[C@H](O)O[C@@H]2CO)[C@H](O)[C@@H](O)[C@H]1O|Milk sugar: one galactose and one glucose. People who lack the enzyme to split it cannot digest milk well.|milk sugar
lactic-acid|Lactic acid|C[C@H](O)C(=O)O|Made in muscles that work hard, and by the bacteria that turn milk into yogurt.|lactate
citric-acid|Citric acid|OC(=O)CC(O)(CC(=O)O)C(=O)O|What makes lemons sour. Your cells also make and use it all day long to get energy from food.|
vitamin-c|Vitamin C|OC[C@H](O)[C@H]1OC(=O)C(O)=C1O|Ascorbic acid. We need it to build collagen and cannot make it ourselves. Without it you get scurvy.|ascorbic acid
vitamin-a|Vitamin A|CC1=C(C(C)(C)CCC1)/C=C/C(C)=C/C=C/C(C)=C/CO|Retinol. Your eyes turn it into the part that catches light, so without it you see badly in the dark.|retinol
vitamin-d3|Vitamin D3|C[C@H](CCCC(C)C)[C@H]1CC[C@@H]2[C@@]1(CCC/C2=C\\C=C/3\\C[C@H](CCC3=C)O)C|Your skin makes it in sunlight. It helps the body take up calcium for the bones.|vitamin d,cholecalciferol
caffeine|Caffeine|Cn1cnc2c1c(=O)n(C)c(=O)n2C|It looks enough like the body's sleep signal, adenosine, to block it. That is how coffee keeps you awake.|coffee molecule,1 3 7 trimethylxanthine
theobromine|Theobromine|Cn1cnc2c1c(=O)[nH]c(=O)n2C|The mild stimulant in chocolate. It is caffeine with one methyl group less, and dogs cannot handle it.|chocolate molecule
nicotine|Nicotine|CN1CCC[C@H]1c1cccnc1|The addictive part of tobacco. The plant makes it to poison insects.|
aspirin|Aspirin|CC(=O)Oc1ccccc1C(=O)O|Acetylsalicylic acid, sold since 1899. It eases pain and keeps blood platelets from clumping.|acetylsalicylic acid
ibuprofen|Ibuprofen|CC(C)Cc1ccc(cc1)C(C)C(=O)O|A painkiller that also brings down fever and swelling. Sold as Advil and Motrin.|advil,motrin,nurofen
paracetamol|Paracetamol|CC(=O)Nc1ccc(O)cc1|Acetaminophen, the painkiller in Tylenol. It lowers fever and pain but does little against swelling.|tylenol,acetaminophen,panadol
penicillin-g|Penicillin G|CC1(C)S[C@@H]2[C@H](NC(=O)Cc3ccccc3)C(=O)N2[C@H]1C(=O)O|The first antibiotic, found in a mold in 1928. Its tight ring of four atoms stops bacteria from building their wall.|penicillin,benzylpenicillin
adrenaline|Adrenaline|CNC[C@H](O)c1ccc(O)c(O)c1|The fight-or-flight hormone. It speeds up the heart and opens the airways within seconds.|epinephrine
dopamine|Dopamine|NCCc1ccc(O)c(O)c1|A messenger in the brain for drive, reward and movement.|
serotonin|Serotonin|NCCc1c[nH]c2ccc(O)cc12|A messenger for mood and sleep. Most of it is made in the gut, not in the brain.|5 ht
melatonin|Melatonin|CC(=O)NCCc1c[nH]c2ccc(OC)cc12|The hormone that tells the body it is night. Light in the evening holds it back.|sleep hormone
testosterone|Testosterone|C[C@]12CC[C@H]3[C@@H](CCC4=CC(=O)CC[C@]34C)[C@@H]1CC[C@@H]2O|The main male sex hormone. It is made from cholesterol and has the same four rings.|
estradiol|Estradiol|C[C@]12CC[C@H]3[C@@H](CCc4cc(O)ccc34)[C@@H]1CC[C@@H]2O|The main female sex hormone. The body makes it from testosterone.|estrogen,oestrogen
cortisol|Cortisol|C[C@]12CCC(=O)C=C1CC[C@@H]1[C@@H]2[C@@H](O)C[C@@]2(C)[C@H]1CC[C@]2(O)C(=O)CO|The stress hormone. It is highest in the early morning and helps you wake up.|hydrocortisone,stress hormone
cholesterol|Cholesterol|C[C@H](CCCC(C)C)[C@H]1CC[C@@H]2[C@@]1(CC[C@H]3[C@H]2CC=C4[C@@]3(CC[C@@H](C4)O)C)C|Part of the skin of every cell in your body, and the base for many hormones. The liver makes most of it.|
creatine|Creatine|CN(CC(=O)O)C(=N)N|Muscles use it to recharge quickly for short, hard efforts. It is in meat and fish.|
taurine|Taurine|NCCS(=O)(=O)O|Found in meat, fish and energy drinks. The body makes some of it on its own.|
glycine|Glycine|NCC(=O)O|The smallest amino acid. It makes up about a third of collagen.|
alanine|Alanine|C[C@H](N)C(=O)O|One of the 20 amino acids that proteins are built of.|l alanine
tryptophan|Tryptophan|N[C@@H](Cc1c[nH]c2ccccc12)C(=O)O|An amino acid you have to eat. The body makes serotonin and melatonin from it.|l tryptophan
glutamic-acid|Glutamic acid|N[C@@H](CCC(=O)O)C(=O)O|An amino acid that tastes savory. Its salt is MSG, the umami in soy sauce and cheese.|glutamate,msg
urea|Urea|NC(=O)N|How the body gets rid of spare nitrogen. In 1828 it became the first substance of life made in a lab.|carbamide
glycerol|Glycerol|OCC(O)CO|Sweet and thick. It is the backbone that holds three fatty acids together in every fat.|glycerin,glycerine
oleic-acid|Oleic acid|CCCCCCCC/C=C\\CCCCCCCC(=O)O|The main fat in olive oil. The bend in the middle keeps it liquid.|
capsaicin|Capsaicin|COc1cc(CNC(=O)CCCC/C=C/C(C)C)ccc1O|What makes chili hot. It sets off the nerve that feels heat, though nothing is really burning.|
menthol|Menthol|CC(C)[C@@H]1CC[C@@H](C)C[C@H]1O|The cool of mint. It sets off the nerve that feels cold.|
vanillin|Vanillin|COc1cc(C=O)ccc1O|The smell of vanilla. The bean holds only about 2 percent of it.|
cinnamaldehyde|Cinnamaldehyde|O=C/C=C/c1ccccc1|The smell and taste of cinnamon, from the bark of a tree.|
limonene|Limonene|CC(=C)[C@@H]1CCC(C)=CC1|The smell of orange peel. Its mirror image smells more like turpentine.|d limonene
adenine|Adenine|Nc1ncnc2[nH]cnc12|The letter A of DNA. It pairs with T by two hydrogen bonds.|
thymine|Thymine|Cc1c[nH]c(=O)[nH]c1=O|The letter T of DNA. In RNA another letter, U, takes its place.|
guanine|Guanine|Nc1nc2[nH]cnc2c(=O)[nH]1|The letter G of DNA. It pairs with C by three hydrogen bonds. It also makes fish scales shine.|
cytosine|Cytosine|Nc1cc[nH]c(=O)n1|The letter C of DNA. It pairs with G.|
atp|ATP|Nc1ncnc2c1ncn2[C@@H]1O[C@H](COP(=O)(O)OP(=O)(O)OP(=O)(O)O)[C@@H](O)[C@H]1O|The energy coin of every cell. Breaking off the last phosphate gives the push, and you recycle your own weight of it a day.|adenosine triphosphate
thc|THC|CCCCCc1cc(O)c2[C@@H]3C=C(C)CC[C@H]3C(C)(C)Oc2c1|The part of cannabis that acts on the mind. It fits the same receptor as a messenger the brain makes itself.|tetrahydrocannabinol
teflon|PTFE piece|FC(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)C(F)(F)F|A short piece of Teflon. The tight coat of fluorine lets almost nothing stick to it.|teflon,ptfe
'''.strip().split('\n')
# measured shapes of the smallest ones: bond lengths in Angstrom, angles in degrees
BENT = {'water': (0.958, 104.5), 'hydrogen-sulfide': (1.336, 92.1), 'sulfur-dioxide': (1.431, 119.3), 'ozone': (1.278, 116.8)}
LINE = {'oxygen': [1.208], 'nitrogen': [1.098], 'hydrogen': [0.741], 'carbon-dioxide': [1.162, 1.162], 'carbon-monoxide': [1.128], 'hydrochloric-acid': [1.275], 'nitrous-oxide': [1.128, 1.184]}
EL = {'H': ('Hydrogen', .31, 1.10), 'B': ('Boron', .84, 1.92), 'C': ('Carbon', .76, 1.70), 'N': ('Nitrogen', .71, 1.55), 'O': ('Oxygen', .66, 1.52), 'F': ('Fluorine', .57, 1.47), 'Na': ('Sodium', 1.66, 2.27),
      'P': ('Phosphorus', 1.07, 1.80), 'S': ('Sulfur', 1.05, 1.80), 'Cl': ('Chlorine', 1.02, 1.75)}
MASS = {k: Chem.GetPeriodicTable().GetAtomicWeight(k) for k in EL}


def align(x):
    x = x - x.mean(0)
    w, v = np.linalg.eigh(x.T @ x)
    v = v[:, ::-1]
    if np.linalg.det(v) < 0:
        v[:, 2] *= -1
    x = x @ v
    return x - x.mean(0)


def build(mid, smi):
    m = Chem.AddHs(Chem.MolFromSmiles(smi))
    el = [a.GetSymbol() for a in m.GetAtoms()]
    k = Chem.Mol(m)
    Chem.Kekulize(k, clearAromaticFlags=True)
    order = [b.GetBondTypeAsDouble() for b in k.GetBonds()]
    for ring, at in zip(m.GetRingInfo().BondRings(), m.GetRingInfo().AtomRings()):      # a true benzene ring shares its electrons evenly: 1.5 all round; other rings keep single and double
        if len(ring) == 6 and all(m.GetAtomWithIdx(a).GetSymbol() == 'C' and m.GetAtomWithIdx(a).GetIsAromatic() for a in at) and sum(k.GetBondWithIdx(b).GetBondTypeAsDouble() == 2 for b in ring) == 3:
            for b in ring:
                order[b] = 1.5
    bonds = [(b.GetBeginAtomIdx(), b.GetEndAtomIdx(), order[b.GetIdx()]) for b in m.GetBonds()]
    if mid in BENT:
        r, a = BENT[mid]
        h = math.radians(a / 2)
        mid_i = next(a.GetIdx() for a in m.GetAtoms() if a.GetDegree() == 2)
        x = np.zeros((3, 3))
        for s, i in zip((-1, 1), [i for i in range(3) if i != mid_i]):
            x[i] = (s * r * math.sin(h), -r * math.cos(h), 0)
    elif mid in LINE:
        x, at = np.zeros((len(el), 3)), 0
        for i, r in enumerate(LINE[mid]):
            at += r
            x[i + 1, 0] = at
    else:
        p = AllChem.ETKDGv3()
        p.randomSeed = 7
        ids = list(AllChem.EmbedMultipleConfs(m, 1 if len(el) < 6 else 12, p))
        assert ids, mid
        e = AllChem.MMFFOptimizeMoleculeConfs(m, maxIters=4000) if AllChem.MMFFHasAllMoleculeParams(m) else None
        if e is None:
            print('   no MMFF, UFF instead:', mid)
            e = AllChem.UFFOptimizeMoleculeConfs(m, maxIters=4000)
        best = min(range(len(ids)), key=lambda i: e[i][1])
        x = m.GetConformer(ids[best]).GetPositions()
    return el, align(x), bonds, rdMolDescriptors.CalcMolFormula(m), Descriptors.MolWt(m)


def near(x, r):
    return [(i, j) for i in range(len(x)) for j in range(i + 1, len(x)) if np.linalg.norm(x[i] - x[j]) < r]


def c60():
    f = (1 + 5 ** .5) / 2
    pts = set()
    for base in ((0, 1, 3 * f), (1, 2 + f, 2 * f), (f, 2, 2 * f + 1)):
        for sx in (1, -1):
            for sy in (1, -1):
                for sz in (1, -1):
                    v = (base[0] * sx, base[1] * sy, base[2] * sz)
                    for k in range(3):
                        pts.add(tuple(round(c, 9) + 0.0 for c in v[k:] + v[:k]))
    x = np.array(sorted(pts)) * (1.43 / 2)
    assert len(x) == 60
    b = near(x, 1.6)
    assert len(b) == 90
    nb = {i: [] for i in range(60)}
    for i, j in b:
        nb[i].append(j)
        nb[j].append(i)
    five = set()          # a bond in a five-ring is the long one (1.45), the 30 between two six-rings are short (1.39): moved apart a little so that it shows in the numbers
    for a in range(60):
        for p in nb[a]:
            for q in nb[p]:
                for r in nb[q]:
                    for s in nb[r]:
                        if len({a, p, q, r, s}) == 5 and a in nb[s]:
                            five |= {tuple(sorted(e)) for e in ((a, p), (p, q), (q, r), (r, s), (s, a))}
    assert len(five) == 60
    return ['C'] * 60, x - x.mean(0), [(i, j, 1 if (i, j) in five else 2) for i, j in b]


def graphene():
    d = 1.42
    x = []
    for i in range(-5, 6):
        for j in range(-5, 6):
            cx, cy = d * 1.5 * i, d * 3 ** .5 * (j + i / 2)
            if max(abs(i), abs(j), abs(i + j)) <= 2:
                x += [(cx + d * math.cos(k * math.pi / 3), cy + d * math.sin(k * math.pi / 3), 0) for k in range(6)]
    x = np.array(sorted({(round(a, 4), round(b, 4), 0.0) for a, b, _ in x}))
    keep = []
    for p in x:
        if all(np.linalg.norm(p - q) > 0.1 for q in keep):
            keep.append(p)
    x = np.array(keep)
    b = near(x, 1.5)
    return ['C'] * len(x), align(x), [(i, j, 1.5) for i, j in b]


def diamond():
    a = 3.567
    x = []
    for i in range(-3, 4):
        for j in range(-3, 4):
            for k in range(-3, 4):
                for c in ((0, 0, 0), (0, .5, .5), (.5, 0, .5), (.5, .5, 0)):
                    for o in (0, .25):
                        x.append(((i + c[0] + o) * a, (j + c[1] + o) * a, (k + c[2] + o) * a))
    x = np.array(x)
    c = np.array([a / 8] * 3)
    x = x[np.linalg.norm(x - c, axis=1) < 4.7]
    while True:
        deg = np.zeros(len(x), int)
        for i, j in near(x, 1.6):
            deg[i] += 1
            deg[j] += 1
        if (deg >= 2).all():
            break
        x = x[deg >= 2]
    return ['C'] * len(x), x - x.mean(0), [(i, j, 1) for i, j in near(x, 1.6)]


def salt():
    g = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
    return ['Cl' if (i + j + k) % 2 else 'Na' for i, j, k in g], np.array(g, float) * 2.82, []


CRYSTAL = [
    ('salt', 'Table salt', 'NaCl', salt, 'Sodium and chlorine ions taking turns in a cube. There are no single molecules in salt, this is a corner of the crystal.', 'table salt,salt,sodium chloride,nacl,salt crystal,sea salt'),
    ('diamond', 'Diamond', 'C', diamond, 'Every carbon holds four others, in all directions. That is why diamond is the hardest natural material. This is a small piece.', 'diamond crystal,diamonds'),
    ('graphene', 'Graphene', 'C', graphene, 'One sheet of carbon, a single atom thick. Many of them stacked are graphite, the gray part of a pencil.', 'graphite'),
    ('c60', 'Buckminsterfullerene', 'C60', c60, 'Sixty carbon atoms in the pattern of a soccer ball. Found in 1985, and since seen in space.', 'c60,buckyball,bucky ball,buckyballs,fullerene,carbon 60'),
]
AL = ''.join(chr(c) for c in range(33, 127) if chr(c) not in '"\\,;|=')


def n2(v, k=2):
    s = ''
    for _ in range(k):
        s = AL[v % len(AL)] + s
        v //= len(AL)
    assert v == 0
    return s


def pack(el, x, bonds):
    """atoms: runs of one element 'C8' then '.' then 6 letters per atom (x, y, z in hundredths + 3000); bonds: 3 letters each (i, j, order*2)"""
    q = np.round(x * 100).astype(int)
    runs = []
    for e in el:
        if runs and runs[-1][0] == e:
            runs[-1][1] += 1
        else:
            runs.append([e, 1])
    return ''.join(f'{e}{c}' for e, c in runs) + ',' + ''.join(n2(int(v) + 3000) for p in q for v in p) + ',' + ''.join(n2(i, 1) + n2(j, 1) + n2(int(o * 2), 1) for i, j, o in bonds)


def main():
    rows = []
    for ln in MOLS:
        mid, name, smi, say, more = ln.split('|')
        el, x, b, formula, mass = build(mid, smi.replace('\\\\', '\\'))
        formula = {'bicarbonate': 'NaHCO3', 'hydrochloric-acid': 'HCl', 'nitric-acid': 'HNO3', 'sulfuric-acid': 'H2SO4', 'ammonia': 'NH3', 'nitrous-oxide': 'N2O', 'carbon-monoxide': 'CO', 'hydrogen-sulfide': 'H2S', 'sulfur-dioxide': 'SO2'}.get(mid, re.sub(r'[+-]\d*$', '', formula))
        if mid == 'bicarbonate':      # the sodium ion next to the two oxygens that carry the charge, as in the crystal
            x = align(place_na(el, x, b))
        assert len(say) <= 180 and not set(';|') & set(say), (mid, len(say))
        assert np.abs(x).max() < 29 and len(el) <= len(AL), (mid, len(el))
        rows.append('|'.join([mid, name, formula, say, more, f'{mass:.1f}', pack(el, x, b)]))
        print(f'{name:22s} {formula:12s} {mass:7.1f} {len(el):3d} atoms')
    for mid, name, formula, fn, say, more in CRYSTAL:
        el, x, b = fn()
        mass = MASS['Na'] + MASS['Cl'] if mid == 'salt' else MASS['C'] * (60 if mid == 'c60' else 1)
        assert len(say) <= 180, (mid, len(say))
        rows.append('|'.join([mid, name, formula, say, more, f'{mass:.1f}', pack(el, x, b)]))
        print(f'{name:22s} {formula:12s} {mass:7.1f} {len(el):3d} atoms, {len(b)} bonds')
    gen = '\n'.join([f'// {len(rows)} molecules, baked by tools/make_holo_molecules.py (2027-01-02, RDKit, no downloads)',
                     f'const AL = {json.dumps(AL)};', 'export const EL = {' + ', '.join(f"{k}: {{ n: '{n}', r: {r}, vdw: {v} }}" for k, (n, r, v) in EL.items() if k in USED) + '};',
                     f'const DATA = {json.dumps(";".join(rows), ensure_ascii=False)};'])
    with open(OUT, encoding='utf-8') as f:
        s = f.read()
    a, b = s.index('// <GENERATED>') + 14, s.index('// </GENERATED>')
    s = s[:a] + '\n' + gen + '\n' + s[b:]
    with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
        f.write(s)
    print(f'molecules.js {len(s.encode()) / 1000:.1f} KB, {len(rows)} molecules')


USED = {'H', 'C', 'N', 'O', 'F', 'Na', 'P', 'S', 'Cl'}


def place_na(el, x, b):
    na = el.index('Na')
    deg = {i: sum(1 for p, q, _ in b if i in (p, q)) for i in range(len(el))}
    os_ = [i for i, e in enumerate(el) if e == 'O' and deg[i] == 1]
    c = el.index('C')
    m = (x[os_[0]] + x[os_[1]]) / 2
    d = (m - x[c]) / np.linalg.norm(m - x[c])
    half = np.linalg.norm(x[os_[0]] - x[os_[1]]) / 2
    x = x.copy()
    x[na] = m + d * math.sqrt(2.35 ** 2 - half ** 2)
    return x


if __name__ == '__main__':
    main()
