"""The data builder of the demo "Argo Harbor" (docs/plans/demo-map.md, section 7).

It turns finished run folders into viewer/demo/data.js (`window.ARGO_DEMO = {...};`). It is a replay: no model
loads here. Every number comes from a run file (log.jsonl, scores.json), from `metrics.compare_runs`, or from
a results/ file. From the hidden truth only `correct` (the right answer of an email) is used.

    python -m argo.eval.demo --runs runs [--config configs/demo.yaml] [--out viewer/demo] [--check-only]

The `expect:` part of the config is checked against the built data. A failed check stops the build.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

import yaml

from argo.config import REPO
from argo.eval import metrics
from argo.schemas import NO_SHIP
from argo.sim.course import Course

CONFIG = REPO / "configs" / "demo.yaml"
PORTS = REPO / "configs" / "demo_ports.yaml"
HIDDEN_KEYS = {"rules_applied", "decline_reason", "reason_code", "hidden_exclusion", "score", "structured",
               "nickname", "naive_best"}  # fmt: skip
"""Keys that must never appear in data.js (plan section 10.1)."""


class DemoCheckError(ValueError):
    """An `expect:` check does not match the run files."""


def iso(t: datetime | str | None) -> str | None:
    """One date format everywhere: '2026-10-01T07:17:00Z' (UTC)."""
    if t is None:
        return None
    if isinstance(t, str):
        t = datetime.fromisoformat(t.replace("Z", "+00:00"))
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def right_of(right: int, n: int) -> str:
    """'7 of 20'. Below 20 emails a number gets the mark 'too few to trust'."""
    return f"{right} of {n}" + (" (too few to trust)" if n < metrics.TOO_FEW else "")


# ---------------------------------------------------------------- the world (public views, plus `correct`)


def request_data(course: Course, rid: str) -> dict:
    """What the page shows of one email. Table rows: [line, ship id, free port, free date, empty trip nm,
    spare days, tonnes, money]. Money is 'result' (USD after hire) or 'break_even' (USD per tonne)."""
    r = course.request(rid)
    c = r.cargo
    money_kind = "result" if c.freight_usd_t is not None else "break_even"
    digits = 0 if money_kind == "result" else 2
    table = [[q.label, q.vessel_id, q.open_port, iso(q.open_at), round(q.ballast_nm), q.margin_days,
              round(q.intake_t), round(q.money, digits)] for q in r.table]  # fmt: skip
    return {
        "t": iso(r.received_at), "week": r.week, "sender": r.email.sender, "subject": r.email.subject,
        "body": r.email.body, "customer": r.customer,
        "cargo": {"qty": c.quantity_t, "commodity": c.commodity, "load": c.load_port,
                  "discharge": list(c.discharge_ports),
                  "window": [c.laycan_start.isoformat(), c.laycan_end.isoformat()], "freight": c.freight_usd_t, "freight_type": c.freight_type},
        "money_kind": money_kind, "table": table, "automatic": r.automatic,
        "correct": course.truth(rid).correct,  # the only field taken from the hidden truth
    }  # fmt: skip


def vessel_data(course: Course) -> dict:
    return {vid: {"name": v["name"], "size": v["size_class"], "built": v["build_year"], "scrubber": v["scrubber"],
                  "owner": v["owner"], "from": v["owned_from"], "until": v["owned_until"]}
            for vid, v in sorted(course.vessels.items())}  # fmt: skip


def port_data(course: Course, requests: dict, fleet: dict) -> dict:
    """Every port the stream uses, with its name, and lat / lon when configs/demo_ports.yaml has them."""
    used = set(fleet["start_ports"])
    for r in requests.values():
        used |= {r["cargo"]["load"], *r["cargo"]["discharge"], *(row[2] for row in r["table"])}
    used |= {c["port"] for c in fleet["changes"] if c["port"]}
    where = (yaml.safe_load(PORTS.read_text()) or {}).get("ports", {}) if PORTS.exists() else {}
    out = {}
    for p in sorted(used):
        out[p] = {"name": course.port_name.get(p, p)}
        if "lat" in where.get(p, {}) and "lon" in where.get(p, {}):
            out[p] |= {"lat": where[p]["lat"], "lon": where[p]["lon"]}
    return out


def fleet_data(course: Course, ids: list[str]) -> dict:
    """Start positions at the first email, then only what changes at each later email: {at, ship, port, free}.
    A ship that leaves the fleet gets port and free = null."""
    start = {v: [p, iso(t)] for v, (p, t) in course.fleet_positions(ids[0]).items()}
    changes, now = [], dict(start)
    for rid in ids[1:]:
        pos = {v: [p, iso(t)] for v, (p, t) in course.fleet_positions(rid).items()}
        for v in sorted(set(now) | set(pos)):
            if now.get(v) != pos.get(v):
                port, free = pos.get(v, [None, None])
                changes.append({"at": rid, "ship": v, "port": port, "free": free})
        now = pos
    return {"start": start, "changes": changes, "start_ports": sorted({p for p, _ in start.values()})}


def replay_fleet(fleet: dict, ids: list[str]) -> dict[str, dict]:
    """The page's way back: positions at every email, from start plus changes ({ship: [port, free]})."""
    now, out = dict(fleet["start"]), {}
    for rid in ids:
        for c in fleet["changes"]:
            if c["at"] == rid:
                if c["port"] is None:
                    now.pop(c["ship"], None)
                else:
                    now[c["ship"]] = [c["port"], c["free"]]
        out[rid] = dict(now)
    return out


def events_data(course: Course, events: list[dict]) -> list[dict]:
    """Each change of the world with its date and exact public text. A silent change has no text."""
    far = datetime(2100, 1, 1, tzinfo=course.stream_start.tzinfo)
    items = {n.news_id: (n.available_at, None, n.text) for n in course.news_at(far)}
    items |= {d.doc_id: (d.available_at, d.title, d.text) for d in course.documents_at(far)}
    out = []
    for e in events:
        if e.get("silent"):
            when, title, text, public = course.change_periods()[e["silent"]][0], None, None, False
        else:
            (when, title, text), public = items[e["source"]], True
        out.append({"key": e["key"], "label": e["label"], "date": iso(when), "day": iso(when)[:10],
                    "week": (when - course.stream_start).days // 7 + 1, "public": public,
                    "source_id": e.get("source"), "title": title, "text": text, "effect": e.get("effect", {})})  # fmt: skip
    return sorted(out, key=lambda x: (x["date"], x["key"]))


# ---------------------------------------------------------------- one run log


def decisions_data(rows: list[dict], requests: dict) -> dict:
    """Per stream email: choice c, top3, the person's reply (null for automatic emails), and what the notebook
    filter did (fired: [{filter, note}], removed: {ship id: [filter]}, no_ship). A filter that fired is a log row
    of type 'filter' (src/argo/models/system_filter.py); it is not a notebook entry."""
    out: dict = {}
    for r in rows:
        rid = r.get("request_id") or r.get("entry", {}).get("source")
        if r["kind"] == "decision" and r["split"] == "stream":
            if r["table"] != [row[1] for row in requests[rid]["table"]]:
                raise ValueError(f"{rid}: the logged table is not the table of the world")
            out[rid] = {"c": r["choice"], "top3": r["ranking"][:3], "reply": None, "fired": [], "removed": {},
                        "no_ship": False}  # fmt: skip
        elif r["kind"] == "feedback" and rid in out:
            out[rid]["reply"] = {"ok": r["accepted"], "final": r["final"], "msg": r["message"]}
        elif r["kind"] == "notebook" and r["op"] == "add" and r["entry"]["type"] == "filter" and rid in out:
            e = r["entry"]
            out[rid] |= {"fired": [{"filter": f["filter"], "note": f["from"]} for f in e["filters"]],
                         "removed": e["removed"], "no_ship": e["no_ship"]}  # fmt: skip
    if list(out) != list(requests):
        raise ValueError("the log does not have one stream decision for every stream email, in order")
    return out


def notebook_data(rows: list[dict], ids: list[str]) -> list[dict]:
    """The notebook entries (facts, rules, examples), each with created and retired_at (null = still active).
    seen_from / gone_from: the first stream email that sees the entry / no longer sees it (null = never / to the
    end). They come from the order of the log, so a correction is never seen by its own email (score before
    feedback). Entries retired before the stream starts are left out."""
    pos = {rid: i for i, rid in enumerate(ids)}
    nxt: list = [None] * len(rows)  # for each log row: the next stream email decided after it
    upcoming = None
    for i in range(len(rows) - 1, -1, -1):
        r = rows[i]
        if r["kind"] == "decision" and r["split"] == "stream":
            upcoming = r["request_id"]
        nxt[i] = upcoming
    out: dict = {}
    for i, r in enumerate(rows):
        if r["kind"] != "notebook" or r["entry"]["type"] == "filter":
            continue
        e = r["entry"]
        if r["op"] == "add":
            if e["id"] in out:
                raise ValueError(f"notebook entry {e['id']} is added twice")
            out[e["id"]] = {"id": e["id"], "type": e["type"], "text": e["text"], "source": e["source"],
                            "created": iso(e["created"]), "retired_at": None, "replaces": e.get("replaces"),
                            "seen_from": nxt[i], "gone_from": None}  # fmt: skip
        elif r["op"] == "retire":
            out[e["id"]] |= {"retired_at": iso(r["at"]), "gone_from": nxt[i], "retired": True}
        else:
            raise ValueError(f"unknown notebook op {r['op']!r}")
    kept = [x for x in out.values() if not (x.pop("retired", False) and x["seen_from"] == x["gone_from"])]
    return sorted(kept, key=lambda x: (pos.get(x["seen_from"], len(ids)), x["created"] or "", x["id"]))


def active_at(notebook: list[dict], rid: str, ids: list[str]) -> list[str]:
    """Ids of the entries the system saw when it answered email `rid`."""
    i = ids.index(rid)
    on = [x for x in notebook if x["seen_from"] is not None and ids.index(x["seen_from"]) <= i]
    return [x["id"] for x in on if x["gone_from"] is None or i < ids.index(x["gone_from"])]


def score_data(cfg: dict, s: dict) -> dict:
    """The numbers of one scores.json the page needs, all with their n."""
    st = s["splits"]["stream"]
    return {
        "stream": {k: st["all"][k] for k in ("n", "right", "top1", "range")},
        "by_week": {w: {k: v[k] for k in ("n", "right", "top1")} for w, v in st["by_week"].items()},
        "changes": {k: {"n": v["all"]["n"], "right": v["all"]["right"]} for k, v in st["changes"].items()},
        "alarm": s["alarm"],
        "notebook_by_week": s["notebook_by_week"],
        "run": {"run_id": s["run_id"], "system": s["system"], "git_commit": s["git_commit"],
                "config_hash": s["config_hash"], "model": short_model(cfg.get("model"))},
    }  # fmt: skip


def short_model(model: str | None) -> str | None:
    """The model of a run without the folder of this laptop: '.../runs/brain2/try4/best' -> 'runs/brain2/...'."""
    if not model:
        return None
    return "+".join(p[p.index("runs/"):] if p.startswith("/") and "runs/" in p else p for p in model.split("+"))


def paired_data(dirs: dict[str, Path], pairs: list[dict], course: Course | None) -> dict:
    out = {}
    for p in pairs:
        c = metrics.compare_runs(dirs[p["a"]], dirs[p["b"]], "stream", course)
        lo, hi = c["range"]
        out[p["id"]] = {"a": p["a"], "b": p["b"], "n": c["n"], "diff": c["diff"], "lo": lo, "hi": hi,
                        "clear": not (lo <= 0 <= hi)}  # fmt: skip
    return out


def load_runs(runs_dir: Path, run_ids: dict[str, str], version: str) -> dict[str, tuple[Path, dict, list, dict]]:
    """Each run: folder, config.json, log rows, scores.json. It must be finished and on this world."""
    out = {}
    for key, run_id in run_ids.items():
        d = runs_dir / run_id
        cfg, rows = metrics.read_run(d)
        if not cfg.get("finished") or not (d / "scores.json").exists():
            raise ValueError(f"{key}: run {d} is not finished or has no scores.json")
        if cfg.get("data_version") != version:
            raise ValueError(f"{key}: run {d} is on world {cfg.get('data_version')!r}, not {version!r}")
        out[key] = (d, cfg, rows, json.loads((d / "scores.json").read_text()))
    return out


# ---------------------------------------------------------------- facts and checks


def gate_counts(gates: dict) -> tuple[dict, dict]:
    """A gates.json of scripts/train_brain2.py -> (obey, fooled) as counts {"k", "n"}.

    `obey_by_kind` holds "right/n" per kind of made-up note. For `distractor` (a note that must not change the
    answer) "right" means not fooled. The counts must give the percentages R3_obey and R4_fooled of the same file.
    """
    kinds = {k: tuple(int(x) for x in v.split("/")) for k, v in gates["obey_by_kind"].items()}
    kept, n_dis = kinds.pop("distractor")
    obey = {"k": sum(k for k, _ in kinds.values()), "n": sum(n for _, n in kinds.values())}
    fooled = {"k": n_dis - kept, "n": n_dis}
    for name, c, pct in (("R3_obey", obey, gates["R3_obey"]), ("R4_fooled", fooled, gates["R4_fooled"])):
        if round(100 * c["k"] / c["n"], 1) != pct:
            raise ValueError(f"{name}: the counts {c['k']} of {c['n']} do not give {pct}%")
    return obey, fooled


def night2_data(facts: dict, spec: dict, replay: dict[str, dict]) -> dict:
    """The stream runs of the night of 23 to 24 Nov (results/night2_facts.json of scripts/night2_facts.py).

    They are not in this replay: only their counts are shown. `spec` is `facts.night2` of the config:
    `versions` maps a short name to a version of the facts file, `paired` names A minus B on the stream.
    `replay` maps the run ids of this replay to their stream counts: a run that is in both must give the
    same counts, so the facts file is about the same world and the same runs.
    """
    w, names = facts["worlds"][spec["world"]], spec["versions"]
    out: dict = {}
    for key, version in names.items():
        v = w[version]
        out[key] = {"run": v["run"],
                    "stream": {k: v["stream"][k] for k in ("right", "n", "top1")},
                    "change": {k: v["change@own"][k] for k in ("right", "n", "top1")},  # just after a change
                    "no_ship": {"k": v["stream_no_ship_answers"], "n": v["stream_decisions_by_model"]}}  # fmt: skip
        same = replay.get(v["run"])
        if same and (same["right"], same["n"]) != (v["stream"]["right"], v["stream"]["n"]):
            raise ValueError(f"night2 {key}: run {v['run']} gives {same['right']} of {same['n']} in this replay, "
                             f"{v['stream']['right']} of {v['stream']['n']} in {spec['file']}")  # fmt: skip
    for p in spec.get("paired", []):
        c = facts["paired"][spec["world"]][f"{names[p['a']]} - {names[p['b']]} @ stream"]
        if c["clear"] != (not (c["lo"] <= 0 <= c["hi"])):
            raise ValueError(f"night2 {p['id']}: 'clear' does not fit the range {c['lo']} to {c['hi']}")
        out[p["id"]] = {"a": p["a"], "b": p["b"], "n": c["n"], "diff": c["diff"], "lo": c["lo"], "hi": c["hi"],
                        "clear": c["clear"]}  # fmt: skip
    return out


def facts_data(cfg: dict, data: dict, ids: list[str]) -> dict:
    f = cfg.get("facts", {})
    reqs, out = data["requests"], {}
    week = [r for r in ids if reqs[r]["week"] == f.get("week")]
    out["week6"] = {"week": f.get("week"), "n": len(week), "nonauto": sum(not reqs[r]["automatic"] for r in week)}
    for key, dec in data["decisions"].items():
        line_b = [r for r in week if len(reqs[r]["table"]) > 1 and dec[r]["c"] == reqs[r]["table"][1][1]]
        out["week6"][key] = {"right": sum(dec[r]["c"] == reqs[r]["correct"] for r in week), "line_b": len(line_b)}
    if f.get("silent"):
        dec = data["decisions"][f["silent"]["system"]]
        hits = [r for r in ids if dec[r]["reply"] and dec[r]["reply"]["msg"].startswith(f["silent"]["prefix"])]
        out["silent"] = {"system": f["silent"]["system"], "n": len(hits), "requests": hits}
    if f.get("obey"):
        a = json.loads((REPO / f["obey"]["file"]).read_text())["adapters"][f["obey"]["adapter"]]
        out["obey"] = {"k": a["obey_k"], "n": a["obey_n"]}
        out["fooled"] = {"k": a["fooled_k"], "n": a["fooled_n"]}
    if f.get("obey_new"):  # try 6b, trained to follow notes, on the same emails; it is in no run of the replay
        out["obey_new"], out["fooled_new"] = gate_counts(json.loads((REPO / f["obey_new"]["file"]).read_text()))
    if f.get("night2"):  # try 6b on the stream emails (24 Nov); these runs are not in the replay either
        world = cfg["world"].get("key")
        if f["night2"]["world"] != world:
            raise ValueError(f"night2: the facts are for world {f['night2']['world']}, the replay is {world}")
        replay = {s["run"]["run_id"]: s["stream"] for s in data["scores"].values()}
        out["night2"] = night2_data(json.loads((REPO / f["night2"]["file"]).read_text()), f["night2"], replay)
    start = data["meta"]["stream"]["first"]
    new = {v: x for v, x in data["vessels"].items() if x["from"][:10] > start}
    left = [{"ship": v, "name": x["name"], "day": x["until"][:10]} for v, x in data["vessels"].items()
            if x["until"] and x["until"][:10] >= start]  # fmt: skip
    out["fleet"] = {"start": len(data["fleet"]["start"]), "new": len(new),
                    "new_from": min((x["from"][:10] for x in new.values()), default=None), "left": left}  # fmt: skip
    return out


def lookup(data: dict, path: str):
    for part in path.split("."):
        data = data[part]
    return data


def episode_view(data: dict, system: str, rid: str) -> dict:
    """One email for one system in the words of the plan's table 5.3 (ship names, not ids)."""
    req, d, ves, ports = data["requests"][rid], data["decisions"][system][rid], data["vessels"], data["ports"]

    def name(v):
        return "no ship" if v == NO_SHIP else ves[v]["name"]

    lines = {row[1]: row[0] for row in req["table"]}
    chosen = ves.get(d["c"], {})
    return {
        "t": req["t"][:16], "customer": req["customer"], "commodity": req["cargo"]["commodity"],
        "route": ports[req["cargo"]["load"]]["name"] + " -> "
        + ", ".join(ports[p]["name"] for p in req["cargo"]["discharge"]),
        "ships": len(req["table"]), "line": lines.get(d["c"], "X"), "ship": name(d["c"]),
        "built": chosen.get("built"), "scrubber": chosen.get("scrubber"), "right": d["c"] == req["correct"],
        "reply": d["reply"]["msg"] if d["reply"] else None, "final": name(d["reply"]["final"]) if d["reply"] else None,
        "fired": [f"{f['filter']} from {f['note']}" for f in d["fired"]],
        "removed": sorted(f"{ves[v]['name']} ({ves[v]['built']})" for v in d["removed"]), "no_ship": d["no_ship"],
    }  # fmt: skip


def check(data: dict, expect: dict) -> int:
    """Compare every `expect:` entry with the data. Raises DemoCheckError naming each failed check."""
    fails, n = [], 0

    def same(name, got, want):
        nonlocal n
        n += 1
        if got != want:
            fails.append(f"{name}: expected {want!r}, the run files say {got!r}")

    def fields(name, got, e, skip):
        for k, w in e.items():
            if k not in skip:
                same(f"{name} {k}", (got or {}).get(k, "<missing>"), w)

    def each(x):
        return x if isinstance(x, list) else [x]

    for path, want in expect.get("values", {}).items():
        try:
            got = lookup(data, path)
        except (KeyError, TypeError):
            got = "<missing>"
        if isinstance(want, dict) and isinstance(got, dict):
            fields(path, got, want, ())
        else:
            same(path, got, want)
    for e in expect.get("episodes", []):
        for rid in each(e["request"]):
            for system in each(e["system"]):
                fields(f"episode {rid} {system}", episode_view(data, system, rid), e, ("request", "system"))
    for e in expect.get("notes", []):
        note = next((x for x in data["notebook"].get(e["system"], []) if x["id"] == e["id"]), None)
        days = note and {"created": note["created"][:10], "retired": note["retired_at"] and note["retired_at"][:10]}
        fields(f"note {e['system']} {e['id']}", note and note | days, e, ("system", "id"))
    for e in expect.get("events", []):
        fields(f"event {e['key']}", next((x for x in data["events"] if x["key"] == e["key"]), None), e, ("key",))
    if fails:
        raise DemoCheckError(f"{len(fails)} of {n} checks failed:\n" + "\n".join(fails))
    return n


def hidden_keys(x, path: str = "") -> list[str]:
    """Paths of every hidden key anywhere in x (should be none)."""
    if isinstance(x, list):
        x = {f"[{i}]": v for i, v in enumerate(x)}
    if not isinstance(x, dict):
        return []
    return [p for k, v in x.items() for p in ([f"{path}.{k}"] * (k in HIDDEN_KEYS)) + hidden_keys(v, f"{path}.{k}")]


# ---------------------------------------------------------------- build


def build(runs_dir: Path | str, cfg: dict, config_hash: str = "", course: Course | None = None,
          ids: list[str] | None = None, story: dict | None = None) -> dict:  # fmt: skip
    """All of data.js as one dict (plan section 7.2). `ids`: a few stream emails (tests). `story`: the content of
    configs/demo_story.yaml; its texts are filled from the data (src/argo/eval/demo_story.py)."""
    runs_dir = Path(runs_dir)
    course = course or Course.from_world(REPO / cfg["world"]["dir"])
    version = course.manifest["version"]
    ids = ids or course.ids("stream")
    systems = cfg["systems"]
    runs = load_runs(runs_dir, {k: s["run"] for k, s in systems.items()}, version)
    requests = {rid: request_data(course, rid) for rid in ids}
    fleet = fleet_data(course, ids)
    logged = [k for k, s in systems.items() if s.get("log")]
    data: dict = {
        "meta": {"world": version, "world_name": cfg["world"]["name"], "n": len(ids),
                 "model": (short_model(runs[cfg["model_from"]][1].get("model")) or "").split("+")[0].split("/")[-1],
                 "built_from": {"config_hash": config_hash},  # no git commit of our own: it would be old after each commit
                 "stream": {"first": requests[ids[0]]["t"][:10], "last": requests[ids[-1]]["t"][:10],
                            "weeks": max(r["week"] for r in requests.values())}},
        "systems": {k: {"name": s["name"], "internal": s["internal"], "tag": s.get("tag"), "extra": bool(s.get("extra")),
                        "log": bool(s.get("log")), "notebook": False} for k, s in systems.items()},
        "vessels": vessel_data(course),
        "events": events_data(course, cfg.get("events", [])),
        "requests": requests,
        "fleet": {"start": fleet["start"], "changes": fleet["changes"]},
        "decisions": {k: decisions_data(runs[k][2], requests) for k in logged},
        "notebook": {},
        "scores": {k: score_data(runs[k][1], runs[k][3]) for k in systems},
        "paired": paired_data({k: r[0] for k, r in runs.items()}, cfg.get("paired", []), course),
        "quiz": cfg.get("quiz", []),
    }  # fmt: skip
    data["ports"] = port_data(course, requests, fleet)
    for k in logged:
        nb = notebook_data(runs[k][2], ids)
        if nb:
            data["notebook"][k] = nb
            data["systems"][k]["notebook"] = True
    data["facts"] = facts_data(cfg, data, ids)
    if cfg.get("world2"):
        c2 = Course.from_world(REPO / cfg["world2"]["dir"])
        runs2 = load_runs(runs_dir, cfg["world2_systems"], c2.manifest["version"])
        data["world2"] = {"name": cfg["world2"]["name"], "world": c2.manifest["version"], "n": len(c2.ids("stream")),
                          "scores": {k: score_data(r[1], r[3]) for k, r in runs2.items()},
                          "paired": paired_data({k: r[0] for k, r in runs2.items()}, cfg.get("world2_paired", []), c2)}  # fmt: skip
    if story:
        from argo.eval.demo_story import build_story  # it imports right_of from here

        data["story"] = build_story(story, data)
    bad = hidden_keys(data)
    if bad:
        raise ValueError(f"hidden keys in the demo data: {bad[:5]}")
    return data


def to_js(data: dict) -> str:
    """Same bytes for the same data: sorted keys, no clock time."""
    return "window.ARGO_DEMO = " + json.dumps(data, sort_keys=True, separators=(",", ":")) + ";\n"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", default="runs")
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--out", default=str(REPO / "viewer" / "demo"))
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args(argv)
    cfg_path = Path(a.config)
    cfg = yaml.safe_load(cfg_path.read_text())
    story = yaml.safe_load((REPO / cfg["story"]).read_text()) if cfg.get("story") else None
    data = build(a.runs, cfg, hashlib.sha256(cfg_path.read_bytes()).hexdigest()[:12], story=story)
    n = check(data, cfg.get("expect", {}))
    print(f"{n} checks passed")
    if not a.check_only:
        out = Path(a.out) / "data.js"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(to_js(data))
        print(f"wrote {out} ({out.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
