"""Load configs/night.yaml and hash it, so every result can name the exact settings it ran with."""

from __future__ import annotations

import hashlib
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = REPO / "configs" / "night.yaml"


def load_config(path: Path | str = DEFAULT_CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text())


def config_hash(path: Path | str = DEFAULT_CONFIG) -> str:
    """sha256 of the file bytes, first 12 hex characters."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]
