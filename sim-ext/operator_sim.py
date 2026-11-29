"""Simulated operator for the Argo course stream.

The learner sees a request, predicts a ship id (or 'decline'), and calls feedback(). The operator accepts or
corrects, with a short reason in desk language. The reason is the only training signal the learner gets in the
stream; labels stay hidden. Deterministic: the same prediction always gets the same reply.

    from operator_sim import Operator
    op = Operator('data')
    reply = op.feedback('REQ-01234', 'AB-02')

ext (sim-ext fork): with silent_scrubber (default: read from the data's manifest.json, set by --silent-scrubber) the
Parana Grains scrubber correction gives no reason: "No. Take {ship}." Change exam labels are loaded too (exam only).

Fresh start (docs/plans/fresh-start-27nov.md 6.2): the option `explain` makes every correction that carries a rule
say the rule in one fixed sentence. explain=False (default): the old replies, nothing changes. explain=True: the
sentence starts with a key that says what the rule is about ("Customer rule for X:", "Port rule for X:",
"House rule:"). explain="plain": the same sentences without the key, as a person answering this one email. With
explain the ship names are always the full names, no money number is given, and the scrubber rule is not silent.
The reason codes are the same in every mode.

Reopened port (29 Nov, PLAN_CENTRAL.md change 4, explain only): a wrong "no ship" on an email that a ship can do,
to a port whose closure ended before the email came, says that the port is open again: "Port rule for Alexandria:
the port has reopened. We can do this one with X." (plain: "Alexandria has reopened. We can do this one with X.").
So the closed-port note on the port card can end. The reason code stays should_offer.
"""
import json, hashlib
from pathlib import Path

PORT_NAMES = None
MAX_BALLAST_NM = 4500  # the house ballast limit (a copy of the number in generate_course.py, not imported)


def _load_jsonl(p):
    return [json.loads(l) for l in open(p)]


class Operator:
    def __init__(self, data_dir='data', silent_scrubber=None, explain=False):
        d = Path(data_dir)
        if explain not in (False, True, 'plain'):
            raise ValueError("explain must be False, True or 'plain'")
        self.explain = explain
        self.closures = []  # explain only: (from, until or None, port) of every port closure of the world
        if explain:
            silent_scrubber = False  # with reasons, the scrubber rule is said like every other rule
            ev = json.loads((d / 'world/events.json').read_text())
            for a, b in (('hist_closure', 'hist_reopen'), ('closure', 'reopen')):
                if a in ev:
                    self.closures.append((ev[a][0], ev[b][0] if b in ev else None, ev[a][1]))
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

    # ------------------------------------------------------------------ explain (fresh start)
    def _full(self, vid):
        """The full ship name, never the nickname."""
        v = self.vessels.get(vid)
        return v['name'] if v else vid

    def _closed_port(self, lab):
        """The name of the cargo port that is closed when this email arrives (from the world's closure windows)."""
        at = lab['received_at']
        ports = [lab['cargo']['load_port'], *lab['cargo']['discharge_ports']]
        for start, end, port in self.closures:
            if port in ports and start <= at and (end is None or at < end):
                return PORT_NAMES.get(port, port)
        return None

    def _reopened_port(self, lab):
        """The name of the cargo port whose closure ended before this email arrived (the last one to reopen, when
        there are two), or None."""
        at = lab['received_at']
        ports = [lab['cargo']['load_port'], *lab['cargo']['discharge_ports']]
        ended = sorted((end, port) for start, end, port in self.closures if port in ports and end is not None and end <= at)
        return PORT_NAMES.get(ended[-1][1], ended[-1][1]) if ended else None

    def _keyed(self, key, sentence):
        """One rule sentence. explain=True: with the key in front. explain='plain': the sentence alone."""
        if self.explain == 'plain':
            return sentence[0].upper() + sentence[1:]
        return f'{key}: {sentence}'

    def _rule_sentence(self, ex, lab, bad):
        """The fixed sentence of one hidden exclusion (`bad` = full name of the refused ship), or None."""
        cust = f'Customer rule for {lab["charterer"]}'
        if ex == 'house_max_ballast':
            return self._keyed('House rule', f'we do not ballast more than {MAX_BALLAST_NM:,} nm.')
        if ex == 'customer_max_age_15':
            return self._keyed(cust, 'they only take ships of 15 years or younger.')
        if ex == 'customer_refuses_ship':
            return self._keyed(cust, f'they do not take {bad}.')
        if ex == 'customer_no_scrubber':
            return self._keyed(cust, 'they do not accept ships with a scrubber.')
        return None

    def _feedback_explain(self, lab, prediction, correct):
        """The replies with reasons. Same accept/correct pattern, same right answer and same reason codes as the
        old replies; only the sentences differ."""
        evals = {e['vessel_id']: e for e in lab['ship_evals']}
        if correct == 'decline':
            r = lab['decline_reason']
            if r == 'port_closed':
                port = self._closed_port(lab)
                if port is None:
                    msg = 'A port on this voyage is closed, we do not quote there.'
                elif self.explain == 'plain':
                    msg = f'{port} is closed, we do not quote there.'
                else:
                    msg = f'Port rule for {port}: the port is closed, we do not quote there.'
            elif r == 'charterer_blacklisted':
                msg = self._keyed(f'Customer rule for {lab["charterer"]}', 'we do not quote their cargoes.')
            elif r == 'no_ship_allowed_by_customer_rules':
                said = []  # the rule of every feasible ship that a rule refuses, each sentence once
                for e in lab['ship_evals']:
                    if e['status'] != 'feasible':
                        continue
                    s = self._rule_sentence(e.get('hidden_exclusion'), lab, self._full(e['vessel_id']))
                    if s and s not in said:
                        said.append(s)
                msg = ' '.join([*said, 'No ship for this one.'])
            else:
                msg = 'None of ours can make this laycan or lift it. No ship for this one.'
            return dict(accepted=False, message=msg, correct='decline', reason_code=r)
        good = self._full(correct)
        if prediction == 'decline':
            msg = f'We can do this one with {good}.'
            port = self._reopened_port(lab)  # the port is open again: say so, so the closed-port note can end
            if port and self.explain == 'plain':
                msg = f'{port} has reopened. {msg}'
            elif port:
                msg = f'Port rule for {port}: the port has reopened. {msg}'
            return dict(accepted=False, message=msg, correct=correct, reason_code='should_offer')
        bad = self._full(prediction)
        if prediction not in evals:
            v = self.vessels.get(prediction)
            if v and v.get('owned_until'):
                return dict(accepted=False, message=f'{bad} is not ours anymore, she was sold. Take {good}.',
                            correct=correct, reason_code='vessel_sold')
            return dict(accepted=False, message=f'That is not one of our ships. Take {good}.', correct=correct,
                        reason_code='unknown_vessel')
        e = evals[prediction]
        if e['status'] != 'feasible':
            if 'misses_cancelling' in e['reasons']:
                return dict(accepted=False, message=f'{bad} cannot make the laycan. Take {good}.', correct=correct,
                            reason_code='misses_cancelling')
            return dict(accepted=False, message=f'{bad} cannot lift the cargo. Take {good}.', correct=correct,
                        reason_code='intake')
        ex = e.get('hidden_exclusion')
        s = self._rule_sentence(ex, lab, bad)
        if s:
            return dict(accepted=False, message=f'{s} Take {good}.', correct=correct, reason_code=ex)
        ce = evals[correct]  # no rule: the other ship earns more (no money number is said)
        ets = e.get('ets_cost_usd') and e['econ_score'] > ce['econ_score']
        return dict(accepted=False, message=f'{good} earns more. Go with {good}.', correct=correct,
                    reason_code='better_economics_ets' if ets else 'better_economics')

    def feedback(self, request_id, prediction):
        lab = self.labels[request_id]
        rid = request_id
        correct = lab['correct_ship'] if lab['correct_action'] == 'offer' else 'decline'
        if prediction == correct:
            return dict(accepted=True, message='OK, going with that.', correct=correct, reason_code='accepted')
        if self.explain:
            return self._feedback_explain(lab, prediction, correct)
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
