PY ?= python3.11
VPY := .venv/bin/python
# macOS can mark the editable-install .pth file hidden (seen in synced folders), and Python then skips it.
export PYTHONPATH := src
# the models are in ~/.cache/huggingface already; never download during the night
export HF_HUB_OFFLINE := 1
GUARD := $(VPY) scripts/guard.py --max-gb 8 --min-free-gb 1.5
SYSTEM ?= B3
DEMO_RUNS ?= runs
TIER ?= full
RUN_ID ?= $(shell echo $(SYSTEM)-$(TIER) | tr A-Z a-z)

.PHONY: setup test lint check data smoke run report queue night demo-map demo demo-shots

setup:
	$(PY) -m venv .venv
	.venv/bin/pip install -q -U pip
	.venv/bin/pip install -q -e ".[dev]"

test:
	.venv/bin/pytest -q

lint:
	.venv/bin/ruff check .

check: lint test

# gate G1: B1..B4 through our data door give Paul's validation-report numbers
data:
	$(VPY) scripts/check_g1.py

# gate G3: two stream weeks (plus their weekly probes) with B3 and V1, V1 through the memory guard
smoke:
	@start=$$(date +%s); \
	$(VPY) scripts/run.py --system B3 --tier smoke --run-id smoke-b3 && \
	$(GUARD) --name smoke-v1 -- $(VPY) scripts/run.py --system V1 --tier smoke --run-id smoke-v1 && \
	echo "smoke took $$(( $$(date +%s) - start )) s"

# one run, always through the guard: make run SYSTEM=V1 TIER=dev [RUN_ID=v1-dev]
run:
	$(GUARD) --name $(RUN_ID) -- $(VPY) scripts/run.py --system $(SYSTEM) --tier $(TIER) --run-id $(RUN_ID)

report:
	@if [ -f src/argo/eval/report.py ]; then $(VPY) -m argo.eval.report; else echo "no src/argo/eval/report.py yet, skipped"; fi

# every job in configs/jobs.yaml, one after another (nohup-able: nohup make queue > /dev/null 2>&1 &)
queue:
	$(VPY) scripts/queue.py

night: data queue report

# the clickable map demo (docs/plans/demo-map.md): a replay of finished runs, no model
demo-map:
	$(VPY) -m argo.eval.demo_map

demo:
	$(VPY) -m argo.eval.demo --runs $(DEMO_RUNS)

# screenshots of every story beat; waits for free memory first (a model job may run beside it)
demo-shots:
	$(VPY) scripts/polite.py -- $(VPY) scripts/demo_shots.py
