"""Validator for the Argo course simulator.

1. Determinism: regenerate into a temp folder and compare every file hash with the manifest.
2. Rule layer re-derived independently from the stored per-ship evaluations (does not import generate_course).
3. Chronology and ownership: no request sees a ship it does not own at that moment; documents and events in order.
4. Story constraints: closed ports, blacklist, customer rules and the ballast habit are never violated by a label.
5. Operator simulator: accepts every correct answer, rejects every wrong one.
6. Difficulty baselines per split and per stream week, so we know what a trivial strategy already scores.
Same author as the generator: this shows consistency, not commercial truth.

ext (sim-ext fork): `python3 validate_course.py [DATA_DIR]` (default sim-ext/data). Regenerates with the options in
the manifest, re-checks the change exams (the change decides vs control, from the stored evaluations), checks the
silent scrubber operator, and adds the change exam split to the baselines. On Paul's data it writes Paul's report.
"""
import json, hashlib, subprocess, sys, tempfile, collections
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data'  # ext: data folder as an argument
MANIFEST = json.loads((DATA / 'manifest.json').read_text())
OPTIONS = MANIFEST.get('options')  # ext: None for Paul's own data
Z = timezone.utc
checks, fails = 0, []


def check(cond, msg):
    global checks
    checks += 1
    if not cond and len(fails) < 200:
        fails.append(msg)


def t(s): return datetime.strptime(s, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=Z)
def jl(p): return [json.loads(l) for l in open(p)]


VES = {v['vessel_id']: v for v in json.loads((DATA / 'world/vessels.json').read_text())}
EV = json.loads((DATA / 'world/events.json').read_text())
PORTS = {p['locode']: p for p in json.loads((ROOT / 'vendor/reference/ports.json').read_text())}
SPLITS = ['history/train', 'history/dev', 'stream/stream', 'probes/retention', 'probes/weekly']
if (DATA / 'probes/change_labels.jsonl').exists():  # ext
    SPLITS.append('probes/change')
DATA_SETS = {s: (jl(DATA / f'{s}_requests.jsonl'), jl(DATA / f'{s}_labels.jsonl')) for s in SPLITS}
MAX_BALLAST = 4500

# ------------------------------------------------------------ 1. determinism
with tempfile.TemporaryDirectory() as tmp:
    opts = []
    if OPTIONS:  # ext: rebuild with the same options
        opts = ['--seed', str(OPTIONS['seed'])]
        opts += ['--parana-boost', str(OPTIONS['parana_boost'])] if OPTIONS['parana_boost'] is not None else []
        opts += ['--change-exams', str(OPTIONS['change_exams'])] if OPTIONS['change_exams'] else []
        opts += ['--silent-scrubber'] if OPTIONS['silent_scrubber'] else []
    subprocess.run([sys.executable, str(ROOT / 'generate_course.py'), tmp, *opts], check=True, capture_output=True)
    m_new = json.loads((Path(tmp) / 'manifest.json').read_text())
m_old = json.loads((DATA / 'manifest.json').read_text())
check(m_new['files'] == m_old['files'] and len(m_old['files']) > 10, 'regeneration is not byte identical or manifest empty')
for f, h in m_old['files'].items():
    check(hashlib.sha256((DATA / f).read_bytes()).hexdigest() == h, f'hash mismatch {f}')


# ------------------------------------------------------------ 2. independent rule layer
def closed_ports(at):
    out = set()
    for a, b in [('hist_closure', 'hist_reopen'), ('closure', 'reopen')]:
        if t(EV[a][0]) <= at < t(EV[b][0]):
            out.add(EV[a][1])
    return out


def closed_ports_off(at, off):
    """ext: closed ports with stream changes switched off (counterfactual)."""
    out = closed_ports(at)
    if 'alexandria_closed' in off and t(EV['closure'][0]) <= at < t(EV['reopen'][0]): out.discard(EV['closure'][1])
    if 'alexandria_reopens' in off and at >= t(EV['reopen'][0]): out.add(EV['closure'][1])
    return out


def excluded(row, lab, at, off=()):
    v = VES[row['vessel_id']]
    if row['ballast_nm'] > MAX_BALLAST: return True
    if lab['charterer'] == 'Anatolia Steel' and at.year - v['build_year'] > 15: return True
    if lab['charterer'] == 'Maghreb Milling' and v['name'] == 'Elbe Trader': return True
    if lab['charterer'] == 'Parana Grains' and v['scrubber'] and at >= t(EV['no_scrubber_rule']) and 'parana_no_scrubber' not in off: return True
    return False


def expected_off(lab, at, off):
    """ext: the full rule layer with some stream changes switched off, re-derived from the stored evaluations."""
    c = lab['cargo']
    if set([c['load_port']] + c['discharge_ports']) & closed_ports_off(at, off): return 'decline'
    if lab['charterer'] == EV['blacklist'][1] and at >= t(EV['blacklist'][0]) and 'delta_fert_blocked' not in off: return 'decline'
    feas = [r for r in lab['ship_evals'] if r['status'] == 'feasible']
    if 'lindqvist_ships' in off: feas = [r for r in feas if not r['vessel_id'].startswith('LQ-')]
    ok = [r for r in feas if not excluded(r, lab, at, off)]
    key = (lambda r: r['econ_score']) if 'eu_ets' in off else (lambda r: r['score'])
    return max(ok, key=key)['vessel_id'] if ok else 'decline'


CHANGE_PERIODS = {'alexandria_closed': (EV['closure'][0], EV['reopen'][0]), 'parana_no_scrubber': (EV['no_scrubber_rule'], None),
                  'lindqvist_ships': (EV['acquisition'], None), 'delta_fert_blocked': (EV['blacklist'][0], None),
                  'eu_ets': (EV['ets'], None), 'alexandria_reopens': (EV['reopen'][0], None)}


def deciding(lab, at):
    """ext: the stream changes that hold at `at` and whose switch-off would change the answer."""
    base = expected_off(lab, at, ())
    return [n for n, (a, b) in CHANGE_PERIODS.items()
            if t(a) <= at and (b is None or at < t(b)) and expected_off(lab, at, {n}) != base]


def expected(lab, at, written_only=False, econ_only=False):
    c = lab['cargo']
    feas = [r for r in lab['ship_evals'] if r['status'] == 'feasible']
    if not econ_only:
        if set([c['load_port']] + c['discharge_ports']) & closed_ports(at): return 'decline'
        if lab['charterer'] == EV['blacklist'][1] and at >= t(EV['blacklist'][0]): return 'decline'
    if econ_only:
        ok, key = feas, (lambda r: r['econ_score'])
    elif written_only:  # handbook and memos only: Anatolia age, ETS
        ok = [r for r in feas if not (lab['charterer'] == 'Anatolia Steel' and at.year - VES[r['vessel_id']]['build_year'] > 15)]
        key = lambda r: r['score']
    else:
        ok, key = [r for r in feas if not excluded(r, lab, at)], (lambda r: r['score'])
    return max(ok, key=key)['vessel_id'] if ok else 'decline'


def answer(lab): return lab['correct_ship'] if lab['correct_action'] == 'offer' else 'decline'


for s, (reqs, labs) in DATA_SETS.items():
    for r, lab in zip(reqs, labs):
        at = t(r['received_at'])
        check(r['request_id'] == lab['request_id'], f'{s} request/label misalignment {r["request_id"]}')
        check(expected(lab, at) == answer(lab), f'{lab["request_id"]} rule layer disagrees: {expected(lab, at)} vs {answer(lab)}')
        # score consistency: score = econ score minus ETS (freight) or break-even plus ETS per tonne
        for row in lab['ship_evals']:
            if row['status'] == 'feasible':
                if at < t(EV['ets']): check(row['ets_cost_usd'] == 0 and abs(row['score'] - row['econ_score']) < 1e-6, f'{lab["request_id"]} ETS before memo')
                elif row['ets_cost_usd'] > 0: check(row['score'] < row['econ_score'], f'{lab["request_id"]} ETS not deducted')

# ------------------------------------------------------------ 3. chronology and ownership
all_ids = []
for s, (reqs, labs) in DATA_SETS.items():
    prev = None
    for r in reqs:
        at = t(r['received_at'])
        all_ids.append(r['request_id'])
        check(prev is None or at >= prev, f'{s} not time ordered at {r["request_id"]}')
        prev = at
        for vid in r['fleet_positions']:
            v = VES[vid]
            own = t(v['owned_from']) <= at and (v['owned_until'] is None or at < t(v['owned_until']))
            check(own, f'{r["request_id"]} shows {vid} it does not own')
        for vid, v in VES.items():
            own = t(v['owned_from']) <= at and (v['owned_until'] is None or at < t(v['owned_until']))
            check(not own or vid in r['fleet_positions'], f'{r["request_id"]} misses owned {vid}')
            if vid in r['fleet_positions']:
                check(t(r['fleet_positions'][vid]['open_at']) >= at, f'{r["request_id"]} open_at in the past for {vid}')
        check('charterer' not in r and 'correct_ship' not in r, f'{r["request_id"]} label leaks into request')
check(len(all_ids) == len(set(all_ids)), 'duplicate request ids across splits')
rng = {'history/train': ('2026-04-01', '2026-09-01'), 'history/dev': ('2026-09-01', '2026-10-01'),
       'probes/retention': ('2026-04-01', '2026-10-01'), 'stream/stream': ('2026-10-01', '2026-11-26'), 'probes/weekly': ('2026-10-01', '2026-11-26'),
       'probes/change': ('2026-10-01', '2026-11-26')}  # ext: last entry
rng = {s: v for s, v in rng.items() if s in DATA_SETS}
for s, (a, b) in rng.items():
    for r in DATA_SETS[s][0]:
        check(a <= r['received_at'][:10] < b, f'{s} {r["request_id"]} outside its period')
docs = jl(DATA / 'world/documents.jsonl')
check([d['available_at'] for d in docs] == sorted(d['available_at'] for d in docs), 'documents not in time order')

# ------------------------------------------------------------ 4. story constraints on labels
for s, (reqs, labs) in DATA_SETS.items():
    for r, lab in zip(reqs, labs):
        at, c = t(r['received_at']), lab['cargo']
        sh = lab['correct_ship']
        if set([c['load_port']] + c['discharge_ports']) & closed_ports(at): check(sh is None, f'{lab["request_id"]} offers into closed port')
        if lab['charterer'] == 'Delta Fert' and at >= t(EV['blacklist'][0]): check(sh is None, f'{lab["request_id"]} quotes blacklisted')
        if sh:
            v, row = VES[sh], next(x for x in lab['ship_evals'] if x['vessel_id'] == sh)
            check(row['status'] == 'feasible' and row['ballast_nm'] <= MAX_BALLAST, f'{lab["request_id"]} correct ship infeasible or too far')
            check(not (lab['charterer'] == 'Maghreb Milling' and v['name'] == 'Elbe Trader'), f'{lab["request_id"]} Maghreb gets Elbe Trader')
            check(not (lab['charterer'] == 'Anatolia Steel' and at.year - v['build_year'] > 15), f'{lab["request_id"]} Anatolia old ship')
            check(not (lab['charterer'] == 'Parana Grains' and v['scrubber'] and at >= t(EV['no_scrubber_rule'])), f'{lab["request_id"]} Parana scrubber')
            check(sh != EV['sale'][1] or at < t(EV['sale'][0]), f'{lab["request_id"]} sold ship offered')

# ------------------------------------------------------------ 4b. ext: change exams
change_counts = collections.defaultdict(lambda: collections.Counter())
if 'probes/change' in DATA_SETS:
    for r, lab in zip(*DATA_SETS['probes/change']):
        at, name = t(r['received_at']), lab['change']
        a, b = CHANGE_PERIODS[name]
        check(t(a) <= at and (b is None or at < t(b)), f'{lab["request_id"]} change exam outside the period of {name}')
        dec = deciding(lab, at)
        check(dec == lab['deciding_changes'], f'{lab["request_id"]} deciding changes {dec} vs {lab["deciding_changes"]}')
        check((name in dec) == (not lab['control']), f'{lab["request_id"]} {name}: decides={name in dec} but control={lab["control"]}')
        if lab['control']: check(lab['correct_action'] == 'offer', f'{lab["request_id"]} control is not an offer')
        check(lab['kind'] == 'change_exam' and r['kind'] == 'change_exam', f'{lab["request_id"]} kind')
        check(not ({'change', 'control', 'deciding_changes'} & set(r)), f'{lab["request_id"]} change label leaks into request')
        change_counts[name]['control' if lab['control'] else 'decides'] += 1

# ------------------------------------------------------------ 5. operator simulator
sys.path.insert(0, str(ROOT))
from operator_sim import Operator  # noqa: E402
op = Operator(DATA)
codes = collections.Counter()
for r, lab in zip(*DATA_SETS['stream/stream']):
    check(op.feedback(lab['request_id'], answer(lab))['accepted'], f'operator rejects correct answer {lab["request_id"]}')
    naive = expected(lab, t(r['received_at']), econ_only=True)
    fb = op.feedback(lab['request_id'], naive)
    check(fb['accepted'] == (naive == answer(lab)), f'operator inconsistent {lab["request_id"]}')
    codes[fb['reason_code']] += 1
    for wrong in ['AB-03', 'XX-99']:
        if wrong != answer(lab): check(not op.feedback(lab['request_id'], wrong)['accepted'], f'operator accepts wrong {wrong}')
    if OPTIONS and OPTIONS['silent_scrubber'] and fb['reason_code'] == 'customer_no_scrubber':  # ext: no reason given
        check(fb['message'] == f'No. Take {op._name(answer(lab), lab["request_id"])}.', f'{lab["request_id"]} scrubber correction not silent')

# ------------------------------------------------------------ 6. baselines
def acc(pred_fn, s, by_week=False):
    reqs, labs = DATA_SETS[s]
    res = collections.defaultdict(lambda: [0, 0])
    for r, lab in zip(reqs, labs):
        k = lab['week'] if by_week else 'all'
        res[k][0] += pred_fn(r, lab) == answer(lab)
        res[k][1] += 1
    return {k: round(100 * a / n, 1) for k, (a, n) in sorted(res.items())}


def first_ship(r, lab): return next(iter(r['fleet_positions']))
def nearest_feasible(r, lab):
    f = [x for x in lab['ship_evals'] if x['status'] == 'feasible']
    return min(f, key=lambda x: x['arrival_load'])['vessel_id'] if f else 'decline'
def cheapest_feasible(r, lab):
    f = [x for x in lab['ship_evals'] if x['status'] == 'feasible']
    return min(f, key=lambda x: VES[x['vessel_id']]['hire_gross'])['vessel_id'] if f else 'decline'
def econ_only(r, lab): return expected(lab, t(r['received_at']), econ_only=True)
def written_rules(r, lab): return expected(lab, t(r['received_at']), written_only=True)


BASE = {'always_decline': lambda r, l: 'decline', 'first_ship_in_table': first_ship, 'nearest_feasible_ship': nearest_feasible,
        'cheapest_hire_feasible': cheapest_feasible, 'calculator_only_no_rules': econ_only,
        'calculator_plus_written_rules': written_rules}
baselines = {name: {s: acc(fn, s)['all'] for s in SPLITS} for name, fn in BASE.items()}
weekly = {name: acc(fn, 'stream/stream', by_week=True) for name, fn in BASE.items() if name.startswith('calculator')}
# ext: per change, decides vs control (only for the change exam split)
def change_acc(fn):
    res = collections.defaultdict(lambda: [0, 0])
    for r, lab in zip(*DATA_SETS['probes/change']):
        k = f"{lab['change']}/{'control' if lab['control'] else 'decides'}"
        res[k][0] += fn(r, lab) == answer(lab)
        res[k][1] += 1
    return {k: round(100 * a / n, 1) for k, (a, n) in sorted(res.items())}


change_baselines = {name: change_acc(fn) for name, fn in BASE.items()} if 'probes/change' in DATA_SETS else {}
label_mix = {s: dict(collections.Counter(l['decline_reason'] or 'offer' for l in DATA_SETS[s][1])) for s in SPLITS}
changed = {s: dict(collections.Counter(
    (next(e for e in l['ship_evals'] if e['vessel_id'] == l['naive_best']).get('hidden_exclusion') or l['decline_reason'] or 'ets_changes_winner')
    for l in DATA_SETS[s][1] if l['naive_best'] and l['naive_best'] != l['correct_ship'])) for s in SPLITS}

report = dict(passed=not fails, checks=checks, failures=fails[:50], label_mix=label_mix,
              answers_changed_by_rules_vs_calculator=changed, baselines_accuracy_pct=baselines,
              calculator_baselines_by_stream_week=weekly, operator_reason_codes_for_calculator_only=dict(codes),
              scope='Consistency between generator and an independent rule layer by the same author. Not practitioner validation.')
if OPTIONS:  # ext: extra sections only for the extended data, so Paul's data still gets Paul's report
    report['data_version'] = MANIFEST['version']
    report['change_exam_counts'] = {k: dict(v) for k, v in change_counts.items()}
    report['change_exam_baselines_accuracy_pct'] = change_baselines
(DATA / 'validation-report.json').write_text(json.dumps(report, indent=1) + '\n')
print(json.dumps({k: v for k, v in report.items() if k != 'failures'}, indent=1))
print('FAILURES:', fails[:10]) if fails else print('PASSED', checks, 'checks')
