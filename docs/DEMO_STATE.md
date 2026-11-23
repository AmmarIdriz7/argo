# Demo build: state

The night log of the build of "Argo Harbor" (`docs/plans/demo-map.md`). One line per step when it starts and when it ends, and every decision where the plan was silent or wrong. Times are local (PST).

## How it is built

- Started Mon 23 Nov 2026, 01:56, by Ammar ("run this") from the planning session.
- **Decision:** the build runs from the planning session, not from a new terminal. Opus agents build the steps one after another. The lead session checks every gate itself (`make check`, the gate of the step, the pictures) and makes the commits. Why: a session cannot open a second interactive session, and this way every gate is checked by someone who did not write the code.
- **Decision:** steps 1 and 2 are built at the same time by two agents (the plan allows it: the map builder can be given away). Only while no model job runs. From step 3 on, one agent at a time.
- **Decision:** the lead added the three Makefile targets and the `.gitignore` line in step 0, so the two agents do not both edit the Makefile.

## Laptop at the start (`scripts/polite.py --ready`, 01:56)

```
NO  memory: 4.8 GB free, need 8.0 GB (a model job and the demo build together)
NO  power: ON BATTERY, plug in the strong charger, battery 68%
OK  keep-awake: caffeinate is running
OK  model job: none running now
NOT READY
```

For Ammar: the demo build goes on anyway, it needs little memory. But the laptop is **on battery**. And these lines mean no model job should start yet.

## Steps

- 01:56 step 0 start.
- 02:00 step 0 done. `make check`: 320 passed. Plan, fonts, map source and `scripts/polite.py` committed.
- 01:59 step 1 (data builder) and step 2 (map builder) start, one Opus agent each, at the same time. No model job runs.
- 02:03 step 2 done (agent took 5 minutes). Gate checked by the lead: `tests/test_demo_map.py` 12 passed, `mapdata.js` is 12 kB, the picture of the mask looks like `world.png`, every port sits on its coast. Commit waits for step 1 (one `make check` for both).
  - Decision (corner rule): a diagonal move is blocked only when **both** side cells are land (the plan's words). The planning example blocked it when either was land.
  - Decision: "at most 4 cells" from port to dock is straight-line distance. In fact every dock is 0 or 1 cell from its port.
  - Decision: `mapdata.js` also holds `lat`, `lon` and the label offset per port. Port names come from `data.js`.
  - No port was moved. Unsure by a few km: Amsterdam, Riga, Abidjan. Aliaga and Nemrut Bay fall into the same cell, only their labels keep them apart.
  - The bottom edge of the map is latitude -39.97, not -40 (493 whole rows).
- 02:12 step 1 done (agent took 11 minutes). Gate checked by the lead: `make demo` writes `data.js` (0.91 MB), **all 276 checks of section 7.4 pass on the real runs, no number was changed**, two builds give the same bytes, full `make check` 342 passed. Lead also read the main numbers back from `data.js` with node: they equal the tables in section 7.4.
  - Decision: "active at an email" for a notebook entry is decided by **log order**, not by time stamps (`seen_from`, `gone_from`). A correction has the same time stamp as its own email but must not count for it (score before feedback).
  - Decision: notebook entries retired before the stream starts are left out.
  - Decision (lead): `meta.built_from` holds only the config hash, not a git commit. The commit of the builder would be old again after every commit. Each run still shows its own git commit.
  - Decision: `data.js` has one more key, `systems` (name, internal name, tag, extra, has a log, has a notebook). `money_kind` is `result` or `break_even`; the page writes the words.
  - Decision: the effect of an event on the map (port closed, ships join, ...) is written by hand in `configs/demo.yaml`, not read from the hidden `structured` field.
  - Over the aim: `demo.py` has 434 lines, `demo_map.py` 175. Together 609 lines before the story part (the aim was under 600 for all Python).
- 02:12 steps 1 and 2 committed.
