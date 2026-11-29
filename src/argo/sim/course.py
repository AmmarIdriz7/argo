"""The data door: a world's files in (read only), public views and hidden truth out.

A world is a data folder with a manifest.json. Paul's world is argo-sim/data (the default); our extended worlds
(docs/DATA_EXT.md) are made by sim-ext/ into data/worlds/<name>/. The code folder of a world (argo-sim/ or sim-ext/)
holds its vendor files (hashed in the manifest) and its operator. Nothing else in Argo reads these folders. Context
and model code get only the public types this module builds.

Extended worlds may have the change exam split "change" (probes/change_*). Its extra label fields (change, control,
deciding_changes) are hidden: only the harness and the metrics read them, through `change_info`.
The file ids of change exam emails ("CHG-0001") would tell a system that an email is an exam, so every public view
uses a neutral id instead ("REQ-90001", `public_change_id`, collision-free with every other id of the world). Logs
carry the public id; `hidden_id` maps it back (eval side). Every method here accepts either id.

Rules kept here (docs/NIGHT_RUN.md B4.1, P1, version-1 fallback):
* table numbers come from the label's `ship_evals` through the fixed allow-list `QUOTE_FIELDS` only;
* only feasible ships are listed, at most `max_rows`, best money first;
* ship facts only for ships owned at the request time;
* documents and news as text only, visible when `available_at <= t`;
* the ship nickname is not shown (lead decision): it equals the hidden structured lexicon and would give the
  nickname exam away. `ShipQuote.nickname` is a required str in the contract, so it is always "".

The B4.1 column "EU carbon cost" is left out in version 1: its only source is `ets_cost_usd`, which is 0 before
the ETS memo and so gives the change date away (B4.1, last check). The money columns do not depend on ETS
(Paul's generate_course.py adds ETS only to the hidden `score`).

The note of an old email (`history`, PLAN_ABLATION.md change 1): by default the label's own `operator_note` (the
generator wrote one for some old emails only). With the config key `operator.history_reasons: true` (fresh
configs only) every old email where the operator did not take the calculator's first ship gets the operator's
reply to that ship instead: the world's own operator (operator_sim.py of its code folder), in the mode of
`operator.explain`, so in the same words as in the test weeks (`calculator_reason`). An old email that a rule
which is out decides (EU carbon, the named-ship rule: decision of 28 Nov) gets no note (`rule_is_out`).

The two rules that are out (PLAN_ABLATION.md change 8): with the config key `operator.rules_out: true` (fresh
configs only) the EU ETS memo of week 5 is in no public view (`is_out_memo`), and the harness gives no feedback on
an email that EU carbon or the named-ship rule decides. Without the key every document is handed over, as before.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import UTC, date, datetime, time, timedelta
from functools import cached_property
from pathlib import Path

from argo.config import REPO
from argo.schemas import (
    NO_SHIP,
    Cargo,
    Day,
    Decision,
    Document,
    Email,
    HistoryRecord,
    LexiconAnswer,
    LexiconProbe,
    NewsItem,
    Request,
    ShipQuote,
    Truth,
)

UTC = UTC
SIM_DIR = REPO / "argo-sim"
EXT_DIR = REPO / "sim-ext"
WORLDS_DIR = REPO / "data" / "worlds"
SPLITS = {
    "train": "history/train",
    "dev": "history/dev",
    "stream": "stream/stream",
    "weekly": "probes/weekly",
    "retention": "probes/retention",
}
"""The splits every world has (Paul's version 1)."""
OPTIONAL_SPLITS = {"change": "probes/change"}

# The sealed worlds (docs/plans/delta-plan.md, step 0; the professor's point F1). A sealed world is the exam: nobody
# looks at its emails or answers, and each final system runs on it once, after its guess is committed. Loading it
# needs ARGO_FINAL=1 (scripts/run.py --final sets it), and every opening is written to runs/exam_opens.log.
SEALED = {"argo-ext-1.0-seed20261203": "the exam world ext-seed3"}
FINAL_ENV = "ARGO_FINAL"
OPENS_LOG = REPO / "runs" / "exam_opens.log"


class SealedWorld(RuntimeError):
    """A sealed world was opened without the final switch."""


def check_seal(version: str, env: dict | None = None, log: Path | None = None, argv: list[str] | None = None) -> bool:
    """Raise SealedWorld when `version` is sealed and the final switch is off. With the switch on, write one line
    to the opens log (time, command) and return True. A world that is not sealed returns False."""
    if version not in SEALED:
        return False
    env = os.environ if env is None else env
    if env.get(FINAL_ENV) != "1":
        raise SealedWorld(f"{version} is {SEALED[version]}: sealed. It is only for the final runs "
                          f"(scripts/run.py --final, after the guess is committed). Use the look world ext-1.")  # fmt: skip
    log = OPENS_LOG if log is None else log
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a") as f:
        f.write(f"{datetime.now(UTC).isoformat(timespec='seconds')}\t{version}\t{' '.join(argv or sys.argv)}\n")
    return True


"""Splits only some worlds have; loaded when the manifest lists their files."""
QUOTE_FIELDS = (
    "vessel_id", "status", "reasons", "arrival_load", "intake_t", "ballast_nm", "voyage_days",
    "completion", "result_after_hire_usd", "tce_usd_day", "break_even_with_hire",
)  # fmt: skip
"""The only ship_evals fields that may leave this module. Never hidden_exclusion, score, econ_score, ets_cost_usd."""
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVW"  # 'X' is the no-ship line
ETS_MEMO_KEY = "eua_usd"  # only the EU ETS memo has this in its hidden part: the price of one EU allowance
CHANGE_ID_PREFIX = "CHG-"
PUBLIC_CHANGE_PREFIX = "REQ-9"


def public_change_id(file_id: str) -> str:
    """The neutral public id of a change exam email: 'CHG-0001' -> 'REQ-90001' (a fixed mapping)."""
    if not file_id.startswith(CHANGE_ID_PREFIX):
        raise ValueError(f"not a change exam id: {file_id!r}")
    return f"{PUBLIC_CHANGE_PREFIX}{int(file_id[len(CHANGE_ID_PREFIX) :]):04d}"


def ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_ext(manifest: dict) -> bool:
    """True for a world made by our fork sim-ext/ (docs/DATA_EXT.md), False for Paul's."""
    return bool(manifest.get("not_paul_v2")) or str(manifest.get("version", "")).startswith("argo-ext")


def code_dir_for(manifest: dict) -> Path:
    """The code folder that made a world: its vendor files and its operator live there."""
    return EXT_DIR if is_ext(manifest) else SIM_DIR


def find_world(version: str) -> Path | None:
    """The data folder whose manifest has this version: argo-sim/data or one of data/worlds/*."""
    for d in [SIM_DIR / "data", *sorted(WORLDS_DIR.glob("*"))]:
        m = d / "manifest.json"
        if m.exists() and json.loads(m.read_text()).get("version") == version:
            return d
    return None


def calculator_reason(operator, request: Request, chosen: str) -> str | None:
    """What the operator says to an old email when the calculator's first ship is proposed: the message of
    `operator` (an argo.sim.operator.OperatorDoor) for that ship. `chosen` is the operator's own choice.

    None when the table is empty (no ship can do the job, so nothing is proposed) or when the operator took the
    first ship (nothing to correct). So a note comes for every old email where the operator took another ship,
    or no ship while the table had one. The reason code stays inside the operator's reply, here."""
    if not request.table or chosen == request.table[0].vessel_id:
        return None
    first = Decision(request_id=request.request_id, system="calculator", ranking=[request.table[0].vessel_id])
    reply = operator.feedback(first).feedback
    if reply.accepted or reply.correct != chosen:
        raise ValueError(f"{request.request_id}: the operator's reply does not fit the label ({reply.correct} "
                         f"against {chosen})")  # fmt: skip
    return reply.message


class Course:
    def __init__(self, sim_dir: Path | str | None = None, max_rows: int = 8, verify: bool = True,
                 handbook_at: str = "2026-03-31T00:00:00Z", data_dir: Path | str | None = None,
                 history_reasons: bool | str | None = None, rules_out: bool = False):  # fmt: skip
        """`data_dir` is the world (default: `sim_dir`/data). `sim_dir` is its code folder (default: argo-sim/, or
        sim-ext/ when only `data_dir` is given and its manifest says it is an extended world).

        `history_reasons` says where the note of an old email comes from (see `history`). None, the default: the
        label's own operator note, as before. An operator mode (False, True or "plain", the values of the config
        key operator.explain): the reply of this world's operator in that mode to the calculator's first ship.

        `rules_out` (config key operator.rules_out, fresh configs only; default False, as before): the decision
        of 28 Nov, EU carbon and the named-ship rule are out. Then the EU ETS memo is in no public view
        (`is_out_memo`), and the harness gives no feedback on an email that one of the two rules decides
        (argo.eval.harness, `rule_is_out`)."""
        self.history_reasons = history_reasons
        self.rules_out = bool(rules_out)
        self._history_operator = None  # made on first use (`history_operator`)
        if data_dir is None:
            self.sim_dir = Path(sim_dir) if sim_dir is not None else SIM_DIR
            self.data = self.sim_dir / "data"
        else:
            self.data = Path(data_dir)
        self.max_rows = max_rows
        self.handbook_at = ts(handbook_at)
        self.manifest = json.loads((self.data / "manifest.json").read_text())
        check_seal(self.manifest.get("version", ""))
        if data_dir is not None:
            self.sim_dir = Path(sim_dir) if sim_dir is not None else code_dir_for(self.manifest)
        if verify:
            self.verify()
        self.vessels = {v["vessel_id"]: v for v in json.loads((self.data / "world/vessels.json").read_text())}
        self.port_name = {
            p["locode"]: p["name"] for p in json.loads((self.sim_dir / "vendor/reference/ports.json").read_text())
        }
        self._req: dict[str, dict] = {}
        self._lab: dict[str, dict] = {}
        self._split_ids: dict[str, list[str]] = {}
        files = self.manifest.get("files", {})
        optional = {k: v for k, v in OPTIONAL_SPLITS.items() if f"{v}_requests.jsonl" in files}
        self.splits = [*SPLITS, *optional]
        """The splits of this world: the five of SPLITS, plus "change" when the world has change exams."""
        for name, stem in (SPLITS | optional).items():
            reqs = _jsonl(self.data / f"{stem}_requests.jsonl")
            labs = _jsonl(self.data / f"{stem}_labels.jsonl")
            if [r["request_id"] for r in reqs] != [lab["request_id"] for lab in labs]:
                raise ValueError(f"{stem}: requests and labels do not line up")
            self._split_ids[name] = [r["request_id"] for r in reqs]
            for r, lab in zip(reqs, labs, strict=True):
                self._req[r["request_id"]] = r
                self._lab[r["request_id"]] = lab | {"_split": name}
        self._hidden: dict[str, str] = {}  # public id -> file id, change exam emails only
        self._public: dict[str, str] = {}  # file id -> public id, change exam emails only
        for rid in self._split_ids.get("change", []):
            pub = public_change_id(rid)
            if pub in self._lab or pub in self._hidden:
                raise ValueError(f"public id {pub} of {rid} collides with another request id")
            self._hidden[pub], self._public[rid] = rid, pub
        self._docs = _jsonl(self.data / "world/documents.jsonl")
        self._news = _jsonl(self.data / "world/news.jsonl")
        self._lexicon = _jsonl(self.data / "probes/lexicon_probes.jsonl")

    @classmethod
    def from_config(cls, cfg: dict) -> Course:
        """data.sim_dir is the code folder (argo-sim or sim-ext); data.dir, if set, the world folder (default
        <sim_dir>/data). Both relative to the repo root. The world's version must equal data.version, and the code
        folder must be the one that made the world (Paul's argo-sim/ or our sim-ext/).

        operator.history_reasons: true (fresh configs only) gives the old emails the operator's reasons, in the
        mode of operator.explain: the same kind of operator that scripts/run.py makes for the test weeks.
        operator.rules_out: true (fresh configs only) takes EU carbon and the named-ship rule out (`rules_out`)."""
        d = cfg["data"]
        data_dir = REPO / d["dir"] if d.get("dir") else None
        op = cfg.get("operator") or {}
        reasons = op.get("explain", False) if op.get("history_reasons") else None
        course = cls(REPO / d["sim_dir"], cfg["table"]["max_rows"], d["verify_hashes"], cfg["table"]["handbook_at"],
                     data_dir=data_dir, history_reasons=reasons, rules_out=bool(op.get("rules_out")))  # fmt: skip
        if d["version"] != course.manifest["version"]:
            raise ValueError(f"config data.version {d['version']!r} but manifest has "
                             f"{course.manifest['version']!r}")  # fmt: skip
        want = code_dir_for(course.manifest)
        if course.sim_dir.resolve() != want.resolve():
            raise ValueError(
                f"world {course.data} was made by {want.name}/, but config data.sim_dir is {d['sim_dir']!r}"
            )
        return course

    @classmethod
    def from_world(cls, data_dir: Path | str, **kw) -> Course:
        """A world folder with its own code folder (argo-sim/ or sim-ext/, from its manifest)."""
        return cls(None, data_dir=data_dir, **kw)

    def describe(self) -> dict:
        """Where this course comes from, for config.json of a run (paths relative to the repo when inside it)."""

        def rel(p: Path) -> str:
            p = p.resolve()
            return str(p.relative_to(REPO)) if p.is_relative_to(REPO) else str(p)

        return {"data_dir": rel(self.data), "sim_dir": rel(self.sim_dir), "data_version": self.manifest.get("version")}

    # ------------------------------------------------------------------ checks
    def verify(self) -> None:
        """Every data file and every vendor file matches the manifest hash."""
        for rel, h in self.manifest["files"].items():
            if _sha(self.data / rel) != h:
                raise ValueError(f"hash mismatch: data/{rel}")
        for rel, h in self.manifest["vendor_hashes"].items():
            if _sha(self.sim_dir / rel) != h:
                raise ValueError(f"hash mismatch: {rel}")

    def owned(self, vessel_id: str, at: datetime) -> bool:
        v = self.vessels[vessel_id]
        return ts(v["owned_from"]) <= at and (v["owned_until"] is None or at < ts(v["owned_until"]))

    # ------------------------------------------------------------------ ids
    def public_id(self, rid: str) -> str:
        """The id public views use: the neutral id for change exam emails, else the file id."""
        rid = self.hidden_id(rid)
        return self._public.get(rid, rid)

    def hidden_id(self, rid: str) -> str:
        """Eval side: the file id (label row key) of a public or file id."""
        return self._hidden.get(rid, rid)

    # ------------------------------------------------------------------ public views
    def ids(self, split: str) -> list[str]:
        """Public ids of a split, in file order."""
        return [self._public.get(rid, rid) for rid in self._split_ids[split]]

    def _quotes(self, rid: str) -> list[ShipQuote]:
        """All feasible ships, best money first, labelled A, B, ... (the table is the first max_rows)."""
        rid = self.hidden_id(rid)
        r, lab = self._req[rid], self._lab[rid]
        at = ts(r["received_at"])
        cancelling = datetime.combine(date.fromisoformat(lab["cargo"]["laycan_end"]), time(23, 59, 59), UTC)
        has_freight = lab["cargo"]["freight"] is not None
        rows = []
        for e in lab["ship_evals"]:
            e = {k: e[k] for k in QUOTE_FIELDS if k in e}  # the allow-list, applied first
            if e["status"] != "feasible":
                continue
            vid = e["vessel_id"]
            if not self.owned(vid, at):
                raise ValueError(f"{rid}: feasible ship {vid} is not owned at {at}")
            v, pos = self.vessels[vid], r["fleet_positions"][vid]
            arrival = ts(e["arrival_load"])
            rows.append(dict(
                vessel_id=vid, name=v["name"], nickname="", size_class=v["size_class"],
                build_year=v["build_year"], scrubber=v["scrubber"], open_port=pos["open_port"], open_at=ts(pos["open_at"]),
                ballast_nm=e["ballast_nm"], arrival_load=arrival,
                margin_days=round((cancelling - arrival).total_seconds() / 86400, 1),
                intake_t=e["intake_t"], voyage_days=e["voyage_days"], completion=ts(e["completion"]),
                result_after_hire_usd=e["result_after_hire_usd"], tce_usd_day=e["tce_usd_day"],
                break_even_usd_t=e["break_even_with_hire"],
                money=e["result_after_hire_usd"] if has_freight else e["break_even_with_hire"],
            ))  # fmt: skip
        # stable sort: ties keep Paul's ship_evals order, as his max()/min() do
        rows.sort(key=(lambda q: -q["money"]) if has_freight else (lambda q: q["money"]))
        return [ShipQuote(label=LETTERS[i], **q) for i, q in enumerate(rows)]

    def hire_usd_day(self) -> dict[str, float]:
        """Gross daily hire of every ship (a fleet fact; B2 sorts by it)."""
        return {vid: v["hire_gross"] for vid, v in self.vessels.items()}

    def feasible(self, rid: str) -> list[ShipQuote]:
        """Every feasible ship, not cut at max_rows. For baselines in argo.eval (B2 needs all of them)."""
        return self._quotes(rid)

    def request(self, rid: str) -> Request:
        rid = self.hidden_id(rid)
        r, lab = self._req[rid], self._lab[rid]
        c = lab["cargo"]
        table = self._quotes(rid)[: self.max_rows]
        ports = {c["load_port"], *c["discharge_ports"], *(q.open_port for q in table)}
        cargo = Cargo(
            commodity=c["commodity"], quantity_t=c["quantity"], tolerance_pct=c["tolerance_pct"],
            tolerance_option=c["tolerance_option"], load_port=c["load_port"], discharge_ports=c["discharge_ports"],
            discharge_split=c["discharge_split"], laycan_start=c["laycan_start"], laycan_end=c["laycan_end"],
            load_rate=c["load_rate"], load_terms=c["load_terms"], discharge_rate=c["discharge_rate"],
            discharge_terms=c["discharge_terms"], address_comm_pct=c["address_comm_pct"],
            brokerage_pct=c["brokerage_pct"], total_comm_pct=c["total_comm_pct"],
            stowage_factor_m3t=c["stowage_factor_m3t"], freight_usd_t=c["freight"], freight_type=c["freight_type"],
        )  # fmt: skip
        return Request(
            request_id=self.public_id(rid),
            received_at=ts(r["received_at"]),
            week=r["week"],
            email=Email(sender=r["sender"], subject=r["subject"], body=r["body"]),
            customer=lab["charterer"],
            cargo=cargo,
            port_names={p: self.port_name.get(p, p) for p in sorted(ports)},
            table=table,
            automatic=not table,
        )

    def requests(self, split: str) -> list[Request]:
        return [self.request(rid) for rid in self._split_ids[split]]  # request() puts the public id

    def history(self, split: str = "train") -> list[HistoryRecord]:
        """Training view: public view, the operator's final choice, and the operator note (history only).

        The note is the label's own operator note, unless the course has `history_reasons`: then it is the
        operator's reply to the calculator's first ship (`calculator_reason`), and None where there is nothing
        to correct or where a rule that is out decides (`rule_is_out`)."""
        if split not in ("train", "dev"):
            raise ValueError("history is train or dev only")
        out = []
        for rid in self._split_ids[split]:
            request, chosen = self.request(rid), self.truth(rid).correct
            if self.history_reasons is None:
                note = self._lab[rid].get("operator_note")
            elif self.rule_is_out(rid):
                note = None
            else:
                note = calculator_reason(self.history_operator(), request, chosen)
            out.append(HistoryRecord(request=request, chosen=chosen, operator_note=note))
        return out

    def rule_is_out(self, rid: str) -> bool:
        """Eval side. The decision of 28 Nov (PLAN_ABLATION.md, top box and change 8): the EU carbon cost and the
        named-ship rule (Maghreb Milling and Elbe Trader) are out, so no note about them may reach a card. True
        when one of them decides this email; `history` then gives the old email no note. (For the test weeks, the
        harness gives such an email no feedback when the course has `rules_out`.) The answer comes from
        argo.eval.fresh_eval.rule_is_out, the one place that knows the rule kinds."""
        from argo.eval import fresh_eval  # here, not at the top: the data door does not need it otherwise

        return fresh_eval.rule_is_out(self, rid)

    def history_operator(self):
        """The operator that gives the reasons of the old emails: this world's own (argo.sim.operator.OperatorDoor)
        in the mode `history_reasons`, the same kind as the one the harness asks in the test weeks. Made once."""
        if self._history_operator is None:
            from argo.sim.operator import OperatorDoor  # here, not at the top: that module imports this one

            self._history_operator = OperatorDoor.for_course(self, explain=self.history_reasons)
        return self._history_operator

    def documents_at(self, at: datetime) -> list[Document]:
        """The documents available at `at`. With `rules_out` the EU ETS memo is never among them, so it reaches no
        system: not in `days`, `before_stream`, the handbook or the old month of the harness."""
        return [Document(doc_id=d["doc_id"], available_at=ts(d["available_at"]), kind=d["kind"], title=d["title"],
                         text=d["text"]) for d in self._docs
                if ts(d["available_at"]) <= at and not self.is_out_memo(d)]  # fmt: skip

    def is_out_memo(self, doc: dict) -> bool:
        """Eval side. True for the EU ETS memo (week 5) when the course has `rules_out`: the EU carbon rule is out
        (decision of 28 Nov), so the memo is handed to no system. Found by its hidden part, which gives the price
        of one EU allowance (ETS_MEMO_KEY); its title and text are never read for this."""
        return self.rules_out and ETS_MEMO_KEY in (doc.get("structured") or {})

    def news_at(self, at: datetime) -> list[NewsItem]:
        return [NewsItem(news_id=n["news_id"], available_at=ts(n["available_at"]), text=n["text"])
                for n in self._news if ts(n["available_at"]) <= at]  # fmt: skip

    @cached_property
    def handbook(self) -> str:
        """The documents available at the handbook date (version 1: the handbook and the lexicon)."""
        return "\n\n".join(f"{d.title}\n{d.text}" for d in self.documents_at(self.handbook_at))

    @cached_property
    def stream_start(self) -> datetime:
        return ts(self.manifest["periods"]["stream"][0])

    def days(self) -> list[Day]:
        """Every calendar day of the stream, in order. A day carries the news and documents with
        day 00:00 <= available_at < next day 00:00 (items before the stream start are in `before_stream`).

        Visibility rule (lead decision, same as B4's news_at): an item is visible to an email when
        available_at <= received_at. A day's items are therefore not all visible at 00:00; the harness releases
        each item just before the first email at or after its available_at (see `visible_at`)."""
        start, end = self.stream_start, ts(self.manifest["periods"]["stream"][1])
        stream = self.requests("stream")
        probes = self.requests("weekly")
        far = ts("2100-01-01T00:00:00Z")
        all_news, all_docs = self.news_at(far), self.documents_at(far)
        out, d = [], start
        while d < end:
            nxt = d + timedelta(days=1)
            news = [n for n in all_news if d <= n.available_at < nxt]
            docs = [x for x in all_docs if d <= x.available_at < nxt]
            reqs = [q for q in stream if q.received_at.date() == d.date()]
            prb = [q for q in probes if q.received_at.date() == d.date()]
            week = (d - start).days // 7 + 1
            for q in reqs + prb:
                if q.week != week:
                    raise ValueError(f"{q.request_id}: week {q.week} but day {d.date()} is week {week}")
            out.append(Day(date=d.date(), week=week, news=news, documents=docs, requests=reqs, probes=prb))
            d = nxt
        return out

    @staticmethod
    def visible_at(day: Day, at: datetime) -> tuple[list[NewsItem], list[Document]]:
        """The items of `day` that an email received at `at` may see (available_at <= at)."""
        return [n for n in day.news if n.available_at <= at], [x for x in day.documents if x.available_at <= at]

    def before_stream(self) -> tuple[list[Document], list[NewsItem]]:
        """Documents and news published before the stream starts, for System.start."""
        start = self.stream_start
        docs = [d for d in self.documents_at(start) if d.available_at < start]
        return docs, [n for n in self.news_at(start) if n.available_at < start]

    def lexicon_probes(self) -> list[LexiconProbe]:
        return [LexiconProbe(probe_id=p["probe_id"], sender=p["sender"], received_at=ts(p["received_at"]), text=p["text"])
                for p in self._lexicon]  # fmt: skip

    # ------------------------------------------------------------------ hidden: harness only
    def truth(self, rid: str) -> Truth:
        lab = self._lab[self.hidden_id(rid)]
        has_freight = lab["cargo"]["freight"] is not None
        ets = {}
        for e in lab["ship_evals"]:
            if e["status"] == "feasible":
                # Paul's `score` is econ_score minus ETS; econ_score is result (freight) or minus break-even.
                ets[e["vessel_id"]] = e["score"] if has_freight else -e["score"]
        return Truth(
            request_id=self.public_id(rid),
            split=lab["_split"],
            correct=lab["correct_ship"] if lab["correct_action"] == "offer" else NO_SHIP,
            decline_reason=lab["decline_reason"],
            rules_applied=lab["rules_applied"],
            naive_best=lab["naive_best"],
            ets_adjusted_money=ets,
        )

    def change_info(self, rid: str) -> dict:
        """Hidden, harness and metrics only: which change a change exam email tests, whether it is a control email,
        and every change that decides it. Empty dict for emails of other splits. Takes the public or the file id."""
        lab = self._lab[self.hidden_id(rid)]
        if lab["_split"] != "change":
            return {}
        return {"change": lab["change"], "control": lab["control"], "deciding_changes": list(lab["deciding_changes"])}

    def change_periods(self) -> dict[str, tuple[datetime, datetime | None]]:
        """When each change of the change exams holds: (start, end or None = still holds at the end of the stream).
        From world/events.json, the same table as sim-ext/validate_course.py CHANGE_PERIODS."""
        ev = json.loads((self.data / "world/events.json").read_text())
        return {
            "alexandria_closed": (ts(ev["closure"][0]), ts(ev["reopen"][0])),
            "parana_no_scrubber": (ts(ev["no_scrubber_rule"]), None),
            "lindqvist_ships": (ts(ev["acquisition"]), None),
            "delta_fert_blocked": (ts(ev["blacklist"][0]), None),
            "eu_ets": (ts(ev["ets"]), None),
            "alexandria_reopens": (ts(ev["reopen"][0]), None),
        }

    def lexicon_answer(self, probe_id: str) -> LexiconAnswer:
        p = next(p for p in self._lexicon if p["probe_id"] == probe_id)
        return LexiconAnswer(probe_id=probe_id, answer=p["answer"], ambiguous_nickname=p["ambiguous_nickname"])
