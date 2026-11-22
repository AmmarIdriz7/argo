"""Argo synthetic v2 calculation oracle.

Declared planning conventions (see README). Imports no Argo application code.
All times UTC. All money USD. Quantities in metric tonnes.
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).parent
UTC = timezone.utc
SEA_MARGIN = 0.05
TURN_HOURS = 12
BENCHMARK_COMM_PCT = 5.0
HOLIDAYS = {'2026-12-25', '2026-12-26', '2027-01-01'}
# weekday(): Monday 0 ... Sunday 6. Whole calendar days are excluded.
EXCLUDED_WEEKDAYS = {'SHINC': None, 'SHEX': {6}, 'SATSHEX': {5, 6}, 'FHEX': {4}}
CLASS_DA_FACTOR = {'handy': 1.0, 'supra': 1.2, 'ultra': 1.3}

PORTS = {p['locode']: p for p in json.loads((ROOT / 'reference' / 'ports.json').read_text())}
DIST = json.loads((ROOT / 'reference' / 'distances.json').read_text())['pairs']


def ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def iso(d):
    return d.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')


def leg(a, b):
    if a == b:
        return {'nm': 0, 'eca_nm': 0}
    return DIST[f'{a}>{b}']


def counts(t, terms):
    ex = EXCLUDED_WEEKDAYS[terms]
    if ex is None:
        return True
    return t.weekday() not in ex and t.strftime('%Y-%m-%d') not in HOLIDAYS


def cargo_work(start, qty, rate, terms):
    """Cargo work only on counting calendar days. Returns end, work days, excluded idle days."""
    remaining = qty / rate
    t, excluded = start, 0.0
    while remaining > 1e-12:
        midnight = datetime(t.year, t.month, t.day, tzinfo=UTC) + timedelta(days=1)
        seg = (midnight - t).total_seconds() / 86400
        if counts(t, terms):
            use = min(seg, remaining)
            t = t + timedelta(days=use)
            remaining -= use
        else:
            excluded += seg
            t = midnight
    return t, qty / rate, excluded


def intake(cargo, v):
    """Working intake: lowest of deadweight, draft-limited deadweight and cube."""
    dwcc = v['dwt'] - v['constants_t'] - v['planning_rob_t'] - v['fresh_water_t']
    limits = [PORTS[p]['max_draft_m'] for p in [cargo['load_port']] + cargo['discharge_ports']
              if PORTS[p]['max_draft_m'] is not None]
    lim = min(limits) if limits else None
    draft_dw = dwcc - (v['summer_draft_m'] - lim) * 100 * v['tpc'] if lim is not None and lim < v['summer_draft_m'] else dwcc
    cube = v['grain_cbm'] / cargo['stowage_factor_m3t']
    options = {'deadweight': dwcc, 'draft': draft_dw, 'cube': cube}
    binding = min(options, key=lambda k: (options[k], ['deadweight', 'draft', 'cube'].index(k)))
    return int(options[binding] // 1), binding


REQUIRED = ['quantity', 'load_port', 'discharge_ports', 'laycan_start', 'laycan_end', 'load_rate',
            'load_terms', 'discharge_rate', 'discharge_terms', 'total_comm_pct', 'stowage_factor_m3t']


def evaluate(cargo, v, pos, ctx):
    """One cargo state, one vessel, its position and the case context."""
    base = {'vessel_id': v['vessel_id']}
    if cargo.get('status') == 'withdrawn':
        return {**base, 'status': 'withdrawn', 'economics': None}
    missing = [k for k in REQUIRED if cargo.get(k) in (None, [])]
    if missing:
        return {**base, 'status': 'needs_input', 'missing': missing, 'economics': None}
    take, binding = intake(cargo, v)
    tol = (cargo.get('tolerance_pct') or 0) / 100
    qmin, qmax = cargo['quantity'] * (1 - tol), cargo['quantity'] * (1 + tol)
    if cargo.get('tolerance_option') == 'MOLCO':
        qmin = qmax = cargo['quantity'] * (1 + tol)  # charterers may declare the maximum
    reasons = []
    if take < qmin - 1e-9:
        reasons.append(f'intake_below_minimum:{binding}')
    # MOLOO: owners lift as much as fits within tolerance. MOLCO and exact: estimate on the nominal quantity.
    lifted = min(take, qmax) if cargo.get('tolerance_option') == 'MOLOO' else cargo['quantity']
    lp, dps = cargo['load_port'], cargo['discharge_ports']
    open_at = ts(pos['open_at'])
    b = leg(pos['open_port'], lp)
    sea = lambda nm, kn: nm / (kn * 24) * (1 + SEA_MARGIN)
    bd = sea(b['nm'], v['ballast_speed'])
    arrival = open_at + timedelta(days=bd)
    cancelling = ts(cargo['laycan_end'] + 'T23:59:59Z')
    if arrival > cancelling:
        reasons.append('misses_cancelling')
    if reasons:
        return {**base, 'status': 'excluded', 'reasons': reasons, 'intake_t': take, 'binding_constraint': binding,
                'arrival_load': iso(arrival), 'economics': None}

    legs = [{'from': pos['open_port'], 'to': lp, 'kind': 'ballast', 'days': bd, **b}]
    calls = []
    lc_start = ts(cargo['laycan_start'] + 'T00:00:00Z')
    laycan_wait = max(0.0, (lc_start - arrival).total_seconds() / 86400)
    t = max(arrival, lc_start)
    wait = cargo.get('load_wait_days', PORTS[lp]['congestion_days'])
    t += timedelta(days=wait + TURN_HOURS / 24)
    t, work, excl = cargo_work(t, lifted, cargo['load_rate'], cargo['load_terms'])
    calls.append({'port': lp, 'role': 'load', 'qty': lifted, 'work_days': work,
                  'idle_days': laycan_wait + wait + TURN_HOURS / 24 + excl, 'excluded_days': excl})
    prev = lp
    split = cargo.get('discharge_split') or [1 / len(dps)] * len(dps)
    for i, dp in enumerate(dps):
        l = leg(prev, dp)
        d = sea(l['nm'], v['laden_speed'])
        legs.append({'from': prev, 'to': dp, 'kind': 'laden', 'days': d, **l})
        t += timedelta(days=d)
        wait = (cargo.get('discharge_wait_days') or {}).get(dp, PORTS[dp]['congestion_days'])
        t += timedelta(days=wait + TURN_HOURS / 24)
        q = lifted * split[i]
        t, work, excl = cargo_work(t, q, cargo['discharge_rate'], cargo['discharge_terms'])
        calls.append({'port': dp, 'role': 'discharge', 'qty': q, 'work_days': work,
                      'idle_days': wait + TURN_HOURS / 24 + excl, 'excluded_days': excl})
        prev = dp
    days = (t - open_at).total_seconds() / 86400

    prices = ctx['fuel_prices']
    fuel = {'HSFO': 0.0, 'VLSFO': 0.0, 'LSMGO': 0.0}
    for g in legs:
        cons = v['ballast_cons'] if g['kind'] == 'ballast' else v['laden_cons']
        burn = g['days'] * cons
        if v['scrubber']:
            fuel['HSFO'] += burn
        else:
            share = g['eca_nm'] / g['nm'] if g['nm'] else 0
            fuel['LSMGO'] += burn * share
            fuel['VLSFO'] += burn * (1 - share)
    for c in calls:
        burn = c['work_days'] * v['port_work_cons'] + c['idle_days'] * v['port_idle_cons']
        p = PORTS[c['port']]
        grade = 'LSMGO' if (p['in_eca'] or p['eu']) else ('HSFO' if v['scrubber'] else 'VLSFO')
        fuel[grade] += burn
    fuel['LSMGO'] += days * v['aux_cons']
    bunker_cost = sum(fuel[g] * prices[g] for g in fuel)

    port_cost = 0.0
    for c in calls:
        override = ctx.get('port_cost_overrides', {}).get(f"{c['port']}|{v['vessel_id']}")
        port_cost += override if override is not None else ctx['port_allowances'][v['size_class']][c['port']]
    misc = ctx['misc_cost_usd']
    voyage_costs = bunker_cost + port_cost + misc
    comm = cargo['total_comm_pct'] / 100
    net_qty = lifted * (1 - comm)
    net_hire = v['hire_gross'] * (1 - v['tc_comm_pct'] / 100)
    hire_cost = net_hire * days
    cve = v['cve_per_30d'] * days / 30
    bench_gross = ctx['tc_benchmarks'][v['size_class']][f"{PORTS[pos['open_port']]['region']}>{PORTS[dps[-1]]['region']}"]
    bench_net = bench_gross * (1 - BENCHMARK_COMM_PCT / 100)
    e = {'ballast_nm': b['nm'], 'laden_nm': sum(g['nm'] for g in legs[1:]),
         'eca_nm': sum(g['eca_nm'] for g in legs),
         'ballast_days': bd, 'laden_days': sum(g['days'] for g in legs[1:]),
         'laycan_wait_days': laycan_wait,
         'port_work_days': sum(c['work_days'] for c in calls),
         'port_idle_days': sum(c['idle_days'] for c in calls),
         'excluded_calendar_days': sum(c['excluded_days'] for c in calls),
         'days': days, 'lifted_t': lifted,
         'hsfo_t': fuel['HSFO'], 'vlsfo_t': fuel['VLSFO'], 'lsmgo_t': fuel['LSMGO'],
         'bunker_cost_usd': bunker_cost, 'port_cost_usd': port_cost, 'misc_cost_usd': misc,
         'voyage_cost_usd': voyage_costs, 'net_hire_usd_day': net_hire, 'hire_cost_usd': hire_cost,
         'cve_usd': cve,
         'break_even_freight_no_hire': voyage_costs / net_qty,
         'break_even_freight_with_hire': (voyage_costs + hire_cost + cve) / net_qty,
         'benchmark_tc_gross_usd_day': bench_gross,
         'freight_to_match_benchmark': (voyage_costs + bench_net * days) / net_qty}
    if cargo.get('freight') is not None:
        gross = lifted * cargo['freight']
        contribution = gross * (1 - comm) - voyage_costs
        e.update({'gross_freight_usd': gross, 'commission_usd': gross * comm,
                  'contribution_usd': contribution, 'tce_usd_day': contribution / days,
                  'result_after_hire_usd': contribution - hire_cost - cve,
                  'beats_benchmark': contribution / days > bench_net})
    return {**base, 'status': 'feasible', 'intake_t': take, 'binding_constraint': binding,
            'arrival_load': iso(arrival), 'completion': iso(t), 'economics': e}


def rank(evals, has_freight):
    ok = [x for x in evals if x['status'] == 'feasible']
    if has_freight:
        by_result = sorted(ok, key=lambda x: -x['economics']['result_after_hire_usd'])
        by_tce = sorted(ok, key=lambda x: -x['economics']['tce_usd_day'])
        return {'basis': 'result_after_hire', 'ranking': [x['vessel_id'] for x in by_result],
                'ranking_by_tce': [x['vessel_id'] for x in by_tce]}
    by_be = sorted(ok, key=lambda x: x['economics']['break_even_freight_with_hire'])
    return {'basis': 'break_even_freight_with_hire', 'ranking': [x['vessel_id'] for x in by_be], 'ranking_by_tce': None}
