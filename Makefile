PY ?= python3.11
# macOS can mark the editable-install .pth file hidden (seen in synced folders), and Python then skips it.
export PYTHONPATH := src

setup:
	$(PY) -m venv .venv
	.venv/bin/pip install -q -U pip
	.venv/bin/pip install -q -e ".[dev]"

test:
	.venv/bin/pytest -q

lint:
	.venv/bin/ruff check .

check: lint test
