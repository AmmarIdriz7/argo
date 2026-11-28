"""Build viewer/outlook/data.js: the small extract of viewer/demo/data.js that the mail preview needs.

The mail preview (viewer/outlook/) shows two emails of one customer, Argo's real answers to them, the
person's real replies, one notebook entry and a few scores. This script copies exactly these things out of
the big demo data file, which was built from the run logs. Nothing is typed by hand.

It stops with an error when something the page tells is not true in the data.

Run:  python scripts/build_outlook_demo.py
"""

import json
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "viewer/demo/data.js"
TARGET = REPO / "viewer/outlook/data.js"
PREFIX = "window.ARGO_DEMO = "

# Everything the page shows is chosen here.
PICK = {
    "first": "REQ-01479",  # the email where the person corrects Argo and says the rule
    "later": "REQ-01655",  # a later email of the same customer, the note is in the notebook
    "argo": "reads",  # the version the page plays: the trained model that reads the notebook
    "no_notebook": ["once", "calc"],  # shown as one quiet line after the later email
    "retrained": "replay",  # the run with weekly retraining (for the retraining card)
    "scores": ["base", "once", "reads", "replay", "both", "calc"],  # the score lines of the last card
    "rule_group": "old_age_15",  # the emails where the rule of the note decides the right answer
    "rule_words": "15 years",  # the words every note with this rule has
    "rule_max_age": 15,  # the rule as a number: the page crosses out the ships that are older
    "paired": ["once_vs_calc", "reads_vs_calc"],
    "list_before": 5,  # how many earlier emails the message list shows under each of the two
}
BANNED = ("filter", "EXTRA", "simple code")  # the version of Argo this page never shows


def load_source(path=SOURCE):
    text = path.read_text(encoding="utf-8")
    if not text.startswith(PREFIX):
        raise SystemExit(f"{path} does not start with {PREFIX!r}")
    return json.loads(text[len(PREFIX) :].rstrip().rstrip(";"))


def need(ok, message):
    if not ok:
        raise SystemExit("build_outlook_demo: " + message)


def preview(body, n=90):
    return " ".join(body.split())[:n]


def note_visible(entry, rid, order):
    """True when this notebook entry was in the notebook while Argo answered email `rid`."""
    if entry["seen_from"] not in order:
        return False
    gone = order.get(entry["gone_from"], len(order))
    return order[entry["seen_from"]] <= order[rid] < gone


def scene(demo, rid, order):
    """One email of the path: its text, its ship table, Argo's answer and the person's reply."""
    req = demo["requests"][rid]
    dec = demo["decisions"][PICK["argo"]][rid]
    need(not req["automatic"] and dec["reply"], f"{rid} has no reply from the person")
    ids = list(order)
    earlier = ids[max(0, order[rid] - PICK["list_before"]) : order[rid]]
    return {
        "request": {k: req[k] for k in ("customer", "sender", "subject", "t", "week", "body", "money_kind", "table")},
        "rid": rid,
        "answer": dec["c"],
        "reply": dec["reply"],
        "before": [
            {
                "rid": r,
                "sender": demo["requests"][r]["sender"],
                "subject": demo["requests"][r]["subject"],
                "t": demo["requests"][r]["t"],
                "preview": preview(demo["requests"][r]["body"]),
            }
            for r in reversed(earlier)
        ],
        "notes": sum(note_visible(e, rid, order) for e in demo["notebook"][PICK["argo"]]),
    }


def build(demo):
    for key in [PICK["argo"], PICK["retrained"], *PICK["no_notebook"], *PICK["scores"]]:
        need(key != "filter" and not demo["systems"][key]["extra"], f"version {key} must not be shown")
    order = {rid: i for i, rid in enumerate(demo["requests"])}
    first, later = scene(demo, PICK["first"], order), scene(demo, PICK["later"], order)
    notebook = demo["notebook"][PICK["argo"]]

    # the story of the page, checked against the data
    need(first["request"]["customer"] == later["request"]["customer"], "the two emails have different customers")
    need(first["request"]["t"] < later["request"]["t"], "the later email is not later")
    need(first["reply"]["ok"] is False, "Argo was not corrected on the first email")
    need(
        first["reply"]["final"] in [row[1] for row in first["request"]["table"]],
        "the person's ship is not in the table",
    )
    need(
        later["reply"]["ok"] is True and later["answer"] == later["reply"]["final"],
        "Argo was not right on the later email",
    )
    made = [e for e in notebook if e["source"] == PICK["first"] and e["type"] == "rule"]
    need(len(made) == 1, "the first reply did not make exactly one rule note")
    note = made[0]
    need(first["reply"]["msg"] in note["text"], "the note does not hold the person's words")
    need(note_visible(note, PICK["later"], order), "the note was not in the notebook at the later email")
    same_rule = [
        e
        for e in notebook
        if e["type"] == "rule"
        and note_visible(e, PICK["later"], order)
        and e["text"].startswith(later["request"]["customer"])
        and PICK["rule_words"] in e["text"]
    ]
    need(same_rule and same_rule[0]["id"] == note["id"], "the note is not the first note with this rule")
    others = {k: demo["decisions"][k][PICK["later"]]["c"] for k in PICK["no_notebook"]}
    need(len(set(others.values())) == 1, "the versions without a notebook gave different answers")
    need(others[PICK["no_notebook"][0]] != later["answer"], "without a notebook the answer was the same")
    need(others[PICK["no_notebook"][0]] == first["answer"], "without a notebook it is not the old ship again")
    # after the first reply the notebook holds the notes made up to that moment
    first["notes"] = sum(e["created"] <= first["request"]["t"] for e in notebook)

    week = later["request"]["week"]
    replies = [
        demo["decisions"][PICK["retrained"]][rid]["reply"]
        for rid, req in demo["requests"].items()
        if req["week"] == week and demo["decisions"][PICK["retrained"]][rid]["reply"]
    ]
    days = [req["t"][:10] for req in demo["requests"].values() if req["week"] == week]

    ships = sorted({row[1] for s in (first, later) for row in s["request"]["table"]})
    # the ships the rule of the note does not allow: older than 15 years in the year of the email
    need(f"{PICK['rule_max_age']} years" in note["text"], "the note does not say the age of the rule")
    year = int(later["request"]["t"][:4])
    too_old = [v for v in ships if year - demo["vessels"][v]["built"] > PICK["rule_max_age"]]
    need(first["answer"] in too_old, "the ship of the first draft is not too old")
    need(first["reply"]["final"] not in too_old and later["answer"] not in too_old, "a right ship is too old")
    ports = sorted({row[2] for s in (first, later) for row in s["request"]["table"]})

    out = {
        "meta": demo["meta"],
        "company": demo["vessels"][first["answer"]]["owner"],
        "first": first,
        "later": {**later, "without_notebook": others},
        "days_later": (
            date.fromisoformat(later["request"]["t"][:10]) - date.fromisoformat(first["request"]["t"][:10])
        ).days,
        "note": note,
        "too_old": too_old,
        "same_rule": [{k: e[k] for k in ("id", "created", "text")} for e in same_rule],
        "week": {
            "week": week,
            "first": min(days),
            "last": max(days),
            "replies": len(replies),
            "corrected": sum(not r["ok"] for r in replies),
        },
        "vessels": {v: {k: demo["vessels"][v][k] for k in ("name", "built", "size")} for v in ships},
        "ports": {p: demo["ports"][p]["name"] for p in ports},
        "systems": {
            k: {
                "name": demo["systems"][k]["name"],
                "run_id": demo["scores"][k]["run"]["run_id"],
                "git_commit": demo["scores"][k]["run"]["git_commit"],
                "config_hash": demo["scores"][k]["run"]["config_hash"],
            }
            for k in PICK["scores"]
        },
        "scores": {k: demo["scores"][k]["stream"] for k in PICK["scores"]},
        "rule_group": {"key": PICK["rule_group"], **demo["scores"][PICK["argo"]]["changes"][PICK["rule_group"]]},
        "paired": {k: demo["paired"][k] for k in PICK["paired"]},
        "pick": {k: PICK[k] for k in ("argo", "no_notebook", "retrained")},
    }
    for score in [*out["scores"].values(), out["rule_group"]]:
        need(score["n"] > 0 and 0 <= score["right"] <= score["n"], "a score has no n")
    text = json.dumps(out, indent=1, sort_keys=True)
    for word in BANNED:
        need(word.lower() not in text.lower(), f"the extract holds the word {word!r}")
    return out, text


def main():
    _, text = build(load_source())
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    head = "// Made by scripts/build_outlook_demo.py from viewer/demo/data.js. Do not edit by hand.\n"
    TARGET.write_text(head + "window.ARGO_OUTLOOK = " + text + ";\n", encoding="utf-8")
    print(f"wrote {TARGET.relative_to(REPO)} ({TARGET.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
