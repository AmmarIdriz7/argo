"""The wall, by syntax tree: code under src/argo/context and src/argo/models never reaches argo.sim or argo.eval and
never names a hidden type. tests/test_course.py keeps the text scan for hidden field names on top of this."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from argo.config import REPO

SRC = REPO / "src" / "argo"
WALLED = ("context", "models", "fresh")
HIDDEN_TYPES = {"Truth", "FeedbackRecord", "LexiconAnswer"}
BLOCKED = ("argo.sim", "argo.eval")
BLOCKED_SUBMODULES = {"sim", "eval"}  # from argo import sim / eval


def _blocked(module: str) -> bool:
    return any(module == b or module.startswith(b + ".") for b in BLOCKED)


def _call_name(node: ast.Call) -> str:
    f = node.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def wall_violations_ast(source: str) -> list[str]:
    """Every way a file reaches past the wall, as short messages (empty list: fine)."""
    out = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out += [f"import {a.name}" for a in node.names if _blocked(a.name)]
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if _blocked(mod):
                out.append(f"from {mod} import")
            if mod == "argo":
                out += [f"from argo import {a.name}" for a in node.names if a.name in BLOCKED_SUBMODULES]
            out += [f"imports hidden type {a.name}" for a in node.names if a.name in HIDDEN_TYPES]
        elif isinstance(node, ast.Call) and _call_name(node) in ("import_module", "__import__"):
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and _blocked(arg.value):
                    out.append(f"dynamic import of {arg.value}")
        elif isinstance(node, ast.Name) and node.id in HIDDEN_TYPES:
            out.append(f"uses name {node.id}")
        elif isinstance(node, ast.Attribute) and node.attr in HIDDEN_TYPES:
            out.append(f"uses attribute .{node.attr}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and _blocked(node.value):
            out.append(f"string {node.value!r}")
    return out


BAD_FILES = {
    "import_sim": "import argo.sim\n",
    "import_sim_course": "import argo.sim.course as c\n",
    "from_argo_sim": "from argo import sim\n",
    "from_argo_eval": "from argo import eval\n",
    "from_sim": "from argo.sim.course import Course\n",
    "from_eval": "from argo.eval.baselines import b3_first_line\n",
    "import_eval": "import argo.eval\n",
    "importlib": "import importlib\nm = importlib.import_module('argo.sim.course')\n",
    "dunder_import": "m = __import__('argo.eval')\n",
    "truth_type": "from argo.schemas import Truth\n",
    "feedback_record": "import argo.schemas as s\nx = s.FeedbackRecord\n",
    "lexicon_answer": "def f(a: LexiconAnswer):\n    return a\n",
}


@pytest.mark.parametrize("name", sorted(BAD_FILES))
def test_scanner_catches_each_leak(tmp_path: Path, name: str):
    f = tmp_path / f"{name}.py"
    f.write_text(BAD_FILES[name])
    assert wall_violations_ast(f.read_text()), name


def test_scanner_passes_clean_code(tmp_path: Path):
    f = tmp_path / "ok.py"
    f.write_text(
        "from argo.schemas import NO_SHIP, Request, Feedback\n"
        "from argo.models.ranker import MlxRanker\n"
        "import argo.simple\n"  # only the exact package or its children are blocked
        "truth = 1\n"
    )
    assert wall_violations_ast(f.read_text()) == []


@pytest.mark.parametrize("package", WALLED)
def test_the_wall_holds(package: str):
    files = list((SRC / package).rglob("*.py"))
    assert files
    for path in files:
        found = wall_violations_ast(path.read_text())
        assert found == [], f"{path.relative_to(REPO)}: {found}"
