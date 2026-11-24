# The two generated files of the demo: what is in them

For whoever writes the page code. Written 23 Nov 2026 from the reports of the two builders. If this file and the generated files differ, the generated files are right: look into them with node.

```
node -e 'global.window={};require("./viewer/demo/data.js");const D=window.ARGO_DEMO;console.log(Object.keys(D))'
```

## `viewer/demo/mapdata.js` → `window.ARGO_MAP` (built by `make demo-map`)

- `w`: 408 columns. `h`: 493 rows. `step`: 0.25 (degrees per cell).
- `lon0`: -60, `lon1`: 42, `lat0`: -40, `lat1`: 62.
- `y_top`: 79.583033819. The Mercator y of latitude 62, in degrees.
- `land_runs`: about 3,100 whole numbers that add up to 408 × 493. Read the grid row by row. Row 0 is the north edge. Each row runs west to east. The runs take turns: **sea, land, sea, land, ...** The first run is sea and may be 0.

  ```js
  const land = new Uint8Array(w*h); let i = 0, isLand = 0;
  for (const n of runs) { if (isLand) land.fill(1, i, i + n); i += n; isLand ^= 1; }
  ```
  Cell index is `y*w + x`. 1 means land. The opened straits and rivers are already sea.
- `ports`: `{LOCODE: {cell: [x, y], dock: [x, y], label: [dx, dy], lat, lon}}`. x is the column, y is the row. `dock` is the sea cell where ships lie and where sea paths start and end. `label` is the offset of the name label in game pixels from the marker (right and down are positive). It comes from `configs/demo_ports.yaml`; after a change there run `make demo-map` again (a test compares the committed file with a fresh build).
- 39 ports. Aliaga (`TRALI`) and Nemrut Bay (`TRNEM`) have the **same cell and the same dock**.

Cell centre to longitude and latitude:
```
lon = lon0 + (x + 0.5)*step
yM  = y_top - (y + 0.5)*step
lat = (2*Math.atan(Math.exp(yM*Math.PI/180)) - Math.PI/2)*180/Math.PI
```
Back: `x = floor((lon - lon0)/step)`, `y = floor((y_top - mercY(lat))/step)` with `mercY(lat) = Math.log(Math.tan(Math.PI/4 + lat*Math.PI/360))*180/Math.PI`. Rows are equal steps in Mercator y, so a cell is a square on screen.

Moves for the sea paths: to the 8 neighbours, the target must be sea. A diagonal move from (x, y) to (x+dx, y+dy) is blocked only when **both** side cells, (x+dx, y) and (x, y+dy), are land.

## `viewer/demo/data.js` → `window.ARGO_DEMO` (built by `make demo`)

One line of JSON with sorted keys. Top-level keys: `decisions`, `events`, `facts`, `fleet`, `meta`, `notebook`, `paired`, `ports`, `quiz`, `requests`, `scores`, `systems`, `vessels`, `world2`, and from step 4 on `story` (its parts: `chapters`, `glossary`, `about`, `scores`, and `tour`: the short tour, one list of beats like a chapter).

Dates: times are `"2026-10-01T07:17:00Z"` (UTC). Day-only fields are `"YYYY-MM-DD"`.

- `meta`: `{world, world_name, n: 331, model, built_from: {config_hash}, stream: {first, last, weeks: 8}}`.
- `systems`: `{key: {name, internal, tag (text or null), extra (true/false), log (true/false), notebook (true/false)}}`. Keys: `calc`, `once`, `reads`, `filter`, `replay`, `noreplay` (these six have `log: true`), `both`, `base`, `ceiling` (scores only). Only `filter` has `extra: true`. Only `filter` and `reads` have `notebook: true`.
- `ports`: `{LOCODE: {name, lat, lon}}`, the 37 ports the stream uses. (`ARGO_MAP.ports` has all 39 with cells.)
- `vessels`: `{id: {name, size, built, scrubber, owner, from, until}}`, 22 ships. Ids start with `AB-` (Argo Bulk) or `LQ-` (Lindqvist). `owner` is "Argo Bulk" or "Lindqvist Bulk (acquired)". No nickname.
- `events`: a list sorted by date of `{key, label, date, day, week, public, source_id, title, text, effect}`. Keys: `closure`, `no_scrubber`, `acquisition`, `blacklist`, `ets`, `reopen`, `sale`. The silent one (`no_scrubber`) has `public: false` and no text. `effect` is one of `{port_closed: "EGALY"}`, `{port_open: "EGALY"}`, `{ships_join: true}`, `{customer_blocked: "Delta Fert"}`, `{ship_leaves: "AB-03"}`, `{}`.
- `requests[id]`: `{t, week, sender, subject, body, customer, cargo: {qty, commodity, load, discharge[], window: [first day, last day], freight (number or null), freight_type}, money_kind, table, automatic, correct}`.
  - `money_kind` is `"result"` (result after hire, USD, higher is better) or `"break_even"` (USD per tonne, lower is better).
  - a `table` row is `[line, ship id, free port LOCODE, free time, empty nm, spare days, tonnes, money]`.
  - `correct` is a ship id or `"NO_SHIP"`. **Never show it before Argo's answer.**
  - `automatic: true`: no ship can do it, the answer is given without a system.
  - The object keeps the order of the stream (331 emails, `REQ-01475` first).
- `fleet`: `{start: {ship: [port, free time]}, changes: [{at: request id, ship, port, free}]}`. To get the fleet at an email, start from `start` and apply all changes up to and including that email, in list order. `port: null` means the ship left the fleet. A ship that is free now has its free time equal to the email time.
- `decisions[system][request id]` for the six systems with a log: `{c, top3, reply: {ok, final, msg} or null, fired: [{filter, note}], removed: {ship id: [filter]}, no_ship}`.
  - `c` is the chosen ship id or `"NO_SHIP"`. Treat `c == "NO_SHIP"` as the decline. (`no_ship` is true only when a no-ship filter fired: closed port, blocked customer.)
  - `reply.msg` is the exact text of the person. `reply.final` is what the person took. `reply.ok` is true when the person accepted.
  - `fired` and `removed` exist only for `filter`: which filter fired from which notebook note, and which ships it removed.
- `notebook[system]` for `filter` and `reads`: a list of `{id, type, text, source, created, retired_at, replaces, seen_from, gone_from}`. `type` is `fact`, `rule` or `example`. **An entry is active at an email when the email is at or after `seen_from` and before `gone_from` in stream order** (null `gone_from` means until the end; null `seen_from` means never). Do not use the time stamps for this: a correction has the time stamp of its own email but counts only from the next one.
- `scores[system]` for all nine: `{stream: {n, right, top1, range: [lo, hi]}, by_week: {"1": {n, right, top1}, ...}, changes: {change key: {n, right}}, alarm, notebook_by_week, run: {run_id, system, git_commit, config_hash, model}}`. `top1` and ranges are in percent.
- `paired[id]`: `{a, b, n, diff, lo, hi, clear}` for `filter_vs_calc`, `reads_vs_calc`, `once_vs_calc`, `replay_vs_noreplay`. In points. `clear` is true when the range does not include 0.
- `world2`: `{name, world, n: 308, scores: {calc, filter, replay, noreplay}, paired: {filter_vs_calc, replay_vs_noreplay}}`.
- `facts`: `week6: {week, n, nonauto, <system>: {right, line_b}}`, `silent: {system, n, requests: [...]}`, `obey: {k, n}`, `fleet: {start, new, new_from, left: [{ship, name, day}]}`.
- `quiz`: 8 request ids.

Helpers in `src/argo/eval/demo.py` (Python): `right_of(right, n)` adds " (too few to trust)" when n is below 20; `active_at(notebook, rid, ids)`; `replay_fleet(fleet, ids)`; `episode_view(data, system, rid)`.
