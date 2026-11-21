"""The data door: Paul's files in (argo-sim/data, read only), public views and hidden truth out.

Nothing else in Argo reads argo-sim/. Context and model code get only the public types this module builds.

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
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, date, datetime, time, timedelta
from functools import cached_property
from pathlib import Path

from argo.config import REPO
from argo.schemas import (
    NO_SHIP,
    Cargo,
    Day,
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
SPLITS = {
    "train": "history/train",
    "dev": "history/dev",
    "stream": "stream/stream",
    "weekly": "probes/weekly",
    "retention": "probes/retention",
}
QUOTE_FIELDS = (
    "vessel_id", "status", "reasons", "arrival_load", "intake_t", "ballast_nm", "voyage_days",
    "completion", "result_after_hire_usd", "tce_usd_day", "break_even_with_hire",
)  # fmt: skip
"""The only ship_evals fields that may leave this module. Never hidden_exclusion, score, econ_score, ets_cost_usd."""
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVW"  # 'X' is the no-ship line


def ts(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Course:
    def __init__(self, sim_dir: Path | str = SIM_DIR, max_rows: int = 8, verify: bool = True,
                 handbook_at: str = "2026-03-31T00:00:00Z"):  # fmt: skip
        self.sim_dir = Path(sim_dir)
        self.data = self.sim_dir / "data"
        self.max_rows = max_rows
        self.handbook_at = ts(handbook_at)
        self.manifest = json.loads((self.data / "manifest.json").read_text())
        if verify:
            self.verify()
        self.vessels = {v["vessel_id"]: v for v in json.loads((self.data / "world/vessels.json").read_text())}
        self.port_name = {p["locode"]: p["name"] for p in json.loads((self.sim_dir / "vendor/reference/ports.json").read_text())}
        self._req: dict[str, dict] = {}
        self._lab: dict[str, dict] = {}
        self._split_ids: dict[str, list[str]] = {}
        for name, stem in SPLITS.items():
            reqs = _jsonl(self.data / f"{stem}_requests.jsonl")
            labs = _jsonl(self.data / f"{stem}_labels.jsonl")
            if [r["request_id"] for r in reqs] != [lab["request_id"] for lab in labs]:
                raise ValueError(f"{stem}: requests and labels do not line up")
            self._split_ids[name] = [r["request_id"] for r in reqs]
            for r, lab in zip(reqs, labs, strict=True):
                self._req[r["request_id"]] = r
                self._lab[r["request_id"]] = lab | {"_split": name}
        self._docs = _jsonl(self.data / "world/documents.jsonl")
        self._news = _jsonl(self.data / "world/news.jsonl")
        self._lexicon = _jsonl(self.data / "probes/lexicon_probes.jsonl")

    @classmethod
    def from_config(cls, cfg: dict) -> Course:
        course = cls(REPO / cfg["data"]["sim_dir"], cfg["table"]["max_rows"], cfg["data"]["verify_hashes"],
                     cfg["table"]["handbook_at"])  # fmt: skip
        if cfg["data"]["version"] != course.manifest["version"]:
            raise ValueError(f"config data.version {cfg['data']['version']!r} but manifest has "
                             f"{course.manifest['version']!r}")  # fmt: skip
        return course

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

    # ------------------------------------------------------------------ public views
    def ids(self, split: str) -> list[str]:
        return list(self._split_ids[split])

    def _quotes(self, rid: str) -> list[ShipQuote]:
        """All feasible ships, best money first, labelled A, B, ... (the table is the first max_rows)."""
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
            request_id=rid,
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
        return [self.request(rid) for rid in self._split_ids[split]]

    def history(self, split: str = "train") -> list[HistoryRecord]:
        """Training view: public view, the operator's final choice, and the operator note (history only)."""
        if split not in ("train", "dev"):
            raise ValueError("history is train or dev only")
        out = []
        for rid in self._split_ids[split]:
            out.append(HistoryRecord(request=self.request(rid), chosen=self.truth(rid).correct,
                                     operator_note=self._lab[rid].get("operator_note")))  # fmt: skip
        return out

    def documents_at(self, at: datetime) -> list[Document]:
        return [Document(doc_id=d["doc_id"], available_at=ts(d["available_at"]), kind=d["kind"], title=d["title"],
                         text=d["text"]) for d in self._docs if ts(d["available_at"]) <= at]  # fmt: skip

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
        lab = self._lab[rid]
        has_freight = lab["cargo"]["freight"] is not None
        ets = {}
        for e in lab["ship_evals"]:
            if e["status"] == "feasible":
                # Paul's `score` is econ_score minus ETS; econ_score is result (freight) or minus break-even.
                ets[e["vessel_id"]] = e["score"] if has_freight else -e["score"]
        return Truth(
            request_id=rid,
            split=lab["_split"],
            correct=lab["correct_ship"] if lab["correct_action"] == "offer" else NO_SHIP,
            decline_reason=lab["decline_reason"],
            rules_applied=lab["rules_applied"],
            naive_best=lab["naive_best"],
            ets_adjusted_money=ets,
        )

    def lexicon_answer(self, probe_id: str) -> LexiconAnswer:
        p = next(p for p in self._lexicon if p["probe_id"] == probe_id)
        return LexiconAnswer(probe_id=probe_id, answer=p["answer"], ambiguous_nickname=p["ambiguous_nickname"])
