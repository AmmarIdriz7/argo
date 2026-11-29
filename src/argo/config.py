"""Load configs/night.yaml and hash it, so every result can name the exact settings it ran with."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO / "configs" / "night.yaml"


def load_config(path: Path | str = DEFAULT_CONFIG) -> dict:
    """The settings of one file. A file may build on another one: `extends: ext_r.yaml` (a file next to it).
    Its own keys win, and maps inside maps are merged key by key (docs/plans/night-23nov.md)."""
    path = Path(path)
    cfg = yaml.safe_load(path.read_text())
    base = cfg.pop("extends", None) if isinstance(cfg, dict) else None
    return merge(load_config(path.parent / base), cfg) if base else cfg


def merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def config_hash(path: Path | str = DEFAULT_CONFIG) -> str:
    """sha256 of the file bytes, first 12 hex characters."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


# ---------------------------------------------------------------- fresh start (docs/plans/fresh-build-design.md 1.0)


def results_root() -> Path:
    """Where every fresh result goes. The env var FRESH_RESULTS moves it (a dry run sets it to a temp folder)."""
    return Path(os.environ.get("FRESH_RESULTS") or REPO / "results" / "fresh")


def runs_root() -> Path:
    """Where run folders go. The env var FRESH_RUNS moves it (a dry run never writes a real run folder)."""
    return Path(os.environ.get("FRESH_RUNS") or REPO / "runs")


_SCI = re.compile(r"[+-]?\d+(\.\d*)?[eE][+-]?\d+")  # "2e-5": YAML reads this as a string, we want the number
_NUMBER = re.compile(r"[+-]?(0|[1-9]\d*)(\.\d*)?")  # a plain number as people write it: 300, -1, 0.5
NEW_KEYS = "_new_keys"  # apply_sets lists here the keys it had to make (a typo shows up in config.json)


def read_set_value(raw: str):
    """The value of one --set, read as YAML, with three fixes so that nothing changes silently:
    "2e-5" is a number (YAML says string); "0123", "12:30" or "0x1F" stay strings (YAML says 83, 750 and 31);
    a value in quotes is always a string ('"1e5"', '"true"'). YAML words stay YAML: true/false/on/off/yes/no are
    booleans and null is None."""
    text = raw.strip()
    value = yaml.safe_load(raw)
    if text[:1] in ("'", '"'):
        return value
    if _SCI.fullmatch(text):
        return float(text)
    if isinstance(value, (int, float)) and not isinstance(value, bool) and not _NUMBER.fullmatch(text):
        return text
    return value


def apply_sets(cfg: dict, sets: Sequence[str]) -> dict:
    """Change single keys of a loaded config from the command line. Returns a new dict, `cfg` stays as it was.

    "fresh.weekly.max_cases=300" sets cfg["fresh"]["weekly"]["max_cases"] = 300. The value is read as YAML
    (read_set_value), so "null", "true", "0.5" and "[a, b]" become None, True, a number and a list; anything else
    stays a string. Put a value in quotes to keep it a string.

    Typos must not pass silently (a night step with a misspelled key would run with the old value):
        the first part of the key is not in the config            -> ValueError
        a middle part is there but is a plain value, not a map    -> ValueError (null is fine, it becomes a map)
        a deeper part is not there yet                            -> it is made, with a warning line on stderr,
                                                                     and the key is listed in out["_new_keys"]
                                                                     (play() writes the list into config.json)"""
    out = copy.deepcopy(cfg)
    made = list(out.get(NEW_KEYS) or [])
    for item in sets:
        key, eq, raw = item.partition("=")
        parts = [p for p in key.strip().split(".") if p]
        if not eq or not parts:
            raise ValueError(f"--set needs KEY=VALUE, got {item!r}")
        if parts[0] not in out or parts[0].startswith("_"):
            raise ValueError(f"--set {item!r}: the config has no top-level key {parts[0]!r}")
        value = read_set_value(raw)
        node = out
        is_new = False
        for i, p in enumerate(parts[:-1]):
            if p in node and node[p] is not None and not isinstance(node[p], dict):
                where = ".".join(parts[: i + 1])
                raise ValueError(f"--set {item!r}: {where!r} is the value {node[p]!r}, not a map with keys inside")
            if not isinstance(node.get(p), dict):
                is_new = is_new or p not in node
                node[p] = {}
            node = node[p]
        is_new = is_new or parts[-1] not in node
        node[parts[-1]] = value
        dotted = ".".join(parts)
        if is_new and dotted not in made:
            made.append(dotted)
            print(f"--set warning: new key created: {dotted} (not in the config file; check the spelling)",
                  file=sys.stderr)  # fmt: skip
    if made:
        out[NEW_KEYS] = made
    return out


def merged_hash(cfg: dict) -> str:
    """A hash of the whole merged config (after `extends` and --set), first 12 hex characters.
    `config_hash` sees only the bytes of the last file, so two runs with the same file but other --set values
    would look the same without this."""
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]
