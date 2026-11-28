# Argo in your mail program (preview)

A clickable preview. It shows how Argo could look inside a mail program.

It is a mock-up. No real mail program is used. No model runs on the page.
The page plays back what happened in finished test runs.

## How to open it

Double-click `index.html`. It needs no server and no internet.

The page is one guided path. At each step one thing pulses. Click it to go on.

- Keyboard: `Tab` to the thing that pulses, then `Enter`. No other key moves the path.
- "Back": one step back. "Restart": back to the start.
- `index.html#step=7` opens step 7 directly.
- `index.html?check=1` runs a self-check of every step (the test uses it).

## The files

| file | what it is |
|---|---|
| `index.html` | the page: it only loads the three files below |
| `style.css` | the look |
| `app.js` | the path: all texts (`T`), the steps (`STEPS`), `stateAt(n)` and `render(state)` |
| `data.js` | the data. Made by a script. Do not edit by hand |

## Where every number comes from

Everything comes from `viewer/demo/data.js`. That file was built from the run logs in `runs/`.
The script `scripts/build_outlook_demo.py` copies a small part of it into `data.js` here.

- The two emails: `REQ-01479` (1 Oct) and `REQ-01655` (21 Oct), with their exact text and ship table.
- Argo's answers and the person's replies: the run "Model reads the notebook" (`ext1-v4a-r-full`).
- The note: the notebook entry `rule-REQ-01479` of that run, exact text.
- "Without a notebook": the answers of "Trained once" and of the calculator to `REQ-01655`.
- The week numbers on the retraining card: the run "Retrained weekly, with replay" (a run without a notebook).
- The scores on the last card: `scores.<version>.stream` (right answers and n), for six versions.
  The company, its emails and the person at the desk are simulated.

The letter around the ship ("Dear Rita, we can offer ...") is a fixed text of ours. The page says so.

Things the page does not claim, because the data does not show them:

- It does not say which note the model used. The log only says which notes were in the notebook.
- It does not say that one correction was enough. On the 20 emails where this rule decides,
  the model that reads its notebook was right on 2.

## How to rebuild data.js

```
python scripts/build_outlook_demo.py
```

The emails and versions are chosen in the small dict `PICK` at the top of the script.
The script stops with an error if the story of the page is not true in the data.
For example: Argo was not corrected on the first email, or the note was not in the notebook later.

## How to change the texts

All texts are in the object `T` at the top of `app.js`.
Words in curly brackets, like `{argoShip}`, are filled in from the data (see `V` in `app.js`).
Do not type a number or a ship name into a text. Use a placeholder.

## Tests

```
PYTHONPATH=src python -m pytest tests/test_demo_outlook.py -q
node scripts/outlook_steps.js
```
