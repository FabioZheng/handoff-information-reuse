# Query-aware handoffs on natural documents

When one agent passes work to another, it often condenses a long document into a short note, and the next
agent answers from that note alone. This repository holds a controlled study of what happens when the writer
knows the question the next agent will ask. A **query-aware** writer sees the current question; a **generic**
writer sees none. Both write under the same word budget, and both notes are scored on the current question and
on the document's other, **held-out** questions.

## Main results

200 QASPER papers, six word budgets (96–256 words), every question serving once as the current question;
Mistral-Small-3.2-24B writes and reads.

- **Knowing the question shortens the note.** Without a budget, query-aware notes have a median of 198 words
  against 279 for generic notes (QASPER) and 86 against 476 (SQuAD).
- **Same budget, different allocation.** A query-aware summary gains +0.22 to +0.11 token F1 on the current
  question and loses 0.05 to 0.11 on held-out questions; the loss grows with the budget (all six budgets
  significant after Holm correction).
- **Extra room goes elsewhere.** Normalised retention of the full paper's held-out value rises from 30% to 61%
  for generic summaries and from 12% to 25% for query-aware summaries.
- **Length accounts for little of it.** At matched delivered length the held-out difference is −0.070
  [−0.083, −0.057] (85% of notes matched).
- **Robust.** The pattern holds with Qwen3-32B as reader (mean −0.078) and stays flat over five successive
  rewrites of the note.
- **Distance decides.** Held-out questions whose annotated evidence overlaps the current question's lose
  nothing; those answered elsewhere in the paper lose about 0.10.
- **Sentence copiers hedge.** A writer that copies source sentences shows a small held-out cost: −0.007 with
  the main reader, −0.022 with the second.

Reports and figures: [`results/exp5_cap_only/`](results/exp5_cap_only/). The main report is
[`main/b58e4132a923/report.md`](results/exp5_cap_only/main/b58e4132a923/report.md); retention, evidence and
allocation are in [`followup/`](results/exp5_cap_only/main/b58e4132a923/followup/report.md), moderators in
[`conditions/`](results/exp5_cap_only/main/b58e4132a923/conditions/report.md), the second reader in
[`b58e4132a923-xqwen32/`](results/exp5_cap_only/main/b58e4132a923-xqwen32/report.md), repeated handoffs in
[`b58e4132a923-repeated/`](results/exp5_cap_only/main/b58e4132a923-repeated/report.md), and the sentence-level
judge in [`allocation_judge_v3c/`](results/exp5_cap_only/main/b58e4132a923/allocation_judge_v3c/report.md).

## Layout

| Path | Contents |
|---|---|
| `src/run_exp5_*.py` | the study's runners: no-budget length, capped write/read/judge, second reader, repeated handoff |
| `src/exp5_prompts.py` | the writer prompts (Experiment 5's pair plus the budget clause) |
| `src/reuse_common.py`, `src/vllm_backend.py` | cohort, reader and judge prompts, local vLLM inference |
| `src/freeze_exp5_budgets.py`, `src/exp5_runs.py` | budget freezing; which stored run later stages build on |
| `src/analysis/` | calibration, main, follow-up, conditions and repeated-handoff analyses; allocation judge; forced-fill diagnostic |
| `src/run_chain.py`, `src/run_summary_generalization.py`, other `src/*.py` | the Experiment 5 prompt strings and shared helpers the study imports |
| `tests/` | offline selftests: prompts, capped runner, analysis, budget freeze |
| `configs/exp5_cap_only_config.yaml` | study template, including the pre-registered budget rule |
| `configs/exp5_cap_only_frozen_config.yaml` | the frozen config of the main run (written by `freeze_exp5_budgets.py`) |
| `configs/reuse_config.yaml`, other `configs/` | cohort settings and the configs the inherited modules load |
| `data/reuse_v2/` | the cohort: development (40 SQuAD + 40 QASPER) and main (200 + 200) documents with questions and evidence |
| `results/` | reports and figures; result tables and raw runs stay local |
| `docs/PROMPTS.md` | every prompt, verbatim |

## Design

**Prompts.** The writer prompt is Experiment 5's minimal pair, reused byte for byte, plus one clause appended
to both arms: "Your handoff message must contain at most {cap} words." The only difference between the arms is
the line "Question the final agent must answer: …". Summaries write prose; sentence copiers return sentence IDs,
and the chosen sentences are copied in source order up to the budget. The reader sees only the note and the
question. See [docs/PROMPTS.md](docs/PROMPTS.md).

**Cohort.** Complete SQuAD articles and QASPER papers of 800–8,000 words, with 4 questions per SQuAD article and
up to 6 per QASPER paper, split into disjoint development and main cohorts. QASPER questions come from readers of
the title and abstract and carry annotated evidence.

**Budgets.** A calibration run on the development cohort applied a rule fixed in advance: a budget counts when it
binds at least half of the generic notes and generic retention is between 0.2 and 0.8. QASPER passed from 96 to
256 words, giving the six budgets 96, 120, 144, 176, 208 and 256. SQuAD did not pass and marks the boundary of
the claim.

**Models.** Mistral-Small-3.2-24B (writer and reader), Qwen3-32B (second reader) and Phi-4 (answer judge) run
locally with vLLM at the revisions pinned in the frozen config. The sentence-level allocation judge is a cascade
of low-cost hosted models, validated against hand labels before use (about $2 for the 200 papers).

**Measures.** Token F1 against the gold answers; normalised retention
R = (U − U_closed-book) / (U_full-source − U_closed-book) on the questions each note is scored on;
annotated-evidence recall by distance from the current question; and 95% bootstrap intervals over papers.

**Run identity.** Each run's folder name is a hash of the protocol code and config
(`run_exp5_capped.protocol_hash`), so any edit to the protocol starts a new run. The stored main run is
`b58e4132a923`. The code now hashes to `9f0e103c5524`: shared modules and data paths were renamed after the run,
without behavioural change. `src/exp5_runs.py` maps exactly that hash to the stored run.

## Reproducing

```bash
pip install -r requirements.txt            # analysis and selftests
pip install -r requirements-gpu.txt        # writer, reader and judge stages (vLLM, GPU)
python tests/selftest_exp5_prompts.py      # likewise selftest_exp5_capped, _analysis, _freeze
```

The pipeline, in order (each script's `--help` lists its options; pass `--config` explicitly):

1. `src/run_exp5_uncapped.py`: note length without a budget, development cohort.
2. `src/run_exp5_capped.py --config configs/exp5_cap_only_config.yaml --split development --allow-unfrozen ...`:
   the calibration run at candidate budgets.
3. `src/analysis/analyse_exp5_calibration.py` then `src/freeze_exp5_budgets.py`: apply the rule and write the
   frozen config.
4. `src/run_exp5_capped.py --config configs/exp5_cap_only_frozen_config.yaml --split main --stage write|read|judge`:
   the main run (shardable with `--shard/--shards`).
5. `src/analysis/analyse_exp5_capped.py`, `analyse_exp5_followup.py`, `analyse_exp5_conditions.py`: the reports.
6. `src/run_exp5_cross_reader.py --reader qwen32` and `src/run_exp5_repeated.py`, each followed by its analysis.
7. `src/analysis/judge_exp5_allocation.py --stage judge` (needs `OPENROUTER_API_KEY`), then `--stage analyse`.

Runs write to `runs/` and reports to `results/`.

## Earlier experiments

The repository began as a broader probe of agent handoffs: fourteen experiments on summaries, repeated
handoffs, retrieval, model heterogeneity, size adaptation, communication budgets, anticipatory context, latent
communication and compression mechanisms. Their code, configs, data, reports and figures will be released with
the public repository.
