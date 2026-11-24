"""Load configs/night.yaml and hash it, so every result can name the exact settings it ran with."""

from __future__ import annotations

import hashlib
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
