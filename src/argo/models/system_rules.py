"""V4a-rules: Argo's own notebook, with rules that code can check (docs/plans/delta-plan.md, step 3).

V3-hand-filter showed that rules in the notebook work once code applies them, but people wrote those notes. Here
Argo writes them itself. Nothing is written by hand, and nothing names a real port, customer or ship in the code.

What goes into the notebook:

1. News, memos and the operator's corrections, as in V4a (librarian and router).
2. The handbook's own rule sentences ("Anatolia Steel only accepts ships of 15 years or younger"), copied as notes,
   so the same code that reads memos reads them too.
3. Learned rules (argo.context.rule_learner). Every decision of the operator is evidence: the old emails of the
   history at the start, then each reply in the stream. When he took a ship below line A, the rows above were
   refused. If no note explains a refused row, the learner counts it for its candidate rules, and after 2 emails
   that agree it writes the rule as a note: "Parana Grains takes no scrubber ships ...". The operator's words are
   used when he gives a reason ("Not the Trader for ...", "we do not ballast that long").

What is taken out again: when the operator takes a ship that a note speaks against (it removed that ship, or it
said "no ship"), that note is retired. So a wrong rule costs one email, and a rule that ended is dropped.

Before the model is asked, code applies every note it can check (argo.models.system_filter with the ballast limit
and whole ship names), and those notes are not shown to the model. The model ranks what is left. What code has
dealt with stays out of the prompt on every email: a rule about another customer, news about a port that is not on
this voyage, and the example and the correction of the emails a learned rule came from (27 Nov: before, the rule
"Maghreb Milling: do not offer Elbe Trader" stood in the prompt of 596 emails of other customers).

Behind the wall: public types only.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from argo.context.rule_learner import NEED, Rule, RuleLearner
from argo.models.system_filter import AGE, NOT_NAME, SCRUBBER_NO, FilterMixin, ballast_limit
from argo.models.system_notebook import V4aSystem
from argo.schemas import Document, Feedback, HistoryRecord, NewsItem, Request

SENTENCE = re.compile(r"(?<=[.!?])\s+|\n+")
LONG_AGO = datetime(2000, 1, 1, tzinfo=UTC)


def handbook_rules(handbook: str) -> list[str]:
    """The handbook sentences that state a rule code can check (an age limit, no scrubber, a ballast limit, a ship)."""
    out = []
    for s in SENTENCE.split(handbook or ""):
        s = " ".join(s.split())
        if s and (AGE.search(s) or SCRUBBER_NO.search(s) or ballast_limit(s) is not None or NOT_NAME.search(s)):
            out.append(s)
    return out


class RulesSystem(FilterMixin, V4aSystem):
    name = "V4a-rules"
    filter_options = {"ballast": True, "full_ship_names": True}
    hide_checked = True

    def __init__(self, *args, need: int = NEED, **kw):
        super().__init__(*args, **kw)
        self._filter_init()
        self.need = need
        self.learner = RuleLearner(need=need)
        self._learned: dict[str, tuple[str, str]] = {}  # rule key -> (sentence, notebook entry id)
        self.retired_by_operator: list[str] = []  # entry ids the operator's choice spoke against

    def start(self, handbook: str, history: list[HistoryRecord], documents: list[Document],
              news: list[NewsItem]) -> None:  # fmt: skip
        super().start(handbook, history, documents, news)
        self.learner = RuleLearner(need=self.need)
        self._learned = {}
        records = sorted(history, key=lambda r: r.request.received_at)
        first = records[0].request.received_at if records else LONG_AGO
        for i, sentence in enumerate(handbook_rules(handbook), 1):
            self.keeper.record("add", self.notebook.add("rule", sentence, f"handbook-{i}", first), first)
        for r in records:
            self.evidence(r.request, r.chosen, r.operator_note or "")

    def learn(self, request: Request, feedback: Feedback) -> None:
        super().learn(request, feedback)  # V4a: a correction with words is filed by the router
        self.evidence(request, feedback.correct, "" if feedback.accepted else feedback.message)

    def evidence(self, request: Request, chosen: str, text: str) -> None:
        """One decision of the operator: drop the notes it speaks against, then let the learner count it."""
        at = request.received_at
        f = self.filters_for(request)
        learned_ids = {eid for _, eid in self._learned.values()}
        for eid in f.against(chosen):
            if eid not in learned_ids:  # a learned rule is taken back by the learner itself (below)
                self.keeper.record("retire", self.notebook.retire(eid), at)
                self.retired_by_operator.append(eid)
        self.learner.observe(request, chosen, explained=f.explained(request), text=text)
        self.sync(at)

    def sync(self, at: datetime) -> None:
        """Make the learned notes in the notebook equal to the learner's rules."""
        rules: dict[str, Rule] = {r.key: r for r in self.learner.rules()}
        for key, (sentence, eid) in list(self._learned.items()):
            if key not in rules or rules[key].text != sentence:
                self.keeper.record("retire", self.notebook.retire(eid), at)
                del self._learned[key]
        for key, r in rules.items():
            if key not in self._learned:
                ids = ", ".join(r.support[: self.need])
                text = f"{r.text} (Learned from {len(r.support)} emails: {ids}.)"
                e = self.notebook.add("rule", text, f"learned-{key.replace('|', '-').replace(' ', '_')}", at)
                self.keeper.record("add", e, at)
                self._learned[key] = (r.text, e.id)
            self.replace_notes(r, at)

    def replace_notes(self, r: Rule, at: datetime) -> None:
        """The notes V4a filed from the emails behind a learned rule (the example, the correction) say what the
        rule says, and code applies the rule. They are retired, so the model does not read them on other emails.
        They stay retired if the rule is taken back later."""
        behind = set(r.support)
        for e in self.notebook.active(at):
            if e.source in behind and e.type in ("example", "rule"):
                self.keeper.record("retire", self.notebook.retire(e.id), at)
