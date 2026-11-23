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
