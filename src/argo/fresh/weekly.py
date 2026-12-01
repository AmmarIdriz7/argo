"""Weekly training: open book, then closed book (plan 7.2, build design 1.7).

After each week, for every card that changed in that week:

1. Open book. The model is asked many questions with the card ON the table. The frames are real public
   requests: this week's stream emails, then old history emails. Never an exam email.
2. Only answers the model is very sure about are kept (0.9 or more), plus the real cases of the week that the
   operator confirmed or corrected.
3. Closed book. Each kept case is stored the way the system asks the question LATER, when the operator's
   notes are gone (R3, R5, the take-the-note-away test) and the cards carry a mark (decision D0):
     * every trained card on the table is closed: the cards trained this week AND the cards that already carry
       a mark from an earlier week (not only the one card the case is about);
     * a closed card loses its operator notes only. Notes from documents, the handbook, the news and the old
       emails (source "history", filed at the start) stay on it, because they also stay later. A card with
       operator notes only shows its title only.
   The model is trained to give the same answer as with all notes on the table.

Mixed in: the same questions (question 1 and the ship questions) for two other customers, cases of earlier
weeks and practice cases (replay). When the new question 1 cases say "no" more often than "yes", replay picks
question 1 "yes" cases first, so the model does not learn "a title-only customer card means no".

A week in which no card is trained (only accepted answers) starts no training: its cases are written to the
case file, so later weeks can replay them, and the adapter stays as it is.

Cards with a known end (decision D14): by default a port card, and a card with a note that says "until" or
"reopens", get no case at all, so the weights can never learn a closure or a reopening. With the config key
fresh.weekly.train_ended (PLAN_CENTRAL.md change 5) every card that changed in the week is trained, these too. The
open-book answer is the target, as for every card: a closed port gives "no" cases, a reopened port "yes" cases.
A correction on a port card gives its real cases on question 1, the question the port card is shown with: "no"
for a closed port (the operator said it, so it is no guess), "yes" for a port that has reopened.

All questions of a week are asked "as of the end of the week": every note of the week is on its card, also for
an email that came on Monday, before the operator said the rule on Wednesday.

Weekly training runs inside the run process. That process already runs under the memory watcher and holds the
model lock, so this file calls the trainer directly and never starts a second watcher (it would wait for ever
on the lock its own parent holds).

Behind the wall: this file sees only public types (Request, Feedback) and the cards.
"""

from __future__ import annotations

import json
import random
import re
import time
from collections.abc import Collection, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

from argo.fresh.cards import CardBook, CardView, card_key, kind_of
from argo.fresh.cases import Case, read_cases, write_cases
from argo.fresh.facts import facts_of, request_view
from argo.fresh.questions import ScoreModel, p_yes, q1_prompt, q2_prompt
from argo.schemas import NO_SHIP, Request, ShipQuote

if TYPE_CHECKING:
    from argo.fresh.system import FreshSystem, WeeklyConfig, WeekRecord

SEED_OFFSET = 7000  # the week's random numbers: seeds.global + 7000 + week
CUSTOMER_Q1 = True  # a changed customer card is also asked question 1 (see open_book_cases)
GONE_SOURCES = ("operator",)  # the notes that are gone later (R3, R5, noteout). Documents, news, old notes stay.


@dataclass
class Side:
    """What the case builders also tell train_week. It is not stored in the case file."""

    hidden: dict[str, tuple[str, ...]] = field(default_factory=dict)  # case id -> the cards shown closed in it
    early: set[str] = field(default_factory=set)  # real "yes" cases from before a rule of the week began
    stated: set[str] = field(default_factory=set)  # real question 1 "no" cases of a port rule: said, not guessed


# ---------------------------------------------------------------------------- small helpers


def week_end_of(system: FreshSystem) -> datetime | None:
    """The time all questions of the week are asked at: 7 days after the week's first day, or just after the
    last stream email when that is later. None when the week never began."""
    if system.week_start is None:
        return None
    end = system.week_start + timedelta(days=7)
    if system.week_frames:
        end = max(end, max(f.received_at for f in system.week_frames) + timedelta(seconds=1))
    return end


def _dated(request: Request, at: datetime) -> Request:
    """The same request, read at another time (so the cards show every note up to `at`)."""
    return request.model_copy(update={"received_at": at})


def _slug(text: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-")


def closed_view(view: CardView) -> CardView:
    """A trained card as it is read later: marked, and without the operator's notes. Notes from documents, the
    handbook, the news and the old emails stay (they also stay in R3, R5 and the take-the-note-away test)."""
    return replace(view, notes=tuple(n for n in view.notes if n.source not in GONE_SOURCES), marked=True)


def hidden_cards(book: CardBook, cards: Collection[str], at: datetime) -> set[str]:
    """The cards that are closed in every closed-book prompt of the week: the cards trained this week, and
    every card that already carries a mark."""
    return set(cards) | {card for card, start in book.marks().items() if start <= at}


def table_prompts(book: CardBook, frame: Request, quote: ShipQuote | None,
                  hide: Collection[str]) -> tuple[str, str, list[str]] | None:  # fmt: skip
    """One question about `frame` (question 1 when `quote` is None, else question 2 for that ship), built from
    the same card lists and the same prompt code as FreshSystem.decide.

    Returns (open-book prompt, closed-book prompt, keys of the cards on the table). In the closed-book prompt
    every card in `hide` is closed (see closed_view); the other cards are unchanged. None when no card is on
    the table: the system never asks such a question, so there is nothing to train."""
    cards = book.q1_cards(frame) if quote is None else book.q2_cards(frame, quote)
    if not cards:
        return None
    view = request_view(frame)
    closed = [closed_view(c) if c.key in hide else c for c in cards]
    if quote is None:
        return q1_prompt(view, cards), q1_prompt(view, closed), [c.key for c in cards]
    ship = facts_of(quote, frame.received_at)
    return q2_prompt(view, ship, cards), q2_prompt(view, ship, closed), [c.key for c in cards]


def _history(history_by_customer: dict[str, list[Request]]) -> list[Request]:
    """Every history request, the newest first (its ship table is the most like today's fleet)."""
    every = [r for requests in history_by_customer.values() for r in requests]
    return sorted(every, key=lambda r: r.received_at, reverse=True)


def frames_for(card: str, frames: Sequence[Request], history: Sequence[Request], n: int,
               rng: random.Random) -> list[Request]:  # fmt: skip
    """Up to `n` frames for one card: this week's stream requests first, then history requests.

    customer card: requests of that customer; ship card: requests whose table has the ship; port card:
    requests that use the port; house card: this week's requests only (a random pick when there are more)."""
    kind = kind_of(card)
    if kind == "house":
        mine = [f for f in frames if f.table]
        return mine if len(mine) <= n else [mine[i] for i in sorted(rng.sample(range(len(mine)), n))]
    if kind == "customer":
        fits = lambda r: card_key("customer", r.customer) == card  # noqa: E731
    elif kind == "ship":
        vessel = card.split(":", 1)[1]
        fits = lambda r: any(q.vessel_id == vessel for q in r.table)  # noqa: E731
    else:
        port = card.split(":", 1)[1]
        fits = lambda r: port in (r.cargo.load_port, *r.cargo.discharge_ports)  # noqa: E731
    return [r for r in [*frames, *history] if fits(r)][:n]


# ---------------------------------------------------------------------------- which cards


def trained_cards(system: FreshSystem, book: CardBook, week_end: datetime, ended: bool | None = None) -> list[str]:
    """ "Every card that changed in that week" (plan 7.2), plus every card with a repeat mistake (it is trained
    again, also when it did not change). Cards whose rule has a known end (every port card, a note that says
    "until" or "reopens") are left out: they get no closed-book cases (D14). With `ended` (default: the system's
    fresh.weekly.train_ended) they stay in: every card that changed is trained."""
    if system.week_start is None:
        return []
    cards = set(book.changed_cards(system.week_start, week_end)) | set(system.repeat_cards)
    if system.fc.weekly.train_ended if ended is None else ended:
        return sorted(cards)
    return sorted(c for c in cards if not book.has_known_end(c, week_end))


# ---------------------------------------------------------------------------- open book


def open_book_cases(week: int, cards: Sequence[str], book: CardBook, frames: Sequence[Request],
                    history_by_customer: dict[str, list[Request]], model: ScoreModel, wc: WeeklyConfig,
                    boost: dict[str, int], rng: random.Random, at: datetime | None = None,
                    side: Side | None = None) -> list[Case]:  # fmt: skip
    """The questions about the changed cards, asked open book and stored closed book.

    For each card, with the card ON the table:
      customer card: for each of its frames question 1, then question 2 for every ship of the table (as
        decide does: no ship is asked when the model is sure the request may not be taken);
      ship card: question 2 for that ship in the frames whose table has it;
      house card: question 2 for every ship of this week's frames;
      port card: question 1 for the frames that use the port (only reached with fresh.weekly.train_ended: by
        default every port card has a known end, so it is never trained).
    A card in `boost` (a repeat mistake) gets round(frames_per_card * weak_boost) frames, and each kept "no"
    is tied to a kept "yes" of the same request (its near miss) by a shared pair_id.

    An answer is kept only when the model is sure: max(p, 1 - p) >= wc.sure. Each kept case is stored CLOSED
    BOOK: the same prompt with EVERY trained card closed (all of `cards` and every card that already carries a
    mark, see hidden_cards and closed_view), the other cards unchanged. That is the prompt the system asks
    later, when the operator's notes are gone.

    Plus wc.other_customers other customers: the same questions (question 1, then every ship) with their own
    cards (shape "other_customer"), so the model does not learn "this ship is never allowed" or "a title-only
    customer card means no". Customers whose card carries a mark are taken first.

    `at` is the time the cards are read at (default: the latest frame). `side` gets, per case, the cards that
    are closed in its prompt."""
    if at is None:
        times = [f.received_at for f in frames] or [r.received_at for r in _history(history_by_customer)[:1]]
        if not times:
            return []
        at = max(times)
    history = _history(history_by_customer)
    hide = hidden_cards(book, cards, at)
    asked: dict[str, float] = {}  # open-book prompt -> P(yes): the same prompt is asked once

    def ask(card: str, frame: Request, quote: ShipQuote | None, shape: str, tag: str) -> Case | None:
        """One question. None when no card is on the table, the card is not on it, or the model is not sure."""
        built = table_prompts(book, _dated(frame, at), quote, hide)
        if built is None or (card and card not in built[2]):
            return None
        open_prompt, closed_prompt, keys = built
        if open_prompt not in asked:
            asked[open_prompt] = p_yes(model, open_prompt)
        p = asked[open_prompt]
        if max(p, 1 - p) < wc.sure:
            return None
        end = "q1" if quote is None else f"q2-{quote.vessel_id}"
        if side is not None:
            side.hidden[f"W{week:02d}-{tag}-{frame.request_id}-{end}"] = tuple(k for k in keys if k in hide)
        return Case(case_id=f"W{week:02d}-{tag}-{frame.request_id}-{end}", question=end[:2], shape=shape,
                    answer="yes" if p >= 0.5 else "no", prompt=closed_prompt, source="weekly", card=card,
                    week=week, open_p_yes=round(p, 6))  # fmt: skip

    out: list[Case] = []
    for card in cards:
        kind, tag = kind_of(card), _slug(card)
        boosted = bool(boost.get(card)) and wc.weak_boost != 1.0
        n = round(wc.frames_per_card * wc.weak_boost) if boosted else wc.frames_per_card
        for frame in frames_for(card, frames, history, n, rng):
            mine: list[Case] = []
            if kind == "port" or (kind == "customer" and CUSTOMER_Q1):
                first = ask(card, frame, None, "open_book", tag)
                mine += [first] if first else []
                if kind == "port" or (first is not None and first.answer == "no"):
                    out += mine
                    continue
            quotes = [q for q in frame.table if kind != "ship" or card == card_key("ship", q.vessel_id)]
            mine += [c for c in (ask(card, frame, q, "open_book", tag) for q in quotes) if c]
            if boosted:  # tie each "no" to a "yes" of the same request: the near miss
                ships = [c for c in mine if c.question == "q2"]
                if {c.answer for c in ships} == {"yes", "no"}:
                    pair = f"W{week:02d}-{tag}-{frame.request_id}"
                    mine = [replace(c, pair_id=pair) if c.question == "q2" else c for c in mine]
            out += mine

    if cards and wc.other_customers > 0:
        taken = {c for c in cards if kind_of(c) == "customer"}
        names = list(dict.fromkeys(card_key("customer", r.customer) for r in [*frames, *history]))
        names = [n for n in names if n not in taken]
        rng.shuffle(names)
        names.sort(key=lambda n: n not in hide)  # customers with a mark first: their title-only card says "yes"
        used = tried = 0
        for other in names:
            if used >= wc.other_customers or tried >= 3 * wc.other_customers:
                break
            got: list[Case] = []
            on_table = False  # a customer with no card on any table is never asked: take the next one
            for frame in frames_for(other, frames, history, wc.frames_per_card, rng):
                on_table = on_table or any(table_prompts(book, _dated(frame, at), q, []) for q in [None, *frame.table])
                first = ask("", frame, None, "other_customer", "other")  # question 1 too, as for a trained card
                got += [first] if first else []
                if first is not None and first.answer == "no":
                    continue  # as decide does: no ship is asked when the request may not be taken
                got += [c for c in (ask("", frame, q, "other_customer", "other") for q in frame.table) if c]
            out += got
            used += bool(got)
            tried += on_table
    return out


# ---------------------------------------------------------------------------- the real cases of the week


def real_cases(week: int, records: Sequence[WeekRecord], book: CardBook, cards: Sequence[str],
               at: datetime | None = None, side: Side | None = None, ended: bool = False,
               all_decisions: bool = False) -> list[Case]:  # fmt: skip
    """The cases the operator confirmed or corrected this week.

    With `all_decisions` (R5c, config key fresh.weekly.real_only) also: question 1 "yes" for an accepted ship,
    and question 2 "no" for every ship the system turned down before its answer (it asks the ships in the
    calculator's order and offers the first "yes"), when the operator's ship comes after it too. Only the
    operator's reply decides these labels.

      accepted                        -> question 2 "yes" for the chosen ship;
      corrected, a rule sentence was
      put on a card                   -> question 2 "no" for the ship we proposed and "yes" for the right ship;
                                         also question 1 "no" when no ship is right and the rule is on a
                                         customer card (a guess: see settle);
      corrected, the rule went on a
      port card (only with `ended`)   -> question 1 "no" when no ship is right (the port is closed: the operator
                                         said it, so it is no guess, `side.stated`); else question 1 "yes" (the
                                         port has reopened) and question 2 "yes" for the right ship. No question
                                         2 "no": the port card is not on the table of a ship question;
      corrected without a rule        -> question 2 "yes" for the right ship only.

    The prompts are closed book for every trained card (`cards` and every card with a mark), the same way as
    in open_book_cases. A correction whose card has a known end (a closed port) gives no case, unless `ended`
    (the config key fresh.weekly.train_ended). A question with no card on the table gives no case either: it is
    never asked.

    All prompts are read at the week's end. So a "yes" from Monday is shown with a rule that only began on
    Thursday. `side.early` gets the ids of such "yes" cases (a closed card on their table got a note after the
    email came): settle drops them when the model, with the new note on the table, is sure of "no". In the same
    way a port's question 1 "no" goes into `side.stated` only when no closed card on its table got a note after
    the email came (a port can close on Monday and reopen on Thursday)."""
    if not records:
        return []
    if at is None:
        at = max(r.request.received_at for r in records)
    hide = hidden_cards(book, cards, at)
    out: dict[str, Case] = {}

    def add(record: WeekRecord, vessel: str | None, answer: str, card: str, stated: bool = False) -> None:
        frame = _dated(record.request, at)
        quote = None if vessel is None else next((q for q in frame.table if q.vessel_id == vessel), None)
        if vessel is not None and quote is None:
            return
        built = table_prompts(book, frame, quote, hide)
        if built is None:
            return
        end = "q1" if quote is None else f"q2-{vessel}"
        case_id = f"W{week:02d}-real-{frame.request_id}-{end}"
        if side is not None:
            closed = [k for k in built[2] if k in hide]
            came = record.request.received_at
            side.hidden[case_id] = tuple(closed)
            later = any(came < n.start <= at for k in closed for n in book.notes_on(k))  # a card changed after it
            if answer == "yes" and later:
                side.early.add(case_id)
            if stated and not later:  # a port that closed and opened again in one week: the newer note may win
                side.stated.add(case_id)
        out[case_id] = Case(case_id=case_id, question=end[:2], shape="real", answer=answer, prompt=built[1],
                            source="weekly", card=card, week=week)  # fmt: skip

    for record in records:
        filed = [f.card for f in record.filings if f.card]
        if not ended and any(book.has_known_end(c, at) for c in filed):
            continue
        right, proposed = record.feedback.correct, record.proposed
        card = next((c for c in filed if c in hide), filed[0] if filed else "")
        port = any(kind_of(c) == "port" for c in filed)  # only with `ended`: else a port card has a known end
        if all_decisions:
            for vessel in turned_down(record):
                add(record, vessel, "no", "")
        if record.feedback.accepted:
            if right != NO_SHIP:
                add(record, right, "yes", "")
                if all_decisions:
                    add(record, None, "yes", "")
        else:
            if filed and right == NO_SHIP and any(kind_of(c) in ("customer", "port") for c in filed):
                add(record, None, "no", card, stated=port)
            if port and right != NO_SHIP:  # the port has reopened: the request may be taken
                add(record, None, "yes", card)
            if proposed not in ("", NO_SHIP, right) and any(kind_of(c) != "port" for c in filed):
                add(record, proposed, "no", card)
            if right != NO_SHIP:
                add(record, right, "yes", card if filed else "")
    return list(out.values())


def turned_down(record: WeekRecord) -> list[str]:
    """The ships the system said "no" to and the operator's ship also comes after: the ships before both the
    system's answer and the operator's ship, in the calculator's order. None when the system answered no ship
    (then it is not known which question said no)."""
    order = [q.vessel_id for q in record.request.table]
    if record.proposed not in order or record.feedback.correct not in order:
        return []
    return order[: min(order.index(record.proposed), order.index(record.feedback.correct))]


def settle(real: Sequence[Case], opened: Sequence[Case], early: Collection[str] = (),
           stated: Collection[str] = ()) -> list[Case]:  # fmt: skip
    """One answer per prompt, when two cases have the same closed-book prompt.

    * A real question 1 "no" is only a guess: "no ship is right" can also mean that every ship was refused.
      When the model read the card and is sure the request may be taken ("yes"), the guess is dropped. A
      question 1 "no" in `stated` is no guess (the operator said that the port is closed): it stays.
    * A real "yes" in `early` came before a rule of the same week began (Monday: the ship is accepted,
      Thursday: the operator says the rule). When the model, with the rule on the table, is sure of "no" for
      the same prompt, the old "yes" is dropped.
    * Two real cases with one prompt and two answers: the later one stays (the operator's newest word).
    * In every other clash the operator's word wins and the open-book case is dropped.
    Cases that agree are all kept."""
    yes = {c.prompt for c in opened if c.answer == "yes"}
    no = {c.prompt for c in opened if c.answer == "no"}
    kept = [c for c in real if not (c.question == "q1" and c.answer == "no" and c.prompt in yes
                                    and c.case_id not in stated)
            and not (c.answer == "yes" and c.case_id in early and c.prompt in no)]  # fmt: skip
    said = {c.prompt: c.answer for c in kept}  # the records come in the order of the week: the last one wins
    kept = [c for c in kept if said[c.prompt] == c.answer]
    return kept + [c for c in opened if said.get(c.prompt, c.answer) == c.answer]


# ---------------------------------------------------------------------------- replay


def _pick(pool: list[Case], n: int, q1_yes: int, rng: random.Random) -> list[Case]:
    """`n` cases of the pool by chance (fewer when the pool is smaller). Up to `q1_yes` of them are picked
    from its question 1 "yes" cases first."""
    n = min(max(n, 0), len(pool))
    good = [i for i, c in enumerate(pool) if c.question == "q1" and c.answer == "yes"]
    first = rng.sample(good, min(max(q1_yes, 0), len(good), n))
    rest = [c for i, c in enumerate(pool) if i not in set(first)]
    return [pool[i] for i in first] + rng.sample(rest, n - len(first))


def replay_cases(run_dir: Path, week: int, n: int, practice_file: Path | None, n_practice: int,
                 seed: int, q1_yes: int = 0) -> list[Case]:  # fmt: skip
    """`n` closed-book cases picked from the earlier weeks of this run (weekly/week01 .. week(week-1)), plus
    `n_practice` cases from the practice cases file. Fewer when there are not that many.

    `q1_yes`: so many of the picked cases are question 1 "yes" cases when there are that many (earlier weeks
    first, then practice). The totals stay `n` and `n_practice`. Used in a week whose new question 1 cases
    are mostly "no"."""
    rng = random.Random(seed)
    earlier: list[Case] = []
    for w in range(1, week):
        earlier += read_cases(Path(run_dir) / "weekly" / f"week{w:02d}" / "cases.jsonl")
    practice = read_cases(practice_file) if practice_file is not None else []
    out = _pick(earlier, n, q1_yes, rng)
    have = sum(c.question == "q1" and c.answer == "yes" for c in out)
    return out + _pick(practice, n_practice, q1_yes - have, rng)


# ---------------------------------------------------------------------------- one week


def _cap(cases: list[Case], limit: int, rng: random.Random) -> list[Case]:
    """At most `limit` cases. The real cases stay first (the operator said them), the rest is a random pick."""
    if len(cases) <= limit:
        return cases
    real = [c for c in cases if c.shape == "real"][:limit]
    rest = [c for c in cases if c.shape != "real"]
    keep = set(rng.sample(range(len(rest)), limit - len(real)))
    return real + [c for i, c in enumerate(rest) if i in keep]


def _mark_start(book: CardBook, card: str, since: datetime, until: datetime) -> datetime:
    """The first change of the card in this week. A card that did not change (repeat mistake only): `since`."""
    starts = [n.start for n in book.notes_on(card) if since <= n.start < until]
    return min(starts, default=since)


def train_week(week: int, system: FreshSystem, run_dir: Path | None, wc: WeeklyConfig, trainer) -> dict:
    """The weekly training of one run. Returns the train event; never raises.

    Steps: find the changed cards, build the closed-book cases, mix in old cases (only with the replay
    switch), train, set the marks. The trainer is not started in an empty week (no case at all) and in a week
    with no trained card (only accepted answers: all "yes", not worth a model unload and reload; the event
    then says "skipped", and the cases stay in the case file for replay). When the training fails the old
    adapter stays and the event carries "error"."""
    from argo.fresh.system import repo_path
    from argo.models import brain

    event = {"week": week, "examples": 0, "seconds": 0, "adapter": system.adapter, "new": 0, "replay": 0,
             "cards": [], "repeats": dict(system.repeat_cards)}  # fmt: skip
    week_end = week_end_of(system)
    if week_end is None or run_dir is None:
        return event
    work = Path(run_dir) / "weekly" / f"week{week:02d}"
    rng = random.Random(system.fc.seed + SEED_OFFSET + week)
    settings = brain.LoraSettings.from_config(system.fc.brain, model=system.fc.model,
                                              learning_rate=wc.learning_rate)  # fmt: skip
    t0 = time.time()
    book = system.week_book()
    titles = dict(book._display)  # reading a card can learn its title name: put that back after (as decide does)
    dropped_long = 0
    side = Side()
    try:
        cards = trained_cards(system, book, week_end, ended=wc.train_ended)
        cases: list[Case] = []
        if cards or system.week_records:
            cases = real_cases(week, system.week_records, book, cards, at=week_end, side=side, ended=wc.train_ended,
                               all_decisions=wc.real_only)  # fmt: skip
            opened: list[Case] = []
            if cards and not wc.real_only:
                opened = open_book_cases(week, cards, book, system.week_frames, system.history_by_customer,
                                         system.ensure_model(), wc, system.repeat_cards, rng, at=week_end,
                                         side=side)  # fmt: skip
            cases = settle(cases, opened, side.early, side.stated)
            if cases:  # a case longer than the training window would be cut in the middle: leave it out
                model = system.ensure_model()
                short = [c for c in cases if model.count_tokens(c.prompt, " " + c.answer) <= settings.max_seq_length]
                dropped_long, cases = len(cases) - len(short), short
            cases = _cap(cases, wc.max_cases, rng)
    finally:
        book._display = titles
    write_cases(work / "cases.jsonl", cases)
    mixed: list[Case] = []
    if system.switches.replay and cases and (cards or wc.real_only):
        practice = Path(wc.practice_file) if wc.practice_file else None
        q1 = [c.answer for c in cases if c.question == "q1"]  # more "no" than "yes": replay "yes" on purpose
        mixed = replay_cases(Path(run_dir), week, round(wc.replay_per_new * len(cases)), practice,
                             round(wc.practice_per_new * len(cases)), system.fc.seed + SEED_OFFSET + week,
                             q1_yes=q1.count("no") - q1.count("yes"))  # fmt: skip
    event |= {"new": len(cases), "replay": len(mixed), "dropped_long": dropped_long,
              "ask_seconds": round(time.time() - t0, 1)}  # fmt: skip
    if not cases or not (cards or wc.real_only):  # an empty week, or no trained card: the trainer is not started
        if cases:
            event |= {"skipped": "no trained card"}
        _write_event(work, event)
        return event

    # The marks: every card of the week that is closed in a kept case, dated at its first change in the week
    # (D20). They are set on the system's own cards in every run with weekly training, also when the training
    # fails below.
    got = sorted({k for c in cases for k in side.hidden.get(c.case_id, ()) if k in cards})
    for card in got:
        system.cards.mark(card, book.display_of(card), _mark_start(book, card, system.week_start, week_end))
    examples = [c.example() for c in [*cases, *mixed]]
    rng.shuffle(examples)
    event |= {"examples": len(examples), "cards": got}
    try:
        system.close_model()  # one model at a time: the reading model goes before the training starts
        brain.free_model()
        resume = repo_path(system.adapter)
        out = trainer(examples, work, settings, epochs=wc.epochs, resume_from=str(resume) if resume else None)
        if out.get("exit", 0) != 0:
            raise RuntimeError(f"the trainer ended with exit {out.get('exit')}")
        event |= {"adapter": out["adapter"], "seconds": out.get("seconds", 0)}
    except Exception as e:  # noqa: BLE001 - a failed training must not end an 8-week run
        event |= {"error": repr(e)}
    _write_event(work, event)
    return event


def _write_event(work: Path, event: dict) -> None:
    """The whole train event as a file (the harness log keeps only some of its keys)."""
    work.mkdir(parents=True, exist_ok=True)
    (work / "week.json").write_text(json.dumps(event, indent=1) + "\n")
