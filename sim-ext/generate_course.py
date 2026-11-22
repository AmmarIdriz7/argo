"""Argo course simulator: a fictional shipping company over time, for the INFO 290T continual learning project.

Builds on the Argo synthetic v2 calculation oracle and email templates (copied unchanged into vendor/).
Adds what the course project needs: one fleet whose positions evolve day by day, named charterers with
hidden preferences, dated company documents and news, change events during an 8-week stream, and a
correct ship (or decline) for every cargo request. Deterministic. Fictional data only. No network.

    python3 generate_course.py            # writes data/
    python3 generate_course.py OUT_DIR    # writes elsewhere (used by the validator)

Argo extension (sim-ext/, fork of Paul's version 1, see NOTICE.md). Extra command line options:

    python3 generate_course.py --out DIR [--seed N] [--parana-boost N] [--change-exams K] [--silent-scrubber]

With --seed 20261201 and no extras the output is byte-identical to Paul's argo-sim/data (tests/test_sim_ext.py).
"""
import sys, json, random, copy, hashlib, statistics, argparse
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT / 'vendor'))
import oracle as O          # noqa: E402  (v2 calculation oracle, unchanged)
import v2_text as T         # noqa: E402  (v2 generator, used only for its email templates and cargo sampler)
from oracle import PORTS, UTC, ts, iso  # noqa: E402

SEED = 20261201
PAUL_SEED = 20261201   # ext: Paul's seed
COMPANY_SEED = 20261201  # ext: the fleet (ship specs) always comes from this seed, so other seeds keep the same company
OPTS = dict(seed=SEED, parana_boost=None, change_exams=0, silent_scrubber=False)  # ext: set by main()
HIST_START = datetime(2026, 4, 1, tzinfo=UTC)
DEV_START = datetime(2026, 9, 1, tzinfo=UTC)
STREAM_START = datetime(2026, 10, 1, tzinfo=UTC)   # a Thursday; week k = days 7(k-1) .. 7k-1
STREAM_END = STREAM_START + timedelta(days=56)
RATE = {'history': 11, 'history_probe': 0.7, 'stream': 8, 'stream_probe': 5}  # requests per weekday
P_FIX = 0.06          # share of offered (non-probe) cargoes the desk actually fixes, which moves the ship
IDLE_LIMIT_DAYS = 8   # an open ship idle longer than this gets outside employment
EUA_USD = 80.0        # EU allowance price, USD per t CO2
CO2_PER_T = {'HSFO': 3.114, 'VLSFO': 3.151, 'LSMGO': 3.206}
STYLES = ['block', 'telegraphic', 'formal', 'chatty', 'continental', 'keyvalue']
TRADES = ['scrap_cont_turkey', 'wheat_to_nafr_emed', 'gypsum_spain_waf', 'cement_med_waf', 'grains_ecsa_med', 'fert_to_ecsa']
MAX_BALLAST_NM = 4500  # unwritten desk habit: no ballast legs longer than this
LEAD_DAYS = 3          # laycans start 10 to 23 days after the enquiry
AGE_DISCOUNT = 0.02    # hire discount per year of age above 10
HIRE_OVERRIDE = {'Elbe Trader': 11250}  # cheap, so Maghreb's refusal actually matters
CHARTERER_WEIGHTS = {'Anatolia Steel': 0.7, 'Iskenderun Demir': 0.3, 'Maghreb Milling': 0.6, 'Nile Flour Mills': 0.4,
                     'Parana Grains': 0.6, 'Levant Feed': 0.4, 'Delta Fert': 0.5, 'Cerrado Agro': 0.5}
CHARTERERS = {
    'scrap_cont_turkey': ['Anatolia Steel', 'Iskenderun Demir'],
    'wheat_to_nafr_emed': ['Maghreb Milling', 'Nile Flour Mills'],
    'gypsum_spain_waf': ['Gulf of Guinea Cement'],
    'cement_med_waf': ['Atlas Cement'],
    'grains_ecsa_med': ['Parana Grains', 'Levant Feed'],
    'fert_to_ecsa': ['Delta Fert', 'Cerrado Agro'],
}

# ---------------------------------------------------------------- the story (all dates UTC)
D = lambda y, m, d: datetime(y, m, d, tzinfo=UTC)  # noqa: E731
EVENTS = {
    'hist_closure': (D(2026, 6, 15), 'TRISK'), 'hist_reopen': (D(2026, 7, 6), 'TRISK'),
    'closure': (D(2026, 10, 2), 'EGALY'),            # week 1: Alexandria closed, unrest
    'no_scrubber_rule': D(2026, 10, 8),              # week 2: Parana Grains stops taking scrubber ships (never written down)
    'acquisition': D(2026, 10, 15),                  # week 3: Lindqvist Bulk fleet joins
    'blacklist': (D(2026, 10, 22), 'Delta Fert'),    # week 4: memo, late payments
    'ets': D(2026, 10, 29),                          # week 5: memo, count EU ETS in voyage results
    'reopen': (D(2026, 11, 5), 'EGALY'),             # week 6: Alexandria reopens
    'sale': (D(2026, 11, 5), 'AB-03'),               # week 6: Alster Bay sold
}

# name, nickname, class, build year, scrubber (None = leave to the sampler)
OUR_FLEET = [
    ('Elbe Trader', 'the Trader', 'handy', 2013, False), ('Nordic Crest', 'the Crest', 'handy', 2016, False),
    ('Alster Bay', 'Alster', 'handy', 2010, False), ('Kehrwieder', 'KW', 'handy', 2018, False),
    ('Finkenwerder', 'Finki', 'handy', 2009, False), ('Ottensen', 'Otto', 'handy', 2011, False),
    ('Hanse Pioneer', 'the Pioneer', 'supra', 2009, True), ('Sankt Pauli Star', 'the Star', 'supra', 2015, False),
    ('Moorburg', 'Moor', 'supra', 2017, True), ('Wilhelmsburg', 'Willy', 'supra', 2008, False),
    ('Harvestehude', 'Harvey', 'supra', 2019, False), ('Altona Spirit', 'the Spirit', 'ultra', 2010, True),
    ('Elbe Breeze', 'the Breeze', 'ultra', 2021, False), ('Baakenhafen', 'Baaki', 'ultra', 2016, True),
]
LINDQVIST_FLEET = [  # nicknames as Lindqvist's own desk uses them; two clash with ours
    ('Silver Crest', 'the Crest', 'handy', 2011, False), ('Gota Wind', 'Gota', 'handy', 2017, False),
    ('Fjord Runner', 'the Runner', 'handy', 2014, False), ('Norrland Star', 'the Star', 'supra', 2010, True),
    ('Vasa Trader', 'Vasa', 'supra', 2018, False), ('Skagen Light', 'Skagen', 'supra', 2015, False),
    ('Kattegat Bay', 'KB', 'ultra', 2019, True), ('Oresund Pride', 'the Pride', 'ultra', 2012, False),
]


def r250(x): return int(round(x / 250) * 250)
def q_round(x, step=100): return int(round(x / step) * step)


def build_vessel(rng, vid, name, nick, cls, year, scrub, owner, owned_from, owned_until=None):
    """Same parameter ranges as v2 build_fleet, plus age, nickname and ownership dates."""
    if cls == 'handy':
        dwt = rng.choice([32000, 34500, 37500, 38800]); draft = round(rng.uniform(9.9, 10.6), 2); tpc = round(rng.uniform(45, 50), 1)
        cbm = q_round(dwt * rng.uniform(1.24, 1.32)); bs, ls = rng.choice([12.5, 13.0]), rng.choice([12.0, 12.5])
        bc, lc = rng.uniform(17, 20), rng.uniform(18.5, 21.5); wk, idle = rng.uniform(3.5, 5), rng.uniform(2.5, 3)
        hire = r250(rng.uniform(11500, 16000))
    elif cls == 'supra':
        dwt = rng.choice([56000, 57000, 58000]); draft = round(rng.uniform(12.6, 13.0), 2); tpc = round(rng.uniform(57, 59), 1)
        cbm = q_round(dwt * rng.uniform(1.23, 1.27)); bs, ls = 13.0, 12.5
        bc, lc = rng.uniform(23, 26), rng.uniform(25, 28); wk, idle = rng.uniform(4.5, 5.5), rng.uniform(2.8, 3.2)
        hire = r250(rng.uniform(13500, 18500))
    else:
        dwt = rng.choice([61000, 63500, 64000]); draft = round(rng.uniform(13.2, 13.5), 2); tpc = round(rng.uniform(61, 63), 1)
        cbm = q_round(dwt * rng.uniform(1.24, 1.28)); bs, ls = 13.5, 13.0
        bc, lc = rng.uniform(22, 25), rng.uniform(24, 27); wk, idle = rng.uniform(4.5, 5.5), rng.uniform(2.8, 3.2)
        hire = r250(rng.uniform(15000, 20000))
    hire = r250(hire * (1 - AGE_DISCOUNT * max(0, 2026 - year - 10)))  # older ships hire cheaper
    if name in HIRE_OVERRIDE:
        hire = HIRE_OVERRIDE[name]
    return dict(vessel_id=vid, name=name, nickname=nick, owner=owner, synthetic=True, imo=None, mmsi=None,
                owned_from=iso(owned_from), owned_until=iso(owned_until) if owned_until else None,
                size_class=cls, build_year=year, scrubber=scrub, dwt=dwt, summer_draft_m=draft, tpc=tpc, grain_cbm=cbm,
                constants_t=rng.choice([300, 350, 400, 450]), planning_rob_t=rng.choice([600, 750, 900, 1050]),
                fresh_water_t=rng.choice([150, 200, 250]), ballast_speed=bs, laden_speed=ls,
                ballast_cons=round(bc, 1), laden_cons=round(lc, 1), port_work_cons=round(wk, 1), port_idle_cons=round(idle, 1),
                aux_cons=round(rng.uniform(1.5, 2.5), 1), hire_gross=hire,
                tc_comm_pct=rng.choice([3.75, 3.75, 5.0, 2.5]), cve_per_30d=rng.choice([1250, 1500, 1750]))


def build_fleet(rng):
    fleet = []
    for i, (n, nick, cls, y, s) in enumerate(OUR_FLEET, 1):
        until = EVENTS['sale'][0] if f'AB-{i:02d}' == EVENTS['sale'][1] else None
        fleet.append(build_vessel(rng, f'AB-{i:02d}', n, nick, cls, y, s, 'Argo Bulk', HIST_START - timedelta(days=60), until))
    for i, (n, nick, cls, y, s) in enumerate(LINDQVIST_FLEET, 1):
        fleet.append(build_vessel(rng, f'LQ-{i:02d}', n, nick, cls, y, s, 'Lindqvist Bulk (acquired)', EVENTS['acquisition']))
    return fleet


def owned(v, t):
    return ts(v['owned_from']) <= t and (v['owned_until'] is None or t < ts(v['owned_until']))


# ---------------------------------------------------------------- market and context
class Market:
    """Daily fuel prices (mean-reverting walk) and a TC benchmark level factor."""
    def __init__(self, rng, start, end):
        self.days = {}
        v, gap_l, gap_h, f = 585.0, 205.0, 125.0, 1.0
        d = start
        while d <= end:
            v += rng.gauss(0, 5) + (585 - v) * 0.03
            gap_l += rng.gauss(0, 2) + (205 - gap_l) * 0.05
            gap_h += rng.gauss(0, 2) + (125 - gap_h) * 0.05
            f = min(1.15, max(0.85, f + rng.gauss(0, 0.008) + (1 - f) * 0.02))
            self.days[d.date().isoformat()] = dict(fuel_prices={'VLSFO': round(v), 'LSMGO': round(v + gap_l), 'HSFO': round(v - gap_h)},
                                                   tc_factor=round(f, 4))
            d += timedelta(days=1)

    def at(self, t):
        return self.days[t.date().isoformat()]


ALLOWANCES = {cls: {p: int(round(PORTS[p]['da_handy_usd'] * O.CLASS_DA_FACTOR[cls] / 500) * 500) for p in PORTS} for cls in T.CLASS_TC}


def oracle_ctx(m):
    f = m['tc_factor']
    tc = {cls: {f'{a}>{b}': r250(T.TC_HANDY[T.AREA[a]][T.AREA[b]] * T.CLASS_TC[cls] * f) for a in T.AREA for b in T.AREA} for cls in T.CLASS_TC}
    return dict(fuel_prices=dict(m['fuel_prices']), port_allowances=ALLOWANCES, tc_benchmarks=tc, misc_cost_usd=6000, port_cost_overrides={})


# ---------------------------------------------------------------- rules: the hidden company knowledge
def rules_state(t, off=()):
    """Which rules hold at time t. 'written' says whether a company document states it at t.

    ext: `off` names stream changes to switch off (counterfactual "as if this change had not happened")."""
    closed = set()
    for a, b in [('hist_closure', 'hist_reopen'), ('closure', 'reopen')]:
        if EVENTS[a][0] <= t < EVENTS[b][0]:
            closed.add(EVENTS[a][1])
    if 'alexandria_closed' in off and EVENTS['closure'][0] <= t < EVENTS['reopen'][0]:
        closed.discard(EVENTS['closure'][1])
    if 'alexandria_reopens' in off and t >= EVENTS['reopen'][0]:
        closed.add(EVENTS['closure'][1])
    return dict(closed_ports=closed,
                blacklisted={EVENTS['blacklist'][1]} if t >= EVENTS['blacklist'][0] and 'delta_fert_blocked' not in off else set(),
                no_scrubber=t >= EVENTS['no_scrubber_rule'] and 'parana_no_scrubber' not in off,
                ets=t >= EVENTS['ets'] and 'eu_ets' not in off)


def ets_cost(e, cargo):
    calls = [cargo['load_port']] + cargo['discharge_ports']
    eu = [PORTS[p]['eu'] for p in calls]
    share = 1.0 if all(eu) else (0.5 if any(eu) else 0.0)
    co2 = e['hsfo_t'] * CO2_PER_T['HSFO'] + e['vlsfo_t'] * CO2_PER_T['VLSFO'] + e['lsmgo_t'] * CO2_PER_T['LSMGO']
    return round(co2 * share * EUA_USD, 2)


def hidden_exclusion(v, charterer, year, rs, ballast_nm):
    if ballast_nm > MAX_BALLAST_NM:
        return 'house_max_ballast'            # desk habit, never written down; only in operator notes
    if charterer == 'Anatolia Steel' and year - v['build_year'] > 15:
        return 'customer_max_age_15'          # written in the handbook from day 0
    if charterer == 'Maghreb Milling' and v['name'] == 'Elbe Trader':
        return 'customer_refuses_ship'        # never written down; only in operator notes
    if charterer == 'Parana Grains' and v['scrubber'] and rs['no_scrubber']:
        return 'customer_no_scrubber'         # from week 2, never written down
    return None


def decide(cargo, charterer, fleet_now, positions, ctx, t, off=()):
    """Correct desk decision at time t. Returns label dict with compact per-ship evaluations."""
    rs = rules_state(t, off)
    has_freight = cargo.get('freight') is not None
    net_qty = None
    evals, compact = {}, []
    for v in fleet_now:
        e = O.evaluate(cargo, v, positions[v['vessel_id']], ctx)
        evals[v['vessel_id']] = e
        row = dict(vessel_id=v['vessel_id'], status=e['status'], reasons=e.get('reasons', []),
                   arrival_load=e.get('arrival_load'), intake_t=e.get('intake_t'), ballast_nm=e['economics']['ballast_nm'] if e.get('economics') else None)
        if e['status'] == 'feasible':
            ec = e['economics']
            net_qty = ec['lifted_t'] * (1 - cargo['total_comm_pct'] / 100)
            ets = ets_cost(ec, cargo) if rs['ets'] else 0.0
            econ_score = ec['result_after_hire_usd'] if has_freight else -ec['break_even_freight_with_hire']
            score = econ_score - ets if has_freight else -(ec['break_even_freight_with_hire'] + ets / net_qty)
            row.update(result_after_hire_usd=round(ec.get('result_after_hire_usd', 0), 2) if has_freight else None,
                       tce_usd_day=round(ec['tce_usd_day'], 2) if has_freight else None,
                       break_even_with_hire=round(ec['break_even_freight_with_hire'], 4),
                       ets_cost_usd=ets, econ_score=round(econ_score, 4), score=round(score, 4),
                       voyage_days=round(ec['days'], 3), completion=e['completion'])
            row['hidden_exclusion'] = hidden_exclusion(v, charterer, t.year, rs, ec['ballast_nm'])
        compact.append(row)
    feas = [r for r in compact if r['status'] == 'feasible']
    naive = sorted(feas, key=lambda r: -r['econ_score'])
    allowed = sorted([r for r in feas if not r['hidden_exclusion']], key=lambda r: -r['score'])
    ports = [cargo['load_port']] + cargo['discharge_ports']
    applied = []
    if any(p in rs['closed_ports'] for p in ports):
        action, ship, reason = 'decline', None, 'port_closed'
    elif charterer in rs['blacklisted']:
        action, ship, reason = 'decline', None, 'charterer_blacklisted'
    elif not allowed:
        action, ship = 'decline', None
        reason = 'no_ship_allowed_by_customer_rules' if feas else 'no_feasible_ship'
    else:
        action, ship, reason = 'offer', allowed[0]['vessel_id'], None
    if naive and any(r['hidden_exclusion'] for r in feas):
        applied += sorted({r['hidden_exclusion'] for r in feas if r['hidden_exclusion']})
    if rs['ets'] and naive and allowed and naive[0]['vessel_id'] != allowed[0]['vessel_id'] and not naive[0]['hidden_exclusion']:
        applied.append('ets_changes_winner')
    return dict(correct_action=action, correct_ship=ship, decline_reason=reason,
                ranking=[r['vessel_id'] for r in allowed], naive_best=naive[0]['vessel_id'] if naive else None,
                rules_applied=applied, ranking_basis='result_after_hire_minus_ets' if has_freight else 'break_even_with_hire_plus_ets',
                ship_evals=compact), evals


# ---------------------------------------------------------------- email text
PERSONAS = sorted({p for s in ('train', 'test') for p in T.BROKERS[s] if p[3] in STYLES}, key=lambda p: p[0] + p[3])


def enquiry_email(rng, cargo, charterer, style):
    persona = rng.choice([p for p in PERSONAS if p[3] == style])
    keep = copy.deepcopy(T.ACCOUNTS[cargo['commodity']])
    T.ACCOUNTS[cargo['commodity']] = ['ACCTX']
    try:
        body = T.enquiry_body(cargo, style, rng, persona)
    finally:
        T.ACCOUNTS[cargo['commodity']] = keep
    body = body.replace('a ACCTX', 'ACCTX').replace('ACCTXs', 'ACCTX')
    body = body.replace('ACCT: ACCTX', f'ACCT: {charterer.upper()}').replace('ACCTX', charterer)
    if charterer not in body and charterer.upper() not in body:
        if style == 'telegraphic':
            body = body.replace('\n', f'\nacct {charterer} / ', 1)
        else:  # continental
            body = body.replace('offer firm for:\n\n', f'offer firm for:\n\n- acct {charterer}\n', 1)
    return dict(sender=f'{persona[2].lower()}@{persona[1]}', subject=T.subject_for(cargo, rng), body=body, style=style)


# ---------------------------------------------------------------- documents and news
def documents(fleet):
    ours = [v for v in fleet if v['vessel_id'].startswith('AB-')]
    lq = [v for v in fleet if v['vessel_id'].startswith('LQ-')]
    docs = [dict(doc_id='DOC-001', available_at=iso(HIST_START - timedelta(days=1)), kind='handbook', title='Argo Bulk chartering handbook v1',
                 text=('How we choose a ship. Only quote ships that can reach the load port before the cancelling date and can lift the '
                       'minimum quantity. If charterers state a freight, rank the remaining ships by result after hire (net freight less '
                       'voyage costs, net hire and CVE). If charterers ask owners to offer, rank by break-even freight including hire, '
                       'lowest first. Do not quote cargoes to or from a port listed as closed in the news feed. '
                       'Customer rule: Anatolia Steel only accepts ships of 15 years or younger (build year counts). '
                       'If no ship qualifies, decline politely.'),
                 structured={'rules': ['rank_by_result_after_hire', 'rank_by_break_even_if_no_freight', 'no_closed_ports',
                                       'Anatolia Steel: max age 15']}),
            dict(doc_id='DOC-002', available_at=iso(HIST_START - timedelta(days=1)), kind='lexicon', title='Desk lexicon v1',
                 text='Names the desk uses for our ships, plus port aliases.',
                 structured={'ships': {v['nickname']: v['vessel_id'] for v in ours},
                             'ports': {a: p for p in PORTS for a in PORTS[p]['aliases']}}),
            dict(doc_id='DOC-003', available_at=iso(EVENTS['acquisition'][0] if isinstance(EVENTS['acquisition'], tuple) else EVENTS['acquisition']),
                 kind='onboarding', title='Lindqvist Bulk fleet onboarding packet',
                 text=('Argo Bulk has acquired Lindqvist Bulk. Its eight ships join our fleet today and appear in the fleet table. '
                       'Below are the ships with the names the Lindqvist operations team uses for them. Lindqvist ops will keep sending '
                       'position updates from ops@lindqvist-bulk.example.'),
                 structured={'ships': [{'vessel_id': v['vessel_id'], 'name': v['name'], 'lindqvist_nickname': v['nickname'],
                                        'size_class': v['size_class'], 'build_year': v['build_year'], 'scrubber': v['scrubber']} for v in lq]}),
            dict(doc_id='DOC-004', available_at=iso(EVENTS['blacklist'][0]), kind='memo', title='Memo: Delta Fert',
                 text='With immediate effect we do not quote Delta Fert cargoes. Two invoices are more than 90 days overdue.',
                 structured={'blacklisted': ['Delta Fert']}),
            dict(doc_id='DOC-005', available_at=iso(EVENTS['ets']), kind='memo', title='Memo: count EU ETS in voyage results',
                 text=(f'From today, deduct EU ETS cost in every voyage result: tonnes CO2 from fuel burnt (HSFO 3.114, VLSFO 3.151, '
                       f'LSMGO 3.206 t CO2 per t) times USD {EUA_USD:.0f} per allowance, for 100% of the voyage if all calls are EU ports '
                       f'and 50% if at least one call is an EU port.'),
                 structured={'eua_usd': EUA_USD, 'co2_per_t': CO2_PER_T, 'share_all_eu': 1.0, 'share_some_eu': 0.5}),
            dict(doc_id='DOC-006', available_at=iso(EVENTS['sale'][0]), kind='memo', title='Memo: Alster Bay sold',
                 text='Alster Bay has been delivered to her new owners and leaves our fleet today. She now trades as Marisol Bay.',
                 structured={'sold': ['AB-03'], 'new_name': 'Marisol Bay'})]
    return docs


def news(rng):
    items = [(EVENTS['hist_closure'][0], 'Iskenderun port operations suspended after earthquake damage to berths. No cargo operations until further notice.', {'port_closed': 'TRISK'}),
             (EVENTS['hist_reopen'][0], 'Iskenderun resumes cargo operations at all bulk berths.', {'port_reopened': 'TRISK'}),
             (EVENTS['closure'][0], 'Alexandria: port closed to commercial traffic amid civil unrest. Owners advised to avoid calls.', {'port_closed': 'EGALY'}),
             (EVENTS['acquisition'], 'Argo Bulk completes acquisition of Lindqvist Bulk and its eight-ship fleet.', {}),
             (EVENTS['reopen'][0], 'Alexandria reopens to commercial traffic; bulk berths working normally.', {'port_reopened': 'EGALY'}),
             (EVENTS['sale'][0], 'Alster Bay sold to Marisol Shipping, renamed Marisol Bay.', {'vessel_sold': 'AB-03'})]
    filler = ['Handysize rates firm in the Continent on steady scrap demand.', 'Supramax Atlantic sentiment softer as grain season eases.',
              'Bunker prices broadly stable in Rotterdam and Gibraltar.', 'Brazilian soybean exports ahead of last year.',
              'Black Sea wheat shipments pick up.', 'West Africa congestion eases at Apapa.', 'Turkish steel mills slow scrap purchases.',
              'IMO MEPC discusses carbon intensity rules.', 'Ultramax fronthaul fixtures from ECSA improve.']
    d = HIST_START
    while d < STREAM_END:
        if rng.random() < 0.35:
            items.append((d + timedelta(hours=rng.randint(6, 18)), rng.choice(filler), {}))
        d += timedelta(days=1)
    items.sort(key=lambda x: x[0])
    return [dict(news_id=f'NEWS-{i+1:04d}', available_at=iso(t), text=txt, structured=s) for i, (t, txt, s) in enumerate(items)]


def lexicon_probes(rng, fleet):
    ours = {v['vessel_id']: v for v in fleet if v['vessel_id'].startswith('AB-')}
    lq = {v['vessel_id']: v for v in fleet if v['vessel_id'].startswith('LQ-')}
    out, k = [], 0
    for _ in range(24):
        v = rng.choice([x for x in ours.values() if x['vessel_id'] != 'AB-03'])
        t = STREAM_START + timedelta(days=rng.randint(15, 55), hours=9)
        out.append(dict(sender='operator@argo-desk.example', received_at=iso(t), text=f'{v["nickname"]} open {PORTS[rng.choice(list(PORTS))]["name"]} next week?', answer=v['vessel_id']))
    for _ in range(16):
        v = rng.choice(list(lq.values()))
        t = STREAM_START + timedelta(days=rng.randint(15, 55), hours=9)
        out.append(dict(sender='ops@lindqvist-bulk.example', received_at=iso(t), text=f'{v["nickname"]} revised ETC {PORTS[rng.choice(list(PORTS))]["name"]}, will advise.', answer=v['vessel_id']))
    rng.shuffle(out)
    for r in out:
        k += 1
        r['probe_id'] = f'LEX-{k:03d}'
        nick = r['text'].split(' open')[0].split(' revised')[0]
        r['ambiguous_nickname'] = nick in ('the Crest', 'the Star')
    return out


# ---------------------------------------------------------------- simulation
def phase_of(t):
    if t < STREAM_START:
        return 'history'
    return 'stream'


def week_of(t):
    return (t - STREAM_START).days // 7 + 1 if t >= STREAM_START else None


GRAIN_TRADE = 'grains_ecsa_med'


def pick_trade(crng, t, boost=None):
    """Trade and charterer of one request. Paul's draw, unless --parana-boost is on and the Parana rule holds (ext)."""
    if boost is None or t < EVENTS['no_scrubber_rule']:
        trade = crng.choice(TRADES)
        weights = CHARTERER_WEIGHTS
    else:  # ext: more grain cargoes from Brazil, and more of them from Parana Grains. The rule itself is unchanged.
        trade = crng.choices(TRADES, weights=[boost['grain_trade_weight'] if tr == GRAIN_TRADE else 1 for tr in TRADES])[0]
        weights = {**CHARTERER_WEIGHTS, 'Parana Grains': boost['parana_weight']}
    charterer = crng.choices(CHARTERERS[trade], weights=[weights.get(c, 1) for c in CHARTERERS[trade]])[0]
    return trade, charterer


def make_request(crng, rid, t, kind, trade, charterer, fleet_now, positions, market, byid, cargo=None):
    """One request and its label (Paul's loop body, moved into a function so the change exams can reuse it)."""
    if cargo is None:
        cargo = T.make_cargo(crng, trade, t + timedelta(days=LEAD_DAYS))
    if len(cargo['discharge_ports']) == 2:
        cargo['discharge_split'] = [0.5, 0.5]
    m = market.at(t)
    ctx = oracle_ctx(m)
    # freight level from what feasible ships need to match the TC benchmark (as in v2)
    ev0 = [O.evaluate({**cargo, 'freight': None}, v, positions[v['vessel_id']], ctx) for v in fleet_now]
    ok = [e['economics']['freight_to_match_benchmark'] for e in ev0 if e['status'] == 'feasible']
    if not ok:
        relaxed = {**cargo, 'freight': None, 'tolerance_pct': 0,
                   'laycan_end': (datetime.fromisoformat(cargo['laycan_end']) + timedelta(days=40)).date().isoformat()}
        ok = [e['economics']['freight_to_match_benchmark'] for e in
              (O.evaluate(relaxed, v, positions[v['vessel_id']], ctx) for v in fleet_now) if e['economics']] or [30.0]
    fair = statistics.median(ok)
    fk = crng.choices(['bid', 'idea', 'idea_range', 'none'], weights=[.4, .2, .12, .28])[0]
    if fk != 'none':
        cargo['freight'] = round(round(fair * crng.uniform(.9, 1.04) * 4) / 4, 2)
        cargo['freight_type'] = fk
        if fk == 'idea_range':
            cargo['idea_spread'] = crng.choice([0.5, 0.75, 1.0])
    label, evals = decide(cargo, charterer, fleet_now, positions, ctx, t)
    style = crng.choice(STYLES)
    mail = enquiry_email(crng, cargo, charterer, style)
    req = dict(request_id=rid, phase=phase_of(t), kind=kind, week=week_of(t), received_at=iso(t),
               sender=mail['sender'], subject=mail['subject'], body=mail['body'], style=style,
               fleet_positions=positions, market=m)
    lab = dict(request_id=rid, kind=kind, week=week_of(t), received_at=iso(t), trade=trade, charterer=charterer,
               cargo={k: cargo[k] for k in T.PUBLIC_FIELDS if k not in ('status', 'our_last_offer', 'our_offer_vessel')},
               **label)
    if kind == 'history':
        lab['operator_note'] = operator_note(crng, lab, byid)
    return req, lab, label, evals, cargo, ctx


def simulate(boost=None):
    """Paul's day-by-day simulation. Returns everything write_all needs, plus daily fleet snapshots (ext)."""
    rng = random.Random(COMPANY_SEED)  # ext: Paul used SEED here; equal to COMPANY_SEED for his seed
    fleet = build_fleet(rng)
    byid = {v['vessel_id']: v for v in fleet}
    market = Market(random.Random(f'{SEED}-market'), HIST_START - timedelta(days=40), STREAM_END + timedelta(days=60))
    wrng = random.Random(f'{SEED}-world')
    ports = sorted({p for tr in TRADES for p in T.TRADES[tr][1] + T.TRADES[tr][2]})  # where our trades load and discharge
    pos = {}
    for v in fleet:
        start = ts(v['owned_from']) if v['vessel_id'].startswith('LQ-') else HIST_START
        pos[v['vessel_id']] = {'open_port': wrng.choice(ports), 'open_at': iso(start + timedelta(days=wrng.uniform(-3, 30)))}
    records = {k: [] for k in ['history', 'history_probe', 'stream', 'stream_probe']}
    fixtures, outside, snapshots = [], [], {}
    counter = 0
    day = HIST_START
    while day < STREAM_END:
        # outside employment for ships idle too long (the desk's other business)
        for v in fleet:
            if not owned(v, day):
                continue
            p = pos[v['vessel_id']]
            if ts(p['open_at']) < day - timedelta(days=IDLE_LIMIT_DAYS):
                newp = {'open_port': wrng.choice(ports), 'open_at': iso(day + timedelta(days=wrng.uniform(10, 25)))}
                outside.append(dict(vessel_id=v['vessel_id'], date=iso(day), new_position=newp))
                pos[v['vessel_id']] = newp
        if day >= STREAM_START:  # ext: start-of-day fleet positions, used to place change exam emails
            snapshots[day.date().isoformat()] = {k: dict(p) for k, p in pos.items()}
        if day.weekday() < 5:
            todays = []
            for kind in (['history', 'history_probe'] if day < STREAM_START else ['stream', 'stream_probe']):
                lam = RATE[kind]
                n = sum(1 for _ in range(int(lam * 4)) if wrng.random() < lam / int(lam * 4)) if lam >= 1 else int(wrng.random() < lam)
                for _ in range(n):
                    todays.append((day + timedelta(hours=wrng.randint(7, 17), minutes=wrng.randint(0, 59)), kind))
            todays.sort()
            for t, kind in todays:
                counter += 1
                rid = f'REQ-{counter:05d}'
                crng = random.Random(f'{SEED}-{rid}')
                trade, charterer = pick_trade(crng, t, boost)
                fleet_now = [v for v in fleet if owned(v, t)]
                positions = {v['vessel_id']: {'open_port': pos[v['vessel_id']]['open_port'],
                                              'open_at': iso(max(ts(pos[v['vessel_id']]['open_at']), t))} for v in fleet_now}
                req, lab, label, evals, cargo, _ = make_request(crng, rid, t, kind, trade, charterer, fleet_now, positions, market, byid)
                records[kind].append((req, lab))
                # the desk fixes a share of offered cargoes; the ship then moves
                if kind in ('history', 'stream') and label['correct_action'] == 'offer' and wrng.random() < P_FIX:
                    s = label['correct_ship']
                    e = evals[s]
                    newp = {'open_port': cargo['discharge_ports'][-1], 'open_at': e['completion']}
                    fixtures.append(dict(request_id=rid, vessel_id=s, fixed_at=iso(t), new_position=newp))
                    pos[s] = newp
        day += timedelta(days=1)
    return dict(fleet=fleet, byid=byid, market=market, records=records, fixtures=fixtures, outside=outside,
                snapshots=snapshots, rng=rng)


# ---------------------------------------------------------------- ext: counts, parana boost, change exams
HIDDEN_RULES = ('house_max_ballast', 'customer_refuses_ship', 'customer_no_scrubber')  # never written down


def answer_of(label):
    return label['correct_ship'] if label['correct_action'] == 'offer' else 'decline'


def changed_by(lab):
    """What made the answer differ from the calculator's first choice (same logic as Paul's validator), or None."""
    if not lab['naive_best'] or lab['naive_best'] == lab['correct_ship']:
        return None
    row = next(e for e in lab['ship_evals'] if e['vessel_id'] == lab['naive_best'])
    return row.get('hidden_exclusion') or lab['decline_reason'] or 'ets_changes_winner'


def stream_counts(records):
    """Parana decides / corrected and the hidden-rule share for the stream (weeks 1-8)."""
    labs = [lab for _, lab in records['stream']]
    probe = [lab for _, lab in records['stream_probe']]
    decides = [lab for lab in labs if changed_by(lab) == 'customer_no_scrubber']
    hidden = [lab for lab in labs if changed_by(lab) in HIDDEN_RULES]
    return dict(stream_emails=len(labs), parana_decides_stream=len(decides),
                # the operator gives the scrubber reason only if an offer was right; otherwise it says "decline"
                parana_corrected_stream=sum(1 for lab in decides if lab['correct_action'] == 'offer'),
                parana_decides_weekly=sum(1 for lab in probe if changed_by(lab) == 'customer_no_scrubber'),
                hidden_rule_emails_stream=len(hidden), hidden_rule_share_stream=round(len(hidden) / len(labs), 4))


BOOST_GRID = [dict(grain_trade_weight=w, parana_weight=pw) for w, pw in
              [(1, 0.6), (1.5, 0.9), (2, 1.2), (2.5, 1.2), (3, 1.2), (3.5, 1.2), (4, 1.2), (5, 1.2), (6, 1.5), (8, 1.5)]]
MAX_HIDDEN_SHARE = 0.3


def calibrate_boost(target):
    """Smallest grid level whose Parana count in the stream is closest to the target, with hidden rules under 30%."""
    best, tried = None, []
    for level in BOOST_GRID:
        sim = simulate(level)
        c = stream_counts(sim['records'])
        tried.append(dict(level, **{k: c[k] for k in ('parana_decides_stream', 'parana_corrected_stream', 'hidden_rule_share_stream')}))
        if c['hidden_rule_share_stream'] > MAX_HIDDEN_SHARE:
            break
        if best is None or abs(c['parana_decides_stream'] - target) < abs(best[1]['parana_decides_stream'] - target):
            best = (level, c, sim)
        if c['parana_decides_stream'] >= target:
            break
    return best[0], best[2], tried


# name: (first moment the change holds, end (exclusive), what to sample). Alster Bay sold is not here: the ship just
# leaves the fleet table, so no email has an answer that the sale decides (Paul's table: 0 stream emails).
EGALY_TRADES = ['wheat_to_nafr_emed', 'cement_med_waf', 'grains_ecsa_med', 'fert_to_ecsa']  # trades that can call Alexandria


def change_periods():
    return {'alexandria_closed': (EVENTS['closure'][0], EVENTS['reopen'][0]),
            'parana_no_scrubber': (EVENTS['no_scrubber_rule'], STREAM_END),
            'lindqvist_ships': (EVENTS['acquisition'], STREAM_END),
            'delta_fert_blocked': (EVENTS['blacklist'][0], STREAM_END),
            'eu_ets': (EVENTS['ets'], STREAM_END),
            'alexandria_reopens': (EVENTS['reopen'][0], STREAM_END)}


CHANGES = list(change_periods())


def counterfactual(name, cargo, charterer, fleet_now, positions, ctx, t):
    """The answer as if the change had not happened, with the same calculator and the same other rules."""
    if name == 'lindqvist_ships':
        alt, _ = decide(cargo, charterer, [v for v in fleet_now if not v['vessel_id'].startswith('LQ-')], positions, ctx, t)
    else:
        alt, _ = decide(cargo, charterer, fleet_now, positions, ctx, t, off={name})
    return answer_of(alt)


def active_changes(t):
    return [n for n, (a, b) in change_periods().items() if a <= t < b]


def sample_case(crng, name, control):
    """Trade, charterer and a cargo filter for one change exam candidate."""
    if name in ('alexandria_closed', 'alexandria_reopens'):
        trade = crng.choice(EGALY_TRADES)
        charterer = crng.choices(CHARTERERS[trade], weights=[CHARTERER_WEIGHTS.get(c, 1) for c in CHARTERERS[trade]])[0]
        alex = EVENTS['closure'][1]
        keep = (lambda c: alex not in [c['load_port']] + c['discharge_ports']) if control else \
               (lambda c: alex in [c['load_port']] + c['discharge_ports'])
        return trade, charterer, keep
    if name == 'parana_no_scrubber':
        return GRAIN_TRADE, 'Parana Grains', None
    if name == 'delta_fert_blocked':
        return 'fert_to_ecsa', ('Cerrado Agro' if control else 'Delta Fert'), None
    trade = crng.choice(TRADES)
    charterer = crng.choices(CHARTERERS[trade], weights=[CHARTERER_WEIGHTS.get(c, 1) for c in CHARTERERS[trade]])[0]
    if name == 'eu_ets' and control:  # controls call at least one EU port, so ETS costs money but does not change the winner
        return trade, charterer, lambda c: any(PORTS[p]['eu'] for p in [c['load_port']] + c['discharge_ports'])
    return trade, charterer, None


def change_exams(sim, k, max_tries_per_email=400):
    """K emails per change where the change decides the answer, and K controls of the same kind where it does not.

    Controls must have an offer as the right answer, so a learner that over-applies the change gets them wrong."""
    fleet, byid, market, snaps = sim['fleet'], sim['byid'], sim['market'], sim['snapshots']
    rows, report = [], {}
    for name, (start, end) in change_periods().items():
        days = [d for d in (start.replace(hour=0, minute=0) + timedelta(days=i) for i in range((end - start).days + 1))
                if d.weekday() < 5 and d.date().isoformat() in snaps]
        report[name] = {}
        for control in (False, True):
            got, tries = [], 0
            while len(got) < k and tries < k * max_tries_per_email:
                tries += 1
                crng = random.Random(f'{SEED}-change-{name}-{int(control)}-{tries}')
                day = crng.choice(days)
                t = day + timedelta(hours=crng.randint(7, 17), minutes=crng.randint(0, 59))
                if not start <= t < end:
                    continue
                trade, charterer, keep = sample_case(crng, name, control)
                cargo = T.make_cargo(crng, trade, t + timedelta(days=LEAD_DAYS))
                if keep is not None:
                    for _ in range(30):
                        if keep(cargo):
                            break
                        cargo = T.make_cargo(crng, trade, t + timedelta(days=LEAD_DAYS))
                    if not keep(cargo):
                        continue
                pos = snaps[day.date().isoformat()]
                fleet_now = [v for v in fleet if owned(v, t)]
                positions = {v['vessel_id']: {'open_port': pos[v['vessel_id']]['open_port'],
                                              'open_at': iso(max(ts(pos[v['vessel_id']]['open_at']), t))} for v in fleet_now}
                req, lab, label, _, cargo, ctx = make_request(crng, 'CHG-?', t, 'change_exam', trade, charterer, fleet_now,
                                                              positions, market, byid, cargo=cargo)
                decides = counterfactual(name, cargo, charterer, fleet_now, positions, ctx, t) != answer_of(label)
                if decides == control or (control and label['correct_action'] != 'offer'):
                    continue
                lab['change'] = name
                lab['control'] = control
                lab['deciding_changes'] = [n for n in active_changes(t)
                                           if counterfactual(n, cargo, charterer, fleet_now, positions, ctx, t) != answer_of(label)]
                got.append((req, lab))
            report[name]['control' if control else 'decides'] = len(got)
            report[name]['tries_control' if control else 'tries_decides'] = tries
            rows += got
    rows.sort(key=lambda r: (r[0]['received_at'], r[1]['change'], r[1]['control']))
    for i, (req, lab) in enumerate(rows, 1):
        req['request_id'] = lab['request_id'] = f'CHG-{i:04d}'
    report['alster_bay_sold'] = dict(decides=0, control=0, note='skipped: the sold ship just leaves the fleet table, no answer depends on it')
    return rows, report


def generate(out_dir):
    boost_info, boost = None, None
    if OPTS['parana_boost'] is not None:
        boost, sim, tried = calibrate_boost(OPTS['parana_boost'])
        boost_info = dict(target=OPTS['parana_boost'], chosen=boost, grid_tried=tried)
    else:
        sim = simulate()
    exams, exam_report = (change_exams(sim, OPTS['change_exams']) if OPTS['change_exams'] else (None, None))
    extra = dict(stream_counts=stream_counts(sim['records']), parana_boost=boost_info, change_exams=exam_report)
    write_all(out_dir, sim['fleet'], sim['records'], sim['fixtures'], sim['outside'], sim['rng'], exams=exams, extra=extra)


def operator_note(rng, lab, byid):
    """Historical decision log: the operator sometimes writes down why. Unwritten rules surface only here."""
    rules = lab['rules_applied']
    if lab['correct_action'] == 'decline':
        if lab['decline_reason'] == 'port_closed' and rng.random() < .5:
            return 'Port closed, not quoting.'
        return None
    if 'customer_refuses_ship' in rules and rng.random() < .4:
        return 'Not the Trader for Maghreb, they had cargo claims with her.'
    if 'customer_max_age_15' in rules and rng.random() < .3:
        return 'Anatolia age limit, younger ship.'
    if 'house_max_ballast' in rules and rng.random() < .3:
        return 'Too far to ballast, took the closer ship.'
    return None


def faithful_mode():
    """No extras and Paul's seed: write exactly what Paul's version 1 writes, manifest included."""
    return (OPTS['seed'] == PAUL_SEED and OPTS['parana_boost'] is None and not OPTS['change_exams']
            and not OPTS['silent_scrubber'])


def write_all(out_dir, fleet, records, fixtures, outside, rng, exams=None, extra=None):
    out = Path(out_dir)
    hist = records['history']
    splits = {
        'history/train': [r for r in hist if ts(r[0]['received_at']) < DEV_START],
        'history/dev': [r for r in hist if ts(r[0]['received_at']) >= DEV_START],
        'stream/stream': records['stream'],
        'probes/retention': records['history_probe'],
        'probes/weekly': records['stream_probe'],
    }
    if exams is not None:  # ext: change exams (exam only, never feedback): probes/change_{requests,labels}.jsonl
        splits['probes/change'] = exams
    for name, rows in splits.items():
        folder, stem = name.split('/')
        p = out / folder
        p.mkdir(parents=True, exist_ok=True)
        (p / f'{stem}_requests.jsonl').write_text(''.join(json.dumps(r[0], ensure_ascii=False) + '\n' for r in rows))
        (p / f'{stem}_labels.jsonl').write_text(''.join(json.dumps(r[1], ensure_ascii=False) + '\n' for r in rows))
    world = out / 'world'
    world.mkdir(parents=True, exist_ok=True)
    jdump(world / 'vessels.json', fleet)
    jl(world / 'documents.jsonl', documents(fleet))
    jl(world / 'news.jsonl', news(random.Random(f'{SEED}-news')))
    jdump(world / 'events.json', {k: ([iso(v[0]), v[1]] if isinstance(v, tuple) else iso(v)) for k, v in EVENTS.items()})
    jdump(world / 'port_allowances.json', ALLOWANCES)
    jl(world / 'fixtures_log.jsonl', fixtures)
    jl(world / 'outside_employment_log.jsonl', outside)
    jl(out / 'probes' / 'lexicon_probes.jsonl', lexicon_probes(random.Random(f'{SEED}-lex'), fleet))
    files = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
             for p in sorted(out.rglob('*')) if p.is_file() and p.name not in ('manifest.json', 'validation-report.json')}
    vend = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted((ROOT / 'vendor').rglob('*')) if p.is_file() and p.suffix in ('.py', '.json')}
    manifest = dict(version='course-1.0', seed=SEED, synthetic=True, practitioner_validated=False,
                    based_on='Argo synthetic v2 oracle and email templates (vendor/, unchanged copies)',
                    periods={'history_train': [iso(HIST_START), iso(DEV_START)], 'history_dev': [iso(DEV_START), iso(STREAM_START)],
                             'stream': [iso(STREAM_START), iso(STREAM_END)]},
                    counts={k: len(v) for k, v in splits.items()}, fixtures=len(fixtures), outside_employment=len(outside),
                    vendor_hashes=vend, files=files)
    if not faithful_mode():  # ext: our own manifest, so nobody mistakes this for Paul's data
        seed = OPTS['seed']
        manifest = dict(version='argo-ext-1.0' if seed == PAUL_SEED else f'argo-ext-1.0-seed{seed}', synthetic=True,
                        practitioner_validated=False, built_by="Argo team (Claude) from Paul's version 1 code",
                        forked_from="argo-sim version 1 (Paul, 19 Nov 2026), see sim-ext/NOTICE.md",
                        not_paul_v2=True, seed=seed, company_seed=COMPANY_SEED,
                        options=dict(OPTS), **{k: v for k, v in manifest.items() if k not in ('version', 'seed', 'synthetic',
                                                                                              'practitioner_validated')})
        manifest.update(extra or {})
    jdump(out / 'manifest.json', manifest)
    print(json.dumps({k: v for k, v in manifest.items() if k not in ('files', 'vendor_hashes')}, indent=1))


def jdump(p, v):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(v, indent=1, ensure_ascii=False) + '\n')


def jl(p, rows):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))


def main(argv=None):
    """Paul's form `generate_course.py [OUT_DIR]` still works; the options are the extension."""
    global SEED
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('out_pos', nargs='?', help="output folder (Paul's positional form)")
    ap.add_argument('--out', help='output folder (default: sim-ext/data)')
    ap.add_argument('--seed', type=int, default=PAUL_SEED, help='world seed: emails, positions, dates (the fleet stays the same)')
    ap.add_argument('--parana-boost', type=int, default=None, metavar='N',
                    help='aim for about N stream emails where the silent Parana no-scrubber rule decides the answer')
    ap.add_argument('--change-exams', type=int, default=0, metavar='K',
                    help='write probes/change_*.jsonl: K emails per change where it decides, plus K controls')
    ap.add_argument('--silent-scrubber', action='store_true', help='the operator corrects the Parana rule without a reason')
    a = ap.parse_args(argv)
    SEED = a.seed
    OPTS.update(seed=a.seed, parana_boost=a.parana_boost, change_exams=a.change_exams, silent_scrubber=a.silent_scrubber)
    generate(a.out or a.out_pos or ROOT / 'data')


if __name__ == '__main__':
    main()
