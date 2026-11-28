# Fresh start: the build design

Written 28 Nov 2026 by Claude, from `docs/plans/fresh-start-27nov.md` (called "the plan" below) and a read of the
code at `cfc143e` (branch `fresh/model-first`, 460 tests pass). Nothing is built yet (state 28 Nov, 10:00). The build and the night run are planned for the night of 28 Nov.

This file is the contract that seven work packages (plan 15 B) follow in parallel. Each package owns its own files and
builds against the names and signatures here, without talking to the others. If code and this file disagree, this file
wins until the lead changes it. If this file and the plan disagree, the plan wins, except for the points in section 6,
which say where the plan did not match the code and what we do instead.

Words used here (as in the plan): **card** = one page of the notebook; **note** = one line on a card; **Q1** = "May we
take this request?"; **Q2** = "Is this ship allowed for this request?"; **P(yes)** = the model's probability of the
word "yes" against "no" for the next word.

Always run Python like this (the editable install is broken on this Mac):

```
cd /Users/ammaridriz/argo-brain2 && PYTHONPATH=src HF_HUB_OFFLINE=1 .venv/bin/python ...
```

Facts checked for this design (no model loaded, tokenizer only):

- In the Qwen2.5-3B tokenizer, `" yes"` (id 9834), `" no"` (902), `" allowed"` (5420) and `" not"` (537) are each one
  token right after `Answer:`. So yes/no and allowed/not can be read from one next-token score.
- `history/dev` of ext-1: 238 emails = 140 safe, 26 delta (18 ballast, 8 age), 72 automatic.
- `configs/ext.yaml` and `load_config` support `extends` chains of any depth (`src/argo/config.py:14`), paths
  relative to the file. `config_hash` hashes only the leaf file.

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
    start: datetime         # available_at of the doc/news, received_at of the corrected email, `from` of a hand note
    until: datetime | None  # only hand notes have one (HandNote.until)
    origin: str             # doc_id, news_id, request_id or hand note id
    def visible(self, at: datetime) -> bool      # start <= at and (until is None or at < until)
    def to_dict(self) -> dict                    # all fields, times as ISO strings
    @classmethod
    def from_dict(cls, d: dict) -> Note

@dataclass(frozen=True)
class CardView:
    key: str                # card key
    kind: str               # one of CARD_KINDS
    display: str            # "Anatolia Steel", "Alexandria", "Nordic Crest", "House rules"
    notes: tuple[Note, ...] # visible notes only, oldest first (by start, then note_id)
    @property
    def empty(self) -> bool
    @classmethod
    def made_up(cls, kind: str, display: str, notes: Sequence[tuple[str, str, datetime]]) -> CardView
        # for practice: (text, source, start) triples; key "<kind>:<display lower>"

def render_card(view: CardView) -> str
    # "Customer card, Anatolia Steel:\n- 31 Mar, handbook: Anatolia Steel only accepts ships ..."
    # Titles: "Customer card, X:", "Port card, X:", "Ship card, X:", "House rules:"
    # Each note line: "- {start:%-d %b}, {source}: {text}". An empty card renders "" (and is left out of prompts).

def split_sentences(text: str) -> list[str]
    # Split on newlines and on [.!?] followed by whitespace. Keeps "46.50" and "e.g." whole. Drops empty parts.

def parse_rule_sentence(sentence: str) -> tuple[str, str] | None
    # "Customer rule for X: ..." -> ("customer", "X"); "Port rule for X: ..." -> ("port", "X");
    # "House rule: ..." -> ("house", ""); anything else -> None.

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
    # --- filing (6.3) ---
    def add(self, card: str, display: str, text: str, source: str, start: datetime,
            until: datetime | None = None, origin: str = "") -> Note | None
        # None when the same text (lower case, no final period) is already on this card: stored once.
    def file_text(self, text: str, source: str, start: datetime, origin: str, index: NameIndex) -> list[Note]
        # Documents and news. Each sentence: on every customer card it names, on every port card it names,
        # and on the ship card of each ship it names only when it names no customer. A sentence that names
        # nothing is kept in self.unfiled and tried again by refile(). Document titles are not filed.
    def refile(self, index: NameIndex) -> list[Note]
        # Called after the index learned a new name (for example new ships of the onboarding memo).
    def file_correction(self, request: Request, feedback: Feedback, index: NameIndex) -> list[Note]
        # Only when feedback.accepted is False. Each sentence of feedback.message that parse_rule_sentence
        # accepts goes on its card: customer -> card_key("customer", name), port -> the LOCODE whose name
        # (from request.port_names, then the index) matches, house -> HOUSE. "Take X." sentences are not filed.
        # start = request.received_at, source "operator", origin = request_id.
    def file_hand_notes(self, notes: Sequence[HandNote], index: NameIndex,
                        always: Sequence[str] = ()) -> list[Note]
        # By scope: customers -> customer cards, ports -> port cards (names and LOCODEs both resolve to the
        # LOCODE), ships -> ship cards, no scope -> HOUSE. source "note". For ids in `always`, start is
        # datetime.min (UTC) (only used by gate B, section 6 item D1).
    # --- reading ---
    def view(self, card: str, at: datetime) -> CardView
    def q1_cards(self, request: Request) -> list[CardView]
        # customer card + load port card + each discharge port card, at request.received_at, empty ones dropped
    def q2_cards(self, request: Request, quote: ShipQuote) -> list[CardView]
        # customer card + this ship's card + house card, at request.received_at, empty ones dropped
    def notes_on(self, card: str) -> list[Note]             # all notes, visible or not
    def changed_by_operator(self, since: datetime) -> list[str]
        # card keys that got an "operator" note with start >= since
    # --- removing ---
    def remove(self, note_ids: Iterable[str]) -> list[Note]
    def drop_operator_notes(self) -> list[Note]             # R3 and R5 after each week
    # --- logging and files ---
    def events(self) -> list[dict]
        # drains {"op": "add"|"retire", "entry": note.to_dict()} since the last call (harness logs them)
    def write_dir(self, cards_dir: Path) -> None            # format in section 2.1
    def to_json(self) -> dict
    @classmethod
    def from_json(cls, d: dict) -> CardBook
```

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
```

The money test (`tests/test_fresh_facts.py`): build a `ShipQuote` whose money fields are unusual numbers
(`result_after_hire_usd=987654.0`, `tce_usd_day=24681.0`, `break_even_usd_t=13.579`, `money=97531.0`,
`margin_days=7.77`, `voyage_days=33.3`, `intake_t=55555`, `label="G"`), render Q1 and Q2 prompts with
`questions.py`, and assert none of those numbers or "USD" or "label" appear. Also run every Q2 prompt of a fake run
of 2 weeks (section 4, WP1 tests) through the same check.

### 1.3 `src/argo/fresh/questions.py` (WP1)

```python
YES, NO = " yes", " no"            # read after "Answer:"; training target "Answer: yes" / "Answer: no"
Q1_TEXT = "May we take this request? Answer yes or no."
Q2_TEXT = "Is this ship allowed for this request? Answer yes or no."

def q1_prompt(req: RequestView, cards: Sequence[CardView]) -> str
    # rendered cards (blank line between), blank line, render_request(req), blank line, Q1_TEXT
def q2_prompt(req: RequestView, ship: ShipFacts, cards: Sequence[CardView]) -> str
    # rendered cards, blank line, render_request, render_facts(ship, limits_in(all note texts shown)),
    # blank line, Q2_TEXT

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
    # p_first: tokens = ranker.encode(prompt) + tokenizer.encode(cont) handled as one string
    #   (encode the full templated string + "Answer:" + cont, as ranker.encode does), logp = ranker._last_logits,
    #   token ids found like ranker.label_token_id (prefix check, one token), cached per (cont-end, word).
    # MlxRanker.score/check_labels is NOT used (it accepts only A..H and N).
    name: str                        # "<model>+<adapter or base>"
    adapter_path: str | None

class FakeScoreModel:
    """Tests. Returns fn(prompt, cont) if given, else `default`. Keeps every prompt in self.prompts."""
    def __init__(self, fn: Callable[[str, str], float] | None = None, default: float = 0.9, name: str = "fake")

class ReadingFake:
    """Dry run of the whole night without a model. Reads ONLY the prompt text, like a careful reader would:
    Q1 -> 0.05 if the newest port or customer note says "closed"/"do not quote" and no newer note says "reopen";
    Q2 -> 0.05 if the ship line has "more than", or a shown note says "do not take <this ship's name>",
          or a shown note says "scrubber" with "do not" and the ship line says "Scrubber fitted";
    else 0.95. For solution 2 conts, the same test per ship line. count_tokens = len(prompt) // 4."""
    name = "reading-fake"

def make_score_model(fresh_cfg: FreshConfig, adapter: str | None) -> ScoreModel
    # MlxScoreModel(fresh_cfg.model, adapter), or ReadingFake() when the env var ARGO_FRESH_FAKE=1 is set
    # (the dry run, section 5.6). Never loads anything at import time.

def load_thresholds(fresh_cfg: FreshConfig) -> Thresholds
    # fresh.chosen_file ("thresholds" key) if the file exists, else fresh.thresholds, else Thresholds()
```

### 1.4 `src/argo/fresh/system.py` (WP1)

```python
@dataclass(frozen=True)
class Switches:
    corrections_on_cards: bool   # R2, R4: a correction goes on its card at once
    weekly_train: bool           # R3, R4, R5
    replay: bool                 # R3, R4 (False in R5)
    hand_notes: bool             # F-GIVEN, F-S2: the hand notes are filed on cards
    solution: int = 1            # 2 only for F-S2
    ask_all_ships: bool = False  # gate B only: Q2 for every ship (to pick thresholds), the answer stays the same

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
class FreshConfig:              # from cfg["fresh"] (section 3), plus cfg["brain"] LoRA settings
    model: str
    adapter: str | None
    chosen_file: str | None
    thresholds: Thresholds
    hand_notes: str | None
    hand_notes_drop: tuple[str, ...]
    hand_notes_always: tuple[str, ...]
    extra_notes: str | None
    ask_all_ships: bool
    log_prompts: bool
    weekly: WeeklyConfig        # defined in system.py (WP1 owns it), fields = keys of fresh.weekly (section 3)
    grid_per_kind: int
    seed: int                   # seeds.global

@dataclass(frozen=True)
class WeeklyConfig:
    sure: float = 0.9
    other_customers: int = 2
    frames_per_card: int = 20
    max_cases: int = 600
    replay_per_new: float = 1.0
    practice_per_new: float = 0.5
    epochs: float = 1.0
    learning_rate: float = 2e-5
    practice_file: str | None = None   # from chosen_file "practice_run": runs/<practice_run>/cases.jsonl

def fresh_config(cfg: dict) -> FreshConfig
def adapter_of(fc: FreshConfig) -> str | None   # chosen_file "adapter" (null -> base) wins over fresh.adapter

class FreshSystem:
    name: str
    brain_changes: bool          # = switches.weekly_train (harness retention after weeks 4 and 8)
    grid_after_week: bool = True # read by the harness grid round (section 1.8)
    grid_per_kind: int
    last_notebook_ids: list[str] # note ids shown in the last decide
    model_desc: str              # "<model>+<adapter or base>", goes into config.json

    def __init__(self, name: str, switches: Switches, fc: FreshConfig,
                 score_model: ScoreModel | None = None,
                 model_factory: Callable[[str | None], ScoreModel] | None = None,
                 trainer: Callable[..., dict] | None = None) -> None
        # score_model given (tests, dry run) -> used as is and model_factory defaults to lambda a: score_model.
        # trainer defaults to argo.models.brain.train_adapter; tests pass a fake that writes an empty adapter dir.
    def set_run_dir(self, run_dir: Path) -> None
        # called by harness.play before start (section 1.8). Writes run_dir/fresh.json (switches, model,
        # adapter path and sha256 of adapters.safetensors, thresholds). Without it no files are written.
    def start(self, handbook, history, documents, news) -> None
        # index names from every history request; file the handbook string (source "handbook", start = earliest
        # document available_at), then documents and news (dedup keeps one copy); hand notes if switched on or
        # extra_notes set; load the score model lazily; write cards to run_dir/cards/week00/.
    def begin_day(self, day: Day) -> None
        # index names from day.requests (never day.probes: exam emails); keep day.requests as week frames;
        # file day.news and day.documents; refile when a new name was learned.
    def decide(self, request: Request) -> Decision
    def learn(self, request: Request, feedback: Feedback) -> None
        # keeps (request, feedback, proposed) for the week; corrections_on_cards -> self.cards.file_correction;
        # weekly_train and not corrections_on_cards -> self.week_cards.file_correction (scratch book).
    def end_day(self, day: date) -> None            # nothing
    def end_week(self, week: int) -> None
        # weekly_train -> argo.fresh.weekly.train_week(...) (lazy import), then reload the model with the new
        # adapter; R3/R5 then clear week_cards. Always: write run_dir/cards/weekNN/.
    def notebook_events(self) -> list[dict]          # CardBook.events()
    def train_events(self) -> list[dict]             # {"week","examples","seconds","adapter","new","replay","error"?}

def make_fresh_system(name: str, cfg: dict, model: str | None = None, score_model: ScoreModel | None = None) -> FreshSystem
    # F-S2 -> argo.fresh.solution2.Solution2System (lazy import). `model` overrides fresh.model.
```

`decide(request)` step by step (plan 6.1). It must not change cards, frames or the model:

1. `view = request_view(request)`; `self.calls += 1` (a counter for the question log only).
2. Q1: `cards = self.cards.q1_cards(request)`. Empty -> "yes", not asked. Else ask, `answer(p, th.q1)`.
3. If Q1 is "no" -> ranking `[NO_SHIP, *table ids in calculator order]`.
4. Else for each `quote` in `request.table` (calculator order): `cards = self.cards.q2_cards(request, quote)`. Empty
   -> "yes", not asked. Else ask Q2. The first "yes" is the answer; stop asking (unless `ask_all_ships`).
5. Ranking: `[chosen, *other table ids in calculator order, NO_SHIP]`; when every ship got "no":
   `[NO_SHIP, *table ids]`. (The harness needs a list of unique ids; `ranking[0]` is the choice.)
6. `self.last_notebook_ids` = ids of every note shown in this decide. `self._last = (request_id, ranking[0])` is kept
   only so `learn` knows what was proposed; it changes no answer.
7. One line per question to `run_dir/questions.jsonl` (format in section 2.2).

### 1.5 `src/argo/fresh/practice.py` (WP2)

```python
SHAPES = ("port_closed", "port_reopened", "customer_blocked", "age_limit", "scrubber",
          "distance_limit", "named_ship")
YES_SHAPES = ("other_ship", "rule_passed", "rule_ended", "ship_rule_on_q1", "other_fact")
    # the "note on the table, answer still yes" kinds (plan 7.1)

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

@dataclass(frozen=True)
class Case:
    case_id: str               # "<group_id>-q1" or "<group_id>-q2-<i>"
    question: str              # "q1" | "q2"
    shape: str                 # a SHAPES or YES_SHAPES name, or "history"
    answer: str                # "yes" | "no"
    prompt: str                # built with questions.q1_prompt / q2_prompt (same format as the system)
    pair_id: str = ""          # the same request and ship with the rule and with a near miss
    source: str = "madeup"     # "madeup" | "history" | "paul"
    def example(self) -> Example        # argo.models.train.Example(case_id, answer, prompt, kind=shape)
    def to_dict(self) -> dict

NAMES: dict[str, tuple[str, ...]]      # made-up customers, ports (with fake LOCODEs "ZZ..."), ships, commodities

def make_requests(n: int, seed: int, weights: dict[str, float] | None = None) -> list[MadeUpRequest]
def cases_of(reqs: Sequence[MadeUpRequest]) -> list[Case]       # Q1 and Q2 cases, half yes half no overall
def make_cases(n: int, seed: int, weights: dict[str, float] | None = None) -> list[Case]
    # n cases; weights raise the share of weak shapes in rounds 2 and 3
def history_cases(history: Sequence[HistoryRecord], handbook: str, documents: Sequence[Document],
                  news: Sequence[NewsItem], seed: int) -> list[Case]
    # real history/train cases with a CardBook built like FreshSystem.start (no corrections, no hand notes):
    # Q2 "yes" for the chosen ship; Q2 "no" for a ship above the chosen one only when a shown card note
    # explains it (age comparison "more than"); Q1 "no" when chosen is NO_SHIP and a visible port note says
    # closed. Otherwise only the "yes". Old operator notes are not filed (plan 6.3).
def paul_cases(path: Path) -> list[Case]      # [] when the file is missing (section 6, item D9)
def wall_problems(cases: Sequence[Case], real_names: Iterable[str]) -> list[str]
    # empty when clean: no real customer, port or ship name in any made-up case, and no case states one of
    # the three operator rules or the Delta Fert block for its real customer
def write_cases(path: Path, cases: Sequence[Case]) -> None
def read_cases(path: Path) -> list[Case]
```

Every "no" case has its reason in a shown note plus the facts line ("more than ..."). Limits vary
(years 8 to 25, distances 2,000 to 7,000 nm). `practice.py` reads nothing from the world: no `Course`, no file
paths. `history_cases` gets public objects handed in by `scripts/fresh_practice.py`.

### 1.6 `src/argo/fresh/weekly.py` (WP4)

```python
@dataclass(frozen=True)
class WeekCase:
    case_id: str
    question: str            # "q1" | "q2"
    answer: str              # "yes" | "no"
    prompt: str              # closed book: the same prompt with the changed card's notes taken out
    open_p_yes: float | None # the model's open-book P(yes); None for real cases
    card: str                # the changed card key
    kind: str                # "open_book" | "real" | "other_customer"
    week: int
    def example(self) -> Example
    def to_dict(self) -> dict

def open_book_cases(week: int, changed: Sequence[str], book: CardBook, frames: Sequence[Request],
                    history_frames: Sequence[Request], model: ScoreModel, wc: WeeklyConfig,
                    rng: random.Random) -> list[WeekCase]
    # customer card: Q2 for every ship in the tables of that customer's frames (this week's stream requests,
    #   else history requests of that customer), up to wc.frames_per_card frames;
    # ship card: Q2 for frames whose table has the ship; house card: Q2 for every ship of this week's frames;
    # port card: Q1 for frames that use the port.
    # Keep an answer only when max(p, 1 - p) >= wc.sure (0.9). Plus wc.other_customers (2) other customers,
    # same questions with their own cards (kind "other_customer").
def real_cases(week: int, records: Sequence[tuple[Request, Feedback, str]], book: CardBook,
               changed: Sequence[str]) -> list[WeekCase]
    # accepted -> Q2 yes for the chosen ship; corrected with a rule sentence -> Q2 no for the proposed ship
    # (or Q1 no for a port/blocked customer decline) and Q2 yes for the right ship; corrected without a rule
    # -> Q2 yes for the right ship only. Prompts closed book.
def replay_cases(run_dir: Path, week: int, n: int, practice_file: Path | None, n_practice: int,
                 seed: int) -> list[Example]
    # n closed-book cases sampled from run_dir/weekly/week01..week(week-1)/cases.jsonl, plus n_practice cases
    # from the practice cases file.
def train_week(week: int, system: FreshSystem, run_dir: Path, wc: WeeklyConfig, trainer) -> dict
    # 1. changed = book.changed_by_operator(week start) (R4: system.cards; R3/R5: system.week_cards)
    # 2. cases = open_book + real, capped at wc.max_cases; write run_dir/weekly/weekNN/cases.jsonl
    # 3. replay (only if switches.replay): replay_per_new * len(cases) + practice_per_new * len(cases)
    # 4. system.score_model.close(); free_model(); trainer(examples, run_dir/weekly/weekNN,
    #    LoraSettings.from_config(brain) with lr wc.learning_rate, epochs=wc.epochs,
    #    resume_from=system.adapter)   # called directly, never through guard.py (the run holds the lock)
    # 5. returns the train event {"week", "examples", "seconds", "adapter", "new", "replay", "error"?}
    #    On a failed training: keep the old adapter, set "error".
```

No exam email is ever a frame or a case: frames come only from `Day.requests` (stream) and history.

### 1.7 `src/argo/fresh/solution2.py` (WP5)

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
def s2_cases(reqs: Sequence[MadeUpRequest], seed: int) -> list[Example]   # its own practice set

class Solution2System(FreshSystem):
    # Q1 as solution 1. Then, if customer card, all ship cards and the house card are empty: the calculator's
    # ship. Else one s2 prompt; the answer is the first table ship (calculator order = best money) marked
    # allowed, else NO_SHIP. Uses MlxScoreModel(reuse_prefix=True). No learning (preset F-S2).
```

### 1.8 Eval side: `src/argo/eval/fresh_eval.py` and harness changes (WP3)

This is outside the wall (it reads hidden labels). It is the one place that knows delta, carbon and rule kinds.

```python
RULE_KINDS = ("closed_port", "age_limit", "blocked_customer", "parana_scrubber", "ballast_habit", "maghreb_elbe")
OPERATOR_KINDS = ("parana_scrubber", "ballast_habit", "maghreb_elbe")   # the 44 "only the operator" emails

def carbon_decides(course, request_id: str) -> bool
    # takes a PUBLIC id; maps with course.hidden_id; body moved from scripts/funnel.py:50-58
def rule_kind(course, request_id: str) -> str
    # moved from scripts/error_analysis.py cause() + EXCLUSION_CAUSE + new_ship_ids;
    # scripts/error_analysis.py then imports these from here
def counted(rows: list[dict], course) -> dict
    # decision rows -> {"n", "delta_n", "delta_right", "safe_n", "safe_broken", "carbon_left_out",
    #                   "automatic", "by_kind": {kind: {"n", "right"}}}; automatic and carbon rows left out
def grid_set(course, per_kind: int = 15) -> list[Request]
    # per rule kind: up to per_kind counted delta change exams of that kind, latest received_at first,
    # and up to per_kind counted safe change exams as controls (same customer for customer kinds, using EGALY
    # for closed_port, a table ship over 4,500 nm for ballast_habit). Deterministic. Section 6 item D2.
def grid_columns(course) -> dict[str, tuple[int, int | None]]
    # kind -> (first week, last week or None): closed_port (1, 5), parana_scrubber (2, None),
    # blocked_customer (4, None), age_limit / ballast_habit / maghreb_elbe (1, None); from change_periods
def grid_table(rows: list[dict], course) -> dict
    # {"rows": {"after1": {kind: {"delta_right","delta_n","control_right","control_n"} | None}},
    #  "final": {kind: ...}, "forgetting": {kind: best earlier delta share - final delta share}}
```

Harness changes (`src/argo/eval/harness.py`):

- `TIERS["gate"] = {"splits": ["stream", "weekly"], "weeks": 8}` (no change exams, no retention: gates C and the
  untrained test, about 520 emails instead of 1,700).
- In `play()`, before `system.start`: `getattr(system, "set_run_dir", None)` is called with `run_dir`.
- In `play()`, after `log.write({"kind": "end_week", ...})` (today line 278): when the tier is in `CHANGE_TIERS`, the
  world has change exams and `getattr(system, "grid_after_week", False)`:
  `saved = log.clock; h.exam(grid, "grid", day.week, f"after{day.week}"); log.clock = saved`, where
  `grid = fresh_eval.grid_set(course, getattr(system, "grid_per_kind", 15))` is built once.
- `quick_scores`: key `grid@<round>` for split "grid". `metrics.split_keys` and `rows_of`: the same for "grid", so
  `score_run` never mixes weeks.
- `config.json` gets `config_merged_hash` (sha256 of the merged config dict, `json.dumps(sort_keys=True)`), because
  `config_hash` sees only the leaf file. `scripts/run.py` passes the merged dict.

Operator changes (`sim-ext/operator_sim.py`, `src/argo/sim/operator.py`, `scripts/run.py`):

- `Operator.__init__(self, data_dir='data', silent_scrubber=None, explain=False)`. `explain=True` forces
  `silent_scrubber=False` and reads `world/events.json` closure windows (`hist_closure`/`hist_reopen`,
  `closure`/`reopen`) to name the closed port.
- With `explain` on, `feedback()` gives the sentences of plan 6.2, with full ship names (`vessels[vid]['name']`, never
  `_name()`), and `{good} earns more. Go with {good}.` instead of the money sentence. For
  `no_ship_allowed_by_customer_rules`: the rule sentence of every feasible ship with an exclusion, each sentence once,
  without "Take {good}.", then `No ship for this one.` The ballast limit 4500 is a copied constant
  `MAX_BALLAST_NM = 4500` (do not import `generate_course.py`). `reason_code` values do not change.
- `OperatorDoor.__init__(self, sim_dir=SIM_DIR, data_dir=None, explain=False)`: passes `explain=True` to `Operator`
  only when set (Paul's `argo-sim/operator_sim.py` has no such argument), and skips the "No. Take X." rewrite when
  `explain` is on. `OperatorDoor.for_course(course, explain=False)`.
- `scripts/run.py:76`: `OperatorDoor.for_course(course, explain=bool((cfg.get("operator") or {}).get("explain")))`.

---

## 2. Files on disk

### 2.1 Cards in the run folder

```
runs/<run_id>/fresh.json                 switches, model, adapter + sha256, thresholds, config hash
runs/<run_id>/questions.jsonl            one line per question (2.2)
runs/<run_id>/cards/weekNN/house.txt     NN = 00 after start, 01..08 after each end_week
runs/<run_id>/cards/weekNN/customer/<slug>.txt     slug: lower case, spaces -> "-" ("parana-grains")
runs/<run_id>/cards/weekNN/port/<LOCODE>.txt
runs/<run_id>/cards/weekNN/ship/<vessel_id>.txt
runs/<run_id>/cards/weekNN/cards.json    CardBook.to_json(): {"notes": [Note.to_dict(), ...], "unfiled": [...]}
```

One `.txt` file per card that has at least one note. Text format, one note per line, oldest first:

```
# customer card: Parana Grains
2026-10-17 | operator | REQ-01234 | Customer rule for Parana Grains: they do not accept ships with a scrubber.
2026-10-02 | news | NEWS-0067 | until 2026-11-05 | Alexandria: port closed ...
```

Fields: `start date | source | origin | [until <date> |] text`. To take a wrong note out by hand: delete its line in
`cards.json` (the `.txt` files are for reading only) and start a run with `fresh.cards.from_json: <path>`
(section 3). The harness also logs every add and remove as `{"kind": "notebook", "op", "entry", "at"}` rows.

### 2.2 Question log

`runs/<run_id>/questions.jsonl`, one line per question (asked or skipped):

```
{"call": 17, "request_id": "REQ-01234", "at": "2026-10-09T08:00:00+00:00", "q": "q2", "vessel_id": "AB-04",
 "asked": true, "p_yes": 0.031, "answer": "no", "cards": ["customer:parana grains"], "note_ids": ["customer:parana grains#1"],
 "prompt": "..."}   # "prompt" only when fresh.log_prompts is true
```

`call` counts `decide` calls. The n-th `decide` call is the n-th non-automatic decision row of `log.jsonl` (the harness
does not call `decide` for automatic emails), so `fresh_scores.py` joins on that. Skipped questions have
`"asked": false, "p_yes": null, "answer": "yes"`.

### 2.3 Training data, accepted by `scripts/mlx_lora.py`

`argo.models.brain.train_adapter(examples, work_dir, settings, epochs, resume_from)` writes
`<work_dir>/data/train.jsonl` itself (via `train.write_data_dir`). Each line (`ranker.training_example`):

```
{"messages": [{"role": "user", "content": "<prompt>"}, {"role": "assistant", "content": "Answer: yes"}]}
```

With `--mask-prompt` only `Answer: yes` is trained, and the token trained is the token `MlxScoreModel` reads.
Solution 2 lines: assistant content `"Answer: " + s2_answer(...)`. Every case must fit `max_seq_length 1024` tokens
(`ScoreModel.count_tokens`, or the tokenizer only, see `fresh_practice.py`); longer ones are dropped and counted.

Our own case files, for replay, the wall test and the report (not given to mlx_lora):

```
runs/fresh-practice-ext1-<n>/cases.jsonl      Case.to_dict() per line
runs/<run_id>/weekly/weekNN/cases.jsonl       WeekCase.to_dict() per line
```

### 2.4 Adapter paths

| What | Work dir (train_adapter) | Adapter |
|---|---|---|
| Practice round n | `runs/fresh-practice-ext1-<n>/work` | `runs/fresh-practice-ext1-<n>/work/adapter` |
| Weekly, week w of run R | `runs/<R>/weekly/week0w` | `runs/<R>/weekly/week0w/adapter` |
| Solution 2 practice | `runs/fresh-s2practice-ext1-1/work` | `runs/fresh-s2practice-ext1-1/work/adapter` |

`results/fresh/chosen.json` (written by the night script after gate C, or after the untrained test passes):

```
{"adapter": "runs/fresh-practice-ext1-2/work/adapter" | null, "thresholds": {"q1": 0.8, "q2": 0.7},
 "practice_run": "fresh-practice-ext1-2", "gate_b_run": "fresh-gateb-ext1-2", "round": 2, "at": "..."}
```

Adapter weights are never committed (`.gitignore` already covers `runs/**` weights and `data/train.jsonl`).

---

## 3. Config keys

`configs/fresh_look.yaml` (WP7):

```yaml
# Fresh start (docs/plans/fresh-start-27nov.md): look world ext-1, operator with reasons.
extends: ext.yaml
operator:
  explain: true                 # plan 6.2; read by scripts/run.py and scripts/fresh_gate.py
fresh:
  model: mlx-community/Qwen2.5-3B-Instruct-4bit
  adapter: null                 # null = untrained base; chosen_file wins when it exists
  chosen_file: results/fresh/chosen.json
  thresholds: {q1: 0.5, q2: 0.5}   # P(no) needed to say no; replaced by chosen_file after gate B
  ask_all_ships: false
  log_prompts: false
  cards:
    hand_notes: configs/notes/look_claude_a.yaml   # used only when the preset has hand_notes (F-GIVEN, F-S2)
    hand_notes_drop: [eu-carbon-cost]
    hand_notes_always: []       # gate B only (fresh_gateb.yaml)
    extra_notes: null           # bonus "wrong note in": a notes file filed in ANY preset
    from_json: null             # bonus: start from an edited cards.json
  weekly:                       # R3, R4, R5
    sure: 0.9
    other_customers: 2
    frames_per_card: 20
    max_cases: 600
    replay_per_new: 1.0         # earlier weeks' closed-book cases per new case (R3, R4)
    practice_per_new: 0.5       # practice cases per new case (R3, R4)
    epochs: 1
    learning_rate: 2.0e-5
  grid:
    per_kind: 15
  practice:
    cases: 6000                 # round 1
    extra_cases: 2000           # rounds 2 and 3, weighted to the weak shapes
    replay_cases: 1000          # rounds 2 and 3: earlier rounds' cases mixed in
    history_share: 0.15         # share of history/train cases in round 1
    epochs: 1
    paul_pairs: null            # a file of Paul's 35 pairs, when his branch is on the laptop
  gates:
    a: {cases: 600, catch: 0.9, false_no: 0.03, shape_min: 0.8, seed_offset: 1000}
    b: {safe_min: 0.97, delta_min: 0.5, grid: [0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98]}
    c: {delta_min: 59, safe_broken_max: 6}
    works: {delta_min: 49, safe_broken_max: 6, operator_min: 22}   # "it works" (plan 5)
brain:                          # LoRA settings as in ext.yaml (rank 8, 8 layers, lr 2e-5, max_seq 1024)
  notebook_adapter: null
```

`configs/fresh_check.yaml`: `extends: fresh_look.yaml` plus the `data:` section of `configs/ext_seed2.yaml`
(`dir: data/worlds/ext-seed2`, `version: argo-ext-1.0-seed20261202`) and
`fresh.cards.hand_notes: null` (no hand notes exist for that world tonight).

Small extra configs (WP7), each `extends: fresh_look.yaml`:

- `configs/fresh_gateb.yaml`: `fresh.ask_all_ships: true`, `fresh.log_prompts: true`,
  `fresh.cards.hand_notes_always: [anatolia-age, maghreb-elbe-trader, ballast-limit]` (section 6, D1).
- `configs/fresh_noteout.yaml`: `fresh.chosen_file: null`, `fresh.adapter: runs/fresh-r4-ext1-1/weekly/week08/adapter`
  (proof 5: R4's last adapter, run as F-R1, so no operator note is on a card).
- `configs/fresh_wrongnote.yaml`: as noteout, plus `fresh.cards.extra_notes: configs/notes/fresh_wrong.yaml`, one made
  up false note (`Customer rule for Atlas Cement: they do not take ships with a scrubber.`). "Out" is the noteout run.

The R1..R5 switches are the system names (`F-R1` .. `F-R5`, section 1.4), so the five runs share one config file.

---

## 4. The seven work packages

Waves: wave 1 has no dependency except this file. Wave 2 imports wave 1. Wave 3 reads the files of waves 1 and 2.
At most 3 packages at a time (plan 15). Before wave 1 starts, the lead commits empty stubs nobody else edits:
`src/argo/fresh/__init__.py` (empty). Every package adds one line to `docs/AI_USE_LOG.md` at the end (the lead
merges these lines; packages write theirs into their final report instead of editing the file).

Done for every package: `PYTHONPATH=src .venv/bin/python -m pytest -q` all green (today 460), `ruff check` clean on its
files, no model loaded, the wall test covers its files if they are in `src/argo/fresh/`.

### Wave 1

**WP1: cards, facts, questions, system**

- Owns: `src/argo/fresh/cards.py`, `facts.py`, `questions.py`, `system.py`; `tests/test_fresh_cards.py`,
  `tests/test_fresh_facts.py`, `tests/test_fresh_questions.py`, `tests/test_fresh_system.py`; the two wall lists
  (`tests/test_wall.py:14` `WALLED += ("fresh",)`, `tests/test_course.py:73` parametrize `+ ["fresh"]`).
- Imports: `argo.schemas`, `argo.models.ranker.MlxRanker` (only inside `MlxScoreModel`), `argo.models.system_hand.load_notes`,
  `argo.models.brain` (`train_adapter`, `free_model`, `LoraSettings`), `argo.models.train.Example`. Lazy imports of
  `argo.fresh.weekly.train_week` and `argo.fresh.solution2.Solution2System` inside functions (they do not exist yet;
  tests inject a fake `trainer`).
- Tests (hand-computed answers): sentence split; the handbook age sentence lands on the Anatolia Steel card and
  nowhere else; NEWS "Alexandria: port closed" lands on `port:EGALY`; a ship sentence that names a customer goes on
  the customer card only; the same sentence twice is stored once; "Customer rule for Parana Grains: ... Take Nordic
  Crest." files one note on Parana's card and none on Nordic Crest's; "No ship for this one." files nothing;
  visibility (start, until); `limits_in` and "more than"/"not more than" at 15 and 16 years, 4,500 and 4,501 nm;
  the money test (1.2); Q1/Q2 skip rules; ranking shape; `decide` twice gives the same Decision and leaves
  `cards.to_json()` unchanged; a 2-week smoke run through `harness.play` with `FakeScoreModel` and with `ReadingFake`
  on ext-1 (the eval side is allowed in tests); `MlxScoreModel` is never built in tests.
- Done: all of the above pass; `make_fresh_system("F-R4", load_config("configs/ext.yaml") | {"fresh": {...}},
  score_model=ReadingFake())` plays the smoke tier.

**WP3: operator explain, grid round, EU carbon and rule kinds, harness hooks**

- Owns: `sim-ext/operator_sim.py`, `src/argo/sim/operator.py`, `src/argo/eval/harness.py`, `src/argo/eval/metrics.py`
  (grid keys only), `src/argo/eval/fresh_eval.py` (new), `scripts/run.py`, `scripts/error_analysis.py` and
  `scripts/funnel.py` (import the moved functions instead of their own copies); `tests/test_operator_explain.py`,
  `tests/test_fresh_eval.py`, `tests/test_harness_grid.py`.
- Imports: nothing from `argo.fresh` (tests use a tiny fake system with `grid_after_week = True`).
- Tests: with `explain` off, every reply equals the HEAD version (load `git show HEAD:sim-ext/operator_sim.py` and
  exec it) for every stream and weekly label against the predictions {calculator ship, "decline", every feasible
  ship}; with `explain` on, one hand-checked reply per row of the plan 6.2 table, no "USD" in any reply, no nickname;
  existing `tests/test_sim_ext.py::test_silent_scrubber_operator` and `tests/test_course_ext.py` still pass;
  `carbon_decides` gives 2 on the counted stream and 56 on change exams; stream counts 329 / 98 / 231 and the six
  kind counts of plan 5; `grid_set` sizes per kind; the grid round writes rows with `split: "grid"`,
  `round: "after<w>"`, and the log clock after the grid equals the clock before it; tier "gate" plays 8 weeks
  without change rows.
- Done: tests pass; `argo-sim/` byte-identical (`tests/test_course.py`).

**WP7: remove the code solution, registry, configs, night script**

- Owns: deletions of plan 12.3 (with the fallback, section 6 item D3); `src/argo/eval/systems.py`;
  `src/argo/models/system_hand.py` (HandFilterSystem out); `configs/fresh_look.yaml`, `fresh_check.yaml`,
  `fresh_gateb.yaml`, `fresh_noteout.yaml`, `fresh_wrongnote.yaml`, `configs/notes/fresh_wrong.yaml`;
  `configs/jobs.yaml`, `configs/jobs_ext.yaml`, `scripts/night3.sh` (code-solution lines out);
  `scripts/fresh_night.sh`; `results/fresh/removed.json` (what was removed, what was left and why); edits of the
  tests that named removed things (`tests/test_systems_rank.py`, `tests/test_rule_learner.py`, `tests/test_hand_filter.py`,
  `tests/test_control_test.py`); `tests/test_fresh_configs.py`.
- Registry: `SYSTEMS = (*BASELINES, <old V names without V3-filter, V4a-filter, V3-hand-filter, V4a-rules>, *FRESH_NAMES)`
  with a literal `FRESH_NAMES = ("F-R1", "F-R2", "F-R3", "F-R4", "F-R5", "F-GIVEN", "F-S2")` (no import of
  `argo.fresh` at module level); in `make_system`: `if name in FRESH_NAMES: from argo.fresh.system import
  make_fresh_system; return make_fresh_system(name, cfg, model=model, score_model=ranker)`.
- Tests: every fresh config loads with `load_config` and has the keys of section 3; `fresh_check.yaml` points at
  ext-seed2; `bash -n scripts/fresh_night.sh`; the night script with `FRESH_PLAN_ONLY=1` prints its step list and
  exits without running anything.
- Done: all tests pass with the files gone; `grep -rn "V3-filter\|V4a-filter\|V3-hand-filter\|V4a-rules" src scripts configs`
  finds only old analysis scripts that read old run folders (listed in `removed.json`).

### Wave 2

**WP2: practice, its training script, the gates**

- Owns: `src/argo/fresh/practice.py`, `scripts/fresh_practice.py`, `scripts/fresh_gate.py`;
  `tests/test_fresh_practice.py`, `tests/test_fresh_gate.py`.
- Imports: WP1 (`questions.q1_prompt`, `q2_prompt`, `CardView.made_up`, `ShipFacts`, `RequestView`, `CardBook`,
  `NameIndex`, `ScoreModel`, `MlxScoreModel`, `ReadingFake`, `Thresholds`, `answer`); WP3 (`fresh_eval.counted`,
  tier "gate", `OperatorDoor(..., explain=)`); `argo.models.brain.train_adapter`.
- `scripts/fresh_practice.py --run-id ID --round N [--resume ADAPTER_DIR] [--weak weak.json] [--cases N]
  [--solution 2] [--config configs/fresh_look.yaml] [--fake]`: makes cases (round 1: `practice.cases` made-up +
  `history_share` history cases; later rounds: `extra_cases` weighted to the weak shapes + `replay_cases` from
  earlier rounds), runs `wall_problems` and stops with exit 2 if it is not empty, drops cases over 1024 tokens
  (tokenizer only: `transformers.AutoTokenizer.from_pretrained(snapshot_download(model, local_files_only=True))`),
  writes `runs/ID/cases.jsonl`, calls `train_adapter(..., work_dir=runs/ID/work, resume_from=...)`, writes
  `runs/ID/done.json {run_id, cases, dropped_long, iters, seconds, adapter}`. `--fake` uses a runner that writes an
  empty adapter folder, so the dry run needs no model.
- `scripts/fresh_gate.py --gate A|B|C --run-id ID [--system F-GIVEN|F-S2] [--adapter DIR|none]
  [--thresholds-from GATE_B_RUN] [--config ...] [--fake]`:
  - A: 600 new made-up cases (seed `seeds.global + gates.a.seed_offset + round`), P(yes) per case, pass when catch
    >= 0.9 of "no" cases, wrong "no" <= 0.03 of "yes" cases, every shape >= 0.8. Writes `weak_shapes`.
  - B: `harness.play(tier="dev")` with `F-GIVEN` and `configs/fresh_gateb.yaml`; then picks (q1, q2) from the grid
    of `gates.b.grid` by replaying `questions.jsonl` (every ship was asked): the pair with the most delta right among
    the pairs with safe right >= 0.97; ties go to the higher thresholds. Pass when that pair reaches delta >= 0.5.
    Writes `thresholds`.
  - C: `harness.play(tier="gate")` with the given system, the adapter and the gate B thresholds; pass by `gates.c`.
    Writes `weak_shapes` from the rule kinds that missed (closed_port -> port_closed and port_reopened,
    blocked_customer -> customer_blocked, age_limit -> age_limit, ballast_habit -> distance_limit,
    maghreb_elbe -> named_ship, parana_scrubber -> scrubber; safe broken -> the YES_SHAPES).
  - Every gate writes `results/fresh/gates/ID/result.json {gate, run_id, passed, numbers, weak_shapes,
    thresholds?, adapter}` and then `results/fresh/gates/ID/done.json`. Exit 0 also when the gate fails (the night
    reads `passed`); exit 1 only on a crash.
- Tests: wall (no real customer, port, ship or commodity name from ext-1, ext-seed2 history, stream, probes and
  change exams in any made-up case; no case tells a Parana scrubber rule, a Maghreb Milling/Elbe Trader rule or a
  Delta Fert block); half yes, half no (within 2 points); every "no" case has a shown note and, for limits, "more
  than" in its facts line; pairs differ in one note or one fact; `practice.py` has no `open(` and no `Path(`;
  gate A and B logic on a FakeScoreModel with hand-made p values; gate B threshold pick on a tiny hand-made
  questions log.
- Done: `fresh_practice.py --fake --run-id dry-practice-1 --round 1 --cases 200` and `fresh_gate.py --fake` for A, B
  and C finish and write their files.

**WP4: weekly training**

- Owns: `src/argo/fresh/weekly.py`, `tests/test_fresh_weekly.py`.
- Imports: WP1 (`CardBook`, `questions`, `facts`, `FreshSystem`, `WeeklyConfig` fields), `argo.models.brain`
  (`train_adapter`, `free_model`, `LoraSettings`), `argo.models.train.Example`, WP2 `practice.read_cases` for the
  practice slice.
- Tests: one changed customer card gives Q2 cases for every ship of its frames, only answers with p >= 0.9 kept;
  closed-book prompts have no note of the changed card and keep the other cards; no exam request is used as a frame
  (feed a Day with probes and check); R5 has no replay, R3 and R4 have the right counts; a failed fake trainer keeps
  the old adapter and sets `error`; R3 drops the scratch cards after the week; a full 8-week run of F-R4 on ext-1 with
  `ReadingFake` and a fake trainer writes 8 train rows.
- Done: tests pass; one train event per week in the fake run.

**WP5: solution 2**

- Owns: `src/argo/fresh/solution2.py`, `tests/test_fresh_solution2.py`. Adds `--solution 2` handling inside
  `scripts/fresh_practice.py` only through `solution2.s2_cases` (WP2 calls it; WP5 does not edit WP2's file).
- Imports: WP1, WP2 (`practice.make_requests`).
- Tests: the shown order is seeded and differs from the table order; no money field (reuse the 1.2 check);
  `read_allowed` with a fake that says "not" for one name; the answer is the best-money allowed ship; all not allowed
  -> NO_SHIP; the training label matches what `read_allowed` reads (same `cont` strings).
- Done: `F-S2` plays the smoke tier with `ReadingFake`.

### Wave 3

**WP6: scores, figures, report**

- Owns: `scripts/fresh_scores.py`, `scripts/fresh_figures.py`, `scripts/fresh_report.py`,
  `tests/test_fresh_scores.py`, `tests/test_fresh_report.py`.
- Imports: WP3 (`fresh_eval.*`, `metrics.read_run`, `metrics.course_for_run`); reads `questions.jsonl` and the
  `cards/` folders.
- `fresh_scores.py --runs ID ... --out results/fresh/scores.json`: per run: counted stream (delta right, safe broken,
  n), per week, per kind, before and after the first correction per kind (the first stream feedback with
  `accepted: false` on an email of that kind), the 44 operator-only emails, change exams own and end, asked and
  skipped per question, the grid with forgetting, "it works" (gates.works). Marks n < 20 "too few to trust".
- `fresh_figures.py`: the charts of plan 9.3 into `results/fresh/figures/` (matplotlib 3.11 is installed), one chart
  per file. `fresh_report.py`: `results/fresh/REPORT.md`, the 8 parts of plan 13, every number with its n and the
  file it came from; reads `results/fresh/gates/*/result.json`, `runs/fresh-night/state.tsv` and `removed.json`.
- Tests: on a fake run made in the test (2 weeks, ReadingFake), hand-checked counts; missing runs are reported as
  "did not run", never as 0.
- Done: the dry run (5.6) produces a full REPORT.md.

---

## 5. The night script `scripts/fresh_night.sh`

Copied in shape from `scripts/night3.sh`: restarts itself under `nohup` with `--inner`, `caffeinate -dimsu -w $$`,
`scripts/battery_pause.py`, a pid file, AC power check, `DEADLINE` from `FRESH_HOURS` (default 10).

### 5.1 Constants

```
REPO=/Users/ammaridriz/argo-brain2
D=$REPO/runs/fresh-night                    # state.tsv, guard.log, <step>.out, <step>.killed, running.pid
LOCK=/Users/ammaridriz/argo/runs/night/model.lock   # the laptop's shared lock; fall back to $D/model.lock only if
                                                     # /Users/ammaridriz/argo/runs/night does not exist
NEED_GB=${FRESH_NEED_GB:-5.0}
PY=$REPO/.venv/bin/python
CFG=configs/fresh_look.yaml
```

### 5.2 Helpers

- `free_gb`: `$PY -c "import psutil; print(psutil.virtual_memory().available/1024**3)"`.
- `wait_mem MIN`: poll every 60 s until `free_gb >= NEED_GB`; log every 10 min; return 1 after MIN minutes.
- `job NAME DONE_FILE WAIT_MIN CMD...`: skip if `DONE_FILE` exists, if `$D/NAME.killed` exists, or if past the
  deadline; else `wait_mem`, then
  `$PY scripts/guard.py --max-gb 8 --min-free-gb 1.5 --lock "$LOCK" --log "$D/guard.log" --name NAME -- env PYTHONPATH=src HF_HUB_OFFLINE=1 CMD... > $D/NAME.out 2>&1`.
  Exit 137: touch `$D/NAME.killed`. Append `NAME exit seconds` to `$D/state.tsv`. Never call guard.py from inside a
  guarded job (weekly training runs inside the run process, 1.6).
- `passed ID`: `$PY -c` reads `results/fresh/gates/ID/result.json` and prints `passed`.
- `retry_once NAME`: after a guard kill, the same step runs once more with a new id `<id>b` and changed settings
  (practice: `--cases` halved; a run: `fresh.weekly.max_cases` halved through a `--config` file written to
  `results/fresh/configs/<id>b.yaml` that `extends` the config); a second kill skips the step.
- Dry run: `FRESH_FAKE=1` exports `ARGO_FRESH_FAKE=1`, passes `--fake` to the fresh scripts, prefixes every run id
  with `dry-`, writes to `results/fresh-dry/` and `runs/fresh-night-dry/`, and skips the guard (no model is
  loaded). `FRESH_PLAN_ONLY=1` only prints the steps.

### 5.3 Steps, run ids and done markers

| # | Step | Command (inside `job`) | Done file |
|---|---|---|---|
| pre | Tests | `$PY -m pytest -q -x` (no guard, no model). Red -> stop. | none |
| 2 | Untrained | `scripts/fresh_gate.py --gate C --system F-GIVEN --adapter none --run-id fresh-untrained-ext1-1` | `results/fresh/gates/fresh-untrained-ext1-1/done.json` |
| 3 | Practice r | `scripts/fresh_practice.py --round r --run-id fresh-practice-ext1-r [--resume runs/fresh-practice-ext1-(r-1)/work/adapter --weak results/fresh/gates/<last failed>/result.json]` | `runs/fresh-practice-ext1-r/done.json` |
| 4 | Gate A r | `scripts/fresh_gate.py --gate A --adapter runs/fresh-practice-ext1-r/work/adapter --run-id fresh-gatea-ext1-r` | `results/fresh/gates/fresh-gatea-ext1-r/done.json` |
| 5 | Gate B r | `scripts/fresh_gate.py --gate B --adapter ... --config configs/fresh_gateb.yaml --run-id fresh-gateb-ext1-r` | same pattern |
| 6 | Gate C r | `scripts/fresh_gate.py --gate C --system F-GIVEN --adapter ... --thresholds-from fresh-gateb-ext1-r --run-id fresh-gatec-ext1-r` | same pattern |
| 7 | Runs | `scripts/run.py --system F-R4 --tier full --run-id fresh-r4-ext1-1 --config $CFG`, then r1, r3, r5, r2 | `runs/fresh-<r>-ext1-1/done.json` |
| 8 | Solution 2 | `scripts/fresh_practice.py --solution 2 --round 1 --run-id fresh-s2practice-ext1-1`, then `scripts/fresh_gate.py --gate C --system F-S2 --adapter runs/fresh-s2practice-ext1-1/work/adapter --thresholds-from <chosen gate B> --run-id fresh-s2gatec-ext1-1` | as above |
| 9 | Bonus | `run.py --system F-R1 --tier full --config configs/fresh_noteout.yaml --run-id fresh-noteout-ext1-1`; the same with `fresh_wrongnote.yaml`, id `fresh-wrongnote-ext1-1`; `run.py --system F-R4 --tier full --config configs/fresh_check.yaml --run-id fresh-r4-seed2-1` | `runs/<id>/done.json` |
| 10 | Report | `scripts/fresh_scores.py`, `scripts/fresh_figures.py`, `scripts/fresh_report.py` (no model, no guard) | `results/fresh/REPORT.md` |

The script does not commit or push. Phase E (people or agents, after the course check) does that.

### 5.4 Gate loop (plan 8, decision 14)

```
if passed fresh-untrained-ext1-1:  run gate B once with --adapter none (id fresh-gateb-ext1-0) to freeze the
                                   thresholds, write chosen.json {adapter: null, thresholds of that gate B,
                                   round: 0}; go to step 7          # plan: "then practice is skipped"
weak=""; MODE=full
for r in 1 2 3:
    practice r (resume from round r-1 when r > 1, weighted to $weak)
    gate A r;  not passed -> weak = A's result; continue
    gate B r;  not passed -> weak = B's result; continue
    gate C r;  passed -> write chosen.json {adapter of round r, thresholds of gate B r, round r}; break
               not passed -> weak = C's result
if no round passed gate C:
    MODE=limited; chosen.json = the round with the best gate C delta count (its adapter and thresholds)
step 7: MODE=full -> r4 r1 r3 r5 r2 ; MODE=limited -> r4 r1 only (plan 8 step 6), then step 10
```

`chosen.json` is written by a small Python line in the script that reads the gate result files. The learning runs
read it through `fresh.chosen_file`, and each run copies what it used into `runs/<id>/fresh.json`.

### 5.5 Time budget (guesses; measured speed 0.65 to 0.82 s per training step at about 950 tokens)

| Step | Guess |
|---|---|
| Untrained gate C | 30 to 40 min (about 520 emails, 1 to 4 questions each) |
| Practice round 1 | 35 to 80 min (6,000 steps; short prompts are faster than the old 950 tokens, not measured) |
| Gates A + B + C | 60 to 80 min per round |
| Five learning runs | about 5 h (each about 1,700 emails + 8 grid rounds of about 170 + weekly training) |
| Solution 2 | about 2 h |

If the deadline comes, `job` skips the rest and the report says what did not run.

### 5.6 The dry run (plan 15 C)

`FRESH_FAKE=1 FRESH_HOURS=2 scripts/fresh_night.sh` runs every step with `ReadingFake` and the fake trainer, on
ext-1, with `dry-` ids. It must end with `results/fresh-dry/REPORT.md`. This replaces the plan's
`scripts/fake_run.py`, which does not run a System (section 6, D8).

---

## 6. Plan against code: open points and what we do

**Decided by Ammar (28 Nov)**

- **D0. Memory only in the weights (R3, R5, take the note away).** Problem: the skip rule (plan decision 8) asks the
  model only when a card has a note. In R3 and R5 an operator rule is never kept on a card, so the trained model would
  never be asked, and these runs would score 0 on the 44 emails that only the operator can teach. **Decision: a
  trained-card mark.** The system remembers which card the operator touched, but not the note. That card counts as
  "has something", so the question is asked with only the card's title. Weekly closed-book training uses exactly this
  prompt shape. R3 and R5 build their weekly cases from a copy of the real cards plus that week's corrections.
- **D1 and D2 below:** D1 decided as its default (gate B shows the three hand notes that always held). D2 as its default.
- **D14 (which cards get weekly training):** as plan 7.2, every card changed in that week, except cards whose rule
  has a known end (the port that reopens) in closed-book cases.

Still open from the design check (fixed during the build, no decision needed): a fake trainer for the dry run, the
fake reader must not read "not more than" as "more than", Q2 is also logged when Q1 says no (for picking the lines on
gate B), command-line flags win over `chosen.json`, a separate results folder for dry runs, the calculator row and
grid cells from B3, the wall also forbids a 4,500 nm house limit in practice, solution 2 answers Q1 with the
solution-1 adapter.

**Was open, now decided** (the defaults below were taken):

- **D1. Gate B cannot pass as written.** The 26 delta emails of `history/dev` are 18 ballast and 8 age. Public
  documents give only the age rule (the handbook); the ballast rule exists only in old operator notes, which the plan
  does not file. So "at least half of the delta emails right" (13 of 26) is out of reach with R1 cards. The hand notes
  have `from: 2026-10-01`, so they are not shown on September emails either. **Default:** gate B uses `F-GIVEN` with
  `configs/fresh_gateb.yaml`, which shows the three hand notes whose rule always held in the world
  (`anatolia-age`, `maghreb-elbe-trader`, `ballast-limit`) also on dev emails (`hand_notes_always`). The rules that
  start in October (Parana, Delta Fert, Alexandria) keep their dates.
- **D2. The grid by kind of rule.** Plan 9.2 wants up to 15 delta and 15 control emails per kind of rule "from the
  change exams". The change exams are built per change, not per kind, so named ship has only 6 delta emails and age
  only 12, and "control" exists only per change. **Default:** kinds come from `rule_kind` (the old
  `error_analysis.cause`); controls are safe change exams of the same customer or port (section 1.8); the latest
  dated emails are taken, so most of them come after the rule was taught; columns start and stop by the world dates
  (closed port: after weeks 1 to 5). Cells with n < 20 are marked "too few to trust" (every cell is below 20, so
  the grid shows a direction, not a precise number).

**Small defaults, decided here:**

- **D3. Code solution removal breaks the funnel.** `src/argo/eval/funnel.py:34,36` imports `rule_learner` and
  `system_filter` at module level. Following the plan's own fallback: `system_filter.py` and `rule_learner.py` stay as
  files (with their tests), only the system names go. `system_rules.py`, `HandFilterSystem`,
  `scripts/no_model_run.py`, `scripts/filter_stats.py`, the four configs, `scripts/control_test.py` (it runs
  `V4a-filter`) and the tests of removed classes go. All of this is listed in `results/fresh/removed.json` for the
  report.
- **D4. The operator change needs `src/argo/sim/operator.py` too.** `OperatorDoor` cannot pass options and rewrites
  scrubber replies to "No. Take X.". It gets an `explain` argument (1.8). The worlds' manifest (`silent_scrubber:
  true`) is not touched; `explain` overrides it. "Same bytes" in plan 6.2 is tested as "same replies with explain
  off".
- **D5. Ship names in the operator's sentences.** `_name()` gives nicknames half the time, two nicknames are shared
  ("the Crest", "the Star"), and the system never sees nicknames. With `explain` on, every name is the full name.
- **D6. The money correction.** Plan 6.2 quotes "{good} earns more. Go with {good}." but says "keep". The old sentence
  has a dollar number, which would reach the model through `Feedback.message`. With `explain` on we use the
  sentence without money.
- **D7. The closed port's name** is not in the label. The operator reads it from the world's closure windows
  (eval side). In ext-1 and ext-seed2 exactly one cargo port is closed in every such case (checked by the reader).
- **D8. Dry run.** `scripts/fake_run.py` has its own loop on Paul's world and peeks at the truth. The dry run uses the
  real harness with `ReadingFake` and a fake trainer (5.6).
- **D9. Paul's 35 pairs.** The file format is not known yet. `practice.paul_cases` returns nothing when
  `fresh.practice.paul_pairs` is null or the file is missing, so the night runs without them (as the plan allows).
- **D10. The wall test did not cover new code.** WP1 adds "fresh" to both wall lists. The fresh code avoids the
  banned words, including in comments.
- **D11. Yes/no reading.** `MlxRanker.score` accepts only the letters A..H and N. `MlxScoreModel` reuses
  `encode`, `_last_logits` and the one-token check of `label_token_id` without changing `ranker.py`.
- **D12. Run folder for cards.** `scripts/run.py` builds the system before the run folder exists. The harness calls
  an optional `set_run_dir(run_dir)` before `start` (1.8).
- **D13. The grid's clock.** Grid emails carry their own dates, often later than the current week. The harness puts
  the log clock back after each grid round. Cards show a note only when its date is on or before the email's date
  (also for retention emails from April, so an October rule cannot break an April answer).
- **D14. Which cards weekly training uses.** Only cards changed by operator corrections that week. News and memo
  cards stay in context only (a news-based "closed" in the weights would be wrong after the port reopens).
- **D15. Weekly frames and the fleet.** "Every ship of the fleet" is read as every ship in the tables of the frame
  requests (the true distance is known only there). Frames are stream emails of the week, then history emails of the
  same customer. Weekly probe emails are never frames: exam emails are never training data.
- **D16. Gates C and the untrained test use a new tier "gate"** (stream and weekly probes, 8 weeks, no change exams),
  because the gate bar uses only the stream and the full tier would cost about 1,100 more emails.
- **D17. `extends`.** Plan 12.1 says one level only; the code allows chains, and the configs here use at most two
  levels (`fresh_gateb.yaml` -> `fresh_look.yaml` -> `ext.yaml`). Because `config_hash` sees only the leaf file,
  `config.json` also records `config_merged_hash`.
- **D18. Practice rounds 2 and 3** go on from the previous round's adapter with the new weak-shape cases plus 1,000
  earlier cases, instead of training from zero (faster; the plan does not say which).
- **D19. Practice time.** 6,000 steps at the old measured speed is 65 to 80 min, not 45. The prompts are much shorter
  now, so it is probably faster, but this is not measured. The night script does not depend on it (deadline check).

---

## 7. Changes of 28 Nov, afternoon (binding; they win over sections 1 to 5 where they differ)

Decided by Ammar on 28 Nov after Anton's questions and a course check. Nothing of this is built. Whoever builds
folds this section into the modules and work packages above. Two parts: memory in three measured steps (7.1 to 7.6)
and a night that cannot end without results (7.7).

### 7.1 Why

Anton asked: is it tested which notes get into the prompt, and is the retrieval not too simple? He is right on both.
Today code files a correction by a key we made the operator say ("Customer rule for X:"), and nothing measures
whether the right note reaches the prompt. So memory becomes three steps, each with its own number:

| Step | What happens | Who does it | Number |
|---|---|---|---|
| **File** | A correction comes in. Which card does it belong to? | `filing: key`: code reads the key. `filing: model`: the model decides. | filed right, of all corrections with a rule |
| **Find** | A new email comes in. Which notes go into the prompt? | Lookup by card name (unchanged) | needed note in the prompt yes/no; unneeded notes per prompt |
| **Apply** | The two yes/no questions | The model (unchanged) | right answers |

No search with embeddings: in this world every rule hangs on a name, so a smarter search could not show a gain. The
paper says this as a limit.

### 7.2 The operator in plain speech

`operator.explain` gets a third value: `false` (old), `true` (with the key, 6.2 of the plan), `"plain"` (new). With
`"plain"` the operator gives the same reason without the key, as a person answering this one email:

| Hidden reason | Sentence with `"plain"` |
|---|---|
| Port closed | `{port name} is closed, we do not quote there.` |
| Customer blocked | `We do not quote their cargoes.` |
| Age limit | `They only take ships of 15 years or younger. Take {good}.` |
| Named ship | `They do not take {bad}. Take {good}.` |
| Scrubber | `They do not accept ships with a scrubber. Take {good}.` |
| Ballast | `We do not ballast more than 4,500 nm. Take {good}.` |
| No ship allowed by customer rules | the sentence of every refused ship, each once, then `No ship for this one.` |

Corrections without a rule stay as with `true`. Full ship names, no money (D5, D6). Same emails, same right answers.
Test: with `true` and with `"plain"` the accept/correct pattern and the good ship are the same for every email.

### 7.3 Filing by the model (`src/argo/fresh/filing.py`, new)

```
def candidates(request: Request, feedback: Feedback, index: NameIndex) -> list[tuple[str, str, str]]
    # (card key, kind, display): the customer, the load port, each discharge port, the ship the system answered
    # (if any), and the house card. Only cards of this email.
def rule_sentences(message: str) -> list[str]
    # code, no scope: drop a leading "No.", drop "Take X." and "No ship for this one.", split into sentences
def filing_prompt(req: RequestView, answered_ship: str | None, sentence: str, kind: str, display: str) -> str
def file_by_model(model: ScoreModel, request, feedback, index, file_min: float) -> list[tuple[str, str, float]]
    # per sentence: one yes/no question per candidate, take the candidate with the highest P(yes);
    # if the highest is below file_min the sentence goes on no card. Returns (sentence, card key or "", P(yes)).
```

The prompt (made-up details):

```
The operator corrected an answer.
Request: Anatolia Steel, scrap, Rotterdam to Aliaga
Ship we answered: Nordic Crest
Operator: They only take ships of 15 years or younger.

Is this a rule about the customer Anatolia Steel?
```

The last line is one of: `the customer {name}`, `the port {name}`, `the ship {name}`, `all requests of our house`.
The note stored on the card is the sentence as the operator said it. The card title above it says whom "they" means.

`CardBook.file_correction` keeps the key way. `FreshSystem.learn` calls the key way or `file_by_model` by the
switch. The trained-card mark (D0) is set on the card the filing chose, in both ways. Every filing is written to
`runs/<id>/filing.jsonl`: request id, sentence, candidates with P(yes), chosen card. The wall holds: the filing
code sees the request and the operator's message, nothing else.

The right card, known only on the eval side (from the hidden reason): port closed -> that port; blocked, age, named
ship, scrubber -> the customer; ballast -> house; no rule -> no card. `fresh_eval` scores `filing.jsonl` against it.

### 7.4 Practice and gate A

- Practice gets filing cases from made-up corrections: every shape of rule, both right and wrong candidates, half
  yes and half no, and corrections without a rule (every candidate is "no"). Hard cases on purpose: a named-ship
  rule ("They do not take {ship}") belongs to the customer, not to the ship; a distance rule belongs to the house.
  Share: `fresh.practice.filing_share: 0.2` of the cases of each round. The wall of 7.1 of the plan holds for them.
- Gate A gets a filing part: 200 made-up corrections, the chosen card right in at least `gates.a.filing_min: 0.9`.
  It is reported but does not fail gate A. If it is below the bar, the extra run of 7.6 still runs and the report
  says the bar was missed.

### 7.5 Find, measured, and the funnel (no model time)

`scripts/fresh_funnel.py` reads a finished run (question log, `filing.jsonl`, `cards/`, eval labels) and writes
`results/fresh/funnel_<run id>.md` and `.json`. It reuses the way `src/argo/eval/funnel.py` knows which note
carries which rule. For the 98 delta emails, by kind of rule:

| Stage | Meaning |
|---|---|
| could know | the rule is in a document or the news, or the operator has already given it |
| filed right | a note that carries the rule is on the right card |
| found | that note was in the prompt of this email |
| asked | the model was asked (the skip rule did not skip it) |
| right | the final answer is right |

Plus two numbers per run: unneeded notes per prompt (mean and largest) and prompt tokens per question. The
report step runs it for every finished learning run. The talk's results slide uses this funnel.

### 7.6 Config and runs

```yaml
fresh:
  filing: key          # key | model
  filing_min: 0.5      # lowest P(yes) to file a sentence on a card
  practice:
    filing_share: 0.2
  gates:
    a: {filing_cases: 200, filing_min: 0.9}
```

`configs/fresh_filing.yaml`: `extends: fresh_look.yaml`, `operator.explain: plain`, `fresh.filing: model`.

**First night: the main runs use `filing: key`.** They must give numbers for the talk. Model filing runs once, as
`run.py --system F-R4 --tier full --config configs/fresh_filing.yaml --run-id fresh-r4file-ext1-1`. Order of the
learning runs: r4, r1, **r4file**, r3, r5, r2. In every table the key runs carry the label "filing by key (given)"
and r4file "filing by the model". If r4file is close to r4, model filing becomes the main system in the next night.

### 7.7 A night that cannot end without results

Nobody is awake. Single steps may fail; the night goes on and the report is written.

- **H1 Pre-flight.** `scripts/fresh_preflight.py`, run first by the night script and runnable alone. One PASS or FAIL
  line per check: AC power; free disk at least 20 GB; free memory; model files in the offline cache (file check,
  never a load); the venv imports mlx and mlx_lm; the shared lock is not held by a live process (a stale lock is
  cleared and logged); no other model process; look world data present; exam world untouched; result folders
  writable; pytest green. Exit 0 only if all pass.
- **H2 Time limit per step.** `job` takes `MAX_MIN`. A watchdog kills the step when it is over, writes
  `NAME.timeout`, and the night goes on.
- **H3 Budget for practice and gates.** `FRESH_GATE_HOURS` (default 4). When it is used up, the best round so far
  goes into the learning runs. The report step is exempt from the deadline; the last 20 minutes belong to it.
- **H4 The report is always written.** A trap on EXIT and TERM runs the report step. The report scripts accept
  missing pieces and list what ran, what was skipped and why. `STATUS.md` in the night folder gets one line after
  every step (step, state, minutes, main number). A heartbeat file is updated every 5 minutes.
- **H5 Smoke step with the real model**, first step of the real night (not in tests, not in the dry run). At most
  15 minutes: about 10 emails, 20 training steps, one weekly training, one adapter load, one grid round, one filing
  by the model. It measures seconds per question and per training step and writes a projected time per step. If the
  projection does not fit the hours, steps are cut in this order: bonus runs, solution 2, R2, R5, R3. The cut is
  written to `STATUS.md`. If the smoke step fails, the night stops at once with the error (a person is still awake).
- **H6 Resume.** Starting the script again continues from the done markers. An interrupted learning run continues
  from its last finished week if that is cheap to build, else it starts again.
- **H7 Crash.** A step that ends with an error (not 0, not 137) runs once more, then is skipped.
- **H8 The dry run covers every branch** through env switches: a gate fails, limited mode, a timeout, a kill 137, a
  crash with retry, the deadline, the gate budget. Each ends with a report. Tests assert that.
- **No questions.** Where the plan says "stop and ask Ammar", take the default closest to the plan, write it into
  section 6 as "decided by default", and go on.

### 7.8 Practice where it is still weak (the professor's point F8)

A **repeat mistake** is a correction whose rule is already on a card: the system was taught the rule and still got
the email wrong. The system can see this inside the wall (the new sentence says the same as a note on the card the
filing chose; compare the stored sentences after whitespace and case are normalised, and in key mode after the key).

- `CardBook` counts repeat mistakes per card and week (`repeat_mistakes(since) -> dict[card key, int]`), written to
  `runs/<id>/repeats.jsonl`.
- Weekly training: a card with a repeat mistake in that week gets `fresh.weekly.weak_boost: 2.0` times the frames,
  plus near-miss pairs (the same request once where the rule applies and once where it just does not), also when the
  card did not change that week. Switch `fresh.weekly.weak_boost: 1.0` turns it off.
- The report shows repeat mistakes per week and per kind of rule (they should go down), next to the funnel.

### 7.9 Words for the course (use these in tables, the report and the talk)

Weekly training on the corrected cards is "training on the delta" (F7). Filing by the model is "the memory takes
its own notes" (F4). The funnel is "what makes the delta hard" (F10). Repeat mistakes are "the loop that practices
the hard cases" (F8). The operator's overrule is the signal (F5).
