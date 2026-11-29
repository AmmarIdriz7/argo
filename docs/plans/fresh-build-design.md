# Fresh start: the build design

Written 28 Nov 2026 by Claude, from `docs/plans/fresh-start-27nov.md` (called "the plan" below) and a read of the
code at `cfc143e` (branch `fresh/model-first`, 460 tests pass). Revised 28 Nov, evening: Ammar's decisions of
28 Nov, the changes of the afternoon (filing by the model, plain operator speech, the funnel, the hardened night),
and every fix of the two design critics are now folded into sections 1 to 5. Nothing is built yet except the empty
package `src/argo/fresh/__init__.py`. The build and the night run are planned for the night of 28 Nov.

This file is the contract that eleven work packages follow, in four waves (section 4). Each package owns its own
files and builds against the names and signatures here, without talking to the others. If code and this file
disagree, this file wins until the lead changes it. If this file and the plan disagree, the plan wins, except for
the points in section 6, which say where the plan did not match the code and what we do instead.

**Nobody asks a person anything.** Where the plan says "stop and ask Ammar", the builder takes the default that is
closest to the plan, writes it into section 6 under "decided by default", and goes on. The night script never
waits for a person either.

Words used here (as in the plan): **card** = one page of the notebook; **note** = one line on a card; **mark** =
the sign on a card that says "this card was trained into the weights" (section 1.1, decision D0); **Q1** = "May we
take this request?"; **Q2** = "Is this ship allowed for this request?"; **P(yes)** = the model's probability of the
word "yes" against "no" for the next word; **filing** = deciding on which card an operator sentence belongs.

Always run Python like this (the editable install is broken on this Mac):

```
cd /Users/ammaridriz/argo-brain2 && PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python ...
```

Facts checked for this design (no model loaded, tokenizer only):

- In the Qwen2.5-3B tokenizer, `" yes"` (id 9834), `" no"` (902), `" allowed"` (5420) and `" not"` (537) are each one
  token right after `Answer:`. So yes/no and allowed/not can be read from one next-token score.
- `history/dev` of ext-1: 238 emails = 140 safe, 26 delta (18 ballast, 8 age), 72 automatic.
- `load_config` supports `extends` chains of any depth (`src/argo/config.py:14`), paths relative to the file (an
  absolute path also works). `config_hash` hashes only the leaf file.
- `scripts/guard.py` holds the shared lock with `flock` (no pid in the file) and starts its child in a new session
  (`start_new_session=True`). So a lock cannot stay behind a dead process, and a watchdog must kill the guard's
  whole process tree, not only the guard.
- `harness.play()` has two `system.start` calls (dev branch and stream branch) and no parameter for the merged
  config. `scripts/run.py` writes to `REPO/runs/<id>` and has no way to override a config key.

---

## 1. Python API of the new modules

All new system code is in `src/argo/fresh/`. It is **behind the wall**: it imports only `argo.schemas`,
`argo.interfaces`, `argo.config`, `argo.models.*` (ranker, brain, train, mlx_safe, system_hand.load_notes) and the
standard library. It never imports `argo.sim` or `argo.eval`. The text scan of `tests/test_course.py` also bans these
words anywhere in a fresh file, comments included: `argo-sim`, `argo_sim`, `operator_sim`, `structured`,
`reason_code`, `correct_ship`, `hidden_exclusion`, `econ_score`, `ets_cost_usd`, `decline_reason`, `naive_best`,
`ranking_basis`, `rules_applied`, `events.json`, `_labels.jsonl`, and the dict key `"score"` (`"score":`,
`['score']`, `.get("score")`). Use `p_yes` as the key name.

Shared rules for every module:

- Times are `datetime` with UTC, as in `argo.schemas`.
- Randomness only through `random.Random(seed)` with a seed from the config (`seeds.global`) plus a fixed offset.
- No module writes outside the run folder it is given.
- The prompts never show the email text, the freight, the quantity, the laycan, the commission, any money field,
  the row order or the row labels (`Request.email.body` states the freight, so it is never used).
- Nothing loads a model at import time. When the env var `ARGO_FRESH_FAKE=1` is set, no fresh code may load a model
  or start a training: `MlxScoreModel.__init__` raises `RuntimeError` and the trainer is the fake one (1.5).

### 1.0 Folders and overrides (`src/argo/config.py`, WP2 adds four small functions)

```python
def results_root() -> Path    # env FRESH_RESULTS, default REPO/"results/fresh"
def runs_root() -> Path       # env FRESH_RUNS, default REPO/"runs"
def apply_sets(cfg: dict, sets: Sequence[str]) -> dict
    # "fresh.weekly.max_cases=300" -> cfg["fresh"]["weekly"]["max_cases"] = 300. The value is read as YAML
    # ("null", "true", "0.5", "[a, b]", a plain string). Returns a new dict. Unknown top-level key -> ValueError.
def merged_hash(cfg: dict) -> str   # sha256 of json.dumps(cfg, sort_keys=True, default=str), first 12 hex chars
```

One results root and one runs root for everything fresh. A dry run sets both (and `FRESH_NIGHT_DIR`), so it never
touches `results/fresh/` or a real run folder. `fresh.chosen_file` is a path **relative to `results_root()`**.

### 1.1 `src/argo/fresh/cards.py` (WP1)

```python
CARD_KINDS = ("customer", "port", "ship", "house")
HOUSE = "house"

def card_key(kind: str, ident: str) -> str
    # "customer:<lower name>", "port:<LOCODE upper>", "ship:<vessel_id>", "house"

@dataclass(frozen=True)
class Note:
    note_id: str            # "<card key>#<n>", n counts from 1 per card, e.g. "customer:parana grains#2"
    card: str               # card key
    text: str               # one sentence, whitespace collapsed
    source: str             # "handbook" | a Document.kind ("memo", "lexicon", ...) | "news" | "operator" | "note"
                            # | "history" (29 Nov: an old email's reason, filed at the start; see 1.5 start)
    start: datetime         # available_at of the doc/news, received_at of the corrected email, `from` of a hand note
    until: datetime | None  # only hand notes have one (HandNote.until)
    origin: str             # doc_id, news_id, request_id or hand note id
    def visible(self, at: datetime) -> bool      # start <= at and (until is None or at < until)
    def to_dict(self) -> dict                    # all fields, times as ISO strings
    @classmethod
    def from_dict(cls, d: dict) -> Note

@dataclass(frozen=True)
class Filing:               # one operator sentence and the card it goes on (made by the key way or by the model)
    request_id: str
    sentence: str           # as the operator said it (key way: with its key, e.g. "Customer rule for X: ...")
    card: str               # card key; "" = the sentence goes on no card
    display: str            # the card's display name ("" when card is "")
    at: datetime            # request.received_at
    way: str                # "key" | "model"
    p_yes: float | None = None   # model way: P(yes) of the chosen card
    def to_dict(self) -> dict

@dataclass(frozen=True)
class CardView:
    key: str                # card key
    kind: str               # one of CARD_KINDS
    display: str            # "Anatolia Steel", "Alexandria", "Nordic Crest", "House rules"
    notes: tuple[Note, ...] # visible notes only, oldest first (by start, then note_id)
    marked: bool = False    # the card carries a trained-card mark that is visible at this time
    @property
    def empty(self) -> bool                 # no notes AND not marked. A marked card with no notes is NOT empty.
    def without_notes(self) -> CardView     # the same card, title only, marked=True (the closed-book shape)
    @classmethod
    def made_up(cls, kind: str, display: str, notes: Sequence[tuple[str, str, datetime]],
                marked: bool = False) -> CardView
        # for practice: (text, source, start) triples; key "<kind>:<display lower>"

def render_card(view: CardView) -> str
    # "Customer card, Anatolia Steel:\n- 31 Mar, handbook: Anatolia Steel only accepts ships ..."
    # Titles: "Customer card, X:", "Port card, X:", "Ship card, X:", "House rules:"
    # Each note line: "- {start:%-d %b}, {source}: {text}".
    # A marked card with no notes renders ONLY its title line ("Customer card, Parana Grains:").
    # An empty card renders "" (and is left out of prompts).

def split_sentences(text: str) -> list[str]
    # Split on newlines and on [.!?] followed by whitespace. Keeps "46.50" and "e.g." whole. Drops empty parts.

def parse_rule_sentence(sentence: str) -> tuple[str, str] | None
    # "Customer rule for X: ..." -> ("customer", "X"); "Port rule for X: ..." -> ("port", "X");
    # "House rule: ..." -> ("house", ""); anything else -> None.

def rule_sentences(message: str) -> list[str]
    # The sentences of an operator message that may carry a rule (code, no scope decided here): drop a leading
    # "No.", drop "Take X.", "Go with X.", "X earns more.", "We can do this one with X." and
    # "No ship for this one.", then split_sentences. Used by both filing ways.

def same_sentence(a: str, b: str) -> bool
    # equal after: lower case, whitespace collapsed, final period dropped, and a leading key
    # ("customer rule for x:", "port rule for x:", "house rule:") dropped

@dataclass
class NameIndex:
    customers: dict[str, str]   # lower name -> display name
    ports: dict[str, str]       # lower name or lower LOCODE -> LOCODE
    port_names: dict[str, str]  # LOCODE -> display name
    ships: dict[str, str]       # lower name -> vessel_id
    ship_names: dict[str, str]  # vessel_id -> display name
    def add_request(self, request: Request) -> bool        # True when a new name was learned
    def mentions(self, sentence: str) -> Mentions           # whole-word, case-insensitive

@dataclass(frozen=True)
class Mentions:
    customers: tuple[str, ...]  # display names
    ports: tuple[str, ...]      # LOCODEs
    ships: tuple[str, ...]      # vessel ids

class CardBook:
    def __init__(self) -> None
    # --- filing (plan 6.3) ---
    def add(self, card: str, display: str, text: str, source: str, start: datetime,
            until: datetime | None = None, origin: str = "") -> Note | None
        # None when the same text (same_sentence) is already on this card: stored once.
    def file_text(self, text: str, source: str, start: datetime, origin: str, index: NameIndex) -> list[Note]
        # Documents, news and the handbook string. Each sentence: on every customer card it names, on every
        # port card it names, and on the ship card of each ship it names only when it names no customer. A
        # sentence that names nothing is kept in self.unfiled and tried again by refile(). Document titles are
        # not filed. (The handbook text arrives twice, as the handbook string and as documents: stored once.)
    def refile(self, index: NameIndex) -> list[Note]
        # Called after the index learned a new name (for example new ships of the onboarding memo).
    def plan_correction(self, request: Request, feedback: Feedback, index: NameIndex) -> list[Filing]
        # The KEY way. Changes nothing. Only when feedback.accepted is False. One Filing per sentence of
        # rule_sentences(feedback.message): parse_rule_sentence decides the card: customer ->
        # card_key("customer", name), port -> the LOCODE whose name (from request.port_names, then the index)
        # matches, house -> HOUSE, no key -> card "" (goes on no card). way "key".
    def apply_filings(self, filings: Sequence[Filing]) -> list[Note]
        # Adds every Filing with a card as a note: source "operator", start = filing.at, origin = request_id.
    def is_repeat(self, filing: Filing) -> bool
        # A repeat mistake (1.4, learn): the card already has a visible note with same_sentence(note, sentence),
        # or the card already carries a mark (the rule was trained) at filing.at. False when card is "".
    def file_hand_notes(self, notes: Sequence[HandNote], index: NameIndex,
                        always: Sequence[str] = ()) -> list[Note]
        # By scope: customers -> customer cards, ports -> port cards (names and LOCODEs both resolve to the
        # LOCODE), ships -> ship cards, no scope -> HOUSE. source "note". For ids in `always`, start is
        # datetime.min (UTC) (only used by gate B, D1).
    # --- the trained-card mark (D0) ---
    def mark(self, card: str, display: str, start: datetime) -> bool
        # Remembers THAT this card was trained, from `start` on. Keeps the earliest start. True when new.
        # No note text is stored with a mark.
    def marks(self) -> dict[str, datetime]                  # card key -> start
    # --- reading ---
    def view(self, card: str, at: datetime) -> CardView     # marked = card has a mark with start <= at
    def q1_cards(self, request: Request) -> list[CardView]
        # customer card + load port card + each discharge port card, at request.received_at;
        # views with .empty True are dropped (a marked card with no notes stays, title only)
    def q2_cards(self, request: Request, quote: ShipQuote) -> list[CardView]
        # customer card + this ship's card + house card, at request.received_at, .empty ones dropped
    def notes_on(self, card: str) -> list[Note]             # all notes, visible or not
    def changed_cards(self, since: datetime, until: datetime) -> list[str]
        # card keys that got ANY note (document, news, operator, hand note) with since <= start < until,
        # sorted. This is "every card that changed in that week" (plan 7.2, D14).
    def has_known_end(self, card: str, at: datetime) -> bool
        # True when the card is a port card (a closure is a state that ends, the end comes as news), or a
        # visible note has an `until`, or a visible note says "reopen", "until" or "temporar" (whole lower-case
        # text search). Such cards get no closed-book cases (D14), unless fresh.weekly.train_ended (29 Nov, 1.7).
        # A note never ends a note: after "the port has reopened" (news, or the operator, 1.8) both notes stay
        # visible, the newest last, so the card ends with the state of now; `add` stores a state sentence
        # (STATE_WORDS: closed, reopen, ...) again when the port changes once more.
    # --- removing and copying ---
    def remove(self, note_ids: Iterable[str]) -> list[Note]
    def drop_source(self, source: str) -> list[Note]        # e.g. "operator" for the take-the-note-away test;
                                                            # marks stay
    def copy(self) -> CardBook                              # deep copy; the copy has an empty event queue
    # --- logging and files ---
    def events(self) -> list[dict]
        # drains {"op": "add"|"retire"|"mark", "entry": note.to_dict() | {"card", "start"}} since the last call
    def write_dir(self, cards_dir: Path) -> None            # format in section 2.1
    def to_json(self) -> dict                               # {"notes": [...], "unfiled": [...], "marks": {...}}
    @classmethod
    def from_json(cls, d: dict) -> CardBook
```

There is **one mechanism** for "the note is not kept": no scratch book and no `drop_operator_notes`. In R3 and R5
the week's `Filing`s are simply never applied to `system.cards`; weekly training applies them to a `copy()` (1.6).

`HandNote` is `argo.models.system_hand.HandNote`, loaded with `load_notes(path, line_chars=10_000)` (no size limit,
plan decision 6). The note id `eu-carbon-cost` is always dropped (`fresh.cards.hand_notes_drop`).

### 1.2 `src/argo/fresh/facts.py` (WP1)

```python
FACT_FIELDS = ("name", "size_class", "scrubber", "build_year", "ballast_nm")
    # the only ShipQuote attributes this module reads. A test passes a proxy that raises on any other attribute.

@dataclass(frozen=True)
class ShipFacts:
    name: str
    size_class: str
    scrubber: bool
    age_years: int        # received_at.year - build_year (as the operator: "build year counts")
    ballast_nm: int       # round(ballast_nm)

@dataclass(frozen=True)
class Limit:
    value: float          # 15, 4500
    unit: str             # "years" | "nm"

@dataclass(frozen=True)
class RequestView:
    customer: str
    commodity: str
    load_port: str              # LOCODE
    load_name: str
    discharge_ports: tuple[str, ...]
    discharge_names: tuple[str, ...]

def facts_of(quote: ShipQuote, received_at: datetime) -> ShipFacts
def request_view(request: Request) -> RequestView
    # customer, cargo.commodity, ports and names from request.port_names (LOCODE when a name is missing).
    # Never the email text, the freight, the quantity, the laycan or the commission.
def limits_in(texts: Iterable[str]) -> list[Limit]
    # Numbers with a unit: r"(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(years?|nm|nautical miles)\b", deduplicated.
def render_request(view: RequestView) -> str
    # "Request: Anatolia Steel, scrap, Rotterdam to Aliaga"   (several discharge ports: "A and B")
def render_facts(f: ShipFacts, limits: Sequence[Limit]) -> str
    # "Ship: Nordic Crest. Size Supramax. Age 16 years: more than 15 years. No scrubber. 1,200 nm away."
    # One comparison per limit of the same unit: "more than L <unit>" if value > L, else "not more than L <unit>".
    # "Scrubber fitted." or "No scrubber." No money, no rank, no row label.
    # With no limit of a unit in the shown notes (for example a title-only card), no comparison is written.
```

The money test (`tests/test_fresh_facts.py`): build a `ShipQuote` whose money fields are unusual numbers
(`result_after_hire_usd=987654.0`, `tce_usd_day=24681.0`, `break_even_usd_t=13.579`, `money=97531.0`,
`margin_days=7.77`, `voyage_days=33.3`, `intake_t=55555`, `label="G"`), render Q1, Q2 and filing prompts with
`questions.py`, and assert none of those numbers or "USD" or "label" appear. WP4 runs every prompt of a fake run of
2 weeks through the same check (the check is a helper `assert_no_money(text)` in `tests/fresh_helpers.py`, WP1).

### 1.3 `src/argo/fresh/questions.py` (WP1)

```python
YES, NO = " yes", " no"            # read after "Answer:"; training target "Answer: yes" / "Answer: no"
Q1_TEXT = "May we take this request? Answer yes or no."
Q2_TEXT = "Is this ship allowed for this request? Answer yes or no."
FILE_TARGETS = {"customer": "the customer {name}", "port": "the port {name}", "ship": "the ship {name}",
                "house": "all requests of our house"}

def q1_prompt(req: RequestView, cards: Sequence[CardView]) -> str
    # rendered cards (blank line between), blank line, render_request(req), blank line, Q1_TEXT
def q2_prompt(req: RequestView, ship: ShipFacts, cards: Sequence[CardView]) -> str
    # rendered cards, blank line, render_request, render_facts(ship, limits_in(all note texts shown)),
    # blank line, Q2_TEXT
def filing_prompt(req: RequestView, answered_ship: str | None, sentence: str, kind: str, display: str) -> str
    # The filing question (the model decides the card). Example, made-up details:
    #   The operator corrected an answer.
    #   Request: Anatolia Steel, scrap, Rotterdam to Aliaga
    #   Ship we answered: Nordic Crest            (line left out when answered_ship is None)
    #   Operator: They only take ships of 15 years or younger.
    #
    #   Is this a rule about the customer Anatolia Steel? Answer yes or no.
    # The last line uses FILE_TARGETS[kind]. Read like Q1 and Q2: P(yes) after "Answer:".

@dataclass(frozen=True)
class Thresholds:
    q1: float = 0.5        # say "no" when 1 - P(yes) >= q1
    q2: float = 0.5
    def to_dict(self) -> dict
    @classmethod
    def from_dict(cls, d: dict) -> Thresholds

def answer(p_yes: float, threshold_no: float) -> str      # "no" if 1 - p_yes >= threshold_no else "yes"

@runtime_checkable
class ScoreModel(Protocol):
    name: str
    def p_first(self, prompt: str, cont: str, a: str, b: str) -> float
        # P(a) / (P(a) + P(b)) for the next token after the chat-templated prompt + "Answer:" + cont.
        # a and b must each be one token there (raise ValueError otherwise).
    def count_tokens(self, prompt: str, answer: str = " yes") -> int   # tokens of the training line
    def close(self) -> None

def p_yes(model: ScoreModel, prompt: str) -> float          # model.p_first(prompt, "", YES, NO)

class MlxScoreModel:
    """Real model. Wraps argo.models.ranker.MlxRanker (which calls mlx_safe.apply_limits() first)."""
    def __init__(self, model: str, adapter_path: str | None = None, reuse_prefix: bool = False)
    # Raises RuntimeError when ARGO_FRESH_FAKE=1 (a dry run must never load a model).
    # p_first: encode the full templated string + "Answer:" + cont as ranker.encode does,
    #   logp = ranker._last_logits, token ids found like ranker.label_token_id (prefix check, one token),
    #   cached per (cont-end, word). MlxRanker.score/check_labels is NOT used (it accepts only A..H and N).
    name: str                        # "<model>+<adapter or base>"
    adapter_path: str | None

class FakeScoreModel:
    """Tests. Returns fn(prompt, cont) if given, else `default`. Keeps every prompt in self.prompts."""
    def __init__(self, fn: Callable[[str, str], float] | None = None, default: float = 0.9, name: str = "fake")

MORE_THAN = re.compile(r"(?<!not )more than")    # matches "more than 15 years", NOT "not more than 15 years"

class ReadingFake:
    """Dry run of the whole night without a model. Reads ONLY the prompt text, like a careful reader would:
    Q1 -> 0.05 if the newest port or customer note says "closed", "suspended", "no cargo operations" or
          "do not quote", and no newer note says "reopen";
    Q2 -> 0.05 if the ship line matches MORE_THAN, or a shown note says "do not take <this ship's name>",
          or a shown note says "scrubber" with "do not"/"not accept" and the ship line says "Scrubber fitted";
    filing question -> 0.95 when the asked target fits the sentence by simple reading ("closed" -> the port;
          "nm"/"ballast" -> the house; any other rule sentence -> the customer), else 0.05;
    else 0.95. For solution 2 conts, the Q2 test per ship line. count_tokens = len(prompt) // 4."""
    name = "reading-fake"

def make_score_model(fresh_cfg: FreshConfig, adapter: str | None) -> ScoreModel
    # ReadingFake() when ARGO_FRESH_FAKE=1, else MlxScoreModel(fresh_cfg.model, adapter).
```

Tests for `ReadingFake` (WP1): a ship line "Age 14 years: not more than 15 years." gives 0.95, "Age 16 years: more
than 15 years." gives 0.05, and a line with both ("more than 15 years. ... not more than 4,500 nm") gives 0.05.

### 1.4 `src/argo/fresh/cases.py` (WP1): the shared case types

These small types are used by practice, weekly training, solution 2 and the scripts, so they are built in wave 1.

```python
@dataclass(frozen=True)
class Case:
    case_id: str               # "<group_id>-q1", "<group_id>-q2-<i>", "<group_id>-file-<i>", "<group_id>-s2"
    question: str              # "q1" | "q2" | "file" | "s2"
    shape: str                 # a practice shape name (1.6), "history", "open_book", "real", "other_customer"
    answer: str                # "yes" | "no"; for "s2" the full label text of solution2.s2_answer
    prompt: str
    pair_id: str = ""          # the same request and ship with the rule and with a near miss
    source: str = "madeup"     # "madeup" | "history" | "paul" | "weekly"
    card: str = ""             # weekly cases: the changed card key
    week: int = 0              # weekly cases
    open_p_yes: float | None = None   # weekly open-book cases: the model's P(yes) with the card on the table
    limit: tuple[float, str] | None = None   # made-up limit cases: (value, unit), for the wall test
    def example(self) -> Example        # argo.models.train.Example(case_id, answer, prompt, kind=shape)
    def to_dict(self) -> dict
    @classmethod
    def from_dict(cls, d: dict) -> Case

@dataclass(frozen=True)
class MadeUpShip:
    facts: ShipFacts
    card: CardView | None
    allowed: bool
    shape: str                 # the shape that decides this ship ("" when nothing applies)

@dataclass(frozen=True)
class MadeUpRequest:
    group_id: str              # "P1-000123"
    view: RequestView
    customer_card: CardView | None
    port_cards: tuple[CardView, ...]
    house_card: CardView | None
    may_take: bool             # Q1 truth
    q1_shape: str
    ships: tuple[MadeUpShip, ...]   # in a made-up money order (for solution 2)

def write_cases(path: Path, cases: Sequence[Case]) -> None      # one Case.to_dict() per line
def read_cases(path: Path) -> list[Case]                         # [] when the file is missing
```

### 1.5 `src/argo/fresh/system.py`, `filing.py`, `solution2.py` (WP4)

```python
@dataclass(frozen=True)
class Switches:
    corrections_on_cards: bool   # R2, R4: a correction goes on its card at once
    weekly_train: bool           # R3, R4, R5
    replay: bool                 # R3, R4 (False in R5)
    hand_notes: bool             # F-GIVEN, F-S2: the hand notes are filed on cards
    solution: int = 1            # 2 only for F-S2

PRESETS: dict[str, Switches] = {
    "F-R1":    Switches(False, False, False, False),
    "F-R2":    Switches(True,  False, False, False),
    "F-R3":    Switches(False, True,  True,  False),
    "F-R4":    Switches(True,  True,  True,  False),
    "F-R5":    Switches(False, True,  False, False),
    "F-GIVEN": Switches(False, False, False, True),
    "F-S2":    Switches(False, False, False, True, solution=2),
}
FRESH_SYSTEMS = tuple(PRESETS)

@dataclass(frozen=True)
class WeeklyConfig:                    # keys of fresh.weekly (section 3)
    sure: float = 0.9
    other_customers: int = 2
    frames_per_card: int = 20
    max_cases: int = 600
    replay_per_new: float = 1.0
    practice_per_new: float = 0.5
    epochs: float = 1.0
    learning_rate: float = 2e-5
    weak_boost: float = 2.0            # 1.0 turns the repeat-mistake boost off
    practice_file: str | None = None   # set by fresh_config from chosen.json "practice_run"

@dataclass(frozen=True)
class FreshConfig:                     # from cfg["fresh"] (section 3), plus cfg["brain"] and cfg["seeds"]
    model: str
    adapter: str | None                # the RESOLVED solution-1 adapter (see fresh_config below)
    thresholds: Thresholds             # the RESOLVED thresholds
    chosen: dict | None                # the content of chosen.json when it was read, else None
    hand_notes: str | None
    hand_notes_drop: tuple[str, ...]
    hand_notes_always: tuple[str, ...]
    extra_notes: str | None
    from_json: str | None              # start from this cards.json (2.1)
    drop_sources: tuple[str, ...]      # sources taken out after from_json is loaded (noteout: ("operator",))
    ask_all_ships: bool                # gate B only
    log_prompts: bool
    filing: str                        # "key" | "model"
    filing_min: float
    weekly: WeeklyConfig
    grid_per_kind: int
    s2_adapter: str | None             # fresh.solution2.adapter
    s2_q1_from: str | None             # fresh.solution2.q1_from: a run folder of the solution-1 gate C
    brain: dict                        # cfg["brain"], the source of LoraSettings.from_config(brain)
    seed: int                          # seeds.global

def fresh_config(cfg: dict) -> FreshConfig
    # Resolves adapter and thresholds ONCE, in this order (the first that is set wins):
    #   adapter:    1. fresh.adapter_override ("none" means the untrained base)
    #               2. "adapter" of results_root()/fresh.chosen_file, when that file exists
    #               3. fresh.adapter
    #   thresholds: 1. fresh.thresholds_override ({q1, q2})
    #               2. "thresholds" of the chosen file, when it exists
    #               3. fresh.thresholds
    # So a command-line flag (which sets an override, 1.9 and 5) always wins over chosen.json, and
    # fresh.adapter_override changes ONLY the adapter: the frozen gate-B thresholds stay (noteout, wrongnote).

def fake_trainer(examples, work_dir, s, epochs=1.0, resume_from=None, **kw) -> dict
    # Writes work_dir/adapter/adapter_config.json {"fake": true, "examples": n} and returns
    # {"adapter": str(work_dir/"adapter"), "iters": n, "seconds": 0.0, "exit": 0}. Never starts a process.
def make_trainer() -> Callable[..., dict]
    # fake_trainer when ARGO_FRESH_FAKE=1, else argo.models.brain.train_adapter

@dataclass(frozen=True)
class WeekRecord:
    request: Request
    feedback: Feedback
    proposed: str                      # what the system answered (a vessel id or NO_SHIP)
    filings: tuple[Filing, ...]        # () for an accepted answer or a correction without a rule sentence

class FreshSystem:
    # --- public attributes (weekly.py builds against exactly these names) ---
    name: str
    switches: Switches
    fc: FreshConfig
    cards: CardBook
    index: NameIndex
    thresholds: Thresholds
    adapter: str | None              # the adapter in use now (changes after a weekly training)
    score_model: ScoreModel | None   # None until first use and after close
    run_dir: Path | None
    week_start: datetime | None      # UTC midnight of the first day of the running week
    week_frames: list[Request]       # this week's stream requests (never probes, never exam emails)
    week_records: list[WeekRecord]   # this week's feedback, in order
    history_by_customer: dict[str, list[Request]]   # lower customer name -> history requests (from start())
    repeat_cards: dict[str, int]     # card key -> repeat mistakes in the running week
    brain_changes: bool              # = switches.weekly_train (harness retention after weeks 4 and 8)
    grid_after_week: bool = True     # read by the harness grid round (1.8)
    grid_per_kind: int
    last_notebook_ids: list[str]     # note ids shown in the last decide
    model_desc: str                  # "<model>+<adapter or base>", goes into config.json

    def __init__(self, name: str, switches: Switches, fc: FreshConfig,
                 score_model: ScoreModel | None = None,
                 model_factory: Callable[[str | None], ScoreModel] | None = None,
                 trainer: Callable[..., dict] | None = None,
                 week_trainer: Callable[..., dict] | None = None) -> None
        # score_model given (tests) -> used as is, and model_factory defaults to lambda adapter: score_model.
        # model_factory default: lambda adapter: make_score_model(fc, adapter).
        # trainer default: make_trainer(). week_trainer default: argo.fresh.weekly.train_week, imported
        # lazily inside end_week (tests of WP4 pass a stub, because weekly.py is built in wave 3).
    def ensure_model(self) -> ScoreModel            # loads through model_factory(self.adapter) when None
    def set_run_dir(self, run_dir: Path) -> None
        # called ONCE by harness.play right after run_dir.mkdir (1.8). Writes run_dir/fresh.json (2.1).
        # Without it no files are written.
    def start(self, handbook, history, documents, news) -> None
        # index names from every history request; fill history_by_customer;
        # fc.from_json set -> self.cards = CardBook.from_json(file), then drop_source for each fc.drop_sources;
        # then file the handbook string (source "handbook", start = earliest document available_at), documents
        # and news (the same sentence on the same card is stored once, so a loaded book gets no doubles);
        # with fc.history_notes (29 Nov, PLAN_ABLATION changes 1 and 2): each history operator_note, the key way
        # as learn() files a correction, source "history", start = the old email's received_at, in EVERY preset
        # (CardBook.file_history; no repeat, no week record, no filing.jsonl line, no mark; weekly closed book
        # keeps these notes, because they are not "operator" notes);
        # hand notes if switches.hand_notes; fc.extra_notes (any preset); write cards to run_dir/cards/week00/.
    def begin_day(self, day: Day) -> None
        # set week_start when it is None; index names from day.requests (never day.probes: exam emails);
        # add day.requests to week_frames; file day.news and day.documents; refile when a new name was learned.
        # 29 Nov (PLAN_CENTRAL change 3): with fc.stream_docs False (fresh.cards.stream_docs: false) the news and
        # documents of a test week (day.week >= 1) are NOT filed; the names are still learned, and the old month
        # of tier dev (week 0) and everything start() gets are filed as before. Then every note dated in the test
        # weeks is an operator note. fresh.json says "stream_docs" and "train_ended".
    def decide(self, request: Request) -> Decision
    def learn(self, request: Request, feedback: Feedback) -> None
    def end_day(self, day: date) -> None            # nothing
    def end_week(self, week: int) -> None
    def week_book(self) -> CardBook
        # The book weekly training reads. corrections_on_cards (R4) -> self.cards. Else (R3, R5) ->
        # self.cards.copy() with apply_filings(all filings of week_records): the REAL cards (documents, news)
        # plus this week's corrections, so open-book prompts match the real prompts.
    def notebook_events(self) -> list[dict]          # CardBook.events()
    def train_events(self) -> list[dict]             # the dicts returned by train_week since the last call

def make_fresh_system(name: str, cfg: dict, model: str | None = None, score_model: ScoreModel | None = None,
                      trainer: Callable[..., dict] | None = None) -> FreshSystem
    # F-S2 -> Solution2System. `model` overrides fresh.model. trainer None -> make_trainer().
```

`decide(request)` step by step (plan 6.1). It must not change cards, marks, frames or the model:

1. `view = request_view(request)`; `self.calls += 1` (a counter for the question log only).
2. Q1: `cards = self.cards.q1_cards(request)`. No card -> "yes", not asked. Else ask, `answer(p, th.q1)`.
3. If Q1 is "no" -> ranking `[NO_SHIP, *table ids in calculator order]`. **With `fc.ask_all_ships`, step 4 still
   runs for every ship, only to log P(yes) (lines with `"extra": true`); the ranking stays the one of Q1.**
4. Else for each `quote` in `request.table` (calculator order): `cards = self.cards.q2_cards(request, quote)`. No
   card -> "yes", not asked. Else ask Q2. The first "yes" is the answer; stop asking (with `ask_all_ships` go on
   asking, logged as `"extra": true`; the answer stays the first "yes").
5. Ranking: `[chosen, *other table ids in calculator order, NO_SHIP]`; when every ship got "no" or the table is
   empty: `[NO_SHIP, *table ids]`. (The harness needs a list of unique ids; `ranking[0]` is the choice.)
6. `self.last_notebook_ids` = ids of every note shown in this decide. `self._last = (request_id, ranking[0])` is kept
   only so `learn` knows what was proposed; it changes no answer.
7. One line per question to `run_dir/questions.jsonl` (2.2).

A card that carries a mark and has no visible note is on the table with its title only, so the question IS asked.
That is how a rule that lives only in the weights gets used (D0).

`learn(request, feedback)` step by step:

1. `proposed` = the choice of the last decide for this request.
2. Accepted, or R1 / F-GIVEN / F-S2 (no correction is used: `not corrections_on_cards and not weekly_train`):
   keep `WeekRecord(request, feedback, proposed, ())` when `weekly_train`, else nothing. Done.
3. `filings` = `self.cards.plan_correction(...)` when `fc.filing == "key"`, else
   `filing.file_by_model(self.ensure_model(), request, feedback, proposed, self.index, fc.filing_min)`.
4. For each filing with a card: `self.cards.is_repeat(filing)` -> `repeat_cards[card] += 1` and one line to
   `run_dir/repeats.jsonl` `{"week", "request_id", "card", "sentence"}`.
5. One line per filing to `run_dir/filing.jsonl` (2.3).
6. `corrections_on_cards` (R2, R4) -> `self.cards.apply_filings(filings)`.
7. Keep `WeekRecord(request, feedback, proposed, tuple(filings))`.

`end_week(week)`:

1. `weekly_train` -> `event = week_trainer(week, self, self.run_dir, fc.weekly, self.trainer)`; keep the event;
   when it has no `"error"` and its adapter differs: `self.adapter = event["adapter"]`, close the score model
   (the next question loads the new adapter).
2. Always: write `run_dir/cards/weekNN/`; clear `week_frames`, `week_records`, `repeat_cards`; `week_start = None`.

`src/argo/fresh/filing.py` (the model decides the card):

```python
def candidates(request: Request, proposed: str, index: NameIndex) -> list[tuple[str, str, str]]
    # (card key, kind, display), only cards of this email: the customer, the load port, each discharge port,
    # the ship the system answered (when proposed is a vessel id), and the house card.
def file_by_model(model: ScoreModel, request: Request, feedback: Feedback, proposed: str, index: NameIndex,
                  file_min: float, log: list[dict] | None = None) -> list[Filing]
    # Only when feedback.accepted is False. For each sentence of rule_sentences(feedback.message): one
    # filing_prompt per candidate, P(yes) each; the candidate with the highest P(yes) gets the sentence; when
    # the highest is below file_min the sentence goes on no card (card ""). way "model".
    # `log` (when given) gets {"sentence", "candidates": [{"card", "p_yes"}], "chosen"} per sentence.
```

The note stored is the sentence as the operator said it. The card title above it says whom "they" means. The
filing code sees the request and the operator's message, nothing else: the wall holds.

`src/argo/fresh/solution2.py`:

```python
ALLOWED, NOT_ALLOWED = " allowed", " not"   # one token each after "<ship>:"
S2_TEXT = "For each ship, write one line: <ship>: allowed or <ship>: not allowed."

def s2_prompt(req: RequestView, customer_card: CardView | None, house_card: CardView | None,
              ships: Sequence[tuple[ShipFacts, CardView | None]], seed: int) -> tuple[str, list[int]]
    # cards, request line, one facts line per ship in a seeded random order (seed + request id), S2_TEXT.
    # Returns the prompt and the shown order (indexes into `ships`).
def s2_answer(names_in_order: Sequence[str], allowed: Sequence[bool]) -> str
    # "Nordic Crest: allowed\nSilver Crest: not allowed"  (training label; the chat line is "Answer: " + this)
def read_allowed(model: ScoreModel, prompt: str, names_in_order: Sequence[str]) -> list[bool]
    # greedy: cont = " " + lines so far + ("\n" if any) + f"{name}:"; allowed iff
    # model.p_first(prompt, cont, ALLOWED, NOT_ALLOWED) >= 0.5; the chosen word is added to the lines.
def s2_cases(reqs: Sequence[MadeUpRequest], seed: int) -> list[Case]
    # one Case per request: question "s2", shape = "s2", answer = s2_answer(...), prompt = s2_prompt(...).
    # They are Case objects, so practice.wall_problems and cases.write_cases work unchanged. No Q1 cases.

class Solution2System(FreshSystem):
    # Q1 is answered by the SOLUTION-1 adapter (plan 7.3: "question 1 is shared with solution 1"):
    #   a) fc.s2_q1_from set and its questions.jsonl has a Q1 line for this request id -> that P(yes) is used
    #      with the frozen q1 threshold (the solution-1 gate C asked the same email with the same cards);
    #   b) else the solution-1 model is loaded through model_factory(fc.adapter), asked, and closed again
    #      before the solution-2 model is used (one model at a time; slow, counted in fresh.json "q1_swaps").
    # Ships: when the customer card, all ship cards and the house card are empty: the calculator's ship.
    # Else one s2 prompt, scored with model_factory(fc.s2_adapter); the answer is the first table ship
    # (calculator order = best money) marked allowed, else NO_SHIP. No learning (preset F-S2).
    # questions.jsonl lines of the ship list have "q": "s2" and "adapter": <s2 adapter>; Q1 lines carry
    # "adapter": <solution-1 adapter> and "from": "log" | "model".
```

### 1.6 `src/argo/fresh/practice.py` (WP5)

```python
SHAPES = ("port_closed", "port_reopened", "customer_blocked", "age_limit", "scrubber",
          "distance_limit", "named_ship")
YES_SHAPES = ("other_ship", "rule_passed", "rule_ended", "ship_rule_on_q1", "other_fact", "title_only")
    # "note on the table, answer still yes" (plan 7.1). "title_only": a card with its title and NO note
    # (the shape of a marked card, D0). Before weekly training the right answer there is always "yes".
FILE_SHAPES = ("file_right", "file_wrong_card", "file_no_rule")
    # filing cases: the right candidate (yes), a wrong candidate (no), a correction without a rule (every
    # candidate is no). Hard ones on purpose: "They do not take {ship}" belongs to the customer, not to the
    # ship; a distance rule belongs to the house, not to the customer.
FORBIDDEN_LIMITS = ((4500.0, "nm"),)       # the house ballast limit is an operator rule: never in practice

NAMES: dict[str, tuple[str, ...]]      # made-up customers, ports (with fake LOCODEs "ZZ..."), ships, commodities

def make_requests(n: int, seed: int, weights: dict[str, float] | None = None,
                  shapes_out: Collection[str] = ()) -> list[MadeUpRequest]
    # Limits: years 8 to 25, distances 2,000 to 7,000 nm in steps of 100, WITHOUT any FORBIDDEN_LIMITS value.
    # shapes_out (29 Nov, PLAN_ABLATION change 8; config key fresh.practice.shapes_out, passed by the scripts):
    # "no" shapes that are never drawn, also not as a second rule or a ship rule on Q1. ("named_ship",) also
    # leaves out its only yes twin "other_ship". A name that is no "no" shape is a ValueError. () = as before,
    # the same cases for the same seed.
def cases_of(reqs: Sequence[MadeUpRequest]) -> list[Case]       # Q1 and Q2 cases, half yes half no overall
FILE_RULE_OF: dict[str, tuple[str, str, str]]   # "no" shape -> (card kind, sentence with the key, plain sentence)
FILE_RULES = tuple(FILE_RULE_OF.values())        # all six, in the old order (gate A's filing trials use them)
def file_rules(shapes_out=()) -> tuple[...]      # FILE_RULES without the sentences of the shapes that are out
def filing_cases(n: int, seed: int, shapes_out: Collection[str] = ()) -> list[Case]
    # question "file", built with questions.filing_prompt from made-up corrections in BOTH operator styles
    # (with the key and plain); half yes, half no. No sentence of a shape in shapes_out.
def make_cases(n: int, seed: int, weights: dict[str, float] | None = None, filing_share: float = 0.0,
               shapes_out: Collection[str] = ()) -> list[Case]
    # n cases in total: round(n * filing_share) filing cases, the rest Q1/Q2 cases; `weights` raise the share
    # of weak shapes in rounds 2 and 3
def history_cases(history: Sequence[HistoryRecord], handbook: str, documents: Sequence[Document],
                  news: Sequence[NewsItem], seed: int) -> list[Case]
    # Real history/train cases with a CardBook built like FreshSystem.start (no corrections, no hand notes):
    # Q2 "yes" for the chosen ship; Q2 "no" for a ship above the chosen one only when a shown card note
    # explains it (facts line with a MORE_THAN match); Q1 "no" when chosen is NO_SHIP and a visible port note
    # says "closed", "suspended" or "no cargo operations". Otherwise only the "yes". Old operator notes are not
    # filed (plan 6.3). Raises ValueError when a document or news item is dated on or after the last history
    # email (a guard against stream-period items).
def paul_cases(path: Path | None) -> list[Case]      # [] when the path is None or the file is missing (D9)
def without_shapes(cases: Iterable[Case], shapes_out: Collection[str] = ()) -> list[Case]
    # 29 Nov: for cases made elsewhere (Paul's, an earlier round's): drops a case of a shape in shapes_out, a
    # case of a "yes" shape that is only ever its twin ("other_ship" for "named_ship"), and every case with the
    # pair_id of one of these. Paul's file: 420 cases, 360 left (his 30 named-ship pairs go). () keeps all.
def wall_problems(cases: Sequence[Case], real_names: Iterable[str]) -> list[str]
    # Empty when clean. Finds: a real customer, port, ship or commodity name in a made-up case; a case that
    # states a Parana scrubber rule, a Maghreb Milling / Elbe Trader rule or the Delta Fert block for its real
    # customer; a made-up case whose `limit` is in FORBIDDEN_LIMITS or whose prompt has "4,500 nm"/"4500 nm".
```

Every "no" case has its reason in a shown note plus the facts line ("more than ..."). `practice.py` reads nothing
from the world: no `Course`, no `open(`, no file paths (only `paul_cases` reads the one file it is handed).
`history_cases` gets public objects handed in by `scripts/fresh_practice.py`, and **only these**:
`course.history("train")`, `course.handbook`, and `docs, news = course.before_stream()`.

### 1.7 `src/argo/fresh/weekly.py` (WP7)

Weekly training runs **inside the run process**, which already runs under the guard and holds the lock. It calls
the trainer directly (`brain.train_adapter` starts `scripts/mlx_lora.py` as a child). It never calls
`scripts/guard.py`: a nested guard would wait for ever on the lock its own parent holds.

```python
def trained_cards(system: FreshSystem, book: CardBook, week_end: datetime, ended: bool | None = None) -> list[str]
    # "Every card that changed in that week" (plan 7.2): book.changed_cards(system.week_start, week_end)
    # plus every card in system.repeat_cards (a repeat mistake trains the card again, also when it did not
    # change). Minus the cards with book.has_known_end(card, week_end): they get no closed-book cases (D14).
    # 29 Nov (PLAN_CENTRAL change 5): with `ended` (default: fresh.weekly.train_ended, WeeklyConfig.train_ended,
    # default False) nothing is taken away: port cards and cards with a known end are trained too, with the
    # open-book answer as the target (a closed port gives "no" cases on question 1, a reopened one "yes" cases).
def open_book_cases(week: int, cards: Sequence[str], book: CardBook, frames: Sequence[Request],
                    history_by_customer: dict[str, list[Request]], model: ScoreModel, wc: WeeklyConfig,
                    boost: dict[str, int], rng: random.Random) -> list[Case]
    # For each card, questions with the card ON the table (prompts exactly as decide builds them from `book`):
    #   customer card: Q2 for every ship in the tables of that customer's frames (this week's stream requests,
    #     then history requests of that customer), up to wc.frames_per_card frames;
    #   ship card: Q2 for frames whose table has the ship; house card: Q2 for every ship of this week's frames;
    #   port card: Q1 for frames that use the port (only reached when the card has no known end).
    # A card in `boost` gets round(wc.frames_per_card * wc.weak_boost) frames, and for each kept "no" answer a
    # near-miss partner when the frames have one (the same request with a ship that the rule just allows).
    # Keep an answer only when max(p, 1 - p) >= wc.sure (0.9). Plus wc.other_customers (2) other customers,
    # the same questions with their own cards (shape "other_customer").
    # Each kept case is stored CLOSED BOOK: the same prompt, with the trained card replaced by
    # view.without_notes() (title only) and the other cards unchanged. answer = the open-book answer,
    # open_p_yes = p. This is exactly the prompt the system asks later when the note is gone (D0).
def real_cases(week: int, records: Sequence[WeekRecord], book: CardBook, cards: Sequence[str]) -> list[Case]
    # accepted -> Q2 yes for the chosen ship; corrected with a filed rule sentence -> Q2 no for the proposed
    # ship (or Q1 no when the right answer is NO_SHIP and the filing went on a customer card) and Q2 yes for
    # the right ship named in the message; corrected without a rule -> Q2 yes for the right ship only.
    # Prompts closed book for the cards in `cards`. Requests whose card has a known end give no case.
    # 29 Nov: `ended=True` (train_week passes wc.train_ended) keeps them. A rule on a PORT card gives question 1:
    # "no" when the right answer is NO_SHIP (the port is closed; said by the operator, not guessed, so its id goes
    # into side.stated and settle(real, opened, early, stated) never drops it for an open-book "yes"; not when a
    # card on its table got a note after the email came, as a port that reopens in the same week), else "yes"
    # (the port has reopened) plus Q2 "yes" for the right ship. A port rule gives no Q2 "no" for the proposed
    # ship (the port card is not on a ship question's table). Without `ended` no port card gets here: as before.
def replay_cases(run_dir: Path, week: int, n: int, practice_file: Path | None, n_practice: int,
                 seed: int) -> list[Case]
    # n closed-book cases sampled from run_dir/weekly/week01..week(week-1)/cases.jsonl, plus n_practice cases
    # from the practice cases file (cases.read_cases; [] when missing).
def train_week(week: int, system: FreshSystem, run_dir: Path, wc: WeeklyConfig, trainer) -> dict
    # 1. book = system.week_book(); week_end = received_at of the last week frame (or week_start + 7 days)
    # 2. cards = trained_cards(system, book, week_end)
    # 3. cases = open_book_cases(...) + real_cases(...), capped at wc.max_cases;
    #    write run_dir/weekly/weekNN/cases.jsonl
    # 4. replay (only if switches.replay): replay_per_new * len(cases) earlier cases
    #    + practice_per_new * len(cases) practice cases
    # 5. NO example at all (an empty week) -> skip the trainer, return
    #    {"week", "examples": 0, "seconds": 0, "adapter": system.adapter, "new": 0, "replay": 0, "cards": []}
    # 6. system.score_model.close(); system.score_model = None; brain.free_model();
    #    out = trainer(examples, run_dir/"weekly"/f"week{week:02d}",
    #                  LoraSettings.from_config(system.fc.brain, model=system.fc.model,
    #                                           learning_rate=wc.learning_rate),
    #                  epochs=wc.epochs, resume_from=system.adapter)
    # 7. system.cards.mark(card, display, start) for every card in `cards`, with start = the earliest start
    #    of the notes that changed it this week (for a repeat-only card: system.week_start). Marks are set on
    #    system.cards in every weekly_train run (R3, R4, R5), also when the training failed.
    # 8. returns {"week", "examples", "seconds", "adapter", "new", "replay", "cards", "repeats", "error"?}.
    #    On a failed training (exception or exit != 0): keep the old adapter, set "error". Never raises.
```

No exam email is ever a frame or a case: frames come only from `Day.requests` (stream) and history.

### 1.8 Eval side: `src/argo/eval/fresh_eval.py`, harness, operator (WP2)

This is outside the wall (it reads hidden labels). It is the one place that knows delta, carbon and rule kinds.

```python
RULE_KINDS = ("closed_port", "age_limit", "blocked_customer", "parana_scrubber", "ballast_habit")
OUT_KINDS = ("maghreb_elbe",)        # 29 Nov (PLAN_ABLATION change 8): the named-ship rule is out, like EU carbon
OPERATOR_KINDS = ("parana_scrubber", "ballast_habit")   # the 37 "only the operator" emails (28 + 9)
EXCLUDED_SYSTEMS = ("B4", "B5")     # never scored and never reported in anything fresh (plan 12.3)

def carbon_decides(course, request_id: str) -> bool
    # takes a PUBLIC id; maps with course.hidden_id; body moved from scripts/funnel.py:50-58
def rule_kind(course, request_id: str) -> str
    # moved from scripts/error_analysis.py cause() + EXCLUSION_CAUSE + new_ship_ids;
    # scripts/error_analysis.py then imports these from here. Still "maghreb_elbe" for a named-ship email.
def rule_is_out(course, request_id: str) -> bool
    # 29 Nov: carbon_decides or rule_kind in OUT_KINDS. Look world: 2 + 7 of the 331 stream emails (named ship:
    # REQ-01546, -01558, -01572, -01778, -01917, -01927, -01960; carbon: REQ-01801, -01975), 56 + 6 of the 600
    # change exams. Never counted, never in the grid; with operator.rules_out no feedback (harness, below).
def says_out_rule(message: str, reason_code: str | None = None) -> bool
    # 29 Nov: a reply about a rule that is out: reason code customer_refuses_ship or better_economics_ets, or the
    # named-ship words ("they do not take ") anywhere in the message (also in a "no ship" reply with several
    # rules). It comes when a system offers Elbe Trader to Maghreb Milling on a counted email (10 in the stream).
def counted(rows: list[dict], course) -> dict
    # decision rows -> {"n", "delta_n", "delta_right", "safe_n", "safe_broken", "carbon_left_out",
    #                   "named_ship_left_out", "automatic", "by_kind": {kind: {"n", "right"}}}; automatic rows
    #                   count as safe, rule_is_out rows are left out. Look world: stream 322 = 231 safe + 91 delta,
    #                   change exams 538 = 357 + 181
def right_card(course, request_id: str) -> str
    # The card a correction of this email belongs on, from the hidden reason: port closed -> "port:<LOCODE>";
    # blocked, age, scrubber -> "customer:<lower name>"; ballast -> "house"; no rule or a rule that is out -> "".
def filing_scores(run_dir: Path, course) -> dict
    # reads run_dir/filing.jsonl: {"n", "right", "wrong_card", "not_filed", "by_kind": {...}} over all
    # corrections that carry a rule; plus {"no_rule_n", "no_rule_filed"} for the others; a named-ship sentence
    # is not scored, only counted in "left_out" (29 Nov)
def grid_set(course, per_kind: int = 15) -> list[Request]
    # per rule kind: up to per_kind counted delta change exams of that kind, latest received_at first,
    # and up to per_kind counted safe change exams as controls (same customer for customer kinds, using EGALY
    # for closed_port, a table ship over 4,500 nm for ballast_habit). Deterministic. D2.
    # 29 Nov: 5 kinds, no named-ship cell: 72 delta + 64 controls = 136 emails at per_kind 15 (was 157), 10 at
    # per_kind 1. A Maghreb Milling email can now be a control of another kind: REQ-90572 (EGALY, week 8)
    # replaces REQ-90491 among the closed-port controls.
def grid_columns(course) -> dict[str, tuple[int, int | None]]
    # kind -> (first week, last week or None): closed_port (1, 5), parana_scrubber (2, None),
    # blocked_customer (4, None), age_limit / ballast_habit (1, None); from change_periods
def grid_table(rows: list[dict], course) -> dict
    # {"rows": {"after1": {kind: {"delta_right","delta_n","control_right","control_n"} | None}},
    #  "final": {kind: ...}, "forgetting": {kind: best earlier delta share - final delta share},
    #  "delta_weeks": {kind: [week of each grid delta email, sorted]}}
    # Review fix (28 Nov): a cell is None only BEFORE the rule starts. closed_port (rule ends after week 5) has
    # two halves: after1..after5 = delta numbers only (control 0 of 0, the controls are dated after the reopening
    # and no system can know them safe yet); after6..after8 = control numbers only (delta 0 of 0). `final` and
    # `forgetting` of closed_port use after5 (delta). Figures (WP9): draw a 0-of-0 half as "not asked", and say
    # from `delta_weeks` how many delta emails are dated before the rule could be known (D13).
def calculator_grid(course, per_kind: int = 15) -> dict
    # the grid cells of the calculator (B3) WITHOUT a run: for every email of grid_set the choice is the
    # first ship of request.table (NO_SHIP for an empty table). Same shape as one row of grid_table.
```

**29 Nov (PLAN_CENTRAL change 6): the column "Alexandria after it reopens" ("does it let go?").**
`REOPENED = "reopened"`. `is_reopened(course, request_id)`: a counted safe email (the calculator's ship is right)
whose load or discharge port is the port that closed in the test weeks (events `reopen`), dated on or after the day
it opened again. Look world: 67 change exams (48 of the change `alexandria_reopens`, 19 of other changes dated
after 5 Nov; 4 more are left out: EU carbon REQ-90321, -90401, -90509, the named ship REQ-90486) and 9 stream emails
(weeks 6, 7, 8: 4, 3, 2). Behind the config key `fresh.grid.reopened` (default false = as before; on in
`fresh_look.yaml` and `fresh_check.yaml`): `grid_plan`, `grid_set`, `grid_columns` and `calculator_grid` take
`reopened=True` and add the column (no delta emails; up to `per_kind` controls, latest first; it starts in the week
of the reopening, `(6, None)`). The cap is the same as for every cell: 15 of 67 (8 after a guard kill). In the look
world these 15 (and 8, and 1) are exactly the closed-port controls, so the grid set does not change (136 emails).
In ext-seed2 (57 such emails) the grid set does not change either (116 emails), but there 1 of the 15 is a Parana
control (REQ-90524) in place of a closed-port control. The column counts its emails on its own, also when they are
controls of another kind. The harness reads the switch as the hook `grid_reopened` (FreshSystem passes `fresh.grid.reopened`
through, like `grid_per_kind`) and writes `"grid": {"per_kind", "reopened": true}` into `config.json`;
`grid_table(rows, course, settings)` takes that "grid" and rebuilds the column's emails (`reopened_ids`). A run
without it (older runs, old configs) has no column. `forgetting` of the column is None (no delta emails); `final`
is its last round.

Harness changes (`src/argo/eval/harness.py`):

- `TIERS["gate"] = {"splits": ["stream", "weekly"], "weeks": 8}` (no change exams, no retention: gate C and the
  untrained test, about 520 emails instead of 1,700).
- `TIERS["tiny"] = {"splits": ["dev"], "weeks": 0, "max_emails": 10, "grid_max": 6}` (the smoke step, 5.7 H5):
  plays `history/dev` like tier "dev" but stops after 10 emails that were really asked (not automatic), then,
  when the world has change exams and the system has `grid_after_week`, one grid round on the first 6 emails of
  `grid_set(course, 1)` with round `"smoke"`. No test-week email gets feedback in this tier.
- `play(system, course, operator, run_dir, tier, run_id, model=None, cfg_path=DEFAULT_CONFIG, cfg: dict | None = None)`.
  `config.json` gets `config_merged_hash = merged_hash(cfg)` when `cfg` is given (because `config_hash` sees only
  the leaf file) and `"sets"` (the `--set` strings, passed inside `cfg["_sets"]` by the scripts, default `[]`).
- `set_run_dir`: called **once**, right after `run_dir.mkdir(...)` (today line 241), before the tier branch:
  `hook = getattr(system, "set_run_dir", None); hook and hook(run_dir)`. Both `system.start` calls come after it.
- Grid round: in `play()`, after `log.write({"kind": "end_week", ...})` (today line 278): when the tier is in
  `CHANGE_TIERS`, the world has change exams and `getattr(system, "grid_after_week", False)`:
  `saved = log.clock; h.exam(grid, "grid", day.week, f"after{day.week}"); log.clock = saved`, where
  `grid = fresh_eval.grid_set(course, getattr(system, "grid_per_kind", 15))` is built once.
- `quick_scores`: key `grid@<round>` for split "grid". `metrics.split_keys` and `rows_of`: the same for "grid", so
  `score_run` never mixes weeks.
- The two rules that are out (29 Nov, PLAN_ABLATION change 8; config key `operator.rules_out`, read by
  `Course.from_config` into `course.rules_out`; default False = as before). `Harness.stream_email`: an email with
  `fresh_eval.rule_is_out` is asked and logged, then gets no feedback (no feedback row, no `learn`), like an exam
  email; the same for a reply with `fresh_eval.says_out_rule`. Their ids go into `config.json` as `"no_feedback"`,
  next to `"rules_out": true`. Look world, a system that takes the first ship: the 9 left-out stream emails get
  none, the other 268 of the 277 asked stream emails do; a system that offers Elbe Trader whenever she is in the
  table: 19 get none. The course hands over no EU ETS memo: `Course.documents_at` leaves out the document whose
  hidden part has the allowance price (`ETS_MEMO_KEY = "eua_usd"`; DOC-005 of 29 Oct in every world), so
  `days`, `before_stream`, the handbook and the old month of tier dev never have it.

`scripts/run.py` changes: `--set KEY=VALUE` (repeatable, `argo.config.apply_sets`); `--runs-dir` (default
`runs_root()`); passes `cfg=` to `play`; `OperatorDoor.for_course(course, explain=(cfg.get("operator") or {}).get("explain", False))`.

Operator changes (`sim-ext/operator_sim.py`, `src/argo/sim/operator.py`). Never `argo-sim/`.

- `Operator.__init__(self, data_dir='data', silent_scrubber=None, explain=False)`. `explain` is `False` (old
  replies), `True` (reasons **with the key**, plan 6.2) or `"plain"` (the same reasons **without the key**, as a
  person answering this one email). `True` and `"plain"` force `silent_scrubber=False` and read
  `world/events.json` closure windows (`hist_closure`/`hist_reopen`, `closure`/`reopen`) to name the closed port.

  | Hidden reason | `explain=True` | `explain="plain"` |
  |---|---|---|
  | Port closed | `Port rule for {port name}: the port is closed, we do not quote there.` | `{port name} is closed, we do not quote there.` |
  | Customer blocked | `Customer rule for {customer}: we do not quote their cargoes.` | `We do not quote their cargoes.` |
  | Age limit | `Customer rule for {customer}: they only take ships of 15 years or younger. Take {good}.` | `They only take ships of 15 years or younger. Take {good}.` |
  | Named ship | `Customer rule for {customer}: they do not take {bad}. Take {good}.` | `They do not take {bad}. Take {good}.` |
  | Scrubber | `Customer rule for {customer}: they do not accept ships with a scrubber. Take {good}.` | `They do not accept ships with a scrubber. Take {good}.` |
  | Ballast | `House rule: we do not ballast more than 4,500 nm. Take {good}.` | `We do not ballast more than 4,500 nm. Take {good}.` |
  | No ship allowed by customer rules | the rule sentence of every feasible ship with an exclusion, each sentence once, without "Take {good}.", then `No ship for this one.` (a ballast exclusion gives the house sentence) | the same with the plain sentences |

  Corrections without a rule: `We can do this one with {good}.` and `{good} earns more. Go with {good}.` (no money
  number, D6), the same in both modes. **Reopened port** (29 Nov, PLAN_CENTRAL change 4): a wrong "no ship" on an
  email that a ship can do, to a cargo port whose closure ended before the email came (`hist_reopen` or `reopen`;
  the last one when there are two), says so first: `Port rule for {port name}: the port has reopened. We can do
  this one with {good}.` (plain: `{port name} has reopened. We can do this one with {good}.`). The reason code stays
  `should_offer`, so every user of the codes stays as it was. The key way files the sentence on that port's card
  after the closed-port note, so the card ends with the reopening. Look world: REQ-01811 (5 Nov, Alexandria);
  Iskenderun emails after 6 Jul get it too. The eval side knows the sentence: `fresh_eval.sentence_kind` gives
  "reopened_port" ("has reopened"), and `right_card` / `filing_scores` want the card of `reopened_port(course,
  request_id)` (the same rule), so filing it there is scored right. Full ship names always (`vessels[vid]['name']`, never `_name()`, D5). The
  ballast limit is a copied constant `MAX_BALLAST_NM = 4500` (do not import `generate_course.py`). `reason_code`
  values do not change and never leave the eval side.
- `OperatorDoor.__init__(self, sim_dir=SIM_DIR, data_dir=None, explain=False)`: passes `explain` to `Operator`
  only when it is set (Paul's `argo-sim/operator_sim.py` has no such argument), and skips the "No. Take X." rewrite
  when it is set. `OperatorDoor.for_course(course, explain=False)`.

### 1.9 The two model scripts (WP8)

`scripts/fresh_practice.py --run-id ID --round N [--resume ADAPTER_DIR] [--weak RESULT_JSON] [--cases N]
[--solution 2] [--config configs/fresh_look.yaml] [--set K=V ...] [--fake]`

- Round 1: `practice.cases` in total = `filing_share` filing cases + `history_share` history cases
  (`practice.history_cases(course.history("train"), course.handbook, *course.before_stream(), seed)`, nothing
  else from the world) + made-up Q1/Q2 cases + Paul's pairs when the file is there. Later rounds: `extra_cases`
  weighted to the weak shapes of `--weak` (its `weak_shapes`) + `replay_cases` from the earlier rounds'
  `cases.jsonl`. `--solution 2`: `solution2.s2_cases(practice.make_requests(practice.s2_cases, seed), seed)`.
- Runs `practice.wall_problems` (real names from every split of ext-1 and ext-seed2, read on the script side) and
  stops with exit 2 when it is not empty. Drops cases over 1024 tokens (tokenizer only:
  `transformers.AutoTokenizer.from_pretrained(snapshot_download(model, local_files_only=True))`; with `--fake`:
  `len(prompt) // 4`). Writes `RUNS/ID/cases.jsonl`, calls `make_trainer()(examples, RUNS/ID/work, settings,
  epochs, resume_from)`, writes `RUNS/ID/done.json {run_id, round, cases, dropped_long, by_shape, iters, seconds,
  adapter}`. Exit 1 when the training failed (no `done.json`).

`scripts/fresh_gate.py --gate A|B|C --run-id ID --round N [--system F-GIVEN|F-S2] [--adapter DIR|none]
[--thresholds-from GATE_B_ID] [--config ...] [--set K=V ...] [--fake]`

- **The flags win over `chosen.json`.** The script always sets `fresh.adapter_override` (`--adapter`, default
  "none") and `fresh.thresholds_override` (the thresholds of `RESULTS/gates/<GATE_B_ID>/result.json`, or the
  config's `fresh.thresholds` when the flag is not given). For `--system F-S2`, `--adapter` is the solution-2
  adapter (`fresh.solution2.adapter`) and the solution-1 adapter stays the one of `chosen.json`.
- A: `gates.a.cases` new made-up cases (seed `seeds.global + gates.a.seed_offset + round`), P(yes) per case, pass
  when catch >= 0.9 of "no" cases, wrong "no" <= 0.03 of "yes" cases, every shape >= 0.8. Writes `weak_shapes`.
  Plus the filing part: `gates.a.filing_cases` made-up corrections, `file_by_model` on each, share with the right
  card; reported with `bar_met`, it never fails the gate.
- B: `harness.play(tier="dev")` with `F-GIVEN` and `configs/fresh_gateb.yaml` into `RUNS/ID/`; then picks (q1, q2)
  from `gates.b.grid` by replaying `questions.jsonl` (every ship was asked, also when Q1 said no): the pair with
  the most delta right among the pairs with safe right >= 0.97; ties go to the higher thresholds. Pass when that
  pair reaches delta >= 0.5. When no pair reaches the safe bar: the pair with the highest safe share is written,
  `passed: false`. `thresholds` is always written. This picks and freezes the "sure enough" lines (plan 6.1).
- C: `harness.play(tier="gate")` with the given system, the adapter and the thresholds, into `RUNS/ID/`; pass by
  `gates.c`. Writes `weak_shapes` from the rule kinds that missed (closed_port -> port_closed and port_reopened,
  blocked_customer -> customer_blocked, age_limit -> age_limit, ballast_habit -> distance_limit,
  maghreb_elbe -> named_ship, parana_scrubber -> scrubber; safe broken -> the YES_SHAPES).
- Every gate writes `result.json` then `done.json` (2.5). Exit 0 also when the gate fails (the night reads
  `passed`); exit 1 only on a crash.
- Dry-run switches, read **only** with `--fake`: `FRESH_FAKE_UNTRAINED=pass|fail` (default `fail`) forces `passed`
  of every gate with `--round 0`; `FRESH_FAKE_GATES` (default `pass`) is a comma list, one entry per round: `pass`,
  or the letter of the gate that fails in that round (`a`, `b`, `c`); a round past the end of the list uses the
  last entry. The numbers are still computed from the `ReadingFake` play; `forced` records the switch.

### 1.10 The report scripts (WP9)

All four run without a model and without the guard. All accept missing pieces: a missing run, gate or file is
written as "did not run" with the reason from `NIGHT/STATUS.md` when there is one, never as 0, and never as an
error. Each exits 0 unless its own output folder cannot be written. Systems in `EXCLUDED_SYSTEMS` (B4, B5) are
left out everywhere.

- `fresh_scores.py [--runs ID ...] [--out RESULTS/scores.json]` (default: every `fresh-*` run with a `log.jsonl`
  under `RUNS`, also half-finished ones, marked "not finished"): per run: counted stream (delta right, safe
  broken, n), per week, per kind, before and after the first correction per kind (the first stream feedback with
  `accepted: false` on an email of that kind), the operator-only emails (44; 37 since the named-ship rule is out,
  29 Nov), change exams own and end, asked and
  skipped per question, questions with a title-only card, the grid with forgetting, `filing_scores`, repeat
  mistakes per week and per kind, "it works" (`gates.works`). Marks n < 20 "too few to trust". **The calculator
  row** comes from the existing run `runs/ext1-b3-full` (stream numbers, counted the same way), and its grid cells
  from `fresh_eval.calculator_grid` (no run needed). 29 Nov (PLAN_CENTRAL sections 4 and 6): the three rules the
  operator teaches in the weeks (closed port, Parana, Delta Fert) and the reopening are in all three measures
  under fixed names: `before_after["reopened"]` (the 9 safe stream emails to Alexandria after 5 Nov,
  `fresh_eval.is_reopened`; the first correction is the first rejected feedback on one of them), `repeats.by_kind`
  lists every kind of rule and `"reopened"` with 0 when none (the operator's sentence kind `reopened_port` is
  counted as `"reopened"`), the grid column `"reopened"` (1.8), and `let_go`: right on all of these emails, the 9
  of the stream and the 67 change exams at their own date and after the last week (a note shows only on emails
  dated on or after it, D13: in the fake R2 run the 3 change exams of 5 Nov before the first reopening
  correction stay wrong, 64 of 67, also at the end). The port card carries both the closure and the
  reopening, so in a run with weekly training the system logs even the FIRST "the port has reopened" as a repeat
  (the closure's training mark, D31); the scores read `filing.jsonl` and leave that first sentence of each card out
  (`first_reopening`).
- `fresh_funnel.py --run ID`: writes `RESULTS/funnel_<run id>.md` and `.json`. For the 98 delta emails (91 since
  29 Nov: EU carbon and named-ship emails are left out everywhere), by kind of
  rule, five stages: **could know** (the rule is in a document or the news, or the operator has already given
  it; 29 Nov: for a run with `"stream_docs": false` in its fresh.json only the handbook counts as a document,
  `written_kinds`, so the first email of the closed port and of the blocked customer is lost there, as Parana's
  first email), **filed right** (a note that carries the rule is on the right card, or the card carries a mark), **found**
  (that note or mark was in the prompt of this email), **asked** (the skip rule did not skip it), **right** (the
  final answer is right). Plus two numbers per run: unneeded notes per prompt (mean and largest) and prompt tokens
  per question (from `"tokens"` in the question log).
- `fresh_figures.py`: the charts of plan 9.3 into `RESULTS/figures/` (matplotlib 3.11 is installed), one chart per
  file, the calculator as the baseline in every chart.
- `fresh_report.py`: `RESULTS/REPORT.md`, the 8 parts of plan 13, every number with its n and the file it came
  from. It reads `RESULTS/scores.json`, `RESULTS/gates/*/result.json`, `RESULTS/chosen.json` (its `mode` and
  `why`), `RESULTS/funnel_*.json`, `NIGHT/STATUS.md`, `NIGHT/plan.json`, `NIGHT/smoke.json`, `removed.json`. Part 7
  and 8 list every step with its state: ran, skipped, cut, killed, timed out, failed, each with its reason. In
  every table the key runs carry the label "filing by key (given)" and `fresh-r4file` "filing by the model". The
  report names the smoke step as a run on old emails (history/dev).

Words for the course, used in tables, the report and the talk: weekly training on the changed cards is "training
on the delta" (F7). Filing by the model is "the memory takes its own notes" (F4). The funnel is "what makes the
delta hard" (F10). Repeat mistakes are "the loop that practices the hard cases" (F8). The operator's overrule is
the signal (F5). No search with embeddings is used: in this world every rule hangs on a name, so a smarter search
could not show a gain; the paper says this as a limit.

---

## 2. Files on disk

`RUNS` = `runs_root()`, `RESULTS` = `results_root()`, `NIGHT` = the night folder (5.1).

### 2.1 The run folder of a fresh system

```
RUNS/<run_id>/fresh.json                 switches, model, adapter + sha256 of adapters.safetensors (when the
                                         file exists), thresholds, filing way, where adapter and thresholds came
                                         from ("override" | "chosen" | "config"), q1_swaps (F-S2)
RUNS/<run_id>/questions.jsonl            one line per question (2.2)
RUNS/<run_id>/filing.jsonl               one line per operator sentence (2.3)
RUNS/<run_id>/repeats.jsonl              one line per repeat mistake: {"week", "request_id", "card", "sentence"}
RUNS/<run_id>/cards/weekNN/house.txt     NN = 00 after start, 01..08 after each end_week
RUNS/<run_id>/cards/weekNN/customer/<slug>.txt     slug: lower case, spaces -> "-" ("parana-grains")
RUNS/<run_id>/cards/weekNN/port/<LOCODE>.txt
RUNS/<run_id>/cards/weekNN/ship/<vessel_id>.txt
RUNS/<run_id>/cards/weekNN/cards.json    CardBook.to_json(): {"notes": [...], "unfiled": [...], "marks": {...}}
RUNS/<run_id>/weekly/weekNN/cases.jsonl  the week's closed-book cases (Case.to_dict() per line)
RUNS/<run_id>/weekly/weekNN/adapter/     the adapter after week NN
```

One `.txt` file per card that has a note or a mark. Text format, one note per line, oldest first:

```
# customer card: Parana Grains
# trained since 2026-10-17
2026-10-17 | operator | REQ-01234 | Customer rule for Parana Grains: they do not accept ships with a scrubber.
2026-10-02 | news | NEWS-0067 | until 2026-11-05 | Alexandria: port closed ...
```

Fields: `start date | source | origin | [until <date> |] text`. The line `# trained since` is there only for a
marked card. To take a wrong note out by hand: delete its entry in `cards.json` (the `.txt` files are for reading
only) and start a run with `fresh.cards.from_json: <path>` (section 3). Test (WP4): a note deleted from
`cards.json` is not on the card in the next run. The harness also logs every add, remove and mark as
`{"kind": "notebook", "op", "entry", "at"}` rows.

### 2.2 Question log

`RUNS/<run_id>/questions.jsonl`, one line per question (asked or skipped):

```
{"call": 17, "request_id": "REQ-01234", "at": "2026-10-09T08:00:00+00:00", "q": "q2", "vessel_id": "AB-04",
 "asked": true, "p_yes": 0.031, "answer": "no", "cards": ["customer:parana grains"],
 "note_ids": ["customer:parana grains#1"], "title_only": [], "tokens": 212, "extra": false,
 "prompt": "..."}   # "prompt" only when fresh.log_prompts is true
```

`call` counts `decide` calls. The n-th `decide` call is the n-th non-automatic decision row of `log.jsonl` (the harness
does not call `decide` for automatic emails), so the score scripts join on that. Skipped questions have
`"asked": false, "p_yes": null, "answer": "yes"`. `title_only` lists the marked cards shown without a note.
`extra: true` marks a question asked only because of `ask_all_ships` (it did not change the answer). Q2 lines are
written in table order (calculator order), so gate B can replay any pair of thresholds from this file alone.

### 2.3 Filing log

`RUNS/<run_id>/filing.jsonl`, one line per operator sentence of a correction:

```
{"request_id": "REQ-01234", "week": 2, "sentence": "They do not accept ships with a scrubber.", "way": "model",
 "candidates": [{"card": "customer:parana grains", "p_yes": 0.91}, {"card": "ship:AB-04", "p_yes": 0.22}, ...],
 "chosen": "customer:parana grains", "p_yes": 0.91, "repeat": false}
```

In the key way `candidates` is `[]` and `p_yes` is null. `chosen` is `""` when the sentence went on no card.

### 2.4 Training data, accepted by `scripts/mlx_lora.py`

`argo.models.brain.train_adapter(examples, work_dir, settings, epochs, resume_from)` writes
`<work_dir>/data/train.jsonl` itself (via `train.write_data_dir`). Each line (`ranker.training_example`):

```
{"messages": [{"role": "user", "content": "<prompt>"}, {"role": "assistant", "content": "Answer: yes"}]}
```

With `--mask-prompt` only `Answer: yes` is trained, and the token trained is the token `MlxScoreModel` reads.
Filing cases have the same form. Solution 2 lines: assistant content `"Answer: " + s2_answer(...)`. Every case must
fit `max_seq_length 1024` tokens (the tokenizer only, see `fresh_practice.py`); longer ones are dropped and counted.

Our own case files, for replay, the wall test and the report (not given to mlx_lora):

```
RUNS/fresh-practice-ext1-<n>/cases.jsonl      Case.to_dict() per line
RUNS/<run_id>/weekly/weekNN/cases.jsonl       Case.to_dict() per line
```

### 2.5 Adapter paths, gate results, chosen.json

| What | Work dir (train_adapter) | Adapter |
|---|---|---|
| Practice round n | `RUNS/fresh-practice-ext1-<n>/work` | `RUNS/fresh-practice-ext1-<n>/work/adapter` |
| Weekly, week w of run R | `RUNS/<R>/weekly/week0w` | `RUNS/<R>/weekly/week0w/adapter` |
| Solution 2 practice | `RUNS/fresh-s2practice-ext1-1/work` | `RUNS/fresh-s2practice-ext1-1/work/adapter` |

Every gate writes `RESULTS/gates/<id>/result.json` and then `RESULTS/gates/<id>/done.json`:

```
{"gate": "A"|"B"|"C", "run_id": "...", "round": 1, "passed": true, "forced": null | "pass" | "fail",
 "numbers": {...}, "weak_shapes": {"age_limit": 2.0, ...}, "thresholds": {"q1": 0.8, "q2": 0.7},   # B only
 "filing": {"n": 200, "right": 187, "bar": 0.9, "bar_met": true},                                 # A only
 "adapter": "<path>" | null, "system": "F-GIVEN", "at": "..."}
```

`numbers` by gate: A `{"catch", "false_no", "by_shape": {shape: share}, "n"}`; B `{"safe_right", "safe_n",
"delta_right", "delta_n", "pairs_tried"}`; C `{"delta_right", "delta_n", "safe_broken", "safe_n", "by_kind"}`.

`RESULTS/chosen.json` (written by `scripts/fresh_nightlib.py choose`, 5.4):

```
{"adapter": "<RUNS>/fresh-practice-ext1-2/work/adapter" | null, "thresholds": {"q1": 0.8, "q2": 0.7},
 "practice_run": "fresh-practice-ext1-2" | null, "gate_b_run": "fresh-gateb-ext1-2", "gate_c_run": "..." | null,
 "round": 2, "mode": "full" | "limited", "why": "passed gate C in round 2", "at": "..."}
```

Adapter weights are never committed (`.gitignore` already covers `*.safetensors` and `runs/**/data/train.jsonl`).

### 2.6 The night folder

```
NIGHT/night.log          every log line of the night script
NIGHT/STATUS.md          one table line after every step: time | step | state | minutes | main number
NIGHT/heartbeat.txt      rewritten every 5 minutes: time, step, minutes in the step, progress
NIGHT/state.tsv          time, step, exit code, minutes (one line per try)
NIGHT/preflight.txt      the PASS / FAIL lines of the pre-flight
NIGHT/smoke.json         what the smoke step measured (5.7 H5)
NIGHT/plan.json          projected minutes per step and the steps that were cut
NIGHT/<step>.out         output of a step        NIGHT/<step>.killed    the guard stopped it (exit 137)
NIGHT/<step>.timeout     the watchdog stopped it  NIGHT/<step>.failed    it crashed twice
NIGHT/half/              half-written run folders that were moved away
NIGHT/running.pid, NIGHT/current_step, NIGHT/guard.log
```

States in `STATUS.md`: `done`, `skipped (<why>)`, `killed`, `timeout`, `failed`, `retried`, `cut (<why>)`.

---

## 3. Config keys

`configs/fresh_look.yaml` (WP3):

```yaml
# Fresh start (docs/plans/fresh-start-27nov.md): look world ext-1, operator with reasons.
extends: ext.yaml
operator:
  explain: true                 # false | true (with the key, plan 6.2) | plain (no key)
  history_reasons: true         # 29 Nov: old emails get the operator's reason too (argo.sim.course.history)
  rules_out: true               # 29 Nov: EU carbon and the named-ship rule are out: no feedback, no ETS memo (1.8)
fresh:
  model: mlx-community/Qwen2.5-3B-Instruct-4bit
  adapter: null                 # null = untrained base; used only when no override and no chosen file
  adapter_override: null        # a path or "none": wins over the chosen file, for the adapter ONLY
  chosen_file: chosen.json      # relative to the results root (env FRESH_RESULTS, default results/fresh)
  thresholds: {q1: 0.5, q2: 0.5}   # P(no) needed to say no; the chosen file wins when it exists
  thresholds_override: null     # {q1, q2}: wins over the chosen file (set by fresh_gate.py)
  ask_all_ships: false
  log_prompts: false
  filing: key                   # key | model: who decides the card of a correction
  filing_min: 0.5               # model filing: lowest P(yes) to put a sentence on a card
  cards:
    hand_notes: configs/notes/look_claude_a.yaml   # used only when the preset has hand_notes (F-GIVEN, F-S2)
    hand_notes_drop: [eu-carbon-cost, maghreb-elbe-trader]   # 29 Nov: the two rules that are out
    hand_notes_always: []       # gate B only (fresh_gateb.yaml)
    extra_notes: null           # bonus "wrong note in": a notes file filed in ANY preset
    from_json: null             # start from a cards.json (edited by hand, or R4's last week)
    drop_sources: []            # e.g. [operator]: taken out after from_json is loaded; marks stay
    history_notes: true         # 29 Nov: at the start, each old email's note goes on its card (1.5 start)
    stream_docs: false          # 29 Nov: only the operator teaches in the 8 weeks (1.5 begin_day); default true
  weekly:                       # R3, R4, R5
    sure: 0.9
    other_customers: 2
    frames_per_card: 20
    max_cases: 600
    replay_per_new: 1.0         # earlier weeks' closed-book cases per new case (R3, R4)
    practice_per_new: 0.5       # practice cases per new case (R3, R4)
    epochs: 1
    learning_rate: 2.0e-5
    weak_boost: 2.0             # frames factor for a card with a repeat mistake; 1.0 = off
    train_ended: true           # 29 Nov: port cards and cards with a known end are trained too (1.7); default false
  grid:
    per_kind: 15
    reopened: true              # 29 Nov: the column "Alexandria after it reopens" (1.8); default false
  solution2:
    adapter: null               # the solution-2 adapter (set by the night with --set)
    q1_from: null               # run folder of the solution-1 gate C: its Q1 answers are reused
  practice:
    cases: 6000                 # round 1, all kinds together
    extra_cases: 2000           # rounds 2 and 3, weighted to the weak shapes
    replay_cases: 1000          # rounds 2 and 3: earlier rounds' cases mixed in
    history_share: 0.15         # share of history/train cases in round 1
    filing_share: 0.2           # share of filing cases in every round
    s2_cases: 3000              # solution 2: one case per made-up request
    epochs: 1
    paul_pairs: null            # a file of Paul's 35 pairs, when his branch is on the laptop
    shapes_out: [named_ship]    # 29 Nov: made-up shapes never made, in practice, gate A and the smoke step (1.6)
  gates:
    a: {cases: 600, catch: 0.9, false_no: 0.03, shape_min: 0.8, seed_offset: 1000,
        filing_cases: 200, filing_min: 0.9}        # the filing part is reported, it does not fail gate A
    b: {safe_min: 0.97, delta_min: 0.5, grid: [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98]}
    c: {delta_min: 59, safe_broken_max: 6}
    works: {delta_min: 46, safe_broken_max: 6, operator_min: 19}   # "it works" (plan 5): 29 Nov, half of 91, half of 37
brain:                          # LoRA settings as in ext.yaml (rank 8, 8 layers, lr 2e-5, max_seq 1024)
  notebook_adapter: null
```

More configs (WP3), each `extends: fresh_look.yaml`:

- `configs/fresh_check.yaml`: plus the `data:` section of `configs/ext_seed2.yaml` (`dir: data/worlds/ext-seed2`,
  `version: argo-ext-1.0-seed20261202`) and `fresh.cards.hand_notes: null` (no hand notes for that world tonight).
  It also says `operator.history_reasons: true`, `operator.rules_out: true`, `fresh.cards.history_notes: true`,
  `fresh.cards.stream_docs: false`, `fresh.weekly.train_ended: true` and `fresh.practice.shapes_out: [named_ship]`
  once more (29 Nov).
- `configs/fresh_gateb.yaml`: `fresh.ask_all_ships: true`, `fresh.log_prompts: true`,
  `fresh.cards.hand_notes_always: [anatolia-age, maghreb-elbe-trader, ballast-limit]` (D1).
- `configs/fresh_filing.yaml`: `operator.explain: plain`, `fresh.filing: model`.
- `configs/fresh_noteout.yaml` (proof 5, take the note away): `fresh.adapter_override:
  runs/fresh-r4-ext1-1/weekly/week08/adapter`, `fresh.cards.from_json: runs/fresh-r4-ext1-1/cards/week08/cards.json`,
  `fresh.cards.drop_sources: [operator]`. Run as `F-R1`: R4's last adapter, R4's cards with the operator notes
  taken out and the **marks kept**, so the question is asked with the card's title only. `chosen_file` stays, so
  the thresholds are the frozen gate-B ones, the same as in R4. (The night passes the two paths with `--set`, so
  they also fit a dry run.)
- `configs/fresh_wrongnote.yaml` (proof 6): as noteout, plus `fresh.cards.extra_notes: configs/notes/fresh_wrong.yaml`,
  one made-up false note (`Customer rule for Atlas Cement: they do not take ships with a scrubber.`). "Out" is the
  noteout run.

The two old-note keys (29 Nov, PLAN_ABLATION.md changes 1 and 2) are off in every old config: there the old
emails keep the label's own `operator_note`, and no system files it. With `operator.history_reasons`, an old email
where the operator did not take the calculator's first ship gets the operator's reply to that ship as its note
(`argo.sim.course.calculator_reason`, the mode of `operator.explain`); an old email that the named-ship rule or EU
carbon decides gets none (`Course.rule_is_out`, decision of 28 Nov). The configs above get both keys from
`fresh_look.yaml`. In `fresh_filing.yaml` the operator speaks plainly, so the old notes have no key, and the start
(which files the key way only) puts none of them on a card.

The two rules that are out (29 Nov, PLAN_ABLATION.md change 8, decision of 28 Nov: EU carbon and the named-ship
rule). The keys `operator.rules_out: true` and `fresh.practice.shapes_out: [named_ship]` are in `fresh_look.yaml`
and once more in `fresh_check.yaml`, so every fresh config has them; every old config has neither (defaults: False
and [], the behaviour before). With them: no feedback on an email that one of the two rules decides, and none on a
reply that would state the named-ship rule; no EU ETS memo for any system (1.8, harness); no made-up named-ship
case in practice, gate A, solution 2 or the smoke step; Paul's cases and replayed cases of an earlier round go
through `practice.without_shapes`, so neither his named-ship cases nor their "other_ship" twins are trained (1.6;
`done.json` of the round says `paul_left_out`). `hand_notes_drop` also drops the hand note `maghreb-elbe-trader`
(F-GIVEN, gate B). The scores need no key: `fresh_eval.counted`, the grid, the funnel, the repeat mistakes, the gate
numbers and the report leave both rules out for every run (1.8). The bar
`works` follows: half of the 91 delta emails (46) and of the 37 operator-only emails (19). The gate C bar (59) is
the one of 98 delta emails; gate C is not in the night of PLAN_ABLATION.md, so it is left as it was.

Only the operator teaches during the 8 weeks (29 Nov, PLAN_CENTRAL.md section 6, changes 3 to 5, default 1 of its
section 8). `fresh.cards.stream_docs: false`: the news and memos of the test weeks are not filed (1.5 `begin_day`),
so the closed port, the blocked customer and the reopening are learned from the operator, like Parana. The operator
says the reopening when Argo wrongly says "no ship" to a port that is open again (1.8). `fresh.weekly.train_ended:
true`: weekly training also trains port cards and cards with a known end (1.7, decision D14 is then off), so the
weights can learn a closure and a reopening. Both keys are in `fresh_look.yaml` and once more in
`fresh_check.yaml`; every old config has neither (defaults true and false: the behaviour before). With a careful
reader (ReadingFake) and corrections on the cards (R2), the look world then gives 88 of 91 delta emails (59 of the
62 of the new rules, all 29 of the old ones) and 1 broken safe email (REQ-01811, the first one from Alexandria
after the reopening): the best possible of PLAN_CENTRAL.md section 4 (`tests/test_fresh_scores.py`).

Test (WP4, which builds `fresh_config`; with a temporary results root): the noteout and wrongnote configs resolve to the thresholds of
`chosen.json` and to the override adapter; a stale `chosen.json` does not change the adapter when
`fresh.adapter_override` is set.

The R1..R5 switches are the system names (`F-R1` .. `F-R5`, 1.5), so the five runs share one config file.

---

## 4. The work packages, in four waves

Rules for the waves: at most 3 packages at a time (plan 15). Inside a wave no two packages touch the same file.
A package imports only code of **earlier** waves (plus this file). Shared types that later packages need live in
wave 1 (`cards.Filing`, `cases.Case`, `cases.MadeUpRequest`, the config helpers).

| Wave | Packages |
|---|---|
| 1 | WP1 cards, facts, questions, cases · WP2 eval side (operator, harness, fresh_eval, run.py) · WP3 fresh start (removal, registry, configs) |
| 2 | WP4 system, filing, solution 2 · WP5 practice maker · WP6 night tools (pre-flight, step runner, night library) |
| 3 | WP7 weekly training · WP8 practice script and gates · WP9 scores, figures, funnel, report |
| 4 | WP10 night script and its dry-run tests · WP11 smoke step |

(The older numbering of this file had seven packages. Old WP1 is now WP1 + WP4, old WP2 is WP5 + WP8, old WP3 is
WP2, old WP4 is WP7, old WP5 is inside WP4, old WP6 is WP9, old WP7 is WP3 + WP6 + WP10.)

For every package: `src/argo/fresh/__init__.py` exists already (empty, nobody edits it). Nobody edits
`docs/AI_USE_LOG.md`; each package writes its one line into its final report and the lead adds it. Nobody edits
`argo-sim/`, `src/argo/schemas.py` or `src/argo/interfaces.py`. No package loads a language model, starts a
training, runs `scripts/guard.py` on a model job or calls `scripts/mlx_lora.py` for real (tokenizer-only checks are
allowed). Simple English in comments and docs.

Done for every package: its own tests pass, the full `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q`
is green except for failures that clearly belong to another package still being built (name them in the report),
and `ruff check` is clean on its files.

### Wave 1

**WP1: cards, facts, questions, cases** (spec: 1.1, 1.2, 1.3, 1.4, 2.1 card files, 2.2 fields)

- Owns: `src/argo/fresh/cards.py`, `facts.py`, `questions.py`, `cases.py`; `tests/test_fresh_cards.py`,
  `tests/test_fresh_facts.py`, `tests/test_fresh_questions.py`, `tests/test_fresh_cases.py`, `tests/fresh_helpers.py`
  (`assert_no_money`); the two wall lists (`tests/test_wall.py:14` `WALLED += ("fresh",)`, `tests/test_course.py:73`
  parametrize `+ ["fresh"]`).
- Imports: `argo.schemas`, `argo.models.ranker.MlxRanker` (only inside `MlxScoreModel`),
  `argo.models.system_hand` (`HandNote`), `argo.models.train.Example`. `questions.make_score_model` takes a
  `FreshConfig`, which does not exist yet: use a type name in quotes and read only `.model`.
- Tests (hand-computed answers): sentence split; the handbook age sentence lands on the Anatolia Steel card and
  nowhere else; NEWS "Alexandria: port closed" lands on `port:EGALY`; a ship sentence that names a customer goes on
  the customer card only; the same sentence twice is stored once (also with and without the key); `plan_correction`
  on "Customer rule for Parana Grains: ... Take Nordic Crest." gives one Filing on Parana's card and none on Nordic
  Crest's; "No ship for this one." gives nothing; a plain sentence (no key) gives a Filing with card `""`;
  `plan_correction` changes nothing, `apply_filings` adds the note; visibility (start, until); **the mark**: a
  marked card with no notes is not empty, renders its title line only, is returned by `q1_cards`/`q2_cards`, is not
  visible before its start, survives `to_json`/`from_json` and `drop_source("operator")`; `is_repeat` for the same
  sentence and for a marked card; `changed_cards` counts news and operator notes; `has_known_end` for a port card
  and for a "reopens" note; `copy()` is independent; `limits_in` and "more than"/"not more than" at 15 and 16
  years, 4,500 and 4,501 nm; no comparison when no limit is shown; the money test (1.2) for Q1, Q2 and filing
  prompts; `filing_prompt` text for the four kinds; `ReadingFake` on both phrasings (1.3); `MlxScoreModel` raises
  under `ARGO_FRESH_FAKE=1` and is never built in tests; `Case` round trip through `write_cases`/`read_cases`.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_cards.py tests/test_fresh_facts.py tests/test_fresh_questions.py tests/test_fresh_cases.py tests/test_wall.py tests/test_course.py`

**WP2: eval side: operator with reasons, harness hooks, grid, rule kinds, run.py** (spec: 1.0, 1.8)

- Owns: `sim-ext/operator_sim.py`, `src/argo/sim/operator.py`, `src/argo/eval/harness.py`, `src/argo/eval/metrics.py`
  (grid keys only), `src/argo/eval/fresh_eval.py` (new), `src/argo/config.py` (the four functions of 1.0),
  `scripts/run.py`, `scripts/error_analysis.py` and `scripts/funnel.py` (import the moved functions instead of
  their own copies); `tests/fixtures/operator_sim_cfc143e.py` (a frozen copy, made with
  `git show cfc143e:sim-ext/operator_sim.py`); `tests/test_operator_explain.py`, `tests/test_fresh_eval.py`,
  `tests/test_harness_grid.py`, `tests/test_config_sets.py`.
- Imports: nothing from `argo.fresh` (tests use a tiny fake system with `grid_after_week = True` and a
  `set_run_dir` that counts its calls).
- Tests: with `explain` off, every reply equals the reply of the **frozen copy** `tests/fixtures/operator_sim_cfc143e.py`
  (not `git show HEAD`, which would compare the file with itself after the commit) for every stream and weekly
  label against the predictions {calculator ship, "decline", every feasible ship}; with `explain=True`, one
  hand-checked reply per row of the table in 1.8; with `explain="plain"`, the same, no reply starts with a key,
  and for every email the accept/correct pattern and the good ship are the same as with `True`; no "USD" and no
  nickname in any reply of either mode; existing `tests/test_sim_ext.py::test_silent_scrubber_operator` and
  `tests/test_course_ext.py` still pass; `carbon_decides` gives 2 on the counted stream and 56 on change exams;
  stream counts 329 / 98 / 231 and the six kind counts of plan 5 (since 29 Nov 322 / 91 / 231 and five kinds:
  the named-ship rule is out, `tests/test_rules_out.py`); `right_card` for one email of each kind;
  `filing_scores` on a hand-made `filing.jsonl`; `grid_set` sizes per kind; `calculator_grid` on two hand-checked
  emails; the grid round writes rows with `split: "grid"`, `round: "after<w>"`, and the log clock after the grid
  equals the clock before it; tier "gate" plays 8 weeks without change rows; tier "tiny" stops after 10 asked
  emails and writes one grid round "smoke"; `set_run_dir` is called exactly once in the dev tier and in the
  stream tiers; `play(cfg=...)` writes `config_merged_hash`; `apply_sets` on four value kinds; `results_root` and
  `runs_root` follow the env vars; `run.py --set` reaches the config.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_operator_explain.py tests/test_fresh_eval.py tests/test_harness_grid.py tests/test_config_sets.py tests/test_harness.py tests/test_sim_ext.py tests/test_course_ext.py tests/test_course.py tests/test_error_analysis.py tests/test_funnel.py`
  and `argo-sim/` is byte-identical (`tests/test_course.py`).

**WP3: fresh start: remove the code solution, registry, configs** (spec: 3, D3, plan 12.3)

- Owns: deletions of plan 12.3 with the fallback of D3 (`src/argo/models/system_rules.py`, `HandFilterSystem` in
  `src/argo/models/system_hand.py`, `scripts/no_model_run.py`, `scripts/filter_stats.py`, `scripts/control_test.py`,
  `configs/ext_rules_*.yaml`, `configs/ext_handfilter_*.yaml`, and the tests of removed things:
  `tests/test_hand_filter.py`, `tests/test_control_test.py`, the cases in `tests/test_systems_rank.py` and
  `tests/test_rule_learner.py` that name removed systems); `src/argo/eval/systems.py`;
  `configs/fresh_look.yaml`, `fresh_check.yaml`, `fresh_gateb.yaml`, `fresh_filing.yaml`, `fresh_noteout.yaml`,
  `fresh_wrongnote.yaml`, `configs/notes/fresh_wrong.yaml`; `configs/jobs.yaml`, `configs/jobs_ext.yaml`,
  `scripts/night3.sh` (code-solution lines out, **and the B4 and B5 lines out of the two jobs files**);
  `.gitignore` (add `results/fresh-dry/`, `runs/dry-*/`, `runs/fresh-night-dry/`); `results/fresh/removed.json`
  (what was removed, what was left and why); `tests/test_fresh_configs.py`.
- `system_filter.py` and `rule_learner.py` stay as files with their tests (the funnel imports them, D3); only the
  system names go.
- Registry: `SYSTEMS = (*BASELINES, <old V names without V3-filter, V4a-filter, V3-hand-filter, V4a-rules>, *FRESH_NAMES)`
  with a literal `FRESH_NAMES = ("F-R1", "F-R2", "F-R3", "F-R4", "F-R5", "F-GIVEN", "F-S2")` (no import of
  `argo.fresh` at module level); in `make_system`: `if name in FRESH_NAMES: from argo.fresh.system import
  make_fresh_system; return make_fresh_system(name, cfg, model=model, score_model=ranker)`.
- Tests: every fresh config loads with `load_config` and has the keys of section 3; `fresh_check.yaml` points at
  ext-seed2; no fresh config points at the exam world; `fresh_filing.yaml` has `explain: plain` and `filing: model`;
  the noteout and wrongnote configs keep `chosen_file` and set `adapter_override` (the resolve test of section 3
  is added by WP4, which builds `fresh_config`); `FRESH_NAMES` are in `SYSTEMS`, the four removed names are not;
  no `B4`/`B5` job in the jobs files.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_configs.py tests/test_systems_rank.py tests/test_rule_learner.py tests/test_system_filter.py tests/test_funnel.py tests/test_queue.py`
  and `grep -rn "V3-filter\|V4a-filter\|V3-hand-filter\|V4a-rules" src scripts configs` finds only old analysis
  scripts that read old run folders (listed in `removed.json`).

### Wave 2

**WP4: the system, filing by the model, solution 2** (spec: 1.5, 2.1, 2.2, 2.3; D0)

- Owns: `src/argo/fresh/system.py`, `filing.py`, `solution2.py`; `tests/test_fresh_system.py`,
  `tests/test_fresh_filing.py`, `tests/test_fresh_solution2.py`, `tests/test_fresh_overrides.py`.
- Imports: WP1 (everything), `argo.config` (`results_root`, WP2), `argo.models.system_hand.load_notes`,
  `argo.models.brain` (`train_adapter`, only inside `make_trainer`). `argo.fresh.weekly` only as a lazy import
  inside `end_week` (it is built in wave 3; tests pass `week_trainer=` a stub).
- Tests: Q1/Q2 skip rules; ranking shape; `decide` twice gives the same Decision and leaves `cards.to_json()`
  unchanged; **the mark is used**: an F-R3 system whose Parana card carries a mark and no note, with a
  `FakeScoreModel` that says "no" when the prompt has the title line "Customer card, Parana Grains:" and "Scrubber
  fitted", changes the answer away from the calculator's ship, and the question log has `title_only`; without the
  mark the same email is not asked; `ask_all_ships` logs Q2 for every ship **also when Q1 says no** (a Q1 with
  P(yes) 0.3 at threshold 0.5: the Decision is NO_SHIP and the Q2 lines are there with `extra: true`); `learn` in
  R2/R4 puts the note on the card at once, in R3/R5 not, in R1 nothing; `week_book()` in R3 has the documents'
  notes plus the week's corrections while `cards` has no operator note; repeat mistakes are counted and logged;
  `end_week` with a stub week trainer switches the adapter and clears the week state; `fresh_config` precedence:
  override over chosen file over config, for adapter and thresholds separately, with a stale `chosen.json` in a
  temporary results root; the noteout config keeps the chosen thresholds; `from_json` + `drop_sources`: a note
  deleted from `cards.json` is gone, marks stay, documents are not doubled; `ARGO_FRESH_FAKE=1`:
  `make_fresh_system("F-R4", cfg)` gets `ReadingFake` and `fake_trainer`, and `fake_trainer` writes its adapter
  folder without starting a process (the full F-R4 run under the env var is tested by WP7); a 2-week smoke run of **F-R2** through `harness.play` with
  `FakeScoreModel` and with `ReadingFake` on ext-1 (F-R4 is tested by WP7); every prompt of that run passes
  `assert_no_money`. Filing: `candidates` for a request with two discharge ports; `file_by_model` picks the highest
  P(yes), files nothing under `filing_min`, writes the log entry; a plain-speech correction is filed on the
  customer card with a fake model. Solution 2: the shown order is seeded and differs from the table order; no
  money field; `read_allowed` with a fake that says "not" for one name; the answer is the best-money allowed ship;
  all not allowed -> NO_SHIP; the training label matches what `read_allowed` reads (same `cont` strings);
  `s2_cases` returns `Case` objects with question "s2"; **which adapter scores Q1 in F-S2**: with a recording
  `model_factory`, Q1 is scored by the solution-1 adapter (or read from `q1_from`), the ship list by the
  solution-2 adapter.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_system.py tests/test_fresh_filing.py tests/test_fresh_solution2.py tests/test_fresh_overrides.py tests/test_wall.py tests/test_course.py`

**WP5: the practice maker and the wall** (spec: 1.6, plan 7.1)

- Owns: `src/argo/fresh/practice.py`, `tests/test_fresh_practice.py`.
- Imports: WP1 only (`cases`, `questions.q1_prompt`/`q2_prompt`/`filing_prompt`, `CardView.made_up`, `CardBook`,
  `NameIndex`, `ShipFacts`, `RequestView`, `MORE_THAN`).
- Tests: the wall (no real customer, port, ship or commodity name from ext-1 and ext-seed2 history, stream, probes
  and change exams in any made-up case; no case tells a Parana scrubber rule, a Maghreb Milling/Elbe Trader rule
  or a Delta Fert block; **no made-up case has a 4,500 nm limit**, and `wall_problems` flags a hand-made case that
  says "we do not ballast more than 4,500 nm"); half yes, half no (within 2 points), also inside the filing cases;
  every "no" case has a shown note and, for limits, a `MORE_THAN` match in its facts line; pairs differ in one
  note or one fact; `title_only` cases exist and are all "yes"; filing cases include "They do not take {ship}" with
  the customer as the right card and a distance rule with the house as the right card; `practice.py` has no
  `open(` except in `paul_cases`; `history_cases` raises when it is handed a news item dated in the test weeks,
  and (with `course.before_stream()` of ext-1) gives a Q1 "no" for the Iskenderun closure ("suspended ... no cargo
  operations"); `make_cases` is the same for the same seed.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_practice.py tests/test_wall.py tests/test_course.py`

**WP6: night tools: pre-flight, step runner, night library** (spec: 2.5 chosen.json, 2.6, 5.2, 5.4, 5.5, 5.7)

- Owns: `scripts/fresh_preflight.py`, `scripts/fresh_step.py`, `scripts/fresh_nightlib.py`;
  `tests/test_fresh_preflight.py`, `tests/test_fresh_step.py`, `tests/test_fresh_nightlib.py`.
- Imports: the standard library, `psutil`, `yaml`, `argo.config` (WP2). Nothing from `argo.fresh`. They read gate
  result files and done files only by the formats of section 2.
- Tests: every pre-flight check as a pure function with injected inputs (battery text, disk bytes, a held and a
  free lock in a temp folder, a stale pid file that is cleared and logged, a fake process list, a temp world
  folder, a non-empty exam log, a read-only folder), the PASS/FAIL line format, exit code 0 only when nothing
  fails, `--dry` prints SKIP for the model checks; the step runner: exit code passed through, a `sleep 30` child
  with `--max-sec 1` is killed with its grandchild (a child started in a new session, as the guard does), exit
  124 and the `.timeout` file; `choose` for every row of the table in 5.4 on hand-made gate result files (also
  "no gate C at all" and "nothing finished"), always with a `why`; `project` on a hand-made `smoke.json`: nothing
  cut when it fits, and the cut order bonus, solution 2, R2, R5, R3, r4file when it does not; `status` line format
  and the main number per kind of step; `steps` prints the full step list; `fallback-report` writes a report from
  `STATUS.md` alone.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_preflight.py tests/test_fresh_step.py tests/test_fresh_nightlib.py`
  and `.venv/bin/python scripts/fresh_preflight.py --dry` prints its lines.
- Notes for WP10 and the report owner (after the review of WP6):
  - `fresh_step.py --max-sec S`: S of 0 or less means "the time is over". The command is not started, the
    timeout file is written, exit 124. So `job` may pass the seconds left to the deadline as they are. No limit
    at all is only `--no-limit` (or no `--max-sec`), for calls by hand.
  - A step that ends with a code other than 0 also gets the processes it left behind stopped (a guard that died
    while its model job ran).
  - `fresh_nightlib.py project` is called only after a real smoke step. Without measured speeds (no `smoke.json`,
    a half one, the dry run) it cuts nothing and says so in `plan.json` (`"measured": false`, `"cut": []`); the
    deadline in `job` still holds.
  - **Open point (not solved in WP6): the main number of a learning run.** 5.2 wants delta right and safe broken
    of the stream in `STATUS.md`. `scripts/run.py` writes only `quick_top1` (right of all emails) into
    `done.json`, so the status line says only `stream right R/N`, and the fallback report has no thesis number
    for the runs. Two ways to close it: (a) WP2 / `scripts/run.py` adds `delta_right, delta_n, safe_broken,
    safe_n` of the stream to `done.json` for fresh systems (`run_number` in the night library reads them as soon
    as they are there, at the top level or under `counted` or `stream`); or (b) WP10 calls
    `fresh_nightlib.py status NAME done MIN --note "delta R/N, safe broken B/N"` with numbers from
    `scripts/fresh_scores.py`.

### Wave 3

**WP7: weekly training** (spec: 1.7, D0, D14, D15, D20)

- Owns: `src/argo/fresh/weekly.py`, `tests/test_fresh_weekly.py`.
- Imports: WP1 (`CardBook`, `Case`, `questions`, `facts`), WP4 (`FreshSystem` attributes exactly as named in 1.5,
  `WeekRecord`, `WeeklyConfig`, `fake_trainer`), `argo.models.brain` (`free_model`, `LoraSettings`).
- Tests: one changed customer card gives Q2 cases for every ship of its frames, only answers with p >= 0.9 kept;
  **closed-book prompts have the trained card's title line and none of its notes**, keep the other cards, and are
  byte-equal to the prompt `decide` builds for the same email once the note is gone and the mark is set; a card
  changed only by news is trained too (plan 7.2), a port card and a card with a "reopens" note get no case; no
  exam request is used as a frame (feed a Day with probes and check); R5 has no replay, R3 and R4 have the right
  counts; a card with a repeat mistake gets `weak_boost` times the frames and is trained though it did not change;
  an **empty week skips the trainer** (the fake trainer is not called, `examples: 0`); a failing fake trainer keeps
  the old adapter and sets `error`; marks are set on `system.cards` after the week in R3, R4 and R5; in R3 the
  cards have no operator note after the week; the trainer is called directly (no `guard.py` in any command);
  **with `ARGO_FRESH_FAKE=1`, F-R4 built through the code path of `scripts/run.py` (`make_system`, then
  `harness.play`, 2 weeks) never calls `subprocess.run` or `subprocess.Popen` with `mlx_lora.py`** (both
  monkeypatched to fail); a full 8-week run of **F-R4** and of **F-R3** on ext-1 through `harness.play` with `ReadingFake` and the fake
  trainer writes 8 train rows each; in the F-R3 run at least one later question is asked with `title_only`.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_weekly.py tests/test_fresh_system.py tests/test_wall.py tests/test_course.py`

**WP8: practice script and the gates** (spec: 1.9, 2.4, 2.5, 5.6; D1, D16, D18)

- Owns: `scripts/fresh_practice.py`, `scripts/fresh_gate.py`; `tests/test_fresh_practice_script.py`,
  `tests/test_fresh_gate.py`.
- Imports: WP1, WP4 (`make_fresh_system`, `fresh_config`, `make_trainer`, `make_score_model`, `solution2.s2_cases`),
  WP5 (`practice`), WP2 (`fresh_eval.counted`, tiers "dev" and "gate", `OperatorDoor(..., explain=)`,
  `apply_sets`, `results_root`, `runs_root`).
- Both scripts are specified in 1.9. Both set `os.environ["ARGO_FRESH_FAKE"] = "1"` first thing when `--fake` is
  given, before any fresh import that could load a model.
- Tests: `fresh_practice.py --fake` writes `cases.jsonl`, `done.json` and a fake adapter, stops with exit 2 on a
  wall problem (a planted real name), mixes the weak shapes and the replay in round 2, and `--solution 2` writes
  "s2" cases; gate A logic on a `FakeScoreModel` with hand-made p values (pass, fail by catch, fail by one shape,
  the filing part reported and not failing); gate B threshold pick on a tiny hand-made questions log, **with one
  email whose Q1 P(yes) is 0.3: at q1 = 0.8 the replay picks a ship from the logged Q2 lines**; gate B with no
  pair over the safe bar still writes thresholds and `passed: false`; **a stale `chosen.json` in the results root
  does not change the adapter or the thresholds of a gate** (`--adapter none` really runs the base); gate C pass
  and fail by the bar; `FRESH_FAKE_GATES` and `FRESH_FAKE_UNTRAINED` force `passed` and write `forced`; exit 0
  when a gate fails, exit 1 only on a crash; nothing is written outside the temporary roots.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_practice_script.py tests/test_fresh_gate.py`
  and, with `FRESH_RESULTS` and `FRESH_RUNS` set to a temp folder, `fresh_practice.py --fake --run-id dry-practice-1
  --round 1 --cases 200` and `fresh_gate.py --fake` for A, B and C finish and write their files.

**WP9: scores, figures, funnel, report** (spec: 1.10, 2.6; plan 9 and 13)

- Owns: `scripts/fresh_scores.py`, `scripts/fresh_figures.py`, `scripts/fresh_funnel.py`, `scripts/fresh_report.py`;
  `tests/test_fresh_scores.py`, `tests/test_fresh_funnel.py`, `tests/test_fresh_report.py`.
- Imports: WP2 (`fresh_eval.*`, `metrics.read_run`, `metrics.course_for_run`, `results_root`, `runs_root`),
  `src/argo/eval/funnel.py` (read only: which note carries which rule); reads the files of section 2. Tests may
  build a small run with WP4's system and `ReadingFake`.
- Tests: on a fake run made in the test (2 weeks, ReadingFake), hand-checked counts; the B3 row comes from
  `runs/ext1-b3-full` and is "did not run" when that folder is missing; the B3 grid cells come from
  `calculator_grid`; a run of B4 or B5 handed to the scripts is left out; missing runs are reported as "did not
  run", never as 0; **the report is written with every piece missing** (empty results root: it lists what did not
  run), with only `STATUS.md`, and with a half-written run folder; skipped, cut, timed-out and killed steps are
  listed with their reason from `STATUS.md`; the funnel stages on a hand-made run of three emails; each script
  exits 0 when inputs are missing.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_scores.py tests/test_fresh_funnel.py tests/test_fresh_report.py`

### Wave 4

**WP10: the night script and its dry-run tests** (spec: all of section 5)

- Owns: `scripts/fresh_night.sh`, `tests/test_fresh_night.py`.
- Uses (as commands): WP6 tools, WP8 scripts, WP9 scripts, `scripts/run.py` (WP2), `scripts/guard.py`,
  `scripts/battery_pause.py`. Does not edit any of them.
- Tests (each runs `bash scripts/fresh_night.sh --inner` with `FRESH_FAKE=1`, `FRESH_TIER=smoke`,
  `FRESH_PRACTICE_CASES=120`, and `FRESH_RESULTS`, `FRESH_RUNS`, `FRESH_NIGHT_DIR` in a temp folder): `bash -n`;
  `FRESH_PLAN_ONLY=1` prints the step list and exits before the background restart, running nothing; the script
  refuses to run a fake night when a child could load a model (it exports `ARGO_FRESH_FAKE=1` itself and checks
  it); and **one test per branch of 5.6**, each asserting that the script ends with exit 0, that `REPORT.md`
  exists in the temp results root and names what ran and what was skipped and why, that `STATUS.md` has a line for
  every step, and that nothing was written to `results/fresh/` or `runs/fresh-night/`. Also: a hard kill
  (`kill -9`) of the script with a new start (the step left running is stopped, dry test 13), a failed pre-flight
  (dry test 14), and an old `running.pid` of another program.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_night.py` and one full dry
  night by hand: `FRESH_FAKE=1 FRESH_HOURS=2 bash scripts/fresh_night.sh --inner` ends with
  `results/fresh-dry/REPORT.md`.

**WP11: the smoke step** (spec: 5.7 H5)

- Owns: `scripts/fresh_smoke.py`, `tests/test_fresh_smoke.py`.
- Imports: WP1, WP4, WP5, WP7, WP2 (tier "tiny", `OperatorDoor`), `argo.config`.
- Tests (only with `--fake`, never the real model): the script runs every part once in a temp folder and writes
  `smoke.json` with all keys; a part that raises gives exit 1 and `"failed": "<part>: <error>"` in `smoke.json`;
  the weekly part really calls the trainer once (the made-up correction gives at least one case); no test-week
  email gets feedback (only `history/dev` and history requests are used); parts 6 to 8 run the night's scripts
  with the night's flags (read from `scripts/fresh_night.sh`), write only into the work folder, and fail the smoke
  step on a bad exit or a time-out.
- Done: `PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python -m pytest -q tests/test_fresh_smoke.py`

---

## 5. The night script `scripts/fresh_night.sh` (WP10, with the tools of WP6)

Copied in shape from `scripts/night3.sh`: `bash scripts/fresh_night.sh` restarts itself under `nohup` with
`--inner`; `caffeinate -dimsu -w $$`; `scripts/battery_pause.py`; a pid file. **`FRESH_PLAN_ONLY=1` is checked
before the restart**: the script prints its step list (`fresh_nightlib.py steps`) and exits 0, running nothing.

The night must give results even when single steps fail, because nobody is awake to help. Only two things stop it
at once, both in the first minutes while a person is still there: a failed pre-flight and a failed smoke step.

### 5.1 Constants and env switches

```
REPO=/Users/ammaridriz/argo-brain2
PY=$REPO/.venv/bin/python
D=${FRESH_NIGHT_DIR:-$REPO/runs/fresh-night}        # the night folder (2.6); exported as FRESH_NIGHT_DIR
R=${FRESH_RESULTS:-$REPO/results/fresh}             # the results root; exported as FRESH_RESULTS
RUNS=${FRESH_RUNS:-$REPO/runs}                      # the runs root; exported as FRESH_RUNS
LOCK=/Users/ammaridriz/argo/runs/night/model.lock   # the laptop's shared lock; fall back to $D/model.lock only
                                                    # if /Users/ammaridriz/argo/runs/night does not exist
NEED_GB=${FRESH_NEED_GB:-5.0}
CFG=configs/fresh_look.yaml
PRE=""                                              # prefix of every run id; "dry-" in a dry run
TIER=${FRESH_TIER:-full}                            # tier of the learning runs (tests use "smoke")
```

| Env | Default | Meaning |
|---|---|---|
| `FRESH_HOURS` | 10 | hours for the whole night |
| `FRESH_GATE_HOURS` | 4 | hours for the gate loop (untrained test, practice, gates A, B, C) |
| `FRESH_NEED_GB` | 5.0 | free memory needed before a model step |
| `FRESH_FAKE` | unset | `1` = dry run: no model, no guard, no smoke step (5.6) |
| `FRESH_PLAN_ONLY` | unset | `1` = print the steps and exit |
| `FRESH_TIER`, `FRESH_PRACTICE_CASES` | full, config | smaller dry runs for the tests |
| `FRESH_HEARTBEAT_SEC` | 300 | heartbeat period |
| `FRESH_FAKE_*` | unset | forced branches of the dry run (5.6) |

With `FRESH_FAKE=1` the script sets `PRE=dry-`, the defaults `D=$REPO/runs/fresh-night-dry` and
`R=$REPO/results/fresh-dry`, **exports `ARGO_FRESH_FAKE=1`** (and stops with an error if it cannot), passes
`--fake` to the fresh scripts and skips the guard. So a dry run never touches `results/fresh/`, never reads the
real `chosen.json`, never loads a model and never trains: the fake trainer is reached through the env var
(`make_trainer`, 1.5), also inside `scripts/run.py`.

### 5.2 Helpers

- `log`, `free_gb`, `wait_mem MIN`: as in `night3.sh`.
- `status NAME STATE MIN`: `$PY scripts/fresh_nightlib.py status ...` appends one line to `$D/STATUS.md` with the
  main number of the step (gate: "delta 61/98, safe broken 4/231, passed"; run: delta right and safe broken of the
  stream from `done.json`; practice: cases and minutes; a skipped step: the reason).
- Heartbeat: a background loop started once. Every `FRESH_HEARTBEAT_SEC` it calls
  `fresh_nightlib.py heartbeat`, which rewrites `$D/heartbeat.txt`: the time, the step in `$D/current_step`, the
  minutes it has run, and its progress (the last line of `$D/NAME.out`; for a run also the number of decision rows
  in `RUNS/<id>/log.jsonl`).
- `job NAME DONE_FILE MAX_MIN CMD...`: one step, with every safety of 5.7. In order:
  1. `DONE_FILE` exists -> `skipped (done)`. `$D/NAME.killed`, `.timeout` or `.failed` exists -> skipped with that
     reason. NAME is in the cut list of `plan.json` -> `cut`.
  2. Past the deadline (5.5) -> `skipped (time limit of the night)`. Never applied to the report step.
  3. `wait_mem 60` (not in a dry run) -> on failure `skipped (not enough free memory)`.
  4. Run the command through the step runner with a time limit of `min(MAX_MIN, minutes left to the deadline)`:
     `$PY scripts/fresh_step.py --name NAME --max-sec S --out $D/NAME.out --timeout-file $D/NAME.timeout -- $PY scripts/guard.py --max-gb 8 --min-free-gb 1.5 --lock "$LOCK" --log "$D/guard.log" --name NAME -- env PYTHONPATH=src HF_HUB_OFFLINE=1 CMD...`
     (dry run: the same without the guard part). **Every CMD starts with `$PY`** (`$PY scripts/fresh_gate.py ...`):
     the scripts are not executable.
  5. Exit 0 -> `done`. Exit 124 (the step runner's timeout) -> `timeout`, no second try. Exit 137 (guard kill) ->
     touch `$D/NAME.killed`, state `killed`; the caller may run the changed variant once (`retry_changed`, below).
     Any other exit -> move a half-written run folder to `$D/half/`, run the same command **once more**; a second
     failure -> touch `$D/NAME.failed`, state `failed`.
  6. Append `NAME exit minutes` to `$D/state.tsv`, call `status`. `job` returns the exit code, and **every call
     site goes on whatever it returns** (the script runs without `set -e`).
  Never call guard.py from inside a guarded job (weekly training runs inside the run process, 1.7).
- `scripts/fresh_step.py` (WP6): starts the command in a new session, waits; when `--max-sec` is over it kills the
  whole process tree with `psutil` (children first, also those in another session, as the guard's child is),
  writes the timeout file with the reason, and exits 124. Else it exits with the child's code.
- `retry_changed NAME`: after a guard kill, the step runs once more with a **new id `<id>b` and changed settings**
  (rule: never the same settings after a kill): practice: `--cases` halved; a run with weekly training:
  `--set fresh.weekly.max_cases=<half> --set fresh.grid.per_kind=8`; a run without training (R1, R2, noteout,
  wrongnote): `--set fresh.grid.per_kind=8 --set fresh.log_prompts=false`; gate B: `--set fresh.log_prompts=false`;
  gates A and C have no setting to change and are skipped. A second kill skips the step. The report names the
  variant.
- `passed ID`: `$PY scripts/fresh_nightlib.py passed ID` prints `yes` or `no` from `R/gates/ID/result.json` (`no`
  when the file is missing).
- `run_one ID SYSTEM CONFIG [--set ...]`: a half-written `RUNS/ID` without `done.json` is moved to `$D/half/`, then
  `job ID RUNS/ID/done.json MAX $PY scripts/run.py --system SYSTEM --tier $TIER --run-id ID --config CONFIG --runs-dir $RUNS [--set ...]`.

### 5.3 Steps, run ids and done markers

`<P>` is the id prefix (`""` or `dry-`). MAX is the time limit of the step in minutes.

| # | Step name | Command (inside `job`, after `$PY`) | Done file | MAX |
|---|---|---|---|---|
| 0 | preflight | `scripts/fresh_preflight.py --night-dir $D` (no job, no guard). FAIL -> stop. | none | 20 |
| 1 | smoke | `scripts/fresh_smoke.py --out $D/smoke.json` (real night only). Fails -> stop. Then `fresh_nightlib.py project`. | `$D/smoke.json` | 20 |
| 2a | `<P>fresh-gateb-ext1-0` | `scripts/fresh_gate.py --gate B --round 0 --adapter none --config configs/fresh_gateb.yaml --run-id ...` | `R/gates/<id>/done.json` | 45 |
| 2b | `<P>fresh-gatec-ext1-0` (the untrained test) | `scripts/fresh_gate.py --gate C --round 0 --system F-GIVEN --adapter none --thresholds-from <P>fresh-gateb-ext1-0 --run-id ...` | same pattern | 60 |
| 3 | `<P>fresh-practice-ext1-r` | `scripts/fresh_practice.py --round r --run-id ... [--resume RUNS/<P>fresh-practice-ext1-(r-1)/work/adapter --weak R/gates/<last failed gate>/result.json]` | `RUNS/<id>/done.json` | 120 |
| 4 | `<P>fresh-gatea-ext1-r` | `scripts/fresh_gate.py --gate A --round r --adapter RUNS/<P>fresh-practice-ext1-r/work/adapter --run-id ...` | `R/gates/<id>/done.json` | 30 |
| 5 | `<P>fresh-gateb-ext1-r` | `scripts/fresh_gate.py --gate B --round r --adapter ... --config configs/fresh_gateb.yaml --run-id ...` | same | 45 |
| 6 | `<P>fresh-gatec-ext1-r` | `scripts/fresh_gate.py --gate C --round r --system F-GIVEN --adapter ... --thresholds-from <P>fresh-gateb-ext1-r --run-id ...` | same | 60 |
| 6c | choose | `scripts/fresh_nightlib.py choose` writes `R/chosen.json` (5.4). No model. | `R/chosen.json` | 1 |
| 7 | learning runs, in this order (29 Nov, PLAN_CENTRAL section 6, change 6): `<P>fresh-r1-ext1-1` (F-R1), `<P>fresh-r2-ext1-1` (F-R2), `<P>fresh-r3-ext1-1` (F-R3), `<P>fresh-r5-ext1-1` (F-R5), then `<P>fresh-r4-ext1-1` (F-R4), all with `$CFG`. In both modes (5.4). | `run_one ID SYSTEM $CFG` | `RUNS/<id>/done.json` | 150 (R1, R2: 90) |
| 8 | (not part of the night since 29 Nov, PLAN_CENTRAL section 9) solution 2: `<P>fresh-s2practice-ext1-1`, then `<P>fresh-s2gatec-ext1-1` | `scripts/fresh_practice.py --solution 2 --round 1 --run-id ...`; then `scripts/fresh_gate.py --gate C --round 1 --system F-S2 --adapter RUNS/<P>fresh-s2practice-ext1-1/work/adapter --thresholds-from <gate_b_run of chosen.json> --set fresh.solution2.q1_from=RUNS/<gate_c_run of chosen.json> --run-id ...` | as above | 90, 90 |
| 9 | (not part of the night since 29 Nov, PLAN_CENTRAL section 9; also R4file) bonus: `<P>fresh-noteout-ext1-1`, `<P>fresh-wrongnote-ext1-1`, `<P>fresh-r4-seed2-1` | `run_one ... F-R1 configs/fresh_noteout.yaml --set fresh.adapter_override=RUNS/<P>fresh-r4-ext1-1/weekly/week08/adapter --set fresh.cards.from_json=RUNS/<P>fresh-r4-ext1-1/cards/week08/cards.json`; the same with `fresh_wrongnote.yaml`; `run_one ... F-R4 configs/fresh_check.yaml`. Noteout and wrongnote need a finished R4 (else `skipped (R4 did not finish)`). | `RUNS/<id>/done.json` | 120 each |
| 10 | report | `scripts/fresh_scores.py`, `scripts/fresh_funnel.py --run ID` for every finished learning run, `scripts/fresh_figures.py`, `scripts/fresh_report.py` (no model, no guard, each `|| true`); if `R/REPORT.md` is still missing: `scripts/fresh_nightlib.py fallback-report` | `R/REPORT.md` | 15 |

The first night uses `filing: key` in the main runs, so they give numbers for the talk. Model filing runs once, as
`fresh-r4file` (with the plain operator). If it is close to R4, model filing becomes the main system in the next
night. The script does not commit or push. Phase E (people or agents, after the course check) does that.

### 5.4 The gate loop (plan 8, decision 14), with a budget

```
GATE_END = start + FRESH_GATE_HOURS hours        # every step of the loop has MAX = min(its MAX, time to GATE_END + 20 min)
gate B round 0 (adapter none)  -> the thresholds of the untrained model
gate C round 0 (adapter none, --thresholds-from gate B 0)      # the untrained test, with the lines it will use
if passed gate C 0:  skip practice                              # plan: "then practice is skipped"
else:
    weak=""
    for r in 1 2 3:
        past GATE_END (or FRESH_FAKE_BUDGET says so) -> log "gate budget used up", break
        practice r (resume from round r-1 when r > 1, weighted to $weak); did not finish -> break
        gate A r;  not passed -> weak = A's result; continue
        gate B r;  not passed -> weak = B's result; continue
        gate C r;  passed -> break ; not passed -> weak = C's result
choose                                           # always runs; writes chosen.json with mode and why
step 7: r1 r2 r3 r5 r4, in both modes            # 29 Nov (PLAN_CENTRAL change 6); then step 10
```

Until 29 Nov, mode limited ran only R4 and R1 (plan 8 step 6). Decision 14 of 28 Nov (PLAN_ABLATION section 10)
says the runs happen anyway when the bar is missed, and the report says so; the script follows it since 29 Nov.
The mode is still written to `chosen.json`, the night log and the report.

`fresh_nightlib.py choose` reads the gate result files and takes the first row that applies:

| # | What exists | adapter | thresholds | mode | why |
|---|---|---|---|---|---|
| 1 | gate C of round 0 passed | null (base) | gate B 0 | full | "the untrained model passed gate C" |
| 2 | a round r >= 1 passed gate C (the latest such) | round r | gate B r | full | "passed gate C in round r" |
| 3 | no pass, but gate C results exist (rounds 0 to 3) | the round with the most delta right at gate C (ties: fewer safe broken, then the later round) | its gate B | limited | "best gate C (n of 98), bar missed" |
| 4 | no gate C result, but gate B results of rounds >= 1 | the round with the highest delta share at gate B | its gate B | limited | "no gate C result; best gate B" |
| 5 | only gate A results of rounds >= 1 | the round with the highest catch at gate A | gate B 0 if it exists, else the config's | limited | "no gate B or C result; best gate A" |
| 6 | nothing finished | null (base) | gate B 0 if it exists, else the config's | limited | "no practice round finished" |

So `chosen.json` is always written, and the learning runs never fall back silently to the config defaults. Row 3
can pick round 0 (the base model) when it did better than every practised round. The learning runs read the file
through `fresh.chosen_file`, and each run copies what it used into `RUNS/<id>/fresh.json`.

### 5.5 Time: the deadline, the budget and the projection

- `DEADLINE = start + FRESH_HOURS hours - 20 minutes`. No step other than the report starts after it, and a
  running step is stopped at it (the step's time limit is cut to the minutes left). **The last 20 minutes belong
  to the report**, which is exempt from the deadline.
- The gate loop has its own budget `FRESH_GATE_HOURS` (5.4).
- After the smoke step, `fresh_nightlib.py project --smoke $D/smoke.json --hours H --gate-hours G` writes
  `$D/plan.json`: minutes per step = questions × measured seconds per question + training steps × measured
  seconds per training step + model loads × measured load seconds, with these counts (guesses, kept as one
  table `COUNTS` in the library):

| Step | Emails asked | Training steps | Guess before the smoke |
|---|---|---|---|
| Gate B (238 dev emails, every ship asked) | 166 | 0 | 20 to 30 min |
| Gate C, untrained test (tier gate) | about 520 | 0 | 30 to 40 min |
| Practice round 1 | 0 | 6,000 | 35 to 80 min |
| Practice rounds 2, 3 | 0 | 3,000 | 20 to 40 min |
| Gate A | 600 cases + 200 filings | 0 | 10 to 15 min |
| A learning run with training (R4, R3) | about 3,060 (1,700 + 8 grid rounds) | about 2,400 | 60 to 80 min |
| R5 (no replay) | about 3,060 | about 1,000 | 50 to 60 min |
| R1, R2 | about 3,060 | 0 | 40 to 50 min |

  The gate loop is counted as the untrained test plus two rounds, but not more than its budget. If the sum does
  not fit into the hours that are left, steps are **cut** until it fits. Since 29 Nov (PLAN_CENTRAL change 6) only
  R4 can be cut (`CUT_ORDER = ("r4",)`): it runs last and is "only if there is time". R1, R2, R3, R5 and the gate
  loop are never cut, so none of them is cut before R4; when they still do not fit, the deadline stops the night
  in time. (Until 29 Nov the order was: the bonus runs, solution 2, R2, R5, R3, and last R4file; R4 and R1 were
  never cut.) The cut list is written to
  `plan.json` and to `STATUS.md` (state `cut`), and `job` skips those steps.
- The measured speed before the smoke: 0.65 to 0.82 s per training step at about 950 tokens (old prompts; the new
  prompts are much shorter, so probably faster, D19).

### 5.6 The dry run (plan 15 C), and its switches

`FRESH_FAKE=1 FRESH_HOURS=2 bash scripts/fresh_night.sh --inner` runs every step with `ReadingFake` and the fake
trainer, on ext-1, with `dry-` ids, into `results/fresh-dry/` and `runs/fresh-night-dry/`. It must end with
`results/fresh-dry/REPORT.md`. This replaces the plan's `scripts/fake_run.py`, which does not run a System (D8).
The dry run skips the smoke step and runs the pre-flight with `--dry`.

One dry run cannot walk every branch, so the dry run has switches. They work **only** with `FRESH_FAKE=1`:

| Switch | Read by | Effect |
|---|---|---|
| `FRESH_FAKE_UNTRAINED=pass\|fail` (default fail) | `fresh_gate.py --fake` | the result of the round-0 gates |
| `FRESH_FAKE_GATES=<list>` (default `pass`) | `fresh_gate.py --fake` | per round: `pass`, or the gate that fails (`a`, `b`, `c`), e.g. `c,pass` or `c,c,c` |
| `FRESH_FAKE_TIMEOUT=<step name>` | `job` | that step is replaced by `sleep 30` with a limit of 1 second |
| `FRESH_FAKE_KILL=<step name>` | `job` | that step ends with exit 137 without running (its `b` variant runs normally) |
| `FRESH_FAKE_CRASH=<step name>[:n]` | `job` | that step ends with exit 1 the first n times (default 1) |
| `FRESH_FAKE_DEADLINE=<step name>` | `job` | from that step on the night behaves as past the deadline |
| `FRESH_FAKE_BUDGET=<round>` | the gate loop | the gate budget counts as used up after that round |
| `FRESH_FAKE_PREFLIGHT=fail` | step 0 | the pre-flight really fails (its disk check asks for more space than any disk has) |

Step names match by the name without the `dry-` prefix. The tests of WP10 (one per line; each must end with exit
0 and a `REPORT.md` that names what ran, what was skipped and why):

| # | Switches | What must be seen |
|---|---|---|
| 1 | none | untrained fails, round 1 passes; `mode: full`; the five learning runs in the order R1, R2, R3, R5, R4 (29 Nov; no R4file, solution 2 or bonus run) |
| 2 | `FRESH_FAKE_UNTRAINED=pass` | no practice step ran; `chosen.json` has `adapter: null`, `round: 0`, `mode: full` |
| 3 | `FRESH_FAKE_GATES=c,pass` | two practice rounds, round 2 resumed from round 1 with `--weak`; `round: 2` |
| 4 | `FRESH_FAKE_GATES=c,c,c` | three rounds; `mode: limited`; the five learning runs still ran (29 Nov, decision 14); the report says the bar was missed |
| 5 | `FRESH_FAKE_GATES=a,b,a` | no gate C of rounds 1 to 3; `chosen.json` written by row 3 (round 0) with a `why` |
| 6 | `FRESH_FAKE_TIMEOUT=fresh-r3-ext1-1` | `.timeout` file; R5 and R4 still ran after it; the report lists the timeout |
| 7 | `FRESH_FAKE_KILL=fresh-practice-ext1-1` | `.killed` file; `fresh-practice-ext1-1b` ran with half the cases and the gates used its adapter |
| 8 | `FRESH_FAKE_CRASH=fresh-r1-ext1-1` and, in a second test, `fresh-r5-ext1-1:2` | once: retried and done; twice: `.failed`, skipped, the night went on |
| 9 | `FRESH_FAKE_DEADLINE=fresh-r5-ext1-1` | R1, R2, R3 ran; R5 and R4 are `skipped (time limit of the night)`; the report is there |
| 10 | `FRESH_FAKE_BUDGET=1 FRESH_FAKE_GATES=c,pass` | only one practice round; the best round so far is chosen, `mode: limited` |
| 11 | a TERM signal sent to the script during a step | the trap wrote the report; `STATUS.md` has the line of the stopped step |
| 12 | start again after test 1 | every step is `skipped (done)`, nothing runs twice, the report is written again |
| 13 | `kill -9` of the script during a step, then a new start | the old step was still running; the new start stops it first (`stop-orphan`), writes its `STATUS.md` line, runs it once from zero; no process is left |
| 14 | `FRESH_FAKE_PREFLIGHT=fail` | exit 2; `STATUS.md` has only `preflight` (failed, with the FAIL line) and `report`; a report is there; a new start goes on |

### 5.7 Harness hardening: a night that cannot end without results

Decided 28 Nov. Each point names where it is built and tested.

- **H1 Pre-flight** (`scripts/fresh_preflight.py`, WP6; run first by the night script, and runnable alone). One
  line `PASS <check>: <detail>` or `FAIL <check>: <detail>` per check, also written to `$D/preflight.txt`:
  1. `power`: `pmset -g batt` says "AC Power".
  2. `disk`: at least 20 GB free on the disk of the repo.
  3. `memory`: free memory at least `FRESH_NEED_GB`.
  4. `model`: the model's files are in the offline HF cache (`config.json`, the tokenizer files and at least one
     weights file in the snapshot folder). A file check only; the model is never loaded.
  5. `imports`: `.venv/bin/python -c "import mlx.core, mlx_lm"` ends with 0 (no model is loaded by an import).
  6. `lock`: the shared lock can be taken with a non-blocking `flock` and is released at once (so no live process
     holds it). A stale `running.pid` of an earlier night (its pid is dead) is cleared and logged.
  7. `no-model-process`: no other process whose command line has `mlx_lora.py`, `mlx_lm`, `scripts/guard.py`,
     `scripts/run.py`, `fresh_practice.py`, `fresh_gate.py`, `train_brain2.py` or `ollama`.
  8. `look-world`: `data/worlds/ext-1` has its manifest and loads; the stream has 331 emails.
  9. `exam-world`: the exam world `ext-seed3` is untouched: `runs/exam_opens.log` is missing or empty, the env
     switch for final runs is not set, and no fresh config points at it.
  10. `folders`: the results root, the runs root and the night folder can be written (a temp file is made and
      removed).
  11. `tests`: `.venv/bin/python -m pytest -q -x` is green.
  Exit code 0 only if every check passes. `--dry` prints `SKIP` for checks 1, 3, 4, 5, 6, 7 and 11 (used by the
  dry run and by the tests, which must not start pytest inside pytest). A failed pre-flight stops the night at
  once, with the lines in `STATUS.md` (a person is still awake). Tests: `tests/test_fresh_preflight.py`, dry
  test 14 (the whole night with a failed pre-flight).
- **H2 Time limit per step** (`job` + `scripts/fresh_step.py`, WP10 + WP6). `job` takes `MAX_MIN`. The step runner
  is the watchdog: when the time is over it kills the step's whole process tree, writes `NAME.timeout`, and the
  night goes on. Tests: `tests/test_fresh_step.py`, dry test 6.
- **H3 Budget for the gate loop** (5.4, 5.5; WP10 + `choose` in WP6). `FRESH_GATE_HOURS` (default 4). When it is
  used up, the best round so far is taken (limited or full by its gate C result) and the learning runs start. The
  report step is exempt from the deadline, and the last 20 minutes are kept for it. Tests: dry tests 9 and 10.
- **H4 The report is always written** (WP10, WP9, WP6). `trap finish EXIT` and `trap 'exit 143' TERM INT HUP`:
  `finish` runs the report step once (a flag stops a second run), then stops the helpers and removes the pid file.
  The report scripts accept missing pieces and list what ran, what was skipped and why (1.10); if they all fail,
  `fresh_nightlib.py fallback-report` writes `REPORT.md` from `STATUS.md`. `$D/STATUS.md` gets one line after
  every step (step, state, minutes, main number). `$D/heartbeat.txt` is updated every 5 minutes with the step and
  its progress. Tests: `tests/test_fresh_report.py`, dry tests 11 and all others.
- **H5 Smoke step with the real model** (`scripts/fresh_smoke.py`, WP11). The first step of the real night, under
  the guard, at most 20 minutes (15 until 28 Nov evening, raised for parts 6 to 8). Not part of the dry run; the
  tests run it only with `--fake`. It walks every code path once:
  1. `tiny`: `harness.play(tier="tiny")` with F-R2, `configs/fresh_filing.yaml` (plain operator, filing by the
     model) and the base model: 10 emails of `history/dev` and one grid round of 6 emails -> seconds per question,
     questions per email, model load seconds.
  2. `train`: 20 made-up practice cases, 20 training steps through the real trainer -> seconds per training step,
     an adapter.
  3. `adapter`: load that adapter, ask 3 questions.
  4. `weekly`: an F-R4 system with that adapter, started on the public history; `learn` with one history request
     and a made-up correction (`Customer rule for <its customer>: they do not take <the first table ship>. Take
     <the second>.`); `end_week(1)` with `fresh.weekly.max_cases=20` -> one weekly training (open book, closed
     book, the trainer called directly), the new adapter loaded, one question asked with it.
  5. `filing`: one `file_by_model` call on that correction.
  6. `practice`: the night's `scripts/fresh_practice.py --round 1`, with `--cases 20` (the wall, the real token
     count, about 20 training steps, `done.json`).
  7. `gates`: the night's `scripts/fresh_gate.py` gates A, B and C of round 1 with that adapter (gate A with
     `--set fresh.gates.a.cases=12 --set fresh.gates.a.filing_cases=4`; gates B and C with `--tier tiny`, gate C
     with `--thresholds-from` that gate B), then `scripts/fresh_nightlib.py choose`, whose `chosen.json` must
     name that adapter. Pass or fail of a gate does not matter here; a crash does (D35).
  8. `run`: the night's `scripts/run.py --system F-R4 --config configs/fresh_look.yaml --runs-dir ...` on
     `--tier tiny`; its `fresh.json` must show the adapter and the lines taken from `chosen.json`.
  Parts 6 to 8 run the scripts as separate programs with the night's flags, not through the guard (the smoke step
  is already inside it), with `FRESH_RUNS` and `FRESH_RESULTS` in the smoke work folder (`smoke/scripts/`), each
  with a limit of 5 minutes. The tier "tiny" has no end of a week, so the weekly training inside a run is proven
  by part 4. Expected time with the real model: parts 1 to 5 about 3 to 6 minutes, parts 6 to 8 about 3 to 5.
  It uses only old emails (`history/dev`, history requests) for feedback, so no test-week email is spent. It writes
  `$D/smoke.json` `{"sec_per_question", "questions_per_email", "sec_per_train_step", "sec_model_load", "parts":
  {name: seconds}, "failed": null}`. Then `fresh_nightlib.py project` writes the projected time per step and the
  cuts (5.5), and the cut is written to `STATUS.md`. **If the smoke step fails, the night stops at once** with the
  error in `STATUS.md` (a person is still awake then). On a restart the smoke step is skipped when `smoke.json`
  exists with `failed: null`.
- **H6 Resume** (WP10). Starting the script again continues from the done markers. At the start, `.timeout` and
  `.failed` markers of the earlier start are moved to `$D/old/` (those steps get one new try); `.killed` markers
  stay (never the same settings after a guard kill). An interrupted learning run **starts again from week 1**: the
  harness cannot continue a run in the middle cheaply (the log clock, the operator and the weekly state would all
  have to be rebuilt), so its half-written folder is moved to `$D/half/` (decided by default, D21). **A hard kill
  of the script** (`kill -9`, a crash of the shell) runs no trap, so the step it was running lives on. For this
  `job` writes the pid and the name of the running step runner to `$D/step.pid`, and a new start first calls
  `fresh_nightlib.py stop-orphan`: when that pid is still a step runner it is stopped with everything it started,
  and `STATUS.md` gets the line `failed (the night was killed while this step ran)` (D34). The heartbeat loop
  ends by itself when the script is gone. A `running.pid` whose pid now belongs to another program does not
  block a new start. Tests: dry tests 12 and 13.
- **H7 A crashing step** (`job`, WP10). Exit not 0, not 137 and not a timeout: the step runs once more, then it is
  skipped. No single step may end the night: the script has no `set -e`, and every `job` result is handled. Test:
  dry test 8.
- **H8 The dry run covers every branch** through the env switches of 5.6: a gate fails, limited mode, a timeout, a
  kill 137, a crash with retry, the deadline, the gate budget. Each ends with a report. `tests/test_fresh_night.py`
  asserts that (WP10).

---

## 6. Plan against code: what was open and what we do

### 6.1 Need Ammar: nothing is open

Both questions that needed Ammar were **decided by Ammar on 28 Nov**:

- **D0. Memory only in the weights (R3, R5, take the note away): the trained-card mark.** Problem: the skip rule
  (plan decision 8) asks the model only when a card has a note. In R3 and R5 an operator rule is never kept on a
  card, and no document names Parana Grains, Maghreb Milling or the ballast limit, so the trained model would never
  be asked, and these runs (and proofs 4 and 5) would score 0 on the 44 emails that only the operator can teach.
  **Decision:** the system remembers WHICH card the operator touched (customer, port, ship or house card), but not
  the note. Such a card counts as non-empty for the skip rule, so the question is asked, with only the card's title
  and no notes. The weekly closed-book training uses exactly this prompt shape (the card title with its notes taken
  away). This holds in R3, R5 and the take-the-note-away test (R4's last adapter, operator notes removed, marks
  kept). R3 and R5 build their week cases from a copy of the real cards (documents, news) plus that week's
  corrections, so open-book prompts match the real prompts. Only one mechanism, not two. Built in 1.1 (`mark`,
  `CardView.marked`, `without_notes`), 1.5 (`week_book`), 1.7 and `configs/fresh_noteout.yaml`.
- **D1. Gate B.** The 26 delta emails of `history/dev` are 18 ballast and 8 age. Public documents give only the
  age rule; the ballast rule exists only in old operator notes, which the plan does not file. So "at least half of
  the delta emails right" is out of reach with R1 cards. **Decision:** gate B uses `F-GIVEN` with
  `configs/fresh_gateb.yaml`, which shows the hand-written notes whose rule held all along (`anatolia-age`,
  `maghreb-elbe-trader`, `ballast-limit`) also on the 238 dev emails (`hand_notes_always`), and keeps the plan's bar
  (97 of 100 safe, half of the delta). It picks and freezes the "sure enough" lines. The rules that start in
  October (Parana, Delta Fert, Alexandria) keep their dates.
- **D14. Which cards get weekly training.** As plan 7.2 is written: every card changed in that week (by a
  document, the news or the operator), **except** that cards whose rule has a known end date (a port that reopens)
  get no closed-book cases. Built as `CardBook.changed_cards` and `CardBook.has_known_end` (1.1, 1.7).
  29 Nov (PLAN_CENTRAL.md change 5): the config key `fresh.weekly.train_ended: true` (in the fresh configs) turns
  this exception off, so in R3 and R5 the weights can learn a closure and a reopening; the default keeps D14.

### 6.2 Decided by default (28 Nov, nobody is asked; each is the choice closest to the plan)

- **D2. The grid by kind of rule.** Plan 9.2 wants up to 15 delta and 15 control emails per kind "from the change
  exams", but those are built per change, not per kind (named ship has 6 delta emails, age 12). Kinds come from
  `rule_kind`; controls are safe change exams of the same customer or port (1.8); the latest dated emails are
  taken; columns start and stop by the world dates (closed port: after weeks 1 to 5). Every cell is below n = 20,
  so it is marked "too few to trust": the grid shows a direction.
- **D20. When the mark is set.** At the end of the week, by `train_week`, for every card that got closed-book
  cases, dated at the first change of that card in the week. Before that the card is not asked (in R3 and R5 the
  calculator's ship goes through until the week's training: "a week late on every new rule", as plan 10.2
  expects). The mark is also set when the training failed; practice teaches that a title-only card means "yes"
  (`title_only` shape), so an untrained mark does no harm.
- **D14a. "Known end" before the end is known.** A port closure is a state whose end comes later as news. So every
  port card counts as "has a known end" and is never trained closed book; closed ports stay in context (the news
  card), where they are in every run from R1 on. 29 Nov: when only the operator teaches (`fresh.cards.stream_docs:
  false`) the news no longer puts the closure on the card, so the fresh configs also set `fresh.weekly.train_ended:
  true` (D14).
- **D21. Resume inside a run.** An interrupted learning run starts again from week 1 (H6): continuing in the
  middle is not cheap in this harness.
- **D22. The untrained branch.** Gate B runs first with the untrained model, then gate C with those thresholds.
  The untrained test passes by the gate C bar alone (plan step 2: "same bar as step 6"); gate B round 0 is
  reported and its lines are the ones the learning runs use.
- **D23. Gate loop fallback.** `chosen.json` is always written, by the table in 5.4, with a `why`. In limited mode
  only R4 and R1 run (plan decision 14); R4file, solution 2 and the bonus do not. 29 Nov: replaced. The night runs
  R1, R2, R3, R5, then R4 in both modes (decision 14 of 28 Nov: the runs happen anyway, the report says the bar
  was missed); R4file, solution 2 and the bonus are not part of the night (PLAN_CENTRAL section 9).
- **D24. Cut order.** Bonus runs, solution 2, R2, R5, R3 as decided; R4file is cut last, after R3 (it comes before
  R3 in the run order, so it is worth more). R4, R1 and the gate loop are never cut. 29 Nov: replaced. Only R4 can
  be cut (it runs last, "only if there is time"); R1, R2, R3, R5 and the gate loop never.
- **D25. What stops the night.** Only a failed pre-flight and a failed smoke step (a person is still awake).
  Everything later is skipped, retried or cut, and written to the report.
- **D26. Retry rules.** A crash: the same step once more. A guard kill: once more with a new id and changed
  settings (5.2), as the memory rules ask. A timeout: no second try in the same night. A restart by a person gives
  timed-out and failed steps one new try and a new clock of `FRESH_HOURS`.
- **D27. Practice limits and the wall.** The house ballast limit of 4,500 nm is one of the three operator rules,
  so no practice case may use a 4,500 nm limit (`FORBIDDEN_LIMITS`, the wall test). A 15-year age limit may appear
  in practice: the age rule is public (the handbook), not an operator rule.
- **D28. Q1 in solution 2** is answered by the solution-1 adapter: read from the question log of the solution-1
  gate C (same emails, same cards, same thresholds), or asked from the solution-1 model when an email is not in
  that log. The solution-2 adapter is trained only on the ship-list lines.
- **D29. The smoke step uses old emails** (`history/dev`) with feedback and 6 exam emails without feedback, so no
  test-week email is spent before the counted runs. The report names it.
- **D30. Gate A's filing part** is reported with its bar (0.9) but does not fail gate A (so a weak filing skill
  cannot block the main runs, which file by key). The R4file run still runs, and the report says when the bar was
  missed.
- **D31. Repeat mistakes without stored notes.** In R3 and R5 a correction filed on a card that already carries a
  mark counts as a repeat mistake (the rule was trained and the answer was still wrong). In R2 and R4 it is the
  same sentence already on the card.
- **D32. Thresholds of the bonus tests.** Noteout and wrongnote keep `chosen_file` and set only
  `fresh.adapter_override`, so they run with the frozen gate-B thresholds, the same as R4.
- **D33. B4 and B5** are left out of every fresh score and report (`EXCLUDED_SYSTEMS`) and their lines leave the
  jobs files. The calculator row is B3, from `runs/ext1-b3-full`, its grid cells from the first table ship.
- **D34. A step left running by a hard kill** (found in the dry night of 28 Nov). After `kill -9` of the night
  script the running step went on, and a new start ran the same step a second time into the same run folder. Now
  the new start stops the old step first (`step.pid`, `stop-orphan`) and runs it once from zero. Only a process
  that is still a step runner (`fresh_step.py`) is stopped, never another program with the same pid.
- **D35. The smoke step runs the night's scripts** (28 Nov, evening). Parts 1 to 5 called the library, so the
  command-line glue of `fresh_practice.py`, `fresh_gate.py` and `run.py` (flags, config, folders, done files,
  `chosen.json`) had run only with `--fake` before the night. Now parts 6 to 8 run them on a few emails with the
  real model, in the first 20 minutes. For this, `fresh_gate.py` got `--tier` (gates B and C; default B `dev`,
  C `gate`); gate C on `dev` or `tiny` counts the old emails. The night itself never passes `--tier`.

### 6.3 Small defaults (plan against code, from the first design)

- **D3. Code solution removal breaks the funnel.** `src/argo/eval/funnel.py:34,36` imports `rule_learner` and
  `system_filter` at module level. Following the plan's own fallback: those two files stay (with their tests), only
  the system names go. `system_rules.py`, `HandFilterSystem`, `scripts/no_model_run.py`, `scripts/filter_stats.py`,
  the four configs, `scripts/control_test.py` and the tests of removed classes go. All listed in
  `results/fresh/removed.json`.
- **D4. The operator change needs `src/argo/sim/operator.py` too.** `OperatorDoor` gets an `explain` argument (1.8).
  The worlds' manifest (`silent_scrubber: true`) is not touched; `explain` overrides it. "Same bytes" in plan 6.2
  is tested as "same replies with explain off", against a frozen copy of the old file.
- **D5. Ship names in the operator's sentences** are the full names (never the nicknames of `_name()`).
- **D6. The money correction** is `{good} earns more. Go with {good}.` without a dollar number.
- **D7. The closed port's name** comes from the world's closure windows (eval side). In ext-1 and ext-seed2
  exactly one cargo port is closed in every such case.
- **D8. Dry run.** The real harness with `ReadingFake` and the fake trainer, not `scripts/fake_run.py`.
- **D9. Paul's 35 pairs.** `practice.paul_cases` returns nothing when the file is missing.
- **D10. The wall test** covers `src/argo/fresh` (WP1 adds "fresh" to both lists).
- **D11. Yes/no reading.** `MlxScoreModel` reuses `encode`, `_last_logits` and the one-token check of
  `label_token_id` without changing `ranker.py`.
- **D12. Run folder for cards.** The harness calls `set_run_dir(run_dir)` once, right after it made the folder.
- **D13. The grid's clock.** The harness puts the log clock back after each grid round. Cards show a note or a
  mark only when its date is on or before the email's date (so an October rule cannot change an April answer).
- **D15. Weekly frames and the fleet.** "Every ship of the fleet" is read as every ship in the tables of the frame
  requests. Frames are stream emails of the week, then history emails of the same customer. Probe and exam emails
  are never frames.
- **D16. Gate C and the untrained test use the tier "gate"** (stream and weekly probes, 8 weeks, no change exams).
- **D17. `extends`** chains work at any depth; `config.json` also records `config_merged_hash` and the `--set`
  strings.
- **D18. Practice rounds 2 and 3** go on from the previous round's adapter with the weak-shape cases plus 1,000
  earlier cases.
- **D19. Practice time** is not measured for the new short prompts; the smoke step measures it (H5).

### 6.4 The critics' findings and where each is fixed

| Finding | Fixed in |
|---|---|
| Weight-only memory is never asked (R3, R5, noteout); scratch book lacks the real cards; two mechanisms | D0: 1.1 mark, 1.5 `week_book`, 1.7; `drop_operator_notes` and `week_cards` are gone |
| Noteout and wrongnote lose the frozen thresholds | `fresh.adapter_override` (1.5 `fresh_config`, section 3), test in WP4 |
| `ask_all_ships` logs no Q2 when Q1 says no | 1.5 decide step 3, 2.2 `extra`, tests in WP4 and WP8 |
| The wall misses the 4,500 nm house limit | 1.6 `FORBIDDEN_LIMITS`, `wall_problems`, test in WP5 |
| Solution 2: which adapter answers Q1 | 1.5 `Solution2System`, D28, test in WP4 |
| No `from_json` in `FreshConfig` | 1.5 `FreshConfig.from_json`, `start`, test in WP4 |
| D14 departs from plan 7.2 and misses the reopened port | 6.1 D14, D14a; 1.1 `changed_cards`, `has_known_end` |
| `history_cases` inputs not fixed; Iskenderun closure missed | 1.6, 1.9 (`course.before_stream()` only), "suspended", test in WP5 |
| No calculator row, no B3 grid, B4/B5 not excluded | 1.8 `calculator_grid`, `EXCLUDED_SYSTEMS`, 1.10, WP3 jobs files |
| The dry run reaches the real trainer | 1.5 `fake_trainer`, `make_trainer`, `trainer=`; `MlxScoreModel` refuses; test in WP4; 5.1 |
| `ReadingFake` reads "not more than" as "more than" | 1.3 `MORE_THAN`, test in WP1 |
| One dry run cannot cover the night | 5.6 switches and the twelve tests |
| Flags lose against `chosen.json`; a dry run overwrites real results | 1.5 precedence, 1.9, `FRESH_RESULTS`, `FRESH_RUNS`, `FRESH_NIGHT_DIR` (1.0, 5.1) |
| `FreshSystem` attributes not named; no `brain` in the config | 1.5 attribute list, `FreshConfig.brain` |
| WP1's done check needs weekly.py | F-R2 in WP4's test, F-R4 in WP7's; `week_trainer=` |
| Waves not independent; `s2_cases` returns `Example` | section 4 waves; `cases.py` in wave 1; `s2_cases -> list[Case]` |
| An empty week starts a training | 1.7 step 5, test in WP7 |
| Operator test compares HEAD with itself | frozen copy `tests/fixtures/operator_sim_cfc143e.py` (WP2) |
| `set_run_dir` with two `start` calls; no `cfg` in `play` | 1.8 |
| Gate loop without a fallback; untrained thresholds differ | 5.4 table with `why`; gate B then gate C for the untrained model |
| Commands without an interpreter; retry repeats settings; plan-only after the restart | 5.2 (`$PY`, `retry_changed`), section 5 intro |
| Weekly training and the guard | 1.7: inside the guarded run process, no nested guard |

---

## 7. Where the changes of 28 Nov afternoon went

The afternoon changes (decided by Ammar after Anton's questions and a course check) are now part of the sections
above. This table is only a map.

| Change | Now in |
|---|---|
| Memory in three measured steps: file, find, apply | 1.5 (`learn`, filing), 1.10 (funnel), 2.3 |
| The operator in plain speech (`explain: plain`) | 1.8, section 3, WP2 |
| Filing by the model | 1.1 (`Filing`, `rule_sentences`), 1.3 (`filing_prompt`), 1.5 (`filing.py`), 1.8 (`right_card`, `filing_scores`) |
| Filing in practice and gate A | 1.6 (`filing_cases`), 1.9 (gate A), section 3 |
| The funnel | 1.10 (`fresh_funnel.py`), WP9 |
| Config and the run order (r4, r1, r4file, r3, r5, r2; since 29 Nov r1, r2, r3, r5, r4) | section 3 (`fresh_filing.yaml`), 5.3 |
| A night that cannot end without results (H1 to H8) | 5.7, with 5.2 to 5.6; WP6, WP10, WP11 |
| Practice where it is still weak (repeat mistakes, `weak_boost`) | 1.1 (`is_repeat`), 1.5 (`repeat_cards`), 1.7, 1.10 |
| Words for the course | 1.10 |
