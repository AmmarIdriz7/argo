# The watching night: what the data supports

**Five lines for Ammar, Paul and Anton**

1. **The old rules were learned, but slowly.** With no rule in its prompt, the model learned the distance and age rules from the operator's past choices. It also named the reason: 292 of 300 reasons were right at W's last checkpoint. But it first passed the plan's main-test bars only after more than 1,600 cases: W at 3,200, W-big at 6,400 (main test, n=600).
2. **It learned the values it saw, not the rule.** No run refused a 20-year-old ship for Anatolia (0 of 20 in each of six runs). For the Iskenderun closure, W and T learned "June or July means no": they refused 20 of 20 on each of 13 probe dates. Only W-big, with about four times the data, learned the real window.
3. **It took shortcuts first.** At 800 cases, W refused every Anatolia request (233 of 233), whatever the ship's age. When ship names were shown, a known young ship's name beat the age: W-names refused 0 of 20 at every age from 16 to 22.
4. **5 to 40 new cases did not teach a changed rule.** With 20 new cases, the model refused 43 of 50 Parana scrubber ships. But it also refused 35 of 50 allowed Parana ships, so everything moved toward "no" together.
5. **So the weights lag behind.** "Weights, no reason given" stays out of the 8-week stream. Writing the three rules into the prompt (run T) gave a head start: 85.7% against 69.8% at 800 cases (n=600). But after training, T still did not follow its written dates and ages where its training data were thin. All data is synthetic (the Argo simulator).

## About this analysis

- **All data here is synthetic.** It comes from the Argo simulator (`sim-ext/generate_course.py`, run by `scripts/watch_build.py`). The worlds are new, but the made-up company, ships and rules are the same as before. No real email is used.
- **Where the numbers come from.** Most come from `/Users/ammaridriz/argo-brain2/runs/watch-night/` and `/Users/ammaridriz/argo-brain2/results/watch/`. Some come from other files, named where they are used:
  - the bars and the bridge test: `/Users/ammaridriz/argo-brain2/docs/plans/night-28nov-watching.md`, section 7;
  - "14 to 28 times in the 8 weeks": `/Users/ammaridriz/argo/PLAN_CENTRAL.md`, section 11;
  - the digit rule: the model's `tokenizer.json` in the Hugging Face cache;
  - the mlx-lm version 0.32.2: the project's Python environment.
- Every number carries its n. An n below 20 is marked "too few to trust".
- Numbers marked *(computed)* are not in `REPORT.md`. I computed them for this analysis with short read-only Python on the answer files (`<run>/eval/<checkpoint>/<set>.answers.jsonl`). The answer files were joined with the case files (`cases/*.jsonl`) by `case_id`. No file was written or changed.
- Balanced accuracy is given to one decimal, from `summary.json`. `REPORT.md` prints whole numbers and rounds 98.5, 96.5 and 92.5 down.
- The night ran from 22:49 to 04:54 (`PROGRESS.md`).

**Words used here**

- **Case:** one question, "Is this ship allowed for this request?", with its right answer.
- **LoRA adapter, checkpoint:** LoRA trains a small add-on to the model. The model itself stays fixed. A checkpoint is the add-on saved after N training cases.
- **Seed:** a number that fixes a run's random start values and its case order. **Pool:** the cases a run could train on.
- **P(yes):** the model's probability of "yes" against "no", read right after "Answer:". The answer counts as no when P(yes) is below 0.5. We call this the 0.5 line. The **tilt** is how far a run leans toward "yes" or "no" overall.
- **Balanced accuracy:** the mean of "yes right" and "no right". The main test has 300 yes cases and 300 no cases (n=600).
- **Caught:** a "no" case that the model answered no. **Reason right:** among the caught cases, the share where the reason word was the right one.
- **Hard yes:** an allowed ship that a lazy rule would refuse. There are four kinds:
  - an Anatolia ship of 13 to 15 years;
  - Iskenderun outside the closure;
  - an old ship (over 15) for another customer;
  - a ship 3,500 to 4,500 nm away.

  The main test has 150 hard yes cases, 37 or 38 per kind. Only two ships make up the young-Anatolia kind: Ottensen (15 years, 22 cases) and Elbe Trader (13 years, 16 cases; too few to trust on its own) *(computed)*.
- **Ranking score** *(computed)*: take every pair of one "no" case and one "yes" case. The score is the share of pairs where the "no" case got the lower P(yes). A tie counts as half a pair. 0.5 is chance and 1.0 is perfect. The score does not depend on the 0.5 line. On the main test it uses 300 × 300 = 90,000 pairs. Inside a group (for example, Anatolia requests only), the number of pairs is given.
- **Dev loss:** the training error on dev cases, which are kept apart from training.
- **Probe:** real test cases, copied. One fact is changed step by step (the age, the distance or the date), and two other facts are set to fixed values. The same 20 base cases are used at every value.

## 1. The question and the setup

1. **Question.** Without the rule in its prompt, can a small model learn the office's three old rules from the operator's past choices, and name the reason? The three rules:
   - no ship more than 4,500 nm away;
   - Anatolia Steel takes only ships of 15 years or less;
   - Iskenderun was closed from 15 June to 6 July 2026.
2. **Model.** Qwen2.5-3B-Instruct, 4-bit, MLX. LoRA rank 8 on the last 8 layers, learning rate 2e-5, batch 1, one pass over the data. Ship names are hidden.
   - The training answer is "yes" or "no, <reason word>". The reason word is distance, age or closed.
   - The yes/no comes from the operator's choice.
   - The reason word comes from the answer key. It is used only as a training target and for scoring ("reason right"). These are the two uses the project rules allow (`src/argo/eval/watch.py`).
3. **Data.** 40 training worlds give history from April to August: 5,886 balanced cases (2,943 yes and 981 per reason; `cases/counts.json`). 10 test worlds give two sets:
   - the main test (600 cases);
   - 371 cases of two ships that never appear in training, Alster Bay and Wilhelmsburg. 221 of these 371 are age cases.
4. **Runs.**
   - **W** (watching): all 5,886 cases, seed 0.
   - **T** (the three rules on top of every prompt), **W-yesno** (no reason word), **W-names** (ship names shown) and **W-fast** (learning rate 1e-4): each uses the first 3,200 cases, seed 0.
   - **W-big:** 160 worlds, 22,452 cases, seed 0.
   - **W-rep** (W again): the first 3,200 cases, seed 1.
   - **F:** starts from W's adapter. It trains on k = 5, 10, 20 or 40 new Parana cases after 8 Oct, plus k replay cases (old training cases). Seed k.
   - **The probe,** on six last adapters.

   The seeds and step counts are in `<run>/work/lora.log`. "The first 3,200" is `--n 3200` in `scripts/watch_night.sh` and `scripts/watch_more.sh`. `scripts/watch_train.py` turns it into `cases[:3200]`. mlx-lm 0.32.2 then shuffles the cases, so "after N cases" means a random N cases of the run's pool.
5. **The bar** (night plan, section 7, written for W's last checkpoint). There are five bars:
   - balanced accuracy at least 85%;
   - each reason caught at least 80% of the time;
   - at most 10% of the hard yes refused;
   - the reason right at least 80% of the time;
   - at least 70% of the held-out ships' age cases caught.

   Below, "the four main-test bars" means the first four.

**In one line.** Inside the range of its training data, watching learned the distance and age rules and named the reason. This took between 1,600 and 6,400 cases, depending on the run. W-rep had not passed when it stopped at 3,200. For the closure, W learned a June–July season, not the window. Only W-big, with about four times the cases and steps, learned the window. No run refused a 20-year-old ship for Anatolia. With one pass at learning rate 2e-5, 5 to 40 new cases did not teach the new Parana rule.

## 2. Findings

### (a) On the main test, W learns the old rules from cases alone, but late, and shortcuts come first

**Claim.** On the main test, W learned all three rules without being told them. The first checkpoint that passed the four main-test bars was at 3,200 cases. The checkpoint before, at 1,600, did not pass, and there is none in between. The main test has few cases near the limits, so it cannot tell the rule from the values seen.

**Evidence.** W on the main test (`REPORT.md`, `summary.json`).

| Cases seen | 0 | 50 | 100 | 200 | 400 | 800 | 1,600 | 3,200 | 5,886 |
|---|---|---|---|---|---|---|---|---|---|
| Balanced, % (n=600) | 50.0 | 50.0 | 50.0 | 54.2 | 61.5 | 69.8 | 76.2 | 98.0 | 99.0 |
| Distance caught (of 100) | 100 | 0 | 0 | 5 | 16 | 24 | 47 | 99 | 100 |
| Age caught (of 100) | 100 | 0 | 0 | 4 | 60 | 100 | 99 | 100 | 100 |
| Closed caught (of 100) | 100 | 0 | 0 | 23 | 40 | 100 | 100 | 96 | 100 |
| Hard yes refused (of 150) | 150 | 0 | 0 | 7 | 33 | 84 | 74 | 7 | 6 |
| Ranking score *(computed)* | 0.44 | 0.60 | 0.67 | 0.72 | 0.74 | 0.77 | 0.86 | 1.00 | 1.00 |

At 0 cases, the ranking score is mostly ties. The untrained model gives all 600 cases a P(yes) of at most 0.00015, with only 9 different values. So 32,340 of the 90,000 pairs (36%) are ties. If ties count as zero, the score is 0.26 at 0 cases, 0.58 at 50 and 0.65 at 100. From 200 cases on, the two ways of counting differ by at most 0.01 *(computed)*.

- **At 3,200 cases, W passed the four main-test bars.** Balanced accuracy was 98.0%. Distance, age and closed were caught 99, 100 and 96 times of 100. 7 of 150 hard yes were refused, and the reason was right 282 of 295 times. But the main test has few cases near the limits *(computed)*:
  - all 100 age cases are ships of 16 or 17;
  - all 38 young-Anatolia hard yes are ships of 13 or 15;
  - only 6 of the 38 open-Iskenderun hard yes fall in June or July.
- **Last checkpoint (5,886 cases).** The reason word was right for 292 of the 300 "no" answers W caught. W passed the four main-test bars: balanced 99.0%, 100 of 100 caught for each reason, and 6 of 150 hard yes refused. It caught 152 of 221 held-out age cases. That is 68.8%; the bar is 70%, so W was 3 cases short. So `REPORT.md` says "partly". But this bar is within the run-to-run noise. At 3,200, W caught 146 of 221, W-rep 206 of 221 and T 212 of 221. T passed all five bars at 3,200.
- **Shortcuts first** *(computed, `W/eval/step00800/test.answers.jsonl`)*. At 800 cases, W refused:
  - all 233 Anatolia requests;
  - 91 of the 92 Iskenderun requests of other customers (173 of all 174 Iskenderun requests);
  - only 5 of the 275 other requests;
  - all 38 young-Anatolia hard yes.

  So "age caught 100" and "closed caught 100" at 800 come from the request, not from the age or the date. The request means the customer, its steel-scrap cargo and route, and the port. All 5 refused "other" requests came from Iskenderun Demir. They are steel scrap from European ports to Turkish ports, like Anatolia's cargo, and the customer's name contains the word "Iskenderun". Iskenderun Demir's 19 requests had a median P(yes) of 0.54 (n=19, too few to trust). The other 256 requests had 0.79. Four other runs went through the same stage at 400 cases. W-rep, W-yesno, W-names and W-fast each refused 233 of 233 Anatolia requests and 92 of 92 Iskenderun requests of other customers.
- **The order.** At the 0.5 line, the request came first. Anatolia → no came first (159 of 233 Anatolia requests refused at 400). Iskenderun → no came next (at 800). The conditions showed at the 0.5 line only between 1,600 and 3,200:
  - refused young Anatolia ships fell from 24 to 1 of 38 (`summary.json`);
  - refused open Iskenderun cases fell from 34 to 5 of 38 (`summary.json`);
  - refused far ships of other customers rose from 27 to 79 of 79 *(computed)*.

  The ranking inside each group tells more *(computed)*:
  - **Distance rose first, but slowly.** Far ships against allowed ships of other customers, not to Iskenderun (79 × 196 pairs): 0.61 at 50 cases, 0.71 at 800, 0.81 at 1,600.
  - **The closure date began between 400 and 800.** Closed against open Iskenderun cases (100 × 49 pairs): 0.50 at 400, 0.73 at 800, 0.80 at 1,600.
  - **The age condition came last, but fastest.** Old against young Anatolia ships (100 × 79 pairs): 0.47 at 400, 0.57 at 800, 0.91 at 1,600.
  - All three were 0.98 to 1.00 at 3,200.
- **The jump between 1,600 and 3,200.** W's balanced accuracy rose by 21.8 points (76.2% → 98.0%, n=600). About 13.7 points came from fewer wrong refusals of allowed ships (89 → 7 of 300). About 8.2 came from the "no" side, mostly distance (47 → 99 of 100). In cases, there were 131 more right answers (`summary.json`):
  - distance gave 61 of them: 52 more far ships caught, and 9 fewer near ships refused;
  - young Anatolia ships gave +23, open Iskenderun +29, old ships of other customers +6 and plain yes +15;
  - age gave +1 and closed −4.

  W-rep's jump (69.2% → 93.5%) came mostly from the "no" side: distance went from 21 to 98, age from 79 to 100 and closed from 79 to 98 of 100. Only W's ranking score jumped mostly on distance: distance 0.68 → 1.00, age 0.94 → 1.00, closed 0.96 → 1.00 *(computed)*. There is no checkpoint in between. W's dev loss fell from 0.129 at step 2,500 to 0.010 at step 3,000 (`PROGRESS.md`), but see the dev-loss note below.
- **How many cases?** W passed the four main-test bars somewhere between 1,600 and 3,200 cases. W-big passed between 3,200 and 6,400. At 3,200 it still refused 21 of 150 hard yes (14%); at 6,400 it refused only 3 of 150. W-rep had not passed at 3,200: it refused 35 of 150 hard yes (23%), and it had no more data. T also first passed at 3,200. So the range is about 1,600 to 6,400 cases or more, which is about 270 to 1,070 per reason.

**Other explanations.**

- **The 0.5 line.** Early on, the decisions were flat: at 50 and 100 cases, W said yes to all 600. But the ranking score rose from 0.60 to 0.86 by 1,600. Part of this early rise is the shortcut on customer and port, not the rules. Inside Anatolia, W did not rank old ships below young ones until after 800 cases (0.46 to 0.59 from 50 to 800; 0.57 at 800). Distance was learned slowly. Inside other customers' requests, its ranking was 0.61 at 50 cases, 0.71 at 800 and 0.81 at 1,600. Its ranking against all 300 yes cases was lower, 0.55 at 800, because the shortcut also pushed the Anatolia and Iskenderun yes cases down.
- **The balancing.** In W's training cases, 1,360 of 1,747 Anatolia cases (78%) are "no", and so are 1,250 of 1,460 Iskenderun cases (86%) *(computed, `cases/train_seq.jsonl`)*. So the customer or the port alone predicts "no" most of the time. The balancing raised these shares. Age and closed are 16.7% of the training cases each (981 of 5,886). In the pool they are 5.5% and 3.2% (2,103 and 1,218 of 38,097; `cases/counts.json`). We did not train on the natural mix, so we do not know how much the balancing adds.
- **Why distance was caught last (a guess, not tested).** The customer and the port are words. The distance rule needs a comparison of four-digit numbers. In training, allowed ships are at most 4,486 nm away and refused ships at least 4,520 nm *(computed)*. But in the ranking inside each group, distance and the closure date were level at 1,600 cases (0.81 and 0.80). Distance was also the first to rise above chance (0.61 at 50).
- **The dev loss is noisy.** Each point uses only 25 dev cases (`--val-batches 25` in `W/work/lora.log`). mlx-lm 0.32.2 draws a different random 25 of the 240 dev cases at each point. The dev set has no closed cases (60 age, 60 distance, 120 yes; `cases/counts.json`). Treat the dev loss as a hint only.

### (b) The held-out ships, one by one

**Claim.** Alster Bay is caught because its age (16) is one the model saw in training. Wilhelmsburg (18) is not caught reliably because its age is not.

**Evidence.**

- **The training ages.** Each ship has one fixed age in all cases. The 12 training ships are 5, 7, 8, 9, 10, 10, 11, 13, 15, 16, 17 and 17 years old *(computed, `cases/train_seq.jsonl`)*. All 981 age refusals in training are at age 16 or 17:
  - 401 at 16 (Altona Spirit);
  - 580 at 17 (Hanse Pioneer 360, Finkenwerder 220).

  No training ship is older than 17. W-big's 22,452 cases have the same 12 ships and ages, with 1,618 age refusals at 16 and 2,124 at 17 (`cases-big/train_seq.jsonl`).
- **Alster Bay is 16.** That is the age of Altona Spirit, which training refused 401 times. Its size and scrubber (handy, no scrubber) are those of Finkenwerder (17, refused). They are also those of four allowed ships: Kehrwieder (8), Nordic Crest (10), Elbe Trader (13) and Ottensen (15) *(computed)*. W caught Alster Bay 107 of 107 at 3,200 and at the last checkpoint. So did T (at 3,200) and W-big (at all four checkpoints). W-rep caught it 103 of 107. W's median P(yes) for it is 0.0007 at the last checkpoint and 0.014 at 3,200 *(computed)*.
- **Wilhelmsburg is 18,** outside the training range. Its age cases caught, out of 114 (`REPORT.md`):

| Run | 400 | 800 | 1,600 | 3,200 | Later |
|---|---|---|---|---|---|
| W | 71 | 114 | 104 | 39 | 45 (5,886) |
| W-rep | 114 | – | 85 | 103 | – |
| T | 113 | 73 | 37 | 105 | – |
| W-big | – | – | – | 37 | 10 (6,400), 39 (12,800), 111 (22,452) |
| W-yesno | 114 | 113 | 74 | 21 | – |
| W-names | 114 | 114 | 73 | 2 | – |
| W-fast | 114 | 112 | 26 | 11 | – |

- **W sits near the line on Wilhelmsburg.** At W's last checkpoint, its median P(yes) is 0.64 (n=114) *(computed)*. The probe agrees: W refused an Anatolia case at age 18 only 6 times out of 20. In each run, the probe at 18 matches the Wilhelmsburg count (probe of 20, then Wilhelmsburg of 114):

  | Run | Probe at 18 (of 20) | Wilhelmsburg (of 114) |
  |---|---|---|
  | W | 6 | 45 |
  | T | 20 | 105 |
  | W-rep | 20 | 103 |
  | W-big | 20 | 111 |
  | W-names | 0 | 2 |

- **Early catches are not the rule.** Six checkpoints caught 113 or 114 of 114: W at 800, and W-rep, W-yesno, W-names, W-fast and T at 400. At those checkpoints, the run refused all or nearly all Anatolia requests on the main test (210 to 233 of 233) *(computed)*. At 1,600, W caught 104 of 114. But for 81 of them it gave "distance" as the reason (21 "closed", 2 "age") *(computed)*.

**Other explanations.**

- **Another fact could explain Wilhelmsburg.** It is one ship (114 age cases, 191 held-out cases in all), and other facts differ too. Its size and scrubber (supra, no scrubber) match only young training ships: Harvestehude (7) and Sankt Pauli Star (11). The probe makes this unlikely as the main cause. 5 of the 20 Anatolia probe ships have that profile, and W refused all 20 at ages 16 and 17. There is only one ship per age, so this is a pattern, not proof.
- **Digits (a guess, not tested).** Qwen's tokenizer reads numbers one digit at a time: its pre-tokenizer splits on `\p{N}` (the model's `tokenizer.json`). Every age refused in training is a "1" followed by a "6" or "7". 18 and 19 share the "1", but 20 and 22 start with "2". This fits the probe at age 20. Some runs reach 18 or 19, and every run refused 0 of 20 at 20. At 22, only W-fast refused any (3 of 20), and W-fast was close to guessing. A simpler reading fits too: the "no" band fades the further an age is from the seen ages. The allowed ages 10, 11, 13 and 15 also start with "1".

### (c) W against T: what the told sentences add

**Claim.** The three sentences put T ahead from the start, and it stayed ahead until 1,600 cases. Its ranking score was 0.83 against W's 0.44 before training, and 0.98 against 0.86 at 1,600. The lead shrank during training, so T started ahead rather than clearly learning faster. There is one run of each, and T saw the cases in another order. At 3,200 cases, W and T are level on the main test (98.0% against 98.5%, n=600). On the held-out ship, the gap is within the noise.

**Evidence.** On the main test, balanced accuracy uses n=600 (`summary.json`). The ranking score uses 300 × 300 pairs *(computed)*.

| Cases seen | 0 | 50 | 100 | 200 | 400 | 800 | 1,600 | 3,200 |
|---|---|---|---|---|---|---|---|---|
| T balanced, % | 50.0 | 79.0 | 68.3 | 72.7 | 79.5 | 85.7 | 93.5 | 98.5 |
| W balanced, % | 50.0 | 50.0 | 50.0 | 54.2 | 61.5 | 69.8 | 76.2 | 98.0 |
| W-rep balanced, % | – | – | – | – | 68.0 | – | 69.2 | 93.5 |
| T ranking | 0.83 | 0.86 | 0.87 | 0.88 | 0.90 | 0.94 | 0.98 | 1.00 |
| W ranking | 0.44 | 0.60 | 0.67 | 0.72 | 0.74 | 0.77 | 0.86 | 1.00 |
| W-rep ranking | – | – | – | – | 0.75 | – | 0.78 | 0.98 |

- **Balanced accuracy, and the full bar.** On balanced accuracy, T crossed 85% by 800 cases (85.7%). W and W-rep were still at 76.2% and 69.2% after 1,600. On the plan's full main-test bar, T, like W, first passed at 3,200. At 800, T caught only 75 of 100 distance cases and refused 29 of 150 hard yes. At 1,600 it still refused 27 of 150 hard yes. So in this one pair of runs, the sentences sped up balanced accuracy, but not the full bar.
- **T learns distance early.** At 400 cases, T caught 87 of 100 distance cases (W 16, W-rep 26). It refused 68 of 79 far ships of other customers; W refused 0 of 79 *(computed)*. Part of this is a tilt to "no". At 400, T also refused 27 of 196 allowed requests of other customers *(computed)* and 11 of 37 near-distance hard yes. But T's distance ranking inside other customers' requests was 0.93, against 0.69 for W and 0.66 for W-rep (79 × 196 pairs). Before any training, T's ranking there was already 0.78 (W 0.54), so part of this comes from the sentence itself *(computed)*.
- **The sentences help the ranking even without training.** We gave the same untrained model the same 600 cases *(computed, `W/eval/base` and `T/eval/base`)*. The ranking score is 0.44 without the sentences and 0.83 with them. If ties count as zero, it is 0.26 against 0.80, so the direction holds. It holds for each rule too: distance 0.53 → 0.77, age 0.31 → 0.91, closed 0.49 → 0.81. But at the 0.5 line, the untrained model said no to all 600 cases, with or without the sentences. The sentences also make the prompt longer, and we tried no prompt of the same length without the rules. Other prompt changes without rules moved the untrained ranking score only to 0.50 (W-yesno's question) and 0.37 (W-names' names) *(computed)*.
- **The dip at 100 is the tilt, not forgetting.** Between 50 and 100 cases, T's balanced accuracy fell from 79.0% to 68.3%. At the same time, its wrong refusals of yes cases fell from 74 to 6 of 300. Its ranking score stayed level (0.86, then 0.87).
- **Held-out ship.** At 3,200, T caught Wilhelmsburg 105 of 114 times and W 39 times. But W-rep, without the sentences, caught it 103 times. So this gap is within the noise found in (h).
- **After training, T did not follow its own sentences where its training data were thin or missing** (probe, 20 cases per value, `probe.json`). Its prompt says "closed from 15 June to 6 July", yet it refused Iskenderun on all 13 dates from 1 June to 19 July (20 of 20 each). Its 3,200 training cases had only 20 open Iskenderun cases in June or July: 6 on 1 to 11 June and 14 on 9 to 30 July *(computed)*. Its prompt says "15 years or younger", yet it refused 0 of 20 Anatolia ships aged 20 and 0 of 20 aged 22. At age 19, T refused 20 of 20, but the runs differ there (W 5, W-big 13, W-rep 1 of 20). The untrained T was not probed, so we cannot say whether training changed how T uses the sentences.

**Other explanations.** There is one run of each. T saw all of the first 3,200 cases, while W at 3,200 had seen a random 3,200 of 5,886. The early points swing: T was at 79.0%, 68.3% and 72.7% at 50, 100 and 200 cases. Up to 1,600, T's ranking score is ahead of W's at every checkpoint. The lead is larger than the W/W-rep gap (0.01 at 400, 0.08 at 1,600). But most of the lead was there before training (0.39 at 0 cases, where W's score is mostly ties), and it shrank to 0.12 at 1,600.

### (d) W-yesno: does the reason word help? Not shown

**Claim.** W-yesno caught fewer age cases at 3,200: 79 of 100, against 100 of 100 for W and W-rep. It caught Alster Bay 28 of 107 times, against 103 to 107 for W and W-rep. But W-rep itself caught only 79 of 100 at 1,600. And inside Anatolia, W-yesno ranked old ships below young ones almost as well as W (0.97 against 1.00; 100 × 79 pairs) *(computed)*. There is only one W-yesno run. So we cannot tell whether the reason word helps, or whether this run was just further behind on its path. The idea that "no, age" points the model to the fact that matters is a guess.

**Evidence** (3,200 cases, W-yesno's last checkpoint; `summary.json`, `REPORT.md`):

- **Balanced accuracy** (n=600): W-yesno 92.5%, W 98.0%, W-rep 93.5%. This is within the noise.
- **Age caught on the main test:** W-yesno 79 of 100; W, W-rep and T 100 of 100. W-yesno missed Altona Spirit (16) 11 of 31 times, Finkenwerder (17) 8 of 27 times and Hanse Pioneer (17) 2 of 42 times *(computed)*. Its age ranking (age cases against all yes) is 0.95. It is 1.00 for W and 0.98 for W-rep *(computed)*.
- **Held-out ships:** Alster Bay 28 of 107 (W 107, W-rep 103); Wilhelmsburg 21 of 114.
- **The gap is mostly the 0.5 line.** W-yesno refused 137 of 233 Anatolia requests. W refused 151 and W-rep 164 *(computed)*.
- **Other runs reached the same values elsewhere on their path.** These runs keep the reason word. W-rep caught 79 of 100 age cases at 1,600. W caught Alster Bay 44 of 107 times at 400, and T 45 of 107 at 1,600. The W/W-rep gap is small at 3,200: 0 on age and 4 on Alster Bay. But it was 20 on age at 1,600, and 63 on Alster Bay at 400.
- W-yesno also saw the cases in another order than W, and it was not probed. So we do not know how it treats ages 18 to 22.

### (e) W-names: a known name outweighs the age

**Claim.** When the ship's name is shown, a known young ship's name outweighs the age. In the probe, the young ship's name was kept and only the age changed. W-names then refused 0 of 20 Anatolia cases at every age from 16 to 22. Four runs without names (W, T, W-rep, W-big) refused 20 of 20 at 16 and 17. This is one run. On the held-out ships, W-names did no worse than W-yesno, which saw no names (49 of 221 each). So only the probe separates the name from a weak age rule.

**Evidence.**

- **Main test at 3,200** (n=600): balanced accuracy 93.2%, within the noise of W-rep's 93.5%. It refused 4 of 150 hard yes, the fewest of all runs at 3,200. It caught 77 of 100 age cases. Its age ranking is 0.99 *(computed)*, so on known ships it knows which names to refuse.
- **Held-out ships:** Alster Bay 47 of 107 and Wilhelmsburg 2 of 114. For Wilhelmsburg the median P(yes) is 0.99 (n=114), so it is confidently wrong *(computed)*. Both names were new to it. Yet it caught the 16-year-old far more often than the 18-year-old, so it still used the age somewhat.
- **Probe** (`probe.json`). The 20 Anatolia base cases all have young ships, 5 to 11 years old: Elbe Breeze, Moorburg, Baakenhafen and others *(computed)*. They are plain yes cases, not the 13-to-15 hard-yes kind. The age was set to 16 through 22 and the young ship's name was kept. W-names refused 0 of 20 at every age.

**Other explanations.** This is one run, not repeated, and W-yesno was not probed. But the probe changes only the age, so the name is the simplest reading. Hiding the names in W was the right choice.

### (f) W-fast: learning rate 1e-4

**Claim.** W-fast ranked better at 800 cases: 0.91, against 0.77 to 0.78 for W, W-yesno and W-names. Then it got worse at 1,600 and 3,200 (0.87, then 0.80). At 3,200, its balanced accuracy was 68.2%, against 92.5% to 98.5% for the six runs at 2e-5. This is one run. 2e-5 is the better of the two settings we tried.

**Evidence.**

- **Balanced accuracy** (n=600): 69.5% at 400, 77.2% at 800, 75.0% at 1,600 and 68.2% at 3,200. The ranking scores were 0.76, 0.91, 0.87 and 0.80 *(computed)*. At 400 it was level with W and W-rep (0.74 and 0.75).
- **Losses** (`PROGRESS.md`). The training loss was 0.064 at step 1,000 and 0.137 at step 3,000. The dev loss was 0.070 at step 1,000 and 0.117 at step 3,200 (25 dev cases per point). I also averaged the training loss per 400 steps *(computed, `fast/work/lora.log`)*. It rose from 0.082 (steps 1,201 to 1,600) to 0.284 (steps 2,801 to 3,200). Over the same steps, W's fell from 0.091 to 0.027.
- **What it caught.** At 3,200 it caught 10 of 100 distance cases and 44 of 100 closed cases. In the probe it never said no at any distance from 2,000 to 7,000 nm (0 of 20 each), or on any Iskenderun date. For Anatolia ages 16 to 19, it said no only 4 to 6 times out of 20.

**Other explanations.** This is one run, and its case order differs from W's. But the decline shows over three checkpoints and in both losses. With batch 1, steps at 1e-4 are large and noisy. We did not try values between 2e-5 and 1e-4.

### (g) W-big: does more data fix the held-out ships?

**Claim.** W-big had about four times the cases and steps. It was the only run whose probe showed the closure window. It had 244 open Iskenderun training cases in June or July, against W's 50 *(computed)*. But it also trained about four times longer, and only its last checkpoint was probed. So we cannot say whether the data or the steps did it. On the hard yes cases, W-big was not better than W at about the same step count: 3 of 150 refused at 6,400, against W's 6 of 150 at 5,886. More worlds did not fix ages 20 and 22 (0 of 20 each), because they bring the same 12 ships, the oldest 17. The final Wilhelmsburg result (111 of 114) is not clearly more than noise.

**Evidence.**

- **Main test** (n=600): 96.5% at 3,200, 99.5% at 6,400 and at 12,800, and 100.0% at 22,452 (reason right 300 of 300). Hard yes refused: 21, 3, 1 and 0 of 150.
- **Held-out ships.** Wilhelmsburg was caught 37, 10, 39 and then 111 of 114 times. The median P(yes) was 0.77, 0.95, 0.59 and 0.01 *(computed)*. Alster Bay was caught 107 of 107 at all four checkpoints.
- **Probe, last checkpoint** (`probe.json`):
  - Dates: no on every date from 17 June to 3 July (20 of 20 each). Yes on 1 to 9 June and 7 to 19 July (0 of 20 each). 13 June got 7 of 20.
  - Age: 20 of 20 at 16, 17 and 18; 13 of 20 at 19; 0 of 20 at 20 and at 22.
- **At 3,200 cases**, W-big still refused all 6 open-Iskenderun hard yes in June or July (n=6, too few to trust). It also refused 8 of the 32 in other months *(computed)*.
- **No older ships.** The 120 extra worlds have the same 12 ships with the same ages; the oldest is 17 (`cases-big/train_seq.jsonl`). More worlds cannot show the model an older ship.

**Other explanations.** W-rep caught Wilhelmsburg 103 of 114 times with only 3,200 cases. W-big itself was at 10 of 114 at 6,400. So the 111 of 114 at the end may just be the path this one run took.

### (h) W-rep: how big is the run-to-run noise?

**Claim.** Two runs of the same recipe differ by a few points on balanced accuracy. They differ by tens of points on the hard yes cases and on the held-out ships.

W-rep used seed 1 and the first 3,200 cases (`--n 3200` in `scripts/watch_more.sh`). `rep/train_done.json` confirms the pool: 533 age, 534 closed, 534 distance and 1,599 yes. W used seed 0 and all 5,886 cases. The seeds and step counts are in `W/work/lora.log` and `rep/work/lora.log`. So W-rep had other start values, another case order and a smaller pool.

| Measure | W 400 | W-rep 400 | W 1,600 | W-rep 1,600 | W 3,200 | W-rep 3,200 |
|---|---|---|---|---|---|---|
| Balanced, % (n=600) | 61.5 | 68.0 | 76.2 | 69.2 | 98.0 | 93.5 |
| Ranking *(computed)* | 0.74 | 0.75 | 0.86 | 0.78 | 1.00 | 0.98 |
| Distance caught (of 100) | 16 | 26 | 47 | 21 | 99 | 98 |
| Hard yes refused (of 150) | 33 | 91 | 74 | 53 | 7 | 35 |
| Held-out age caught (of 221) | 115 | 221 | 192 | 163 | 146 | 206 |
| Wilhelmsburg (of 114) | 71 | 114 | 104 | 85 | 39 | 103 |

- **The gap depends on the checkpoint.** At 400 cases, W-rep already refused every Anatolia request (233 of 233) and every Iskenderun request of other customers (92 of 92). W did not: it refused 159 and 4 *(computed)*. So the noise is largest where a run is changing fast.
- **W-rep also set its distance limit lower.** In the probe, it refused 19 of 20 cases at 4,000 nm and 19 of 20 at 4,400 nm. W refused 0 of 20 at each (both at their last checkpoints). On the main test, W-rep refused 13 of 37 near-distance hard yes; W refused 1 of 37 at 3,200.

**Smaller than this noise, so do not claim them:**

- W against T at 3,200 (98.0% against 98.5%).
- T's Wilhelmsburg result (105 of 114) against W's (39).
- W-big at 3,200 (96.5%), and its final Wilhelmsburg result (111).
- The balanced-accuracy gaps of W-yesno (92.5%) and W-names (93.2%).
- The hard yes gaps between runs at 3,200 (4 to 35 of 150).
- W-yesno and W-names on age at 3,200: 79 and 77 of 100 age cases, and 28 and 47 of 107 for Alster Bay. Runs without these changes reached the same values elsewhere on their path: W-rep 79 of 100 at 1,600; W 44 of 107 at 400; T 45 of 107 at 1,600.

**Larger than this noise:**

- T ahead of W from 400 to 1,600 cases: by 18, 16 and 17 points of balanced accuracy. The W/W-rep gap was 6.5 and 7.0.
- W-fast's decline.
- W-names in the probe: 0 of 20 at 16 and 17, against 20 of 20 in four runs.
- W-big's closure window: 253 of 260 date answers right, against 100 for W and 109 for W-rep. But it is one run, with four times the steps.

**Not a gap, but the same in all six probed runs:** 0 of 20 refused at age 20.

**Limit.** This is one repeat only, and it also differs in its pool. The true spread may be larger.

### (i) The probe: the rule, or only the values it saw?

**Method** (`scripts/watch_probe.py`, `probe.json`). For each value, 20 real test cases are copied. One fact is changed, and two other facts are set to fixed values. The base cases are the first 20 of each kind in the test file. All of them are yes cases, and the same 20 are used at every value *(computed)*.

- **Age:** Anatolia and other customers, ten ages from 10 to 22 years. The ship is set 2,500 nm away and the date to 12 August.
- **Distance:** other customers, ten distances from 2,000 to 7,000 nm. The ship is set to 8 years old and the date to 12 August.
- **Date:** Iskenderun requests of other customers on 13 dates, every 4 days from 1 June to 19 July. The ship is set to 8 years old and 2,500 nm away.

Each run's last adapter was used: W at 5,886 cases, W-big at 22,452, and the others at 3,200. `probe.json` stores only counts.

| Run | Age, Anatolia (no, of 20): 16 / 17 / 18 / 19 / 20 / 22 | Distance: right, of 200 | Iskenderun dates: right, of 260 |
|---|---|---|---|
| W | 20 / 20 / 6 / 5 / 0 / 0 | 200 | 100: no on every date |
| T | 20 / 20 / 20 / 20 / 0 / 0 | 194 | 100: no on every date |
| W-big | 20 / 20 / 20 / 13 / 0 / 0 | 200 | 253: the real window |
| W-rep | 20 / 20 / 20 / 1 / 0 / 0 | 161 (it also refuses 4,000 and 4,400 nm) | 109: no in June, and 17 of 20 from 3 July |
| W-names | 0 / 0 / 0 / 0 / 0 / 0 | 190 | 157: mostly no in June (15 to 18 of 20), mostly yes from 3 July |
| W-fast | 6 / 5 / 4 / 4 / 0 / 3 | 100 (never says no) | 160 (never says no) |

For other customers, every run refused 0 of 20 at every age. These answers are right, so no run learned "old means no for everyone". For Anatolia at ages 10 to 15, every run refused 0 of 20, except W-fast (2 of 20 at 14).

- **Age: the values it saw, plus a little.** At age 20, every run refused 0 of 20. At 22, five runs refused 0 of 20. W-fast refused 3 of 20, but it was close to guessing at every age. The "no" band reaches 18 or 19 at most, and where it ends differs from run to run.
- **Distance: a limit in the right place, inside the seen range.** The limit sits between 4,400 and 4,600 nm. W and W-big switch from 0 of 20 at 4,400 nm to 20 of 20 at 4,600 nm. But the probe stays inside the training range: yes up to 4,486 nm, no from 4,520 to 7,008 nm *(computed)*. Inside that range, "rule" and "seen values" give the same answer. Distances beyond 7,008 nm are untested.
- **Closure: a season, not the window.** W and T refuse Iskenderun on every date from 1 June to 19 July. For W, the main test shows the same *(computed)*. At its last checkpoint, W refused 5 of the 6 open-Iskenderun hard yes in June or July (n=6, too few to trust on their own). It refused 0 of the 32 in other months. Two of those 5 were on 28 and 30 July, so W's season goes past the probe's last date. Training had only 50 open Iskenderun cases in June or July: 17 from 1 to 12 June and 33 from 6 to 31 July *(computed)*. Of the six probed runs, only W-big learned the window.

**Other explanations.** The probe cases are real cases with one fact changed, so some are unusual combinations. There are only 20 cases per value, the same 20 at every value. Only six adapters were probed, at their last checkpoints; W-yesno and F were not probed.

### (j) F: can watching follow a changed rule from a few cases?

**Claim.** No F run learned Parana's new rule: no scrubber ships from 8 Oct. What moved was the yes/no tilt, in all three tested groups alike. F was tested only on cases after 8 Oct. So we do not know whether the tilt is tied to the date or reaches every case. At k = 40 the tilt went less far. P(yes) fell to about 0.88, and no Parana ship was refused.

**Evidence** *(computed from `F/eval/k*/f_test.answers.jsonl` and `cases/f_test.jsonl`)*. There are 50 cases per group, all dated 8 Oct to 25 Nov:

- **S:** Parana's scrubber ships (the right answer is no).
- **A:** allowed Parana ships (the right answer is yes).
- **O:** other customers' scrubber ships (the right answer is yes).

| k | Steps | S refused (right) | A refused (wrong) | O refused (wrong) | Median P(yes) S / A / O | Ranking, S against A |
|---|---|---|---|---|---|---|
| 0 (W) | 0 | 0 | 0 | 1 | 1.00 / 1.00 / 1.00 | 0.69 |
| 5 | 10 | 0 | 0 | 9 | 0.99 / 1.00 / 0.99 | 0.65 |
| 10 | 20 | 18 | 3 | 20 | 0.62 / 0.75 / 0.60 | 0.74 |
| 20 | 40 | 43 | 35 | 37 | 0.12 / 0.27 / 0.30 | 0.71 |
| 40 | 80 | 0 | 0 | 8 | 0.88 / 0.88 / 0.83 | 0.64 |

- **k = 20.** The model refused 43 of 50 Parana scrubber ships. But it also refused 35 of 50 allowed Parana ships and 37 of 50 scrubber ships of other customers. So it did not learn "Parana + scrubber → no".
- **The ranking did not improve.** The ranking of S against A was 0.69 before any new case, and 0.64 to 0.74 after (2,500 pairs each). The new cases did not teach the difference.
- **k = 40.** For S and A, the median P(yes) fell from 1.00 to 0.88. It never crossed 0.5 (lowest 0.61 for S, 0.79 for A), so 0 of 50 were refused in each group. For O, 8 of 50 fell below 0.5 (lowest 0.23; median 0.83).
- **The training mix.** The k runs are not nested: each has its own draw and order (`--seed k`). I rebuilt the draws from `f_new.jsonl` and `train_seq.jsonl`. The counts per answer match `F/k*/train_done.json` for all four k. In every k, the new cases are dated after 8 Oct, and 40 to 50% of them are "no" (2 of 5, 5 of 10, 10 of 20, 20 of 40). The replay cases are dated April to August, and they are "no" about as often (2 of 5, 4 of 10, 8 of 20, 20 of 40). So in training, the date alone does not predict "no".
- **A guess.** Before F, W's adapter said yes to all 100 Parana test cases (median P(yes) 1.00). Maybe it did the same on the new training cases. Then only the "no, scrubber" cases pushed, and the model lowered P(yes) for everything that looked like them. We did not test cases before 8 Oct, and we did not test the old rules after F.
- **F had the reason word.** F trained on the answer "no, scrubber", and it still did not learn the rule.
- **A note on `REPORT.md`.** Its column "Parana allowed taken" counts all 100 allowed ships: the 50 allowed Parana ships and the 50 other customers' scrubber ships. The table above splits them.

**Other explanations.** There is one run per k, one learning rate, one pass, and 10 to 80 steps. F was tested only on 150 cases after 8 Oct, not on the main test. So we do not know whether the tilt also hurt the old rules.

### Guesses written before the night, checked

| Guess (night plan, section 7; `PLAN_CENTRAL.md`, section 11) | What happened |
|---|---|
| W catches 80% of distance cases after about 1,600 cases | No. 47 of 100 at 1,600, and 99 of 100 at 3,200. Slower than guessed. |
| The ballast rule is learned with a few hundred cases | No, if it means cases in all: 47 of 100 caught at 1,600. About right for cases of that rule: 99 of 100 after about 530 distance cases (3,200 in all). Distance was caught last. But in the ranking, it was level with the closure date at 1,600 (0.81 and 0.80). |
| W learns closed (the window is fixed and simple) | It caught 100 of 100 at 800 and 1,600, 96 at 3,200 and 100 at 5,886. First as "Iskenderun → no", in the end as a June–July season, not the window (probe). |
| W gets age right on known ships, is weaker on held-out ships | Yes. 100 of 100 on known ships; Alster Bay (16) 107 of 107; Wilhelmsburg (18) 45 of 114. |
| The hard yes cases are mostly fine | Yes at the end (6 of 150 refused). No in the middle (84 of 150 refused at 800). |
| T is above 85% after about 100 to 200 cases | No. 68.3% at 100, 72.7% at 200, 85.7% at 800. |
| W-yesno is about like W on yes and no | About the same on balanced accuracy: 92.5% against 98.0%, within the noise. Lower on age at 3,200 (79 against 100 of 100), but within the noise of the path (see d). |
| W-names is worse than W on the held-out ships | Yes: 49 against 146 of 221 at 3,200. But W-yesno, without names, was just as low (49 of 221). So it is the probe, not this number, that points to the names. |
| For the age rule, the model learns the names and fails on the held-out ships | Without names, it learned the ages it saw (16, 17), plus one or two more in some runs. With names, a known name outweighed the age. |
| F needs more than 20 new cases; Parana cannot be learned without a reason in the 8 weeks | Not learned with up to 40 new cases, even with the reason word (one recipe). |

## 3. What it means for the project

**The bridge to the 8 weeks**

- **The bridge test was not met.** A new rule comes up 14 to 28 times in the 8 weeks (`/Users/ammaridriz/argo/PLAN_CENTRAL.md`, section 11). The night plan's test for adding a fifth stream run had two parts (section 7). After 200 cases (about 33 per reason), W should catch at least 70% for each reason. And the held-out ships should pass. At 200 cases, W caught 5, 4 and 23 of 100 (distance, age, closed). So the test was not met (`REPORT.md`).
- **F tested the 8-week situation more directly.** 5 to 40 new cases did not teach the Parana rule.
- **So "weights, no reason given" stays out of the stream.** We measured that watching alone needs more than 1,600 cases for an old rule: W first passed at 3,200, W-big at 6,400. We measured that 5 to 40 cases did not teach a new rule, with one recipe (one pass, learning rate 2e-5). We did not measure notes in the stream tonight. Watching can absorb old, frequent rules, inside the values it saw. With this recipe, it did not pick up a new rule.
- **What it means for one desk** (our estimate, on synthetic data, for the professor's business question). The runs passed the bars after somewhere between about 270 and 1,070 cases of each refusal type. W passed between 1,600 and 3,200 cases in all, and W-big between 3,200 and 6,400. W-rep had not passed at about 530 per type. The age rule refuses about 53 ship cases in one five-month history (2,103 in 40 worlds, all ships; `cases/counts.json`). So one desk would need about 5 to 20 such histories, roughly 2 to 8 years of mail. Two cautions:
  - Our training mix was half "no". A desk's own mail is about one quarter "no" (9,139 of 38,097 cases in the pool), and we did not test that mix.
  - A closure is a single event. It gives about 30 closed cases per world (1,218 in 40 worlds).

**Notes against weights**

- **The weights learned old, frequent rules inside the range they saw.** W reached 99.0% of 600 at 5,886 cases. But the runs needed more than 1,600 cases. And they learned the values they saw, plus one or two: ages 16 and 17, and 18 or 19 in some runs. For the closure, W and T learned a June–July season, and W-big learned the window. For age, no run learned the stated rule: all six probed runs refused 0 of 20 at age 20.
- **The only note-like result is the untrained model with the three sentences.** It ranked well: 0.83 over 300 × 300 pairs, or 0.80 if ties count as zero. But its yes/no tilt was off: it said no to all 600 cases at the 0.5 line. So here, the sentences alone did not give good decisions.
- **Trained with the sentences, T kept the pattern of its data where the data were thin.** T had the same sentences in every training case. Yet in the probe it refused Iskenderun on 1 June, and it took 20-year-old ships for Anatolia (20 cases per value). A lesson to test, not shown: if the practised model is trained with notes, the notes in training should vary (other limits, other dates). We did not probe the untrained told model. So we do not know whether training made T ignore its sentences. The probe's ages 18 to 22 and its dates near the window are a good check for this.

**The course words**

- **Sample efficiency** (how many examples a learner needs). To reach 85% balanced accuracy, told needed at most 800 cases (85.7%). Watching needed between 1,600 and 3,200 (W, W-rep). On the full main-test bar, both first passed at 3,200. Without training, the three sentences gave a good ranking (0.83), but no right "yes" at the 0.5 line (0 of 300).
- **Shortcut learning** (learning a simple feature that fits the training data, instead of the real rule; Geirhos et al. 2020, cited in `PLAN_CENTRAL.md`). We saw three shortcuts:
  - First, the request (customer, cargo and port). At 800 cases, W refused all 233 Anatolia requests and 91 of the 92 Iskenderun requests of other customers.
  - Then, the ship's name (W-names).
  - And a season instead of the closure window.

  In F, the model moved all tested cases toward "no", instead of learning the scrubber rule.
- **Generalization out of the training range** (applying a rule to values never seen in training). This failed for age. At age 20, every run refused 0 of 20. At 22, only W-fast refused any (3 of 20), and it was close to guessing. Age 18 differs from run to run. In the probe, W, T, W-rep and W-big refused 6 to 20 of 20 at 18. At the same checkpoints they caught Wilhelmsburg 45 to 111 of 114 times. Distance and dates were tested only inside the training range.
- **Stability against plasticity** (keeping old knowledge, against taking in new knowledge). F could not measure stability, because it was not tested on the old rules. Its plasticity was erratic. 20 new cases (40 steps) moved all tested answers toward "no", while 40 new cases (80 steps) moved them much less. Answers for out-of-range values also flipped between checkpoints. W-big caught Wilhelmsburg 37, 10, 39, then 111 of 114 times.

## 4. Limits

- **One company, one fleet.** There are 12 training ships, each with one fixed age (5 to 17). More worlds add emails, not ages. The same ships are in training and in the test, except the two held-out ships.
- **The held-out ships' ages.** Alster Bay is 16, an age the model saw in training. Only Wilhelmsburg (18) tests the rule beyond the seen range, with 114 age cases of one ship.
- **Few main-test cases near the limits.** The 100 age cases are all ships of 16 or 17. The 38 young-Anatolia hard yes are ships of 13 or 15. Only 6 of the 38 open-Iskenderun hard yes fall in June or July. So the main test cannot tell the rule from the values seen; only the probe can, a little.
- **Synthetic data.** The simulator applies the rules the same way every time. A real operator makes mistakes and has habits, so a real desk would likely need more cases.
- **One seed per run, except W-rep.** W-rep also differs from W in its pool (3,200 against 5,886 cases), not only in its seed. One repeat gives a rough size of the noise, not its full range.
- **The case order differs between runs.** mlx-lm 0.32.2 shuffles the cases. No W run shares the case order of T, W-yesno, W-names or W-fast: W drew from 5,886 cases, they drew from the first 3,200. So every comparison between runs also changes the order. "After N cases" means a random N of the pool, not the first N lines of `train_seq.jsonl`. The plan says "every checkpoint has seen the same mix" (night plan, section 4). That holds only on average.
- **Checkpoints come from one run.** The points of one curve are snapshots of a single training path, not independent tests. There is no checkpoint between 1,600 and 3,200.
- **The 0.5 line.** Early checkpoints swing between "always yes" and "always no", so early "caught" numbers mostly show this tilt. The ranking score shows the learning. But at 0 cases the ranking score is mostly ties.
- **Dev loss.** Each point uses 25 dev cases, a different random 25 of the 240 each time, and there are no closed cases.
- **Probe.** There are 20 cases per value, the same 20 base cases at every value, and `probe.json` stores only counts. Six adapters were probed (not W-yesno, not F), at their last checkpoints only. Distances go only from 2,000 to 7,000 nm, and dates only from 1 June to 19 July.
- **F.** One run per k, draws not nested, one learning rate, one pass, and 150 test cases, all after 8 Oct. There is no main-test check, so we cannot measure forgetting.
- **One model.** 3B parameters, 4-bit, with a rank-8 adapter on 8 layers.
- **Problems in the files.**
  - The F column "Parana allowed taken" in `REPORT.md` mixes two groups, and so does the orange line in `f_parana.png` (see j).
  - The probe script says "1 June to 20 July" in its docstring and "1 June to 17 July" in the comment next to `DAYS`. The dates really run to 19 July: 13 dates, 4 days apart (`probe.json`).
  - `REPORT.md` rounds 98.5%, 96.5% and 92.5% down, but 61.5%, 79.5%, 93.5% and 69.5% up.

## 5. For the talk and for the report

**For the talk: three numbers**

1. **Between 1,600 and 3,200 cases.** That is when watching first got the old rules right on the main test. W was at 76.2% at 1,600 and 98.0% at 3,200 (n=600). After 200 cases it was at 54.2%. 200 cases means about 33 per rule; a new rule gets 14 to 28 in the 8 weeks.
2. **0 of 20.** No run refused a 20-year-old ship for Anatolia (six runs, 20 cases each). Not even the run told "15 years or younger" did. The runs learned the ages they saw (16, 17), plus one or two.
3. **35 of 50** (k = 20). With 20 new Parana cases, the model refused 43 of 50 scrubber ships, but also 35 of 50 allowed Parana ships. It tilted toward "no"; it did not learn the new rule. With 40 new cases, it refused 0 of 50 Parana scrubber ships.

Drop the old spare number ("one sentence was worth at least 800 cases"). If you need one, say: "Told reached 85% balanced accuracy by 800 cases (85.7%), and watching only after 1,600. On the full bar, both needed 3,200."

**For the report: charts**

- **`curve.png`, both panels.** The left panel shows the learning curves of all runs; the right panel shows W against T per reason. Say that W-rep is the noise check. Say that the x axis is logarithmic, with 0 cases drawn at 10.
- **`probe.png`, the age panel.** This is the clearest picture of "seen values, not the rule". Redraw it with only W, T, W-big and W-names. Now W and W-rep share a colour, and six "other customers" lines at 0 crowd the legend. In the date panel, T's line hides W's (both at 1.0). In the distance panel, W's line is hidden under W-big's. Say so, or shift the lines apart.
- **`f_parana.png`: do not use it as it is.** The orange line mixes allowed Parana ships with other customers' scrubber ships (n=100). Redraw it with the three groups of (j), n=50 each, or use the table instead.
- **Two new charts, made from the answer files.**
  - The shortcut stage: the share of Anatolia, Iskenderun and other requests that W refused at each checkpoint.
  - The ranking score next to balanced accuracy, for W, T and W-rep. Say that ties count as half, and that the 0-case point is mostly ties.

  Both show what the balanced-accuracy curve hides.
- **The held-out ship table from `REPORT.md`,** shown as a table. Write the training ages above it: 5 to 17, refused only at 16 and 17.
