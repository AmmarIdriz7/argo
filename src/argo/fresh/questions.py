"""The questions the model is asked, and how its answer is read (plan 6.1, build design 1.3).

Three questions, each answered with yes or no:

* Q1 "May we take this request?" (once per email),
* Q2 "Is this ship allowed for this request?" (per ship),
* the filing question "Is this a rule about ...?" (on which card does an operator sentence belong).

The answer is not written text. We read P(yes): the model's probability of the word "yes" against "no" for the
next word after "Answer:". Nothing here loads a model at import time. With the env var ARGO_FRESH_FAKE=1 no
real model may be loaded at all: the dry run uses ReadingFake, which only reads the prompt text.
"""

from __future__ import annotations

import math
import os
import re
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from argo.fresh.cards import HOUSE, CardView, render_card
from argo.fresh.facts import RequestView, ShipFacts, limits_in, render_facts, render_request

if TYPE_CHECKING:
    from argo.fresh.system import FreshConfig

YES, NO = " yes", " no"  # read after "Answer:"; the training target is "Answer: yes" / "Answer: no"
ANSWER_PREFIX = "Answer:"  # the same as argo.models.ranker.ANSWER_PREFIX
Q1_TEXT = "May we take this request? Answer yes or no."
Q2_TEXT = "Is this ship allowed for this request? Answer yes or no."
FILE_INTRO = "The operator corrected an answer."
FILE_TARGETS = {
    "customer": "the customer {name}",
    "port": "the port {name}",
    "ship": "the ship {name}",
    "house": "all requests of our house",
}
FAKE_ENV = "ARGO_FRESH_FAKE"


def is_fake() -> bool:
    """True in a dry run: no model may be loaded and no training may start."""
    return os.environ.get(FAKE_ENV) == "1"


# ---------------------------------------------------------------------------- prompts


def _cards_text(cards: Sequence[CardView]) -> list[str]:
    return [text for text in (render_card(c) for c in cards) if text]


def q1_prompt(req: RequestView, cards: Sequence[CardView]) -> str:
    """The cards (a blank line between them), the request line, the question."""
    return "\n\n".join([*_cards_text(cards), render_request(req), Q1_TEXT])


def q2_prompt(req: RequestView, ship: ShipFacts, cards: Sequence[CardView]) -> str:
    """The cards, the request line with the ship's facts line under it, the question. The comparisons in the
    facts line come from the numbers in the notes that are shown."""
    limits = limits_in(n.text for c in cards for n in c.notes)
    return "\n\n".join([*_cards_text(cards), render_request(req) + "\n" + render_facts(ship, limits), Q2_TEXT])


def filing_prompt(req: RequestView, answered_ship: str | None, sentence: str, kind: str, display: str) -> str:
    """The filing question: does this operator sentence belong on this card?"""
    lines = [FILE_INTRO, render_request(req)]
    if answered_ship is not None:
        lines.append(f"Ship we answered: {answered_ship}")
    lines.append(f"Operator: {sentence}")
    target = FILE_TARGETS[kind].format(name=display)
    return "\n".join(lines) + f"\n\nIs this a rule about {target}? Answer yes or no."


# ---------------------------------------------------------------------------- reading the answer


@dataclass(frozen=True)
class Thresholds:
    """How sure the model must be to say "no": it says "no" when 1 - P(yes) >= the line of that question."""

    q1: float = 0.5
    q2: float = 0.5

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> Thresholds:
        return cls(q1=float(d.get("q1", 0.5)), q2=float(d.get("q2", 0.5)))


def answer(p_yes: float, threshold_no: float) -> str:
    return "no" if 1 - p_yes >= threshold_no else "yes"


@runtime_checkable
class ScoreModel(Protocol):
    name: str

    def p_first(self, prompt: str, cont: str, a: str, b: str) -> float:
        """P(a) / (P(a) + P(b)) for the next token after the chat prompt + "Answer:" + cont."""

    def count_tokens(self, prompt: str, answer: str = " yes") -> int:
        """Tokens of the training line (prompt plus answer)."""

    def close(self) -> None: ...


def p_yes(model: ScoreModel, prompt: str) -> float:
    return model.p_first(prompt, "", YES, NO)


def softmax(values: Sequence[float]) -> list[float]:
    top = max(values)
    exps = [math.exp(v - top) for v in values]
    total = sum(exps)
    return [e / total for e in exps]


def one_token_id(tokenizer, text: str, word: str) -> int:
    """The id of `word` when it is exactly one token right after `text`. Raises ValueError otherwise."""
    base = tokenizer.encode(text)
    ids = tokenizer.encode(text + word)
    if ids[: len(base)] != base or len(ids) != len(base) + 1:
        raise ValueError(f"{word!r} is not a single token after {text[-20:]!r}")
    return ids[-1]


class MlxScoreModel:
    """The real model. Wraps argo.models.ranker.MlxRanker (which sets the memory limits before it loads).
    Run any process that builds one through scripts/guard.py."""

    def __init__(self, model: str, adapter_path: str | None = None, reuse_prefix: bool = False):
        if is_fake():
            raise RuntimeError(f"{FAKE_ENV}=1: a dry run must never load a model")
        from argo.models.ranker import MlxRanker

        self.adapter_path = str(adapter_path) if adapter_path else None
        self.name = f"{model}+{self.adapter_path or 'base'}"
        self.ranker = MlxRanker(model, adapter_path=self.adapter_path, reuse_prefix=reuse_prefix)
        self._ids: dict[tuple[str, str], int] = {}

    def _chat(self, prompt: str) -> str:
        """The chat-templated prompt, ending right after "Answer:" (the same string MlxRanker.encode builds)."""
        msgs = [{"role": "user", "content": prompt}]
        return self.ranker.tokenizer.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False) + ANSWER_PREFIX

    def _word_id(self, text: str, cont: str, word: str) -> int:
        """The one token of `word` after `text`. Checked once per (end of cont, word), then remembered."""
        key = (cont[-16:], word)
        if key not in self._ids:
            self._ids[key] = one_token_id(self.ranker.tokenizer, text, word)
        return self._ids[key]

    def p_first(self, prompt: str, cont: str, a: str, b: str) -> float:
        text = self._chat(prompt) + cont
        ia, ib = self._word_id(text, cont, a), self._word_id(text, cont, b)
        logp = self.ranker._last_logits(self.ranker.tokenizer.encode(text))
        la, lb = logp[[ia, ib]].tolist()
        return 1.0 / (1.0 + math.exp(min(lb - la, 700.0)))

    def p_words(self, prompt: str, cont: str, words: Sequence[str]) -> list[float]:
        """The probability of each one-token word as the next token after the chat prompt + "Answer:" + cont,
        normalised over these words only (the watching test reads its reason word this way)."""
        text = self._chat(prompt) + cont
        ids = [self._word_id(text, cont, w) for w in words]
        logp = self.ranker._last_logits(self.ranker.tokenizer.encode(text))
        return softmax(logp[ids].tolist())

    def count_tokens(self, prompt: str, answer: str = " yes") -> int:
        msgs = [{"role": "user", "content": prompt}, {"role": "assistant", "content": ANSWER_PREFIX + answer}]
        text = self.ranker.tokenizer.apply_chat_template(msgs, tokenize=False)
        return len(self.ranker.tokenizer.encode(text))

    def close(self) -> None:
        self.ranker.close()


class FakeScoreModel:
    """For tests. Returns fn(prompt, cont) if given, else `default`. Keeps every prompt in self.prompts."""

    def __init__(self, fn: Callable[[str, str], float] | None = None, default: float = 0.9, name: str = "fake"):
        self.fn, self.default, self.name = fn, default, name
        self.prompts: list[str] = []
        self.closed = 0

    def p_first(self, prompt: str, cont: str, a: str, b: str) -> float:
        self.prompts.append(prompt)
        return self.default if self.fn is None else float(self.fn(prompt, cont))

    def p_words(self, prompt: str, cont: str, words: Sequence[str]) -> list[float]:
        """For tests: every word equally likely."""
        self.prompts.append(prompt)
        return [1.0 / len(words)] * len(words)

    def count_tokens(self, prompt: str, answer: str = " yes") -> int:
        return len(prompt) // 4

    def close(self) -> None:
        self.closed += 1


# ---------------------------------------------------------------------------- the reading fake (dry run)

MORE_THAN = re.compile(r"(?<!not )more than")  # matches "more than 15 years", NOT "not more than 15 years"
CARD_TITLE = re.compile(r"^(Customer|Port|Ship) card, (.+):$")
FILE_QUESTION = re.compile(r"^Is this a rule about (the customer|the port|the ship|all requests of our house) ?(.*)\? Answer")
BLOCK_WORDS = ("closed", "suspended", "no cargo operations", "do not quote")
REFUSE_WORDS = ("do not", "does not", "not accept", "never")
SAYS_NO, SAYS_YES = 0.05, 0.95


def read_cards(prompt: str) -> list[tuple[str, list[str]]]:
    """The cards of a prompt as (kind, note texts in lower case), read from the text alone."""
    cards: list[tuple[str, list[str]]] = []
    for line in prompt.splitlines():
        title = CARD_TITLE.match(line)
        if title:
            cards.append((title.group(1).lower(), []))
        elif line == "House rules:":
            cards.append((HOUSE, []))
        elif line.startswith("- ") and cards:
            cards[-1][1].append(line[2:].lower())
        elif line.startswith(("Request:", "Ship:")):
            break
    return cards


class ReadingFake:
    """A stand-in for the model in the dry run of the whole night. It reads ONLY the prompt text, the way a
    careful reader would, and says 0.05 for "no" and 0.95 for "yes":

    * Q1: no, when on a customer or port card the newest note about open or closed says "closed", "suspended",
      "no cargo operations" or "do not quote" (a newer note with "reopen" or "resum", as in "resumes", lifts it);
    * Q2: no, when the ship line says "more than" a limit, or a note says "do not take <this ship>", or a
      note refuses scrubbers and the ship line says "Scrubber fitted";
    * the filing question: yes, when the asked card fits the sentence by simple reading ("closed" -> the port
      named in it, "nm" or "ballast" -> the house, any other sentence -> the customer);
    * solution 2 (a cont that ends with "<ship>:"): the Q2 test for that ship's line.
    """

    name = "reading-fake"

    def __init__(self) -> None:
        self.calls = 0

    def p_first(self, prompt: str, cont: str, a: str, b: str) -> float:
        self.calls += 1
        lines = prompt.splitlines()
        notes = [n for _, texts in read_cards(prompt) for n in texts]
        if cont.strip():  # solution 2: one line per ship, the cont ends with "<ship name>:"
            name = cont.splitlines()[-1].strip().rstrip(":").strip()
            ship = next((x for x in lines if x.startswith(f"Ship: {name}.")), "")
            return self._q2(ship, notes)
        last = lines[-1] if lines else ""
        if lines and lines[0] == FILE_INTRO:
            return self._filing(lines, last)
        if last == Q1_TEXT:
            return self._q1(prompt)
        if last == Q2_TEXT:
            return self._q2(next((x for x in lines if x.startswith("Ship: ")), ""), notes)
        return SAYS_YES

    @staticmethod
    def _q1(prompt: str) -> float:
        for kind, texts in read_cards(prompt):
            if kind not in ("customer", "port"):
                continue
            blocked = False
            for text in texts:  # oldest first, so the newest word on open or closed wins
                if "reopen" in text or "resum" in text:
                    blocked = False
                elif any(w in text for w in BLOCK_WORDS):
                    blocked = True
            if blocked:
                return SAYS_NO
        return SAYS_YES

    @staticmethod
    def _q2(ship_line: str, notes: Sequence[str]) -> float:
        if not ship_line:
            return SAYS_YES
        if MORE_THAN.search(ship_line):
            return SAYS_NO
        name = ship_line[len("Ship: ") :].split(". Size ", 1)[0].lower()
        if any(re.search(rf"not (take|offer) (the )?{re.escape(name)}(?!\w)", n) for n in notes):
            return SAYS_NO
        refuses_scrubber = any("scrubber" in n and any(w in n for w in REFUSE_WORDS) for n in notes)
        if refuses_scrubber and "Scrubber fitted" in ship_line:
            return SAYS_NO
        return SAYS_YES

    @staticmethod
    def _filing(lines: Sequence[str], last: str) -> float:
        asked = FILE_QUESTION.match(last)
        sentence = next((x[len("Operator: ") :] for x in lines if x.startswith("Operator: ")), "").lower()
        if not asked or not sentence:
            return SAYS_NO
        target, name = asked.group(1), asked.group(2).lower()
        if "closed" in sentence:
            fits = target == "the port" and name in sentence
        elif "ballast" in sentence or re.search(r"\bnm\b", sentence):
            fits = target == "all requests of our house"
        else:
            fits = target == "the customer"
        return SAYS_YES if fits else SAYS_NO

    def count_tokens(self, prompt: str, answer: str = " yes") -> int:
        return len(prompt) // 4

    def close(self) -> None:
        pass


def make_score_model(fresh_cfg: FreshConfig, adapter: str | None) -> ScoreModel:
    """ReadingFake in a dry run (ARGO_FRESH_FAKE=1), else the real model with this adapter."""
    if is_fake():
        return ReadingFake()
    return MlxScoreModel(fresh_cfg.model, adapter)
