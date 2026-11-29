# Prior work: what earlier work says about Argo's choices

29 Nov 2026. Written by Claude (Opus 5.5) for the report part "Question and prior work". **A draft for the team to
cut.** Claude opened every source on 29 Nov 2026 (the paper, its abstract page, its PDF or the web page). A second
Claude agent then checked every source again against its own text, the same day, and fixed what was wrong (see the
last section). Every Argo number names its file. Nothing was run for this file.

**How to use it.** Sections 1 to 11 are the report text: about 1,400 words without the "Sources" lines and the team
note. That is about 2 pages at 11 pt in a tight layout, and more in a wide font. To cut about 120 words, keep only
the first three sentences of section 10 and items 1, 2 and 5 of section 11. The "Sources" lines give the full
citation and a link; the assignment does not count references toward its pages. Two of them (Chaudhry et al., Gao et
al.) are optional extras with their own note. Paths that start with `~/argo-brain2` are on branch
`fresh/model-first`; other paths are in this repo.

**Words.** The **calculator** picks the ship that earns the most money. A **delta email** is one where the calculator
is wrong, because an office rule applies; a **safe email** is one where it is right. A **card** holds the notes about
one customer, port or ship. The cards of an email go into the **prompt**, the text the model reads: this is
**context memory**. The **weights** are the numbers inside the model. We train a small add-on to them, a **LoRA
adapter**: this is **parameter memory**. **Replay** means mixing old cases into new training. The runs
(`PLAN_CENTRAL.md`, section 3): R1 frozen, R2 notes, R3 weights with replay, R5 weights without replay.

## 1. A new lesson can break an old one

McCloskey and Cohen (1989) showed **catastrophic forgetting** (they called it catastrophic interference). New
learning can wipe out old learning, because both live in the same weights. Right answers on old addition facts fell
from 100% to 57% after one round on new ones. **For Argo:** each weekend training is such a step, so R5 (no replay)
checks the old rules and the safe emails.

Kirkpatrick et al. (2017) slow learning on the weights that mattered most for earlier tasks (**elastic weight
consolidation**, EWC). **For Argo:** we use replay instead; EWC could also hold on to rules that must be dropped.

Sources:
- McCloskey, M., & Cohen, N. J. (1989). Catastrophic interference in connectionist networks: The sequential learning
  problem. *Psychology of Learning and Motivation*, 24, 109–165. https://doi.org/10.1016/S0079-7421(08)60536-8
- Kirkpatrick, J., Pascanu, R., Rabinowitz, N., Veness, J., Desjardins, G., Rusu, A. A., Milan, K., Quan, J.,
  Ramalho, T., Grabska-Barwinska, A., Hassabis, D., Clopath, C., Kumaran, D., & Hadsell, R. (2017). Overcoming
  catastrophic forgetting in neural networks. *PNAS*, 114(13), 3521–3526. https://doi.org/10.1073/pnas.1611835114
- Chaudhry, A., Dokania, P. K., Ajanthan, T., & Torr, P. H. S. (2018). Riemannian walk for incremental learning:
  Understanding forgetting and intransigence. *ECCV 2018*, LNCS, 556–572.
  https://doi.org/10.1007/978-3-030-01252-6_33 — *For the method section.* It defines forgetting on a task as the
  best score the model had on it earlier, minus its score now (its equation 3). For Argo: our grid uses exactly this
  measure (`PLAN_CENTRAL.md`, section 4).

## 2. Two memories: fast notes and slow weights

McClelland, McNaughton and O'Reilly (1995) explain why the brain has two learning systems. The outer brain
(neocortex) learns slowly, from many items mixed together. A small inner part (hippocampus) stores a new item at once
and replays it to the neocortex later. **For Argo:** the cards are the fast store, the weights the slow store, and
weekend training with replay moves lessons from one to the other.

Kumaran, Hassabis and McClelland (2016) update this theory of **complementary learning systems**: the slow system
can learn fast when new information fits what it already knows. **For Argo:** a rule that fits what the model knows may
reach the weights fast, and a rule against an old habit (Parana) slowly.

Sources:
- McClelland, J. L., McNaughton, B. L., & O'Reilly, R. C. (1995). Why there are complementary learning systems in the
  hippocampus and neocortex: Insights from the successes and failures of connectionist models of learning and memory.
  *Psychological Review*, 102(3), 419–457. https://doi.org/10.1037/0033-295X.102.3.419
- Kumaran, D., Hassabis, D., & McClelland, J. L. (2016). What learning systems do intelligent agents need?
  Complementary learning systems theory updated. *Trends in Cognitive Sciences*, 20(7), 512–534.
  https://doi.org/10.1016/j.tics.2016.05.004

## 3. Replay: mix old cases in

Rolnick et al. (2019), a course reading, mix replayed old experience into new training (CLEAR), in most tests half
new and half old. On Atari and DMLab game tasks this cut forgetting a lot. On Atari (with 3 parts new to 1 part old) it
did as well as, or better than, two methods that are told when the task changes. **For Argo:** R3 adds one old case
and half a practice case for each new case (`~/argo-brain2/configs/fresh_look.yaml`), and R5 adds none.

Sources:
- Rolnick, D., Ahuja, A., Schwarz, J., Lillicrap, T. P., & Wayne, G. (2019). Experience replay for continual learning.
  *Advances in Neural Information Processing Systems 32 (NeurIPS 2019)*. https://arxiv.org/abs/1811.11682

## 4. LoRA: train a small add-on

Hu et al. (2022) introduced **LoRA** (low-rank adaptation). The model's weights stay frozen, and only small added
matrices in each layer are trained: for GPT-3, about 10,000 times fewer values. **For Argo:** this makes weekly training
fit on a 16 GB laptop (rank 8, the last 8 layers, batch size 1; `~/argo-brain2/configs/ext.yaml`).

Biderman et al. (2024) find that LoRA learns less than training all the weights, but also forgets less. The **learning
rate** sets how big each training step is. In their tests (7B models, code and math), LoRA's best rates were about ten
times those of full training, often 5e-5 to 5e-4, and they advise the highest rate that still trains stably. **For
Argo:** our rate is 2e-5 (`~/argo-brain2/configs/fresh_look.yaml`), below that range, so we expect slow learning and
little forgetting; the watching night's run W-fast (1e-4) tests the rate
(`~/argo-brain2/docs/plans/night-28nov-watching.md`, section 5).

Sources:
- Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., & Chen, W. (2022). LoRA: Low-rank
  adaptation of large language models. *ICLR 2022*. https://arxiv.org/abs/2106.09685
- Biderman, D., Portes, J., Gonzalez Ortiz, J. J., Paul, M., Greengard, P., Jennings, C., King, D., Havens, S.,
  Chiley, V., Frankle, J., Blakeney, C., & Cunningham, J. P. (2024). LoRA learns less and forgets less.
  *Transactions on Machine Learning Research*. https://arxiv.org/abs/2405.09673

## 5. Notes or weights for new knowledge?

Ovadia et al. (2024) compare retrieved text in the prompt (**retrieval-augmented generation**, RAG) with
**fine-tuning** (more training on the documents). RAG won, also on new facts. Fine-tuning improved when each fact
came in many wordings, but RAG stayed ahead. **For Argo:** R2 (notes) should beat R3 (weights) on new rules; weekly
training already asks about each changed card in 20 emails, which plays the part of many wordings
(`~/argo-brain2/configs/fresh_look.yaml`).

Gekhman et al. (2024) find that fine-tuning teaches new facts much more slowly than known ones, and that learning
them makes a model invent wrong answers more often. **For Argo:** a new rule comes only 14 to 28 times in the 8 weeks
(`PLAN_CENTRAL.md`, section 11), so the weights should lag behind the notes.

Sources:
- Ovadia, O., Brief, M., Mishaeli, M., & Elisha, O. (2024). Fine-tuning or retrieval? Comparing knowledge injection in
  LLMs. *Proceedings of EMNLP 2024*, 237–250. https://doi.org/10.18653/v1/2024.emnlp-main.15
- Gekhman, Z., Yona, G., Aharoni, R., Eyal, M., Feder, A., Reichart, R., & Herzig, J. (2024). Does fine-tuning LLMs on
  new knowledge encourage hallucinations? *Proceedings of EMNLP 2024*, 7765–7784.
  https://doi.org/10.18653/v1/2024.emnlp-main.444

## 6. Facts that change

Jang et al. (2022a) define **continual knowledge learning**: keep facts that stay true, update changed facts, and
learn new ones. Methods that add new parameters, LoRA among them, worked best. Replay worked worst, because it held
back updating and learning. **For Argo:** our grid has the same three parts (old rules, new rules, the reopened port),
and this fits our guess that replay slows letting go (`PLAN_CENTRAL.md`, section 5).

TemporalWiki (Jang et al., 2022b) trains only on monthly Wikipedia changes, with continual-learning methods, and
scores changed and unchanged facts apart. This did as well as training on the whole new Wikipedia each month, or
better, at about 12 times lower cost (measured by perplexity: how well the model predicts the text). **For Argo:**
weekend training also uses only the cards that changed that week.

ROME and MEMIT (Meng et al., 2022, 2023) edit facts directly in the weights, one fact or thousands at once. They check
that an edit carries over to new wordings and leaves other facts alone. **For Argo:** our lessons are rules, not
single facts, so we train instead, but we keep both checks: held-out ships and safe emails.

Sources:
- Jang, J., Ye, S., Yang, S., Shin, J., Han, J., Kim, G., Choi, S. J., & Seo, M. (2022a). Towards continual knowledge
  learning of language models. *ICLR 2022*. https://arxiv.org/abs/2110.03215
- Jang, J., Ye, S., Lee, C., Yang, S., Shin, J., Han, J., Kim, G., & Seo, M. (2022b). TemporalWiki: A lifelong
  benchmark for training and evaluating ever-evolving language models. *Proceedings of EMNLP 2022*, 6237–6250.
  https://arxiv.org/abs/2204.14211
- Meng, K., Bau, D., Andonian, A., & Belinkov, Y. (2022). Locating and editing factual associations in GPT (ROME).
  *NeurIPS 2022*. https://arxiv.org/abs/2202.05262
- Meng, K., Sen Sharma, A., Andonian, A., Belinkov, Y., & Bau, D. (2023). Mass-editing memory in a transformer
  (MEMIT). *ICLR 2023*. https://arxiv.org/abs/2210.07229

## 7. Lessons in words, kept in memory

Reflexion (Shinn et al., 2023), a course reading, turns a success or failure signal into a written reflection. The
agent reads it on its next try at the same task; no weights change. **For Argo:** R2 works the same way, but the
lesson is the operator's own reason, and it must help on new emails.

MemGPT (Packer et al., 2023) lets the model itself move text between the prompt and outside storage. **For Argo:**
plain code picks each email's cards, so a failure means bad reading, not bad memory management.

Sources:
- Shinn, N., Cassano, F., Gopinath, A., Narasimhan, K., & Yao, S. (2023). Reflexion: Language agents with verbal
  reinforcement learning. *NeurIPS 2023*.
  https://proceedings.neurips.cc/paper_files/paper/2023/hash/1b44b878bb782e6954cd888628510e90-Abstract-Conference.html
  (the arXiv version adds a sixth author, E. Berman)
- Gao, G., Taymanov, A., Salinas, E., Mineiro, P., & Misra, D. (2024). Aligning LLM agents by learning latent
  preference from user edits. *NeurIPS 2024*. https://arxiv.org/abs/2404.15269 — *Optional; our proposal cited
  it.* It turns a user's edits into wishes written in words, which later prompts include, with no fine-tuning. For
  Argo: it is the closest match to R2; we add the same corrections trained into the weights.
- Packer, C., Wooders, S., Lin, K., Fang, V., Patil, S. G., Stoica, I., & Gonzalez, J. E. (2023). MemGPT: Towards LLMs
  as operating systems. arXiv preprint. https://arxiv.org/abs/2310.08560

## 8. Moving a note into the weights

Snell, Klein and Zhong (2022) note that gains from a prompt "disappear when the context tokens are gone". In **context
distillation**, the model answers with instructions or examples in its prompt (the teacher). The same model without
them (the student) is trained to give that answer. On SPIDER (turning questions into database queries), with eight
worked examples in the teacher's prompt, the student beat plain training on the same examples by 9 points (27.9%
against 18.9% fully right). **For Argo:** our weekend training is a kind of context distillation: the answers the
model gives with the operator's notes, when it is at least 90% sure, become its targets without the notes. The week's
real cases that the operator confirmed or corrected are added too (`~/argo-brain2/src/argo/fresh/weekly.py`).

Sources:
- Snell, C., Klein, D., & Zhong, R. (2022). Learning by distilling context. arXiv preprint.
  https://arxiv.org/abs/2209.15189

## 9. Why our first training failed

Geirhos et al. (2020) describe **shortcut learning**: a model learns a simple rule that scores well on the usual test
but is not the real task, and it fails when conditions change. They advise tests on data unlike the training data.
In our first training, the calculator's top ship was right in 591 of 727 old emails (`PLAN_CENTRAL.md`, section 11).
The trained model (try 5) picked it 99.4% of the time (`STATUS_28NOV_EVENING.md`, section 4). **For Argo:** the new
design hides the rank and the money, has as many "yes" as "no" cases, and tests on two ships kept out of training
(`~/argo-brain2/docs/plans/night-28nov-watching.md`, sections 2 and 4).

Sources:
- Geirhos, R., Jacobsen, J.-H., Michaelis, C., Zemel, R., Brendel, W., Bethge, M., & Wichmann, F. A. (2020). Shortcut
  learning in deep neural networks. *Nature Machine Intelligence*, 2(11), 665–673.
  https://doi.org/10.1038/s42256-020-00257-z

## 10. The company the professor named (point F12)

The professor pointed us to a company that runs "the self-improvement loop over the whole thing, data harness model"
and showed "significant improvements on 4 of the benchmarks". The automatic transcript heard the name as
"CanaryStack", and **we have not confirmed which company she meant.** The closest match we found is Noeri, which
posted the first results of its "self-improvement loop" on 23 Nov, the day before the critique (Noeri, 2026). The
loop starts from an open-weight model (one whose weights anyone can download) and improves "the full stack: the data,
the harness, and the models". By our count from its chart, it beats the best closed model by more than 10 points on
four of eight benchmarks (the company's own numbers, not checked by others). **For Argo:** Noeri changes data,
harness and model together and does not show what each part adds; Argo gives the same corrections to two places,
notes and weights, and compares them.

*Note for the team, not for the report.* The transcript line is "not Noeri, but just CanaryStack"
(`~/argo-brain2/docs/tuesday/professor-transcript.md`, line 16). So it names Noeri but seems to rule it out; the
transcript has wrong words in places, as its own header says. We found no company called CanaryStack (searched again
on 29 Nov). Noeri was founded by Yejin Choi and Carlos Guestrin and launched on 16 Nov 2026 (Wheatley, 2026). Its
four big gains over the best of Claude Opus 5.5 and GPT-6.2 Sol, read from the data points of its Figure 1, are:
PRBench +10.6 points, EnterpriseOps-Gym +14.6, Harvey LAB +22.0, AutomationBench +11.8. On a narrow screen the chart
shows exactly these four first, as "Business and law". HealthBench Professional gains 5.1 points; DrugDiscoveryBench,
LabBench2 and MLCR show none (-0.1, -1.4 and 0.0). Two weaker matches. First, Distyl's "Canary" is "the
self-improvement layer" in a "stack" and makes "edits to the prompts, knowledge, and routing rules". Its name is
closest to "CanaryStack", but the two Canary pages say nothing about training the model and show no benchmark scores
(Distyl, n.d.; Dulla & Imanbayev, 2026). A separate Distyl post claims wins on 75 benchmarks for its "adaptive
harness" and does not mention Canary (Distyl, 2026). For Argo, Canary is our R2 idea at company scale. Second, MASS,
a preprint from UC Berkeley and Sakana AI, trains the weights on the model's own best-scored agent runs and reports
better scores on four research benchmarks (Lee et al., 2026); for Argo, it is a cousin of our weekend move from notes
to weights. Ask the professor for the link.

Sources (company pages and preprints, not reviewed by others):
- Noeri. (2026, November 23). A new frontier of self-improving AIs. Noeri's Blog.
  https://noeri.ai/blog/a-new-frontier-of-self-improving-ais/
- Wheatley, M. (2026, November 16). Noeri raises $110M to help companies build living AI systems that self-improve
  over time. SiliconANGLE.
  https://siliconangle.com/2026/11/16/noeri-raises-110m-to-help-companies-build-living-ai-systems-that-self-improve-over-time/
- Distyl. (n.d.). Canary: The self-improvement engine for production AI. Retrieved November 29, 2026, from
  https://www.distyl.ai/technology/canary
- Distyl. (2026, May 6). An adaptive harness to self-construct state-of-the-art systems. Distyl on Substack.
  https://distylai.substack.com/p/an-adaptive-harness-to-self-construct
- Dulla, A., & Imanbayev, D. (2026, July 27). The validation gap in self-improving AI. Distyl blog.
  https://www.distyl.ai/blog/engineering/the-validation-gap-in-self-improving-ai
- Lee, H., Xu, J., Seely, J., Lee, D., Sojoudi, S., Zaharia, M., & Tang, Y. (2026). Recursive self-improvement
  through multi-agent self-supervision. arXiv preprint. https://arxiv.org/abs/2610.12176

## 11. What we do that these works do not

1. **A deployment stream with rules that start, end and contradict the history.** Parana refuses scrubber ships from
   8 Oct, after taking one 20 times in the old emails. Alexandria is closed from 2 Oct to 5 Nov
   (`STATUS_28NOV_EVENING.md`, section 3; `PLAN_CENTRAL.md`, section 11). Replay and EWC keep tasks that stay true;
   CKL and TemporalWiki change facts through text, not through corrections.
2. **Notes against weights on the same corrections,** with the same model, stream and bar.
3. **Replay of rules that have ended:** does replay slow letting go?
4. **Repeat mistakes as the main score:** a perfect learner misses only the first email of each new rule
   (`PLAN_CENTRAL.md`, section 4).
5. **A probe of what the weights learned:** held-out ships, "hard yes" cases and a one-word reason
   (`~/argo-brain2/docs/plans/night-28nov-watching.md`, sections 4 and 6).

## 12. The check of 29 Nov (not for the report)

A second Claude agent opened all 24 sources again and compared each claim with the source's own text: the paper's
PDF, its record on arXiv, Crossref, PubMed, the ACL Anthology or the NeurIPS and ICLR pages, and the company pages.
All 24 exist. Authors, years and venues were right, except two small points (items 8 and 11). What changed:

1. **Rolnick et al.:** half new, half old is their usual mix. But the test against methods that are told when the
   task changes ran on Atari only, with 3 parts new to 1 part old.
2. **Biderman et al.:** 5e-5 to 5e-4 is where their best LoRA rates often fell, for their models and data. Their
   advice is the highest rate that still trains stably.
3. **Ovadia et al.:** fine-tuning with many wordings improved, but it did not catch up with RAG.
4. **Jang et al. (CKL):** "worked best" holds for the group of methods that add parameters, LoRA among them.
   "Backs our guess" is now "fits our guess": their replay is of old training text, in a different setting.
5. **TemporalWiki:** the comparison is training on the whole monthly Wikipedia, not retraining from scratch, and
   the measure is perplexity.
6. **Snell et al.:** the 9 points (27.9% against 18.9%) came from worked examples in the prompt, not instructions.
7. **Chaudhry et al.:** forgetting uses the best earlier score.
8. **MEMIT:** the second author is Sen Sharma, A. (the authors' own BibTeX). **Reflexion:** the NeurIPS version has
   five authors, so the link now points to it. **Gekhman et al.:** pages and DOI added.
9. **Section 8, Argo side:** weekly training also keeps the week's real cases (`weekly.py`, lines 7 and 8).
10. **Section 9:** "hides the rank and the money" is in section 2 of the night plan, not section 4.
11. **Section 10 (point F12):** "most likely Noeri" is gone, because the transcript says "not Noeri". Noeri is now
    "the closest match we found". "Reports only end scores" was wrong: the post also shows scores against compute,
    but no split by data, harness and model. MASS is a preprint from UC Berkeley and Sakana AI (the work was done
    during an internship at Sakana AI), not Sakana AI's alone. Distyl's Canary page shows no date, so it is "n.d.".
    One Distyl post with benchmark claims is added.

Checked and kept as written, among others: McCloskey and Cohen's 100% to 57% (page 122 of the chapter, by their
"best match" measure), LoRA's 10,000 times fewer trained values, the Snell quote, the Noeri quotes and dates, the four
big gains, and every Argo number against its file. Company names that stay: Noeri, Distyl and Sakana AI, each with a
source above; "CanaryStack" only as the transcript's word.
