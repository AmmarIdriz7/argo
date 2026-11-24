"""The story part of the demo builder (docs/plans/demo-map.md, sections 5.4 and 7.3).

configs/demo_story.yaml holds the chapters, their beats and the glossary, in words. A text may hold
placeholders like `{calc.stream.top1}`. This module fills them from the built data, so nobody types a number:

    {calc.stream.top1}                   69.8%          (a `top1` gets the % sign)
    {calc.stream}                        231 of 331     (a part with `right` and `n`, or `k` and `n`: right_of)
    {week6.noreplay.line_b of week6.nonauto}   29 of 30 (any two counts joined with "of": right_of)
    {paired.filter_vs_calc.diff}         +11.5          (points, with a sign)
    {paired.replay_vs_noreplay.abs}      6.3            (points, without a sign)
    {paired.filter_vs_calc.range}        6.3 to 16.6
    {paired.filter_vs_calc.clear}        a clear difference / not a clear difference (range without 0 or with 0)
    {event.no_scrubber.day}              8 October
    {filter.name}                        Notebook + simple code
    {calc.ship} {calc.line} {calc.verdict} {calc.reply} {calc.final}   that system at the email of the beat

The names of the story are a little shorter than the paths in data.js. ALIASES maps them, for example
`calc.change.port_closure` is `scores.calc.changes.port_closure` and `week6` is `facts.week6`.

Rules (the build stops with StoryError and names the beat):
- an unknown placeholder;
- a typed result in a raw text: a % sign, or "of" between two numbers or placeholders (use `{a of b}`, which adds
  the mark "too few to trust" when n is below 20). Dates and week numbers are fine.
Every beat gets `extra`: the extra systems (EXTRA tag) it names, in its words or in `system` / `systems`.
The part `tour` (the short tour the page opens with) is one more list of beats, built like a chapter.
The parts `about` (the About panel) and `scores` (the Scores page) are filled the same way (fill_tree).
"""

from __future__ import annotations

import re
from datetime import date

from argo.eval.demo import right_of  # adds "too few to trust" below n = 20
from argo.schemas import NO_SHIP

PLACEHOLDER = re.compile(r"\{([^{}]+)\}")
TYPED_PERCENT = re.compile(r"%")
TYPED_OF = re.compile(r"[\d#]\s+of\s+[\d#]")
EPISODE_KINDS = {"mail", "table", "filter", "answer", "reply", "note"}
KINDS = EPISODE_KINDS | {"title", "say", "event", "compare", "montage", "chart", "end"}
TEXT_KEYS = {"title", "text", "small", "label"}  # the words of a beat that are filled and checked
BEAT_FIELDS = {"ship", "line", "verdict", "reply", "final"}  # a system at the email of the beat
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]  # fmt: skip
# story name -> path in data.js ({s} is any system key)
ALIASES = [("{s}.stream", "scores.{s}.stream"), ("{s}.change", "scores.{s}.changes"), ("{s}.week", "scores.{s}.by_week"),
           ("{s}.name", "systems.{s}.name"), ("world2.{s}.stream", "world2.scores.{s}.stream"),
           ("week6", "facts.week6"), ("silent", "facts.silent"), ("obey", "facts.obey"), ("fleet", "facts.fleet"),
           ("fooled", "facts.fooled"), ("obey_new", "facts.obey_new"), ("fooled_new", "facts.fooled_new"),
           ("night2", "facts.night2")]  # fmt: skip


class StoryError(ValueError):
    """The story file is wrong: an unknown placeholder, a typed number, an unknown email or beat kind."""


def points(x: float, sign: bool = False) -> str:
    """One decimal, a real minus sign; with sign=True a plus for positive numbers too."""
    s = f"{abs(x):.1f}"
    return ("−" if x < 0 else "+" if sign and x > 0 else "") + s


def day_words(iso: str) -> str:
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {MONTHS[d.month - 1]}"


def data_path(key: str, systems) -> str:
    """The story's short name -> the dotted path in data.js."""
    parts = key.split(".")
    for short, long in ALIASES:
        sp = short.split(".")
        if len(parts) < len(sp):
            continue
        s = next((p for p, q in zip(parts, sp, strict=False) if q == "{s}"), None)
        if s is not None and s not in systems:
            continue
        if all(q == "{s}" or p == q for p, q in zip(parts, sp, strict=False)):
            return ".".join([long.replace("{s}", s or "")] + parts[len(sp) :])
    return key


def lookup(view: dict, path: str):
    for p in path.split("."):
        view = view[p] if isinstance(view, dict) else view[int(p)]
    return view


def fmt(last: str, v) -> str:
    """A value from data.js in words. `last` is the last part of its name."""
    if isinstance(v, dict) and "n" in v and ("right" in v or "k" in v):
        return right_of(v.get("right", v.get("k")), v["n"])
    if last == "clear" and isinstance(v, bool):
        return "a clear difference" if v else "not a clear difference"
    if last == "range" and isinstance(v, list):
        return f"{points(v[0])} to {points(v[1])}"
    if last == "top1":
        return f"{v:.1f}%"
    if last == "diff":
        return points(v, sign=True)
    if last == "day":
        return day_words(v)
    if isinstance(v, bool) or isinstance(v, (dict, list)):
        raise KeyError(last)
    if isinstance(v, float):
        return points(v)
    return str(v)


def value(key: str, view: dict, rid: str | None) -> str:
    """The words for one placeholder. Raises KeyError when it is unknown."""
    key = key.strip()
    if " of " in key:
        a, b = (x.strip() for x in key.split(" of "))
        return right_of(
            int(lookup(view, data_path(a, view["systems"]))), int(lookup(view, data_path(b, view["systems"])))
        )
    parts = key.split(".")
    if len(parts) == 2 and parts[0] in view["decisions"] and parts[1] in BEAT_FIELDS:
        return beat_field(view, parts[0], parts[1], rid)
    path = data_path(key, view["systems"])
    head, last = path.rsplit(".", 1) if "." in path else ("", path)
    if last in ("range", "abs") and head:
        node = lookup(view, head)
        if isinstance(node, dict) and "lo" in node:
            return f"{points(node['lo'])} to {points(node['hi'])}" if last == "range" else points(abs(node["diff"]))
    return fmt(last, lookup(view, path))


def beat_field(view: dict, system: str, field: str, rid: str | None) -> str:
    if not rid:
        raise KeyError(f"{system}.{field} needs an email (rid) in the beat or before it")
    req, d, ves = view["requests"][rid], view["decisions"][system][rid], view["vessels"]

    def name(v):
        return "no ship" if v == NO_SHIP else ves[v]["name"]

    if field == "ship":
        return name(d["c"])
    if field == "line":
        return next((row[0] for row in req["table"] if row[1] == d["c"]), "X")
    if field == "verdict":
        return "Right" if d["c"] == req["correct"] else "Wrong"
    if not d["reply"]:
        raise KeyError(f"{system} got no reply on {rid}")
    return d["reply"]["msg"] if field == "reply" else name(d["reply"]["final"])


def fill(text: str, view: dict, rid: str | None, where: str) -> str:
    """Check a raw text for typed results, then fill its placeholders."""
    bare = PLACEHOLDER.sub("#", text)
    if TYPED_PERCENT.search(bare) or TYPED_OF.search(bare):
        raise StoryError(f"{where}: typed result in {text!r} (use a placeholder; for counts {{a of b}})")

    def one(m):
        try:
            return value(m.group(1), view, rid)
        except (KeyError, IndexError, ValueError, TypeError) as e:
            raise StoryError(f"{where}: unknown placeholder {{{m.group(1)}}}") from e

    return PLACEHOLDER.sub(one, text)


def extras_named(beat: dict, raw: list[str], filled: list[str], systems: dict) -> list[str]:
    """Keys of the extra systems this beat names: in its words, its placeholders, or system / systems."""
    words = " ".join(filled).lower()
    named = set([beat.get("system")] + list(beat.get("systems") or []))
    out = []
    for k, s in systems.items():
        used = any(re.search(r"\{\s*" + re.escape(k) + r"\.", t) for t in raw)
        said = re.search(r"\b" + re.escape(s["name"].lower()) + r"\b", words)
        if s.get("extra") and (k in named or said or used):
            out.append(k)
    return out


def build_beats(ch: dict, name: str, data: dict, view: dict, news: set) -> list[dict]:
    """The beats of one chapter (or of the short tour): every text filled in and checked."""
    rid, system, beats = None, "filter", []
    for bi, beat in enumerate(ch["beats"]):
        where = f"{name} beat {bi + 1}"
        kind = beat.get("kind")
        if kind not in KINDS:
            raise StoryError(f"{where}: unknown beat kind {kind!r}")
        rid = beat.get("rid", rid)
        if kind in EPISODE_KINDS | {"compare"}:
            system = beat.get("system", system)
            beat = {**beat, "system": system}
        if rid and rid not in data["requests"]:
            raise StoryError(f"{where}: unknown email {rid}")
        if kind in EPISODE_KINDS | {"compare"} and not beat.get("news") and not rid:
            raise StoryError(f"{where}: a {kind} beat needs an email (rid)")
        if beat.get("news") and beat["news"] not in news:
            raise StoryError(f"{where}: unknown news or memo {beat['news']}")
        for s in [beat.get("system")] + list(beat.get("systems") or []):
            if s and s not in data["systems"]:
                raise StoryError(f"{where}: unknown system {s}")
        out, raw, filled = {}, [], []
        for k, v in beat.items():
            if k in TEXT_KEYS and isinstance(v, str):
                raw.append(v)
                out[k] = fill(v, view, rid, where)
                filled.append(out[k])
            elif k == "faces":
                out[k] = []
                for f in v:
                    raw += [f.get("label", ""), f.get("text", "")]
                    out[k].append({**f, **{t: fill(f[t], view, rid, where) for t in ("label", "text") if t in f}})
                    filled += [out[k][-1].get("label", ""), out[k][-1].get("text", "")]
            else:
                out[k] = v
        if kind in EPISODE_KINDS | {"compare"} and not beat.get("news"):
            out["rid"] = rid
            if system not in data["decisions"] or rid not in data["decisions"][system]:
                raise StoryError(f"{where}: no run log of {system} for {rid}")
        out["extra"] = extras_named(beat, raw, filled, data["systems"])
        beats.append(out)
    return beats


def build_story(story: dict, data: dict) -> dict:
    """The story part of data.js: chapters with their beats, every text filled in, and the glossary."""
    view = dict(data)
    view["event"] = {e["key"]: e for e in data["events"]}
    news = {e["source_id"] for e in data["events"] if e["source_id"]}
    chapters = [
        {"id": ch["id"], "title": fill(ch["title"], view, None, f"chapter {ci} title"),
         "beats": build_beats(ch, f"chapter {ci} ({ch['id']})", data, view, news)}
        for ci, ch in enumerate(story["chapters"])
    ]  # fmt: skip
    glossary = []
    for g in story.get("glossary", []):
        if not g.get("term") or not g.get("text"):
            raise StoryError(f"glossary: every word needs a term and a text: {g!r}")
        glossary.append({"term": g["term"], "text": fill(g["text"], view, None, f"glossary {g['term']}")})
    out = {"chapters": chapters, "glossary": glossary}
    if story.get("tour"):  # the short tour the page opens with: one list of beats, the same rules
        t = story["tour"]
        out["tour"] = {"id": t.get("id", "tour"), "title": fill(t.get("title", ""), view, None, "tour title"),
                       "beats": build_beats(t, "tour", data, view, news)}  # fmt: skip
    for part in ("about", "scores"):  # the About panel and the Scores page (plan 5.6, 5.7): the same rules
        if story.get(part):
            out[part] = fill_tree(story[part], view, part)
    return out


def fill_tree(x, view: dict, where: str):
    """Fill every text in a nested part of the story file (lists and dicts), with the same checks as a beat."""
    if isinstance(x, str):
        return fill(x, view, None, where)
    if isinstance(x, list):
        return [fill_tree(v, view, f"{where}[{i}]") for i, v in enumerate(x)]
    if isinstance(x, dict):
        return {k: fill_tree(v, view, f"{where}.{k}") for k, v in x.items()}
    return x
