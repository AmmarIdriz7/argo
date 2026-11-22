"""Argo synthetic dataset v2 generator. Deterministic (seeded). Fictional data, no network, no app imports."""
import json, random, hashlib, copy, statistics
from datetime import datetime, timedelta
from pathlib import Path
import oracle as O
from oracle import PORTS, DIST, UTC, ts, iso

ROOT = Path(__file__).parent
SEED = 20261119
SPLITS = {'train': 100, 'dev': 30, 'test': 30}
CBFT_PER_M3T = 35.8813  # 1 m3/t = 35.88 cbft/lt (1 lt = 1.016 t, 1 m3 = 35.3147 cbft)
OUR = 'chartering@argo-desk.example'

# ---------------------------------------------------------------- reference tables
COMMODITIES = {
    'steel_scrap': dict(sf=1.45, words=['HMS 1/2 80:20', 'steel scrap HMS 1&2 80/20', 'scrap HMS1/2 (80:20) in bulk']),
    'wheat': dict(sf=1.30, words=['wheat in bulk', 'milling wheat', 'wheat']),
    'gypsum': dict(sf=0.85, words=['gypsum in bulk', 'gypsum rock', 'gypsum']),
    'cement': dict(sf=0.75, words=['cement in bulk', 'bulk cement', 'cement clinker']),
    'soybeans': dict(sf=1.36, words=['soybeans in bulk', 'soya beans', 'SBS']),
    'maize': dict(sf=1.38, words=['maize in bulk', 'corn', 'yellow maize']),
    'raw_sugar': dict(sf=1.25, words=['raw sugar in bulk', 'bulk raw sugar', 'VHP sugar']),
    'urea': dict(sf=1.33, words=['urea in bulk', 'granular urea', 'urea']),
    'dap': dict(sf=1.10, words=['DAP in bulk', 'DAP fertilizer', 'diammonium phosphate']),
    'phosphate_rock': dict(sf=0.90, words=['phosphate rock in bulk', 'rock phosphate', 'phosrock']),
    'steel_coils': dict(sf=0.45, words=['HRC steel coils', 'hot rolled coils', 'steel coils']),
}
# trade: commodities, load ports, discharge ports, class weights, load rate range/terms, discharge rate range/terms
TRADES = {
    'scrap_cont_turkey': (['steel_scrap'], ['DEHAM', 'NLRTM', 'NLAMS', 'BEANR', 'GBIMM', 'ESBIO'],
                          ['TRALI', 'TRISK', 'TRNEM', 'TRMER', 'TRDRC'], {'handy': .6, 'supra': .4},
                          (3500, 6000, ['SHINC', 'SHEX']), (5000, 8000, ['SHINC', 'SHEX'])),
    'wheat_to_nafr_emed': (['wheat'], ['FRURO', 'DEHAM', 'PLGDN', 'LTKLJ', 'LVRIX', 'ROCND', 'BEANR'],
                           ['MACAS', 'DZALG', 'DZORN', 'EGALY', 'EGDAM', 'TNRAD', 'TNSFA'], {'handy': .55, 'supra': .45},
                           (8000, 15000, ['SHINC']), (3000, 6000, ['SHEX', 'FHEX', 'SATSHEX'])),
    'gypsum_spain_waf': (['gypsum'], ['ESCRS'], ['NGONN', 'NGAPP', 'GHTEM', 'CIABJ', 'SNDKR'], {'handy': .7, 'supra': .3},
                         (15000, 20000, ['SHINC']), (2500, 4500, ['SHEX'])),
    'cement_med_waf': (['cement'], ['TRALI', 'TRDRC', 'TRISK', 'EGALY'], ['GHTEM', 'CIABJ', 'SNDKR', 'NGONN'], {'handy': .85, 'supra': .15},
                       (6000, 10000, ['SHINC']), (2000, 3500, ['SHEX'])),
    'grains_ecsa_med': (['soybeans', 'maize', 'raw_sugar'], ['BRSSZ', 'BRPNG', 'BRRIG'],
                        ['EGALY', 'EGDAM', 'ESVLC', 'ESCAR', 'ESTAR', 'ITRAN', 'DZALG', 'MACAS'],
                        {'handy': .1, 'supra': .5, 'ultra': .4}, (6000, 10000, ['SHINC']), (5000, 10000, ['SHEX', 'FHEX'])),
    'fert_to_ecsa': (['urea', 'dap'], ['EGDAM', 'EGALY', 'MAJFL', 'ROCND'], ['BRPNG', 'BRRIG', 'BRSSZ'], {'handy': .5, 'supra': .5},
                     (6000, 10000, ['SHINC']), (3000, 5000, ['SHEX', 'SHINC'])),
    # held out: test split only
    'phosrock_morocco_cont': (['phosphate_rock'], ['MAJFL', 'MACAS'], ['BEGNE', 'FRURO', 'PLGDN', 'LTKLJ', 'BEANR'],
                              {'handy': .6, 'supra': .4}, (12000, 18000, ['SHINC']), (6000, 10000, ['SHEX', 'SATSHEX'])),
    'coils_bsea_med_cont': (['steel_coils'], ['ROCND', 'TRISK', 'TRNEM'], ['BEANR', 'ITRAN', 'ESVLC', 'NLRTM'],
                            {'handy': .8, 'supra': .2}, (3000, 5000, ['SHEX']), (3000, 5000, ['SHEX', 'SATSHEX'])),
}
HELD_OUT_TRADES = {'phosrock_morocco_cont', 'coils_bsea_med_cont'}
QTY = {'handy': (25000, 34000), 'supra': (45000, 54000), 'ultra': (55000, 60000)}
AREA = {'CONT': 'NEUR', 'BALT': 'NEUR', 'WMED': 'MED', 'CMED': 'MED', 'EMED': 'MED', 'NAFR': 'MED',
        'BSEA': 'BSEA', 'WAF': 'WAF', 'ECSA': 'ECSA'}
TC_HANDY = {'NEUR': {'NEUR': 15000, 'MED': 17000, 'WAF': 19000, 'ECSA': 12500, 'BSEA': 16000},
            'MED': {'NEUR': 11500, 'MED': 13000, 'WAF': 14000, 'ECSA': 10000, 'BSEA': 12500},
            'BSEA': {'NEUR': 12000, 'MED': 13500, 'WAF': 14500, 'ECSA': 10500, 'BSEA': 13000},
            'WAF': {'NEUR': 11000, 'MED': 11500, 'WAF': 10500, 'ECSA': 13000, 'BSEA': 11000},
            'ECSA': {'NEUR': 14500, 'MED': 15500, 'WAF': 14000, 'ECSA': 12000, 'BSEA': 15000}}
CLASS_TC = {'handy': 1.0, 'supra': 1.22, 'ultra': 1.32}
SHIP_NAMES = {'train': ['Halcyon Tide', 'Moorhen Bay', 'Teal Horizon', 'Corran Star', 'Lindqvist Dawn', 'Pelorus Way', 'Orla Bright', 'Saltmarsh Grace'],
              'dev': ['Kittiwake Run', 'Ferro Linden', 'Brisa Norte', 'Cape Alder', 'Velda Strait', 'Iona Merit'],
              'test': ['Quarry Swift', 'Marlin Keel', 'Talisa Bay', 'Ostrava Sun', 'Breck Harbour', 'Seren Atlas', 'Calloway Rise', 'Nerys Point']}
FLEET_CLASSES = {'train': ['handy', 'handy', 'handy', 'supra', 'supra', 'supra', 'ultra', 'ultra'],
                 'dev': ['handy', 'handy', 'supra', 'supra', 'ultra', 'ultra'],
                 'test': ['handy', 'handy', 'handy', 'supra', 'supra', 'supra', 'ultra', 'ultra']}
BROKERS = {  # persona: (company, domain, person, style); styles 'continental' and 'keyvalue' appear only in test
    'train': [('Kestrel Shipbrokers', 'kestrel-brokers.example', 'Mads', 'block'), ('Halyard Chartering', 'halyard.example', 'Sophie', 'telegraphic'),
              ('Tern & Ward', 'ternward.example', 'Giles', 'formal'), ('Corvid Chartering', 'corvid.example', 'Nikos', 'chatty'),
              ('Bluefin Maritime', 'bluefin-maritime.example', 'Ayse', 'circular')],
    'test': [('Lanyard Shipping Services', 'lanyard.example', 'Jens', 'continental'), ('Gannet Bulk Desk', 'gannet-bulk.example', 'Rita', 'keyvalue'),
             ('Kestrel Shipbrokers', 'kestrel-brokers.example', 'Mads', 'block'), ('Bluefin Maritime', 'bluefin-maritime.example', 'Ayse', 'circular'),
             ('Halyard Chartering', 'halyard.example', 'Sophie', 'telegraphic')]}
BROKERS['dev'] = BROKERS['train']
ACCOUNTS = {'steel_scrap': ['Turkish EAF steel mill', 'first class Turkish mill', 'Iskenderun area steelworks'],
            'wheat': ['state grain buyer', 'North African flour miller', 'first class grain house'],
            'gypsum': ['West African cement producer', 'reputable gypsum shippers'],
            'cement': ['Turkish cement exporter', 'regional cement trader'],
            'soybeans': ['major grain house', 'crusher, first class'], 'maize': ['major grain house', 'feed miller'],
            'raw_sugar': ['sugar trading house', 'refinery receivers'], 'urea': ['fertilizer trader', 'producer'],
            'dap': ['phosphate producer', 'fertilizer importer'], 'phosphate_rock': ['phosphate producer'],
            'steel_coils': ['steel trader', 'mill direct']}


# ---------------------------------------------------------------- helpers
def r250(x): return int(round(x / 250) * 250)
def r500(x): return int(round(x / 500) * 500)
def q_round(x, step=500): return int(round(x / step) * step)
def alias(rng, p): return rng.choice(PORTS[p]['aliases'])
def mid(rng, dom): return f'<{rng.getrandbits(64):016x}@{dom}>'
MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']


def fmt_qty(q, style):
    if style == 'continental': return f'{q:,}'.replace(',', '.')
    if style == 'telegraphic': return f'{q/1000:g}k'
    return f'{q:,}'


def fmt_money(x, style):
    s = f'{x:,.2f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.') if style == 'continental' else s


def fmt_laycan(a, b, style, rng):
    A, B = datetime.fromisoformat(a), datetime.fromisoformat(b)
    if style == 'continental': return f'{A:%d.%m.}-{B:%d.%m.%Y}'
    if style == 'telegraphic':
        return f'{A.day}/{B.day} {B:%b}' if A.month == B.month else f'{A.day} {A:%b}/{B.day} {B:%b}'
    if style == 'keyvalue': return f'{A:%Y-%m-%d} / {B:%Y-%m-%d}'
    if A.month == B.month:
        return rng.choice([f'{A.day:02d}-{B.day:02d} {MONTHS[B.month-1]} {B.year}', f'{A.day:02d}/{B.day:02d} {B:%b}', f'{B:%b} {A.day}-{B.day}'])
    return f'{A.day:02d} {MONTHS[A.month-1]}/{B.day:02d} {MONTHS[B.month-1]} {B.year}'


TERMS_TXT = {'SHINC': ['SHINC', 'shinc', 'PWWD SHINC'], 'SHEX': ['SHEX', 'SHEX UU', 'PWWD SHEX UU', 'shex'],
             'SATSHEX': ['SATSHEX UU', 'SSHEX', 'SATSHEX'], 'FHEX': ['FHEX', 'FHEX UU', 'PWWD FHEX']}


def fmt_rate(r, terms, style, rng):
    t = rng.choice(TERMS_TXT[terms])
    if style == 'telegraphic': return f'{r/1000:g}k {t.lower()}'
    if style == 'continental': return f'{r:,} mts pwwd {t.replace("PWWD ", "")}'.replace(',', '.')
    return f'{r:,} mt {t}' if rng.random() < .6 else f'{r:,} mt pd {t}'


def fmt_comm(c, style, rng):
    a, b, tot = c['address_comm_pct'], c['brokerage_pct'], c['total_comm_pct']
    if a is None: return rng.choice([f'{tot:g}% ttl', f'{tot:.2f} pct total', f'ttl comm {tot:g}%'])
    if a == 0: return rng.choice([f'{b:g}% brkge', f'{b:.2f} pct bkge here'])
    if style == 'telegraphic': return f'{a:g}+{b:g}'
    return rng.choice([f'{a:g}% adcom + {b:g}% brkg', f'{a:.2f} pct add comm plus {b:.2f} pct bkge', f'{a:g}% address + {b:g}% brokerage'])


def fmt_tol(c, rng):
    t, o = c['tolerance_pct'], c['tolerance_option']
    if not t: return rng.choice(['min/max', 'full and complete cargo', ''])
    if o == 'MOLOO': return rng.choice([f'{t:g}% moloo', f'{t:g} pct MOLOO', f'{t:g}% more or less in owners option'])
    return rng.choice([f'{t:g}% MOLCHOPT', f'{t:g} pct more or less in charterers option'])


def fmt_freight(c, style, rng):
    f, kind = c['freight'], c['freight_type']
    if f is None: return rng.choice(['PLS OFFER', 'owners to offer', 'pls advise your best freight', 'open for owners offers'])
    s = fmt_money(f, style)
    if kind == 'idea_range': return f'chrts ideas USD {s}-{fmt_money(f + c["idea_spread"], style)} pmt'
    if kind == 'idea': return rng.choice([f'chrts idea abt USD {s} pmt', f'freight idea USD {s}/mt'])
    return rng.choice([f'USD {s} PMT FIOS', f'chrts bid USD {s} pmt fio', f'USD {s}/mt fios'])


def fmt_sf(c, rng, style):
    if not c['_sf_stated']: return None
    m3 = c['stowage_factor_m3t']
    if c['_sf_unit'] == 'cbft': return f"SF abt {round(m3 * CBFT_PER_M3T)}'" if style != 'keyvalue' else f'SF={round(m3 * CBFT_PER_M3T)} cbft/lt'
    return f'SF {fmt_money(m3, style)} cbm/mt' if style == 'continental' else f'SF {m3:.2f} cbm/mt'


def ports_txt(ps, rng, style):
    names = [alias(rng, p) for p in ps]
    if len(ps) == 1: return rng.choice(['1 SB SP ', '1sb1sp ', '1 safe berth ', '']) + names[0]
    return rng.choice(['1-2 SB SP ', '2 SB 2 SP ', '']) + '/'.join(names)


# ---------------------------------------------------------------- email bodies
def enquiry_body(c, style, rng, persona):
    q, tol = fmt_qty(c['quantity'], style), fmt_tol(c, rng)
    com = c['_commodity_words']
    lp, dp = ports_txt([c['load_port']], rng, style), ports_txt(c['discharge_ports'], rng, style)
    lay = fmt_laycan(c['laycan_start'], c['laycan_end'], style, rng)
    lr = fmt_rate(c['load_rate'], c['load_terms'], style, rng) if c['load_rate'] else None
    dr = fmt_rate(c['discharge_rate'], c['discharge_terms'], style, rng) if c['discharge_rate'] else None
    cm = fmt_comm(c, style, rng) if c['total_comm_pct'] is not None else None
    fr, sf, acct = fmt_freight(c, style, rng), fmt_sf(c, rng, style), rng.choice(ACCOUNTS[c['commodity']])
    name = persona[2]
    if style == 'block':
        lines = [f'ACCT: {acct.upper()}', f'CGO: {q} MT {tol} {com}'.upper().replace('  ', ' ') + (f' {sf}' if sf else ''),
                 f'LOAD: {lp}'.upper(), f'DISCH: {dp}'.upper(), f'LAYCAN: {lay}'.upper()]
        lines.append(f'L/D: {lr or "TBA"} / {dr or "TBA"}'.upper())
        lines.append(f'FRT: {fr}'.upper())
        if cm: lines.append(f'COMM: {cm}'.upper())
        lines.append('SUB STEM / RECEIVERS APPROVAL')
        return 'Pls propose suitable tonnage for:\n\n' + '\n'.join(lines) + f'\n\nTks/brgds\n{name}\n{persona[0]}'
    if style == 'telegraphic':
        bits = [f'{q} {tol} {com}'.replace('  ', ' '), f'{alias(rng, c["load_port"])}/{"+".join(alias(rng, p) for p in c["discharge_ports"])}',
                lay, f'{lr or "ldg tba"} / {dr or "disch rate tba"}', cm or '', fr, sf or '']
        return 'hi\n' + ' / '.join(b for b in bits if b) + f'\npls revert w/ suitable ship\n{name.lower()}'
    if style == 'formal':
        s = (f'Dear Sirs,\n\nOn behalf of a {acct}, we are pleased to invite offers for the following cargo.\n\n'
             f'Quantity: {q} mt {tol}\nCommodity: {com}' + (f', {sf}' if sf else '') + f'\nLoading: {lp}\nDischarging: {dp}\nLaycan: {lay}\n')
        s += f'Load rate: {lr}\n' if lr else 'Load rate: to be advised\n'
        s += f'Discharge rate: {dr}\n' if dr else 'Discharge rate: to be advised\n'
        s += f'Freight: {fr}\n' + (f'Commission: {cm}\n' if cm else '')
        return s + f'Otherwise as per previous charter party, subject to details.\n\nKind regards,\n{name}\n{persona[0]}'
    if style == 'chatty':
        s = (f'Morning,\n\nGot a fresh one from {acct}s, looks like it could work for one of yours. They need {q} mt {tol} {com} '
             f'from {alias(rng, c["load_port"])} to {" and ".join(alias(rng, p) for p in c["discharge_ports"])}, laycan {lay}. ')
        s += f'Loading {lr}' + (f', discharge {dr}. ' if dr else ', discharge rate to follow. ') if lr else 'Rates to follow. '
        s += (f'Comm {cm}. ' if cm else '') + (f'{sf}. ' if sf else '') + f'Freight: {fr}.'
        return s + f'\n\nGive me a shout if interesting, can call you.\n\nCheers\n{name}'
    if style == 'continental':
        s = (f'Good day,\n\nkindly offer firm for:\n\n- appr. {q} mts {tol} {com}' + (f' ({sf})' if sf else '') +
             f'\n- {lp} / {dp}\n- dd {lay}\n')
        s += f'- ldg {lr}\n' if lr else ''
        s += f'- dischg {dr}\n' if dr else '- dischg rate tbc\n'
        s += f'- {fr}\n' + (f'- {cm}\n' if cm else '')
        return s + f'\nwith best regards / mit freundlichen Grüßen\n{name}\n{persona[0]}'
    if style == 'keyvalue':
        rows = [('Account', acct), ('Cargo', f'{q} mt {tol} {com}'), ('Load', lp), ('Discharge', dp), ('Laycan', lay),
                ('Load rate', lr or 'TBA'), ('Disch rate', dr or 'TBA'), ('Freight', fr), ('Comms', cm or 'TBA'), ('Stowage', sf or '')]
        return 'Cargo order\n' + '\n'.join(f'{k:<11}| {v}' for k, v in rows if v) + f'\n\nRegards, {name} ({persona[0]})'
    raise ValueError(style)


IRRELEVANT_ITEMS = [
    ('size', '170,000 mt 10% iron ore Tubarao/Qingdao {lay} - capesize, pls offer'),
    ('size', '75,000 mt 10% coal Puerto Bolivar/Rotterdam {lay} 35k shinc/25k shinc'),
    ('size', '80,000 mt 10% iron ore pellets Ponta da Madeira/Sohar {lay}'),
    ('area', '55,000 mt 10% soybeans Paranagua/China {lay} 8k shinc/10k shex'),
    ('area', '40,000 mt 10% salt Mundra/Chittagong {lay}'),
    ('area', '35,000 mt 10% clinker Japan/Bangladesh {lay}'),
    ('area', '30,000 mt 10% fertilizer Vancouver/Mexico {lay}'),
]


def circular_body(c, rng, persona, number):
    lay = fmt_laycan(c['laycan_start'], c['laycan_end'], 'block', rng)
    items = rng.sample(IRRELEVANT_ITEMS, rng.randint(2, 4))
    pos = rng.randint(0, len(items))
    ours = ' '.join(enquiry_body(c, 'telegraphic', rng, persona).split('\n')[1:2])
    rows = [i[1].format(lay=lay) for i in items]
    rows.insert(pos, ours)
    labels = [{'item': k + 1, 'relevant': k == pos, 'reason': None if k == pos else items[k if k < pos else k - 1][0]} for k in range(len(rows))]
    body = f'CARGO LIST {number} / {persona[0].upper()}\n\n' + '\n'.join(f'{k+1}) {r}' for k, r in enumerate(rows))
    return body + f'\n\nAll subject to stem and details. Pls revert with suitable tonnage.\n{persona[2]}', labels


def subject_for(c, rng):
    com = c['commodity'].replace('_', ' ')
    lp, dp = alias(rng, c['load_port']), alias(rng, c['discharge_ports'][0])
    lay = fmt_laycan(c['laycan_start'], c['laycan_end'], 'telegraphic', rng)
    return rng.choice([f'{round(c["quantity"]/1000)}K {com.upper()} {lp.upper()}/{dp.upper()} {lay.upper()}',
                       f'Fresh: {com} {lp}/{dp}', f'Cgo order {round(c["quantity"]/1000)}k {com} {lay}', f'{com.title()} {lp} - {dp}'])


def quote(body):
    return '\n\n-----Original Message-----\n' + '\n'.join('> ' + l for l in body.split('\n')[:8])


# ---------------------------------------------------------------- fleet
def build_fleet(rng):
    fleet = []
    for split in SPLITS:
        for i, cls in enumerate(FLEET_CLASSES[split]):
            if cls == 'handy':
                dwt = rng.choice([32000, 34500, 37500, 38800]); draft = round(rng.uniform(9.9, 10.6), 2); tpc = round(rng.uniform(45, 50), 1)
                cbm = q_round(dwt * rng.uniform(1.24, 1.32), 100); bs, ls = rng.choice([12.5, 13.0]), rng.choice([12.0, 12.5])
                bc, lc = rng.uniform(17, 20), rng.uniform(18.5, 21.5); wk, idle = rng.uniform(3.5, 5), rng.uniform(2.5, 3)
                hire = r250(rng.uniform(11500, 16000)); scrub = False
            elif cls == 'supra':
                dwt = rng.choice([56000, 57000, 58000]); draft = round(rng.uniform(12.6, 13.0), 2); tpc = round(rng.uniform(57, 59), 1)
                cbm = q_round(dwt * rng.uniform(1.23, 1.27), 100); bs, ls = 13.0, 12.5
                bc, lc = rng.uniform(23, 26), rng.uniform(25, 28); wk, idle = rng.uniform(4.5, 5.5), rng.uniform(2.8, 3.2)
                hire = r250(rng.uniform(13500, 18500)); scrub = rng.random() < .3
            else:
                dwt = rng.choice([61000, 63500, 64000]); draft = round(rng.uniform(13.2, 13.5), 2); tpc = round(rng.uniform(61, 63), 1)
                cbm = q_round(dwt * rng.uniform(1.24, 1.28), 100); bs, ls = 13.5, 13.0
                bc, lc = rng.uniform(22, 25), rng.uniform(24, 27); wk, idle = rng.uniform(4.5, 5.5), rng.uniform(2.8, 3.2)
                hire = r250(rng.uniform(15000, 20000)); scrub = rng.random() < .4
            fleet.append(dict(vessel_id=f'{split}-v{i+1}', name=SHIP_NAMES[split][i], split=split, synthetic=True, imo=None, mmsi=None,
                              size_class=cls, dwt=dwt, summer_draft_m=draft, tpc=tpc, grain_cbm=cbm,
                              constants_t=rng.choice([300, 350, 400, 450]), planning_rob_t=rng.choice([600, 750, 900, 1050]),
                              fresh_water_t=rng.choice([150, 200, 250]), ballast_speed=bs, laden_speed=ls,
                              ballast_cons=round(bc, 1), laden_cons=round(lc, 1), port_work_cons=round(wk, 1), port_idle_cons=round(idle, 1),
                              aux_cons=round(rng.uniform(1.5, 2.5), 1), scrubber=scrub, hire_gross=hire,
                              tc_comm_pct=rng.choice([3.75, 3.75, 5.0, 2.5]), cve_per_30d=rng.choice([1250, 1500, 1750])))
    return fleet


# ---------------------------------------------------------------- case
def nearest_ports(p, k=12):
    return sorted([x for x in PORTS if x != p], key=lambda x: DIST[f'{x}>{p}']['nm'])[:k]


def make_context(rng, split, cid):
    f = rng.uniform(.9, 1.1)
    tc = {cls: {f'{a}>{b}': r250(TC_HANDY[AREA[a]][AREA[b]] * CLASS_TC[cls] * f) for a in AREA for b in AREA} for cls in CLASS_TC}
    allow = {cls: {p: r500(PORTS[p]['da_handy_usd'] * O.CLASS_DA_FACTOR[cls]) for p in PORTS} for cls in CLASS_TC}
    prices = {'HSFO': rng.randint(430, 480), 'VLSFO': rng.randint(545, 615), 'LSMGO': rng.randint(730, 830)}
    return dict(case_id=cid, split=split, synthetic=True, fuel_prices=prices, port_allowances=allow, tc_benchmarks=tc,
                misc_cost_usd=rng.choice([5000, 6000, 7500]), port_cost_overrides={},
                conventions=dict(sea_margin=O.SEA_MARGIN, turn_hours_per_call=O.TURN_HOURS, holidays=sorted(O.HOLIDAYS),
                                 benchmark_comm_pct=O.BENCHMARK_COMM_PCT))


def make_cargo(rng, trade_key, t0):
    comms, lps, dps, classes, (lr0, lr1, lts), (dr0, dr1, dts) = TRADES[trade_key]
    com = rng.choice(comms)
    cls = rng.choices(list(classes), weights=list(classes.values()))[0]
    lp = rng.choice(lps)
    two = rng.random() < .18 and len(dps) > 1
    dsel = rng.sample(dps, 2) if two else [rng.choice(dps)]
    start = (t0 + timedelta(days=rng.randint(7, 20))).date()
    end = start + timedelta(days=rng.choice([4, 5, 7, 9, 10]))
    tolp = rng.choices([10, 5, 0], weights=[.6, .2, .2])[0] if com != 'steel_coils' else 0
    opt = None if not tolp else rng.choices(['MOLOO', 'MOLCO'], weights=[.85, .15])[0]
    cm = rng.choice([(3.75, 1.25), (2.5, 1.25), (0.0, 2.5), (None, 5.0), (None, 3.75), (3.75, 1.25)])
    sf_stated = rng.random() < .45
    sf = COMMODITIES[com]['sf'] * (rng.uniform(.95, 1.06) if sf_stated else 1)
    unit = rng.choice(['cbft', 'cbm'])
    if sf_stated and unit == 'cbft': sf = round(sf * CBFT_PER_M3T) / CBFT_PER_M3T
    elif sf_stated: sf = round(sf, 2)
    dterms = rng.choice(dts)
    if dterms == 'FHEX' and all(PORTS[p]['weekend_day'] != 'FRI' for p in dsel): dterms = 'SHEX'
    if any(PORTS[p]['weekend_day'] == 'FRI' for p in dsel) and 'FHEX' in dts and rng.random() < .6: dterms = 'FHEX'
    return dict(cargo_id=None, trade=trade_key, commodity=com, _commodity_words=rng.choice(COMMODITIES[com]['words']), _class=cls,
                quantity=q_round(rng.uniform(*QTY[cls]), 500 if rng.random() < .7 else 1000), tolerance_pct=tolp, tolerance_option=opt,
                load_port=lp, discharge_ports=dsel, discharge_split=None,
                laycan_start=start.isoformat(), laycan_end=end.isoformat(),
                load_rate=r500(rng.uniform(lr0, lr1)), load_terms=rng.choice(lts),
                discharge_rate=r500(rng.uniform(dr0, dr1)), discharge_terms=dterms,
                address_comm_pct=cm[0], brokerage_pct=cm[1] if cm[0] is not None else None,
                total_comm_pct=(cm[0] + cm[1]) if cm[0] is not None else cm[1],
                stowage_factor_m3t=round(sf, 4), _sf_stated=sf_stated, _sf_unit=unit,
                freight=None, freight_type=None, idea_spread=None, status='open', our_last_offer=None, our_offer_vessel=None)


PUBLIC_FIELDS = ['commodity', 'quantity', 'tolerance_pct', 'tolerance_option', 'load_port', 'discharge_ports', 'discharge_split',
                 'laycan_start', 'laycan_end', 'load_rate', 'load_terms', 'discharge_rate', 'discharge_terms',
                 'address_comm_pct', 'brokerage_pct', 'total_comm_pct', 'stowage_factor_m3t', 'freight', 'freight_type',
                 'status', 'our_last_offer', 'our_offer_vessel']


def public(c):
    return {k: copy.deepcopy(c[k]) for k in PUBLIC_FIELDS}


def evaluate_all(c, fleet, positions, ctx):
    ev = [O.evaluate(c, v, positions[v['vessel_id']], ctx) for v in fleet]
    return ev, O.rank(ev, c.get('freight') is not None)


def sample_positions(rng, fleet, c, t0):
    near = nearest_ports(c['load_port'])
    pos = {}
    for v in fleet:
        p = rng.choice(near) if rng.random() < .55 else rng.choice(list(PORTS))
        when = t0 + timedelta(days=rng.uniform(-3, 22))
        when = max(when, t0).replace(minute=0, second=0, microsecond=0)
        pos[v['vessel_id']] = {'open_port': p, 'open_at': iso(when)}
    return pos


def build_case(rng, split, idx, fleet, t0):
    cid = f'V2-{split[:2].upper()}-{idx+1:03d}'
    trades = list(TRADES) if split == 'test' else [t for t in TRADES if t not in HELD_OUT_TRADES]
    w = [3 if (split == 'test' and t in HELD_OUT_TRADES) else 1 for t in trades]
    trade = rng.choices(trades, weights=w)[0]
    ctx = make_context(rng, split, cid)
    c = make_cargo(rng, trade, t0)
    c['cargo_id'] = cid + '-C1'
    if len(c['discharge_ports']) == 2: c['discharge_split'] = [0.5, 0.5]
    target = rng.choices([0, 1, 2, 4], weights=[.08, .25, .45, .22])[0]
    for _ in range(40):
        pos = sample_positions(rng, fleet, c, t0)
        n = sum(e['status'] == 'feasible' for e in evaluate_all({**c, 'freight': None}, fleet, pos, ctx)[0])
        if (target == 0 and n == 0) or (target == 1 and n == 1) or (target == 2 and n in (2, 3)) or (target == 4 and n >= 4): break
    # freight levels from what feasible ships need to earn the benchmark
    ev, _ = evaluate_all({**c, 'freight': None}, fleet, pos, ctx)
    ok = [e['economics']['freight_to_match_benchmark'] for e in ev if e['status'] == 'feasible']
    if not ok:
        relaxed = {**c, 'freight': None, 'laycan_end': (datetime.fromisoformat(c['laycan_end']) + timedelta(days=40)).date().isoformat(), 'tolerance_pct': 0}
        ok = [e['economics']['freight_to_match_benchmark'] for e in evaluate_all(relaxed, fleet, pos, ctx)[0] if e['economics']] or [30.0]
    fair = statistics.median(ok)
    kind = rng.choices(['bid', 'idea', 'idea_range', 'none'], weights=[.4, .2, .12, .28])[0]
    if kind != 'none':
        c['freight'] = round(round(fair * rng.uniform(.9, 1.04) * 4) / 4, 2)
        c['freight_type'] = kind
        if kind == 'idea_range': c['idea_spread'] = rng.choice([0.5, 0.75, 1.0])
    return cid, ctx, c, pos, fair


def generate():
    rng = random.Random(SEED)
    fleet_all = build_fleet(rng)
    out = {s: {'messages': [], 'labels': [], 'contexts': [], 'cases': []} for s in SPLITS}
    stats = {'enquiry_styles': {}}
    for split, n in SPLITS.items():
        fleet = [v for v in fleet_all if v['split'] == split]
        brokers = BROKERS[split]
        for idx in range(n):
            crng = random.Random(f'{SEED}-{split}-{idx}')
            t0 = datetime(2026, 11, 23, 7, tzinfo=UTC) + timedelta(days=crng.randint(0, 20), hours=crng.randint(0, 9))
            cid, ctx, c, pos, fair = build_case(crng, split, idx, fleet, t0)
            context = copy.deepcopy(ctx)
            context.update(fleet_positions=copy.deepcopy(pos), fleet_vessel_ids=[v['vessel_id'] for v in fleet], available_at=iso(t0 - timedelta(hours=1)))
            out[split]['contexts'].append(context)
            msgs = []  # (time, record, label-fn)
            persona = crng.choice(brokers)
            style = persona[3]
            stats['enquiry_styles'][(split, style)] = stats['enquiry_styles'].get((split, style), 0) + 1
            # missing fields at enquiry time
            hidden = {}
            if crng.random() < .22:
                k = crng.choice(['discharge_rate', 'total_comm_pct', 'load_rate'])
                if k == 'total_comm_pct':
                    hidden = {k: c[k] for k in ['address_comm_pct', 'brokerage_pct', 'total_comm_pct']}
                else:
                    hidden = {k: c[k]}
            shown = {**c, **{k: None for k in hidden}}
            state = None
            t = t0
            events = []
            if style == 'circular':
                body, items = circular_body(shown, crng, persona, crng.randint(30, 90))
                subj = f'CARGO LIST - {persona[0]}'
            else:
                body, items = enquiry_body(shown, style, crng, persona), None
                subj = subject_for(c, crng)
            events.append(('enquiry', t, dict(sender=f'{persona[2].lower()}@{persona[1]}', subject=subj, body=body, items=items, fields=public(shown))))
            thread = {'subject': subj, 'body': body, 'sender': f'{persona[2].lower()}@{persona[1]}'}
            # duplicate from second broker
            if crng.random() < .3:
                other = crng.choice([b for b in brokers if b != persona and b[3] != 'circular'])
                t += timedelta(hours=crng.uniform(.3, 5))
                events.append(('duplicate', t, dict(sender=f'{other[2].lower()}@{other[1]}', subject=subject_for(c, crng),
                                                     body=enquiry_body(shown, other[3], crng, other), items=None)))
            if hidden and crng.random() < .85:
                t += timedelta(hours=crng.uniform(1, 20))
                k = list(hidden)[-1]
                if k == 'total_comm_pct': txt = f'Comm is {fmt_comm(c, "block", crng)}, sorry for omission.'
                elif k == 'discharge_rate': txt = f'Receivers confirm disch rate {fmt_rate(c["discharge_rate"], c["discharge_terms"], "block", crng)}.'
                else: txt = f'Shippers confirm loading {fmt_rate(c["load_rate"], c["load_terms"], "block", crng)}.'
                events.append(('clarification', t, dict(sender=thread['sender'], subject='Re: ' + subj, body=txt + quote(body), fields=hidden)))
            if crng.random() < .5:
                t += timedelta(hours=crng.uniform(1, 30))
                newp = {g: ctx['fuel_prices'][g] + crng.randint(-25, 25) for g in ctx['fuel_prices']}
                port = alias(crng, c['load_port'])
                txt = (f'Good morning,\n\nIndications for delivery {port} area, prompt to 10 days:\n'
                       f'VLSFO 0.5%  USD {newp["VLSFO"]}/mt\nLSMGO 0.1%  USD {newp["LSMGO"]}/mt\nHSFO 3.5%   USD {newp["HSFO"]}/mt\n\n'
                       'Barge delivery, subject to availability at time of firm enquiry.\n\nBR\nFuel desk, Meridia Bunkers')
                events.append(('bunker_quote', t, dict(sender='desk@meridia-bunkers.example', subject=f'Bunker indications {port}', body=txt, prices=newp)))
            ev0, rk0 = evaluate_all({**c, 'freight': c['freight']}, fleet, pos, ctx)
            feas = [e['vessel_id'] for e in ev0 if e['status'] == 'feasible']
            if feas and crng.random() < .55:
                t += timedelta(hours=crng.uniform(2, 30))
                vid = crng.choice(feas); vname = next(v['name'] for v in fleet if v['vessel_id'] == vid)
                vcls = next(v['size_class'] for v in fleet if v['vessel_id'] == vid)
                port = crng.choice([c['load_port']] + c['discharge_ports'])
                total = round(ctx['port_allowances'][vcls][port] * crng.uniform(.85, 1.35), 2)
                parts = [(n, w * crng.uniform(.7, 1.3)) for n, w in [('Port dues', .32), ('Pilotage', .16), ('Towage', .2), ('Mooring/unmooring', .05),
                         ('Agency fee', .07), ('Cargo/hold surveys', .08), ('Light dues', .04), ('Sundries and communication', .08)] if crng.random() < .9 or n == 'Port dues']
                sw = sum(w for _, w in parts); parts = [(n, w / sw) for n, w in parts]
                eur = crng.random() < .3 and PORTS[port]['eu']
                roe = round(crng.uniform(1.04, 1.12), 4)
                cur_total = round(total / roe, 2) if eur else float(total)
                amounts = [round(cur_total * p, 2) for _, p in parts[:-1]]
                amounts.append(round(cur_total - sum(amounts), 2))
                cur = 'EUR' if eur else 'USD'
                lines = '\n'.join(f'{n:<28}{cur} {a:>12,.2f}' for (n, _), a in zip(parts, amounts))
                txt = (f'Dear Owners,\n\nPlease find our proforma DA for MV {vname.upper()} at {alias(crng, port)}, '
                       f'{"loading" if port == c["load_port"] else "discharging"} abt {fmt_qty(c["quantity"], "block")} mt {c["commodity"].replace("_", " ")}:\n\n{lines}\n'
                       f'{"TOTAL":<28}{cur} {sum(amounts):>12,.2f}\n' + (f'\nROE 1 EUR = {roe} USD\n' if eur else '') +
                       '\nEstimated, subject to actual vessel stay and services.\n\nBest regards\nPort agency')
                usd = round(sum(amounts) * roe, 2) if eur else round(sum(amounts), 2)
                events.append(('port_cost_quote', t, dict(sender=f'pda@{PORTS[port]["name"].lower().replace(" ", "")}-agency.example',
                                                           subject=f'PDA MV {vname} / {PORTS[port]["name"]}', body=txt, override={f'{port}|{vid}': usd})))
            if crng.random() < .3:
                t += timedelta(hours=crng.uniform(2, 40))
                v = crng.choice(fleet)
                old = pos[v['vessel_id']]
                delay = crng.choice([-1, 1, 2, 3, 4])
                new = {'open_port': old['open_port'], 'open_at': iso(ts(old['open_at']) + timedelta(days=delay))}
                txt = (f'MV {v["name"]}: revised ETC {PORTS[old["open_port"]]["name"]} now {ts(new["open_at"]):%d %b %H%M} UTC '
                       f'(prev {ts(old["open_at"]):%d %b %H%M}). ' + ('Waiting for berth / slower discharge.' if delay > 0 else 'Discharge going faster than planned.'))
                events.append(('position_update', t, dict(sender='ops@argo-desk.example', subject=f'{v["name"]} - position update', body=txt, update={v['vessel_id']: new})))
            if feas and crng.random() < .35:
                t += timedelta(hours=crng.uniform(1, 12))
                vid = rk0['ranking'][0] if rk0['ranking'] else crng.choice(feas)
                vname = next(v['name'] for v in fleet if v['vessel_id'] == vid)
                ask = round(round(fair * crng.uniform(1.03, 1.12) * 4) / 4, 2)
                txt = f'Owners offer firm MV {vname} USD {ask:.2f} pmt fios basis 1/1, laycan as per your enquiry, rest as per your order. Valid till 1500 London.'
                events.append(('own_offer', t, dict(sender=OUR, subject='Re: ' + subj, body=txt + quote(body), offer=(ask, vid))))
            if crng.random() < .55:
                t += timedelta(hours=crng.uniform(1, 24))
                basef = c['freight'] or round(round(fair * .95 * 4) / 4, 2)
                newf = round(basef + crng.choice([.25, .5, .75, 1.0, 1.5]), 2)
                txt = crng.choice([f'Chrts revert USD {newf:.2f} pmt, rest as per last. Pls revert.',
                                   f'Chrts improve to USD {newf:.2f} pmt fios. Rest unchanged.',
                                   f'Can work at {newf:.2f}, all else as per your last.'])
                events.append(('freight_update', t, dict(sender=thread['sender'], subject='Re: ' + subj, body=txt + quote(body), fields={'freight': newf, 'freight_type': 'bid'})))
            if crng.random() < .35:
                t += timedelta(hours=crng.uniform(2, 30))
                kind = crng.choice(['laycan', 'quantity', 'discharge_port', 'discharge_rate'])
                if kind == 'laycan':
                    s = datetime.fromisoformat(c['laycan_start']) + timedelta(days=crng.choice([-3, 3, 5, 7]))
                    e = s + timedelta(days=crng.choice([4, 6, 8]))
                    f = {'laycan_start': s.date().isoformat(), 'laycan_end': e.date().isoformat()}
                    txt = f'Pls note chrts now require laycan {fmt_laycan(f["laycan_start"], f["laycan_end"], "block", crng)}. Rest unchanged.'
                elif kind == 'quantity':
                    nq = q_round(c['quantity'] * crng.choice([.85, .9, 1.1, 1.15]), 500)
                    f = {'quantity': nq}
                    txt = f'Qty revised to {nq:,} mt, tolerance as before. All else unchanged.'
                elif kind == 'discharge_port':
                    pool = [p for p in TRADES[c['trade']][2] if p not in c['discharge_ports']]
                    np_ = crng.choice(pool)
                    f = {'discharge_ports': [np_] + c['discharge_ports'][1:]}
                    txt = f'Receivers changed disch port to {alias(crng, np_)} instead of {alias(crng, c["discharge_ports"][0])}. Rest as per order.'
                else:
                    nr = r500(c['discharge_rate'] * crng.choice([.7, .8, 1.25]))
                    f = {'discharge_rate': nr}
                    txt = f'Correction: disch rate {nr:,} mt pwwd {c["discharge_terms"]}, not as previously advised.'
                events.append(('amendment', t, dict(sender=thread['sender'], subject='Re: ' + subj, body=txt + quote(body), fields=f)))
            if crng.random() < .1:
                t += timedelta(hours=crng.uniform(1, 10))
                a = round((c['freight'] or fair) + .5, 2); b = round(a + .5, 2)
                txt = f'Hmm, recap from chrts side shows USD {a:.2f} but their trader said {b:.2f} on the phone. Checking, pls hold.'
                events.append(('conflict', t, dict(sender=thread['sender'], subject='Re: ' + subj, body=txt + quote(body))))
            if crng.random() < .12:
                t += timedelta(hours=crng.uniform(2, 48))
                txt = crng.choice(['Chrts have covered elsewhere, tks for your efforts.', 'Cgo now on subs elsewhere, will advise if it fails.', 'Order withdrawn by chrts.'])
                events.append(('withdrawn', t, dict(sender=thread['sender'], subject='Re: ' + subj, body=txt + quote(body))))
            # noise
            for _ in range(crng.randint(1, 3)):
                tn = t0 + timedelta(hours=crng.uniform(-6, max(6, (t - t0).total_seconds() / 3600 + 6)))
                events.append(('noise', tn, noise_message(crng, fleet, c)))
            events.sort(key=lambda e: e[1])

            # replay events, compute labels
            cstate, positions, cctx = None, copy.deepcopy(pos), copy.deepcopy(ctx)
            prev_eval = None
            ids = []
            for seq, (kind, when, e) in enumerate(events, 1):
                did = f'{cid}-M{seq:02d}'
                dom = e['sender'].split('@')[1]
                rec = dict(delivery_id=did, message_id=mid(crng, dom), case_id=cid, split=split, sequence=seq, synthetic=True,
                           sender=e['sender'], recipient=OUR if e['sender'] != OUR else thread['sender'], received_at=iso(when),
                           subject=e['subject'], body=e['body'])
                lab = dict(delivery_id=did, case_id=cid, split=split, sequence=seq, message_type=kind, relevant=kind != 'noise',
                           cargo_ids=[], extracted={}, circular_items=None, duplicate_of=None, no_change=False)
                if kind == 'noise':
                    lab.update(expected_action='ignore', no_change=True, noise_kind=e['noise_kind'], relevant=False)
                elif kind == 'enquiry' and cstate is None:
                    cstate = copy.deepcopy({**c, **{k: None for k in hidden}})
                    ex = {k: v for k, v in e['fields'].items() if k not in ('status', 'our_last_offer', 'our_offer_vessel') and v is not None}
                    defaults = []
                    if not c['_sf_stated']:
                        ex.pop('stowage_factor_m3t'); defaults.append('stowage_factor_m3t')
                    if c['freight_type'] == 'idea_range': ex['freight_idea_high'] = round(c['freight'] + c['idea_spread'], 2)
                    lab.update(expected_action='create_cargo', cargo_ids=[c['cargo_id']], extracted=ex, circular_items=e['items'],
                               defaults_applied=defaults, missing_at_enquiry=sorted(hidden))
                elif kind == 'enquiry' or kind == 'duplicate':
                    lab.update(expected_action='link_duplicate', duplicate_of=c['cargo_id'], cargo_ids=[c['cargo_id']], no_change=True, message_type='duplicate')
                elif cstate is None:
                    lab.update(expected_action='hold_until_cargo_known', no_change=True)
                elif kind in ('clarification', 'freight_update', 'amendment'):
                    if cstate['status'] == 'withdrawn':
                        lab.update(expected_action='ignore_withdrawn', no_change=True, cargo_ids=[c['cargo_id']])
                    else:
                        cstate.update(copy.deepcopy(e['fields']))
                        if kind == 'amendment' and 'discharge_ports' in e['fields']:
                            cstate['discharge_split'] = [0.5, 0.5] if len(cstate['discharge_ports']) == 2 else None
                        if cstate['status'] == 'needs_review' and 'freight' in e['fields']: cstate['status'] = 'open'
                        lab.update(expected_action='propose_update', cargo_ids=[c['cargo_id']], extracted=copy.deepcopy(e['fields']))
                elif kind == 'bunker_quote':
                    cctx['fuel_prices'] = dict(e['prices'])
                    lab.update(expected_action='propose_update', cargo_ids=[c['cargo_id']], extracted={'fuel_prices': e['prices']})
                elif kind == 'port_cost_quote':
                    cctx['port_cost_overrides'].update(e['override'])
                    lab.update(expected_action='propose_update', cargo_ids=[c['cargo_id']], extracted={'port_cost_override_usd': e['override']})
                elif kind == 'position_update':
                    positions.update(copy.deepcopy(e['update']))
                    lab.update(expected_action='propose_update', extracted={'vessel_position': e['update']})
                elif kind == 'own_offer':
                    cstate['our_last_offer'], cstate['our_offer_vessel'] = e['offer']
                    lab.update(expected_action='record_own_offer', cargo_ids=[c['cargo_id']], extracted={'our_last_offer': e['offer'][0], 'our_offer_vessel': e['offer'][1]})
                elif kind == 'conflict':
                    if cstate['status'] != 'withdrawn': cstate['status'] = 'needs_review'
                    lab.update(expected_action='flag_conflict', cargo_ids=[c['cargo_id']])
                elif kind == 'withdrawn':
                    cstate['status'] = 'withdrawn'
                    lab.update(expected_action='mark_withdrawn', cargo_ids=[c['cargo_id']])
                if cstate is not None and not lab['no_change']:
                    ev, rk = evaluate_all(cstate, fleet, positions, cctx)
                    lab.update(cargo_state_after=public(cstate), fleet_positions_after=copy.deepcopy(positions),
                               fuel_prices_after=dict(cctx['fuel_prices']), port_cost_overrides_after=dict(cctx['port_cost_overrides']),
                               evaluations=ev, ranking=rk, invalidates_estimate=prev_eval is not None and ev != prev_eval)
                    prev_eval = ev
                else:
                    lab.update(invalidates_estimate=False)
                if kind == 'own_offer': lab['outbound'] = True
                out[split]['messages'].append(rec); out[split]['labels'].append(lab); ids.append(did)
                eml = (f'Message-ID: {rec["message_id"]}\nFrom: {rec["sender"]}\nTo: {rec["recipient"]}\n'
                       f'Date: {when:%a, %d %b %Y %H:%M:%S +0000}\nSubject: {rec["subject"]}\nX-Synthetic: true\n'
                       f'Content-Type: text/plain; charset=utf-8\n\n{rec["body"]}\n')
                p = ROOT / 'emails' / split / f'{did}.eml'; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(eml)
            out[split]['cases'].append(dict(case_id=cid, split=split, trade=c['trade'], held_out_trade=c['trade'] in HELD_OUT_TRADES,
                                            enquiry_style=style, missing_at_enquiry=list(hidden), synthetic=True, message_ids=ids,
                                            event_types=[e[0] for e in events], cargo_id=c['cargo_id']))
    write(ROOT / 'vessels.json', fleet_all)
    write(ROOT / 'reference' / 'commodities.json', {k: {'default_sf_m3t': v['sf'], 'example_words': v['words']} for k, v in COMMODITIES.items()})
    for split in SPLITS:
        for name in ['messages', 'labels', 'contexts', 'cases']:
            p = ROOT / split / f'{name}.jsonl'; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out[split][name]))
    files = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(ROOT.rglob('*')) if p.is_file() and p.suffix in ('.jsonl', '.eml', '.json') and p.name != 'manifest.json'
             and p.name != 'validation-report.json'}
    manifest = dict(version='2.0', created_date='2026-11-19', synthetic=True, practitioner_validated=False, seed=SEED,
                    cases={s: len(out[s]['cases']) for s in SPLITS}, messages={s: len(out[s]['messages']) for s in SPLITS},
                    vessels=len(fleet_all), held_out_trades=sorted(HELD_OUT_TRADES), test_only_styles=['continental', 'keyvalue'],
                    files=files)
    write(ROOT / 'manifest.json', manifest)
    print(json.dumps({k: v for k, v in manifest.items() if k != 'files'}, indent=1), len(files), 'hashed files')


def noise_message(rng, fleet, c):
    k = rng.choice(['tonnage_list', 'big_ship_cargo', 'bunker_wrap', 'auto_reply', 'old_fda', 'market_report'])
    if k == 'tonnage_list':
        rows = []
        for _ in range(rng.randint(3, 6)):
            p = rng.choice(list(PORTS)); d = rng.randint(1, 28)
            rows.append(f'MV {rng.choice(["NORTHERN", "AEGEAN", "BALTIC", "IBERIAN", "ATLANTIC"])} {rng.choice(["WREN", "CREST", "GLORY", "SPIRIT", "TRADER"])} '
                        f'{rng.choice([33, 37, 58, 63])}k dwt open {PORTS[p]["name"]} {d:02d} Dec')
        return dict(sender='positions@harbourline-owners.example', subject='Open tonnage list', body='Pls find our open positions:\n\n' + '\n'.join(rows) + '\n\nAll details about.', noise_kind=k)
    if k == 'big_ship_cargo':
        return dict(sender='cape@deepwater-brokers.example', subject='Cape cgo Tubarao/Qingdao',
                    body=f'170,000 mt 10% iron ore Tubarao/Qingdao laycan 10/20 Dec, 90k shinc / 30k shinc, pls offer suitable capesize.', noise_kind=k)
    if k == 'bunker_wrap':
        return dict(sender='news@bunker-weekly.example', subject='Weekly bunker wrap',
                    body=f'Rotterdam VLSFO down {rng.randint(3, 15)} on the week, LSMGO steady. Singapore firmer on tighter supply. For information only.', noise_kind=k)
    if k == 'auto_reply':
        return dict(sender='giles@ternward.example', subject='Automatic reply: Open positions', body='I am out of the office until Monday with limited access to email. For urgent matters please call the desk.', noise_kind=k)
    if k == 'old_fda':
        v = rng.choice(fleet)
        return dict(sender='accounts@portline-agency.example', subject=f'FDA MV {v["name"]} - previous call',
                    body=f'Please find final DA for MV {v["name"]} previous call, balance USD {rng.randint(800, 6000):,} in our favour. Kindly remit.', noise_kind=k)
    return dict(sender='research@kestrel-brokers.example', subject='Weekly handy/supra TC report',
                body=f'Handy Cont/Med {r250(rng.uniform(14000, 19000)):,}, Supra Skaw/E Med {r250(rng.uniform(17000, 24000)):,}, Med/WAF steady. Indications only.', noise_kind=k)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    generate()
