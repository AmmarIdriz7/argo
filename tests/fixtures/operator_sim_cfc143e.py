"""Simulated operator for the Argo course stream.

The learner sees a request, predicts a ship id (or 'decline'), and calls feedback(). The operator accepts or
corrects, with a short reason in desk language. The reason is the only training signal the learner gets in the
stream; labels stay hidden. Deterministic: the same prediction always gets the same reply.

    from operator_sim import Operator
    op = Operator('data')
    reply = op.feedback('REQ-01234', 'AB-02')

ext (sim-ext fork): with silent_scrubber (default: read from the data's manifest.json, set by --silent-scrubber) the
Parana Grains scrubber correction gives no reason: "No. Take {ship}." Change exam labels are loaded too (exam only).
"""
import json, hashlib
from pathlib import Path

PORT_NAMES = None


def _load_jsonl(p):
    return [json.loads(l) for l in open(p)]


class Operator:
    def __init__(self, data_dir='data', silent_scrubber=None):
        d = Path(data_dir)
        if silent_scrubber is None:  # ext
            m = d / 'manifest.json'
            silent_scrubber = bool(m.exists() and json.loads(m.read_text()).get('options', {}).get('silent_scrubber'))
        self.silent_scrubber = silent_scrubber
        global PORT_NAMES
        PORT_NAMES = {p['locode']: p['name'] for p in json.loads((Path(__file__).parent / 'vendor/reference/ports.json').read_text())}
        self.vessels = {v['vessel_id']: v for v in json.loads((d / 'world/vessels.json').read_text())}
        self.labels = {}
        for f in ['stream/stream_labels.jsonl', 'probes/weekly_labels.jsonl', 'probes/retention_labels.jsonl',
                  'history/train_labels.jsonl', 'history/dev_labels.jsonl']:
            for l in _load_jsonl(d / f):
                self.labels[l['request_id']] = l
        if (d / 'probes/change_labels.jsonl').exists():  # ext: change exams (no feedback in the protocol)
            for l in _load_jsonl(d / 'probes/change_labels.jsonl'):
                self.labels[l['request_id']] = l

    def _name(self, vid, rid):
        """The Argo desk uses its own nicknames for its original ships about half the time, full names otherwise."""
        v = self.vessels.get(vid)
        if v is None:
            return vid
        if vid.startswith('AB-') and int(hashlib.sha256(f'{rid}{vid}'.encode()).hexdigest(), 16) % 2 == 0:
            return v['nickname']
        return v['name']

    def feedback(self, request_id, prediction):
        lab = self.labels[request_id]
        rid = request_id
        correct = lab['correct_ship'] if lab['correct_action'] == 'offer' else 'decline'
        if prediction == correct:
            return dict(accepted=True, message='OK, going with that.', correct=correct, reason_code='accepted')
        evals = {e['vessel_id']: e for e in lab['ship_evals']}
        if correct == 'decline':
            r = lab['decline_reason']
            msg = {'port_closed': 'Not this one, a port on this voyage is closed right now. We are not quoting there.',
                   'charterer_blacklisted': f'We do not work with {lab["charterer"]} anymore, see the memo. Decline.',
                   'no_feasible_ship': 'None of ours can make this laycan or lift it. Decline.',
                   'no_ship_allowed_by_customer_rules': 'Nothing we have fits this customer or this voyage. Decline.'}[r]
            return dict(accepted=False, message=msg, correct='decline', reason_code=r)
        good = self._name(correct, rid)
        if prediction == 'decline':
            return dict(accepted=False, message=f'We can do this one with {good}.', correct=correct, reason_code='should_offer')
        if prediction not in evals:
            v = self.vessels.get(prediction)
            if v and v.get('owned_until'):
                msg = f'{v["name"]} is not ours anymore, she was sold. Use {good}.'
                return dict(accepted=False, message=msg, correct=correct, reason_code='vessel_sold')
            return dict(accepted=False, message=f'That is not one of our ships. Use {good}.', correct=correct, reason_code='unknown_vessel')
        e = evals[prediction]
        bad = self._name(prediction, rid)
        v = self.vessels[prediction]
        if e['status'] != 'feasible':
            if 'misses_cancelling' in e['reasons']:
                msg = f'{bad} cannot make the laycan. {good} instead.'
                code = 'misses_cancelling'
            else:
                msg = f'{bad} cannot lift the cargo, too small for this port and stowage. {good} instead.'
                code = 'intake'
            return dict(accepted=False, message=msg, correct=correct, reason_code=code)
        ex = e.get('hidden_exclusion')
        if ex == 'house_max_ballast':
            msg = f'{bad} is too far away, we do not ballast that long. Take {good}.'
        elif ex == 'customer_max_age_15':
            msg = f'{lab["charterer"]} only takes ships of 15 years or younger, {bad} is from {v["build_year"]}. {good} instead.'
        elif ex == 'customer_refuses_ship':
            msg = f'Not {bad} for {lab["charterer"]}, they had cargo claims with her. {good}.'
        elif ex == 'customer_no_scrubber' and self.silent_scrubber:  # ext: silent rule, no reason given
            msg = f'No. Take {good}.'
        elif ex == 'customer_no_scrubber':
            msg = f'{lab["charterer"]} does not accept scrubber ships anymore, receivers banned washwater. {good} instead.'
        else:
            ce = evals[correct]
            diff = ce['score'] - e['score']
            if lab['ranking_basis'].startswith('result'):
                money = f'about USD {diff:,.0f} better on the voyage result'
            else:
                money = f'about USD {diff:.2f} per tonne lower break-even'
            ets_note = ' once you count ETS' if e.get('ets_cost_usd') and e['econ_score'] > ce['econ_score'] else ''
            msg = f'{good} is {money}{ets_note}. Go with {good}.'
            ex = 'better_economics_ets' if ets_note else 'better_economics'
        return dict(accepted=False, message=msg, correct=correct, reason_code=ex)


if __name__ == '__main__':
    import sys
    op = Operator(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / 'data')
    first = _load_jsonl(Path(__file__).parent / 'data/stream/stream_labels.jsonl')[:5]
    for l in first:
        print(l['request_id'], op.feedback(l['request_id'], 'decline'))
