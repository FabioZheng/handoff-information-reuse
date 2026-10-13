# What Gets Lost in a Handoff? Query Awareness and Information Reuse Across Questions

Code, data and result reports for the paper of the same name.

When LLM agents pass work to one another, one agent often condenses what it has read into a short **handoff
summary**, and the next agent continues from that summary alone. Tailoring the summary to the question at hand
helps with that question. This repository measures what the tailoring costs on the document's other questions.

Every question of a QASPER research paper takes a turn as the **current question**. A **query-aware**
summarizer sees the paper and the current question; a **generic** summarizer sees only the paper. Both write
under the same word budget. An answerer that sees only the summary then answers the current question and the
paper's remaining, **held-out** questions. The **held-out gap** is the query-aware score minus the generic score
on the held-out questions, so a negative gap is a loss from knowing the question.

## Results

200 complete QASPER papers, 780 questions, six word budgets from 96 to 256 words. Mistral-Small-3.2-24B
summarises and answers; scores are token F1; brackets are 95% paired bootstrap intervals over papers.

| Finding | Numbers | Report |
|---|---|---|
| Query-aware summaries score higher on the current question and lower on held-out questions. | Mean held-out gap −0.082 [−0.094, −0.069], significant at every budget after Holm correction. | [main](results/exp5_cap_only/main/b58e4132a923/report.md) |
| A larger budget helps both summaries and helps generic ones more. | Gap −0.052 at 96 words and −0.108 at 256; the current-question advantage falls from +0.224 to +0.110. | [main](results/exp5_cap_only/main/b58e4132a923/report.md) |
| Generic summaries retain more of the full paper's value. | The answerer scores 0.031 F1 with no summary and 0.326 with the full paper. Of that difference, generic summaries retain 30% to 61% across budgets, query-aware ones 12% to 25%. | [follow-up](results/exp5_cap_only/main/b58e4132a923/followup/report.md) |
| The loss sits outside the evidence for the current question. | Gap +0.004 [−0.028, +0.035] where the held-out evidence overlaps the current question's, −0.100 [−0.124, −0.078] where it is nearby but disjoint, −0.104 [−0.118, −0.090] farther away. Recall of far evidence trails by 0.096 at 96 words and 0.144 at 256. | [conditions](results/exp5_cap_only/main/b58e4132a923/conditions/report.md), [follow-up](results/exp5_cap_only/main/b58e4132a923/followup/report.md) |
| Copying source sentences narrows the gap at a lower absolute score. | Mean gap −0.007 [−0.019, +0.006]; retention stays below 20%; at the 256-word budget the query-aware selection delivers a median of 119 words. | [main](results/exp5_cap_only/main/b58e4132a923/report.md) |
| The gap holds at matched delivered length. | −0.070 [−0.083, −0.057] over the 85% of query-aware summaries with a generic match within 15% of their length. | [main](results/exp5_cap_only/main/b58e4132a923/report.md), "Secondary" |
| The gap holds with a second answerer. | Qwen3-32B reading the same summaries: −0.078 [−0.088, −0.068]; selection −0.022 [−0.031, −0.011]. | [second answerer](results/exp5_cap_only/main/b58e4132a923-xqwen32/report.md) |
| The gap holds over five successive handoffs (50 papers). | At 96 words −0.043 at the first handoff and −0.052 [−0.080, −0.022] at the fifth; at 256 words −0.107 and −0.109. | [repeated](results/exp5_cap_only/main/b58e4132a923-repeated/report.md) |
| Without a budget, query-aware summaries are shorter. | Median 198 words against 279 for generic summaries (40 calibration papers). | [natural length](results/exp5_uncapped/development/mistral24/length_calibration.md) |

The Phi-4 judge, the secondary metric, shows the same pattern: a mean held-out gap of −0.161 [−0.185, −0.138]
in judged accuracy (the `judge_correct` rows of `primary.csv`, which the main analysis regenerates).

One further analysis goes beyond the paper: a sentence-level judge classifies what the sentences added by a
larger budget contain ([report](results/exp5_cap_only/main/b58e4132a923/allocation_judge_v3c/report.md),
[validation](results/exp5_cap_only/main/b58e4132a923/allocation_judge_v3_validation/VALIDATION.md)).

## Layout

| Path | Contents |
|---|---|
| `src/exp5_prompts.py` | The summarizer prompts: one minimal pair, with and without the budget clause. |
| `src/reuse_common.py` | Shared, model-free protocol: sentence view of a document, packing selected sentences into a budget, truncation, answerer and judge prompts. |
| `src/handoffs.py`, `src/score.py` | The sealed handoff an answerer is allowed to see; exact match and token F1. |
| `src/vllm_backend.py` | Batched local vLLM inference with an append-only request cache, and a fake backend for plumbing tests. |
| `src/run_exp5_uncapped.py` | Summary length without a budget (calibration papers). |
| `src/run_exp5_capped.py` | The main run: write, read and judge stages at every budget. |
| `src/run_exp5_cross_reader.py` | A second answerer on the stored summaries. |
| `src/run_exp5_repeated.py` | Successive handoffs: each summary rewritten from the previous one. |
| `src/freeze_exp5_budgets.py`, `src/exp5_runs.py` | Freezing the budgets from calibration; which stored run the later stages build on. |
| `src/analysis/` | Calibration, main, follow-up, conditions and repeated-handoff analyses; the allocation judge and its validation. |
| `src/llm.py` | Hosted-model client (OpenRouter), used only by the allocation judge. |
| `tests/` | Offline selftests: prompts, the capped runner, the analysis, the budget freeze. No GPU or API key. |
| `configs/exp5_cap_only_config.yaml` | Study template, including the budget rule fixed before calibration. |
| `configs/exp5_cap_only_frozen_config.yaml` | The frozen config of the main run, written by `freeze_exp5_budgets.py`. |
| `data/reuse_v2/` | The cohort: development (40 QASPER papers, 40 SQuAD articles) and main (200 and 200) documents with questions, answers and annotated evidence; `manifest.json` records sources and hashes. |
| `results/` | Reports and figures of each analysis. The tables behind them and the raw model outputs are regenerated by the scripts. |
| `docs/PROMPTS.md` | Every prompt, verbatim. |

### Names in the paper and in the code

| Paper | Code |
|---|---|
| summarizer, answerer | writer, reader |
| generic, query-aware | `*_generic`, `*_conditioned` |
| generated summary, sentence selection | `summary_*` (mechanism `generation`), `selection_*` (mechanism `selection`) |
| current question | `anchor`; scores on it are `now` |
| held-out questions | scores on them are `future` (`U_future`) |
| held-out gap | `delta_future` |
| word budget | `cap` |
| no summary, full paper | `closed_book`, `full_source` |
| overlapping, nearby, farther evidence | `shared`, `near`, `far` |

`exp5` in file and folder names is the project's internal label for this study.

## Design

**Prompts.** The summarizer prompt is a minimal pair. Both arms share the system prompt, the instruction and
the layout byte for byte; the query-aware prompt adds one line, "Question the final agent must answer: …". The
budget is one clause appended to both: "Your handoff message must contain at most {cap} words." A summary
shorter than the budget is accepted as written; one over the budget is regenerated up to twice and then cut to
the budget. For sentence selection the summarizer returns sentence IDs, and the chosen sentences are copied in
source order while they fit. The answerer sees only the summary and one question. All prompts are in
[docs/PROMPTS.md](docs/PROMPTS.md).

**Cohort.** Complete QASPER papers of 800 to 8,000 words with 3 to 6 answerable questions each, split into 40
calibration papers and 200 main papers. QASPER questions were written by readers of the title and abstract and
carry annotated evidence paragraphs. The cohort files also hold SQuAD articles; calibration found no budget
range for them that satisfies the rule below, so the reported study uses QASPER.

**Budgets.** The rule was written before the calibration run returned: a budget qualifies when at least half
of the unconstrained generic summaries exceed it, generic retention lies between 0.2 and 0.8, and it holds at
least two typical source sentences. QASPER qualifies from 96 to 256 words, which gives the six budgets 96, 120,
144, 176, 208 and 256 ([calibration](results/exp5_cap_only/calibration/mistral24/calibration.md)).

**Models.** Mistral-Small-3.2-24B (summarizer and primary answerer), Qwen3-32B (second answerer) and Phi-4
(answer judge) run locally with vLLM at temperature 0, at the revisions and library versions pinned in the
frozen config. The allocation judge is a cascade of hosted models, validated against hand labels.

**Measures.** Token F1 against the reference answers, averaged over held-out questions, then over current
questions within a paper, then over papers. Retention is R = (U − C) / (F − C), with U, C and F the aggregate
F1 with the summary, with no summary and with the full paper on the same questions. Evidence coverage is the
recall of content words from the annotated evidence, grouped by where that evidence lies relative to the
current question's. Differences are paired on the paper, with Holm correction across the six budgets.

**Run identity.** A run's folder is named after a hash of the protocol source files and the config
(`run_exp5_capped.protocol_hash`), so an edit to the protocol starts a new run instead of mixing two. The
reported main run is `b58e4132a923`. The code in this repository hashes to `1ec439263925`: the protocol files
were reorganised after the run without changing its behaviour, and `src/exp5_runs.py` maps exactly that hash
to the stored run. `tests/selftest_exp5_capped.py` checks the mapping, and `tests/selftest_exp5_prompts.py`
checks the prompts against the hashes the stored runs record. A checkout without the stored run writes and
reads its own run under the current hash.

## Reproducing

```bash
pip install -r requirements.txt            # analyses and selftests (CPU)
pip install -r requirements-gpu.txt        # summarizer, answerer and judge stages (Linux, vLLM, GPU)

python tests/selftest_exp5_prompts.py
python tests/selftest_exp5_capped.py
python tests/selftest_exp5_analysis.py
python tests/selftest_exp5_freeze.py
```

The pipeline, in order. Every script takes `--help`; add `--fake` to a runner to exercise the plumbing without
a model.

1. **Natural length.** `python src/run_exp5_uncapped.py --split development`
2. **Calibration run** at candidate budgets, write then read:
   `python src/run_exp5_capped.py --split development --allow-unfrozen --tag calib --budgets 24,40,64,96,160,256,384,576 --stage write`
3. **Budgets.** `python src/analysis/analyse_exp5_calibration.py` applies the rule, and
   `python src/freeze_exp5_budgets.py` writes the frozen config. The repository already holds that config, and
   freezing happens once: the script refuses to replace it.
4. **Main run**, for each `--stage` of `write`, `read`, `judge` (`--shard i --shards n` splits the papers):
   `python src/run_exp5_capped.py --config configs/exp5_cap_only_frozen_config.yaml --split main --stage write`
5. **Main analyses.** `python src/analysis/analyse_exp5_capped.py`, then `analyse_exp5_followup.py` and
   `analyse_exp5_conditions.py` in the same folder.
6. **Second answerer.** `python src/run_exp5_cross_reader.py --stage read --reader qwen32`, then `--stage judge`,
   then the main analyses with `--tag xqwen32`.
7. **Successive handoffs.** `python src/run_exp5_repeated.py --stage write`, then `read` and `judge`, then
   `python src/analysis/analyse_exp5_repeated.py`.
8. **Allocation judge.** `python src/analysis/judge_exp5_allocation.py --stage judge` (reads
   `OPENROUTER_API_KEY` from the environment), then `--stage analyse`.

Runs are written to `runs/`, the request cache to `cache/`, and reports to `results/`. Reported token counts
use the summarizer's tokenizer when it is in the local model cache.

## Earlier experiments

The repository began as a broader probe of agent handoffs: fourteen experiments on summaries, repeated
handoffs, retrieval, model heterogeneity, size adaptation, communication budgets, anticipatory context, latent
communication and compression mechanisms. Their code, configs, data, reports and figures will be released with
the public repository.
