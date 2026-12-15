<div align="center">

<img src="assets/banner.svg" alt="FinReason: small models, exact rupees" width="100%">

[![Python](https://img.shields.io/badge/python-3.10%2B-257de0?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-00b894)](LICENSE)
[![CI](https://github.com/lowkey2556/FinReason/actions/workflows/ci.yml/badge.svg)](https://github.com/lowkey2556/FinReason/actions/workflows/ci.yml)
[![IndiaFinBench](https://img.shields.io/badge/IndiaFinBench-440%20questions-f47230)](DATASET_CARD.md)
[![HF model](https://img.shields.io/badge/%F0%9F%A4%97%20model-not%20pushed%20yet-lightgrey)](MODEL_CARD.md)
[![W&B](https://img.shields.io/badge/W%26B-offline%20runs-f2a600?logo=weightsandbiases&logoColor=white)](#reproduce-on-kaggle)

**[Live dashboard](https://lowkey2556.github.io/FinReason/)** · **Demo: HF Space (link added once deployed, see [`demo/`](demo/README.md))** · [Decisions](DECISIONS.md) · [Dataset card](DATASET_CARD.md) · [Model card](MODEL_CARD.md)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/dashboard-dark.png">
  <img src="assets/dashboard.png" alt="FinReason results dashboard" width="90%">
</picture>

</div>

## TL;DR

Big AI models are good at maths but expensive to run. We asked whether a **small, cheap model**, after some extra training, can answer **Indian tax and finance questions** (GST, TDS, income tax, loan EMIs and more) as accurately as a model **5× its size**, or as well as the same small model handed a calculator. We built a 440-question test set with answers computed by code, trained the small model two ways, and measured accuracy, mistakes and running cost. Every number on this page comes from a results file; anything not yet run says **Not run yet**.

## What is this?

- **A question set (IndiaFinBench).** 440 word problems like "an invoice of ₹1,18,000 includes 18% GST: how much is CGST?". The correct answer to each one is calculated by a program from the official rules, so nobody types answers by hand.
- **A small model, trained two ways.** Qwen2.5-1.5B is first *taught with worked examples*, then *trained by trial and reward*: it tries several answers and is nudged toward the ones that are right.
- **Fair comparisons.** The same questions go to the untrained small model, a 5× larger model, and the small model with a calculator tool. Each result has a 95% confidence interval, so small differences are not over-read.
- **A dashboard** that shows all of this in plain language, with a [glossary](https://lowkey2556.github.io/FinReason/#glossary) for every tax and machine-learning term.

<details>
<summary>The same thing, in technical terms</summary>

- **IndiaFinBench**: 440 Indian tax and finance word problems (GST, TDS, income tax old vs new regime, EMI and annuities, depreciation, ratio analysis, Ind AS, GSTR reconciliation). Every gold answer is computed by code from rules frozen to official sources as of 22 Sep 2025.
- **FinReason**: Qwen2.5-1.5B-Instruct post-trained with LoRA SFT, then GRPO with a verifiable correctness reward. Compared against Qwen2.5-7B-Instruct and against the same 1.5B model calling an MCP calculator tool.
- **Serving**: the best model is benchmarked in fp16 and 4-bit on a Kaggle T4, with accuracy, latency and cost per 1k questions side by side.
- **Statistics**: accuracy carries a 95% percentile-bootstrap confidence interval (1,000 resamples over questions, fixed seed 2025), stored in each results file as `accuracy_ci95`. A difference between two systems is called significant only when the paired bootstrap 95% interval of the difference (same questions, same resamples) excludes zero; otherwise it is marked "not significant".
- All numbers below are filled in by `scripts/fill_readme.py` from `results/*.json`. Nothing here is typed by hand.

</details>

## Key results

<!-- RESULTS:START -->
| Model | What it is | Accuracy (95% CI) | Format valid | Avg tokens | p50 latency | Cost / 1k Q |
|---|---|---|---|---|---|---|
| Small model, trained by trial and reward<br><sub>`grpo_small`</sub> | 1.5B + SFT + GRPO | **32.1%** (24.3%–40.0%) | 98.6% | 301 | 24.4 s | $0.160 |
| Small model, taught with examples<br><sub>`sft_small`</sub> | 1.5B + LoRA SFT | **32.9%** (25.0%–40.7%) | 97.1% | 353 | 48.7 s | $0.323 |
| Small model + calculator tool<br><sub>`agent_small_mcp`</sub> | 1.5B + MCP calculator tools | **10.0%** (5.7%–15.0%) | 96.4% | 240 | 37.4 s | $0.354 |
| Trained model, compressed<br><sub>`grpo_small_int4`</sub> | GRPO model, 4-bit serving (transformers) | **24.3%** (17.1%–31.4%) | 92.9% | 292 | 26.3 s | $0.341 |
| Trained model, full precision<br><sub>`grpo_small_fp16_serving`</sub> | GRPO model, fp16 serving (vLLM) | **40.7%** (32.9%–48.6%) | 97.9% | 279 | 18.8 s | $0.244 |
| Small model (untrained)<br><sub>`base_small`</sub> | Qwen2.5-1.5B-Instruct (no tuning) | **18.6%** (12.9%–25.0%) | 77.1% | 322 | 35.0 s | $0.237 |
| Large model (5x bigger)<br><sub>`base_large`</sub> | Qwen2.5-7B-Instruct, 4-bit | **55.0%** (46.4%–62.9%) | 93.6% | 385 | 75.6 s | $0.994 |

<sub>Eval set: 100 templated test questions + 40 handcrafted hard ones. Cost = assumed T4 price x measured wall time (see `pricing_assumption` in each results file). 95% CI: percentile bootstrap over questions, 1,000 resamples, fixed seed 2025.</sub>
<!-- RESULTS:END -->

<p align="center"><img src="assets/accuracy_by_system.png" alt="Accuracy by model, best first, with 95% confidence intervals" width="80%"></p>
<p align="center"><img src="assets/efficiency_frontier.png" alt="Accuracy vs cost per 1k questions" width="70%"></p>

<details>
<summary>Resume bullets (auto-filled; pending ones keep their placeholders)</summary>

<!-- BULLETS:START -->
- Built IndiaFinBench, a 440-question Indian tax and finance benchmark (GST, TDS, income tax, Ind AS) with programmatically verified gold answers and rules frozen to official CBIC and Income Tax Department sources.
- Post-trained Qwen2.5-1.5B with LoRA SFT + GRPO, lifting accuracy from 18.6% to 32.1% (+13.6 pts) versus 55.0% for a 7B model.
- Compared post-training with tool use: the same 1.5B model calling an MCP calculator scored 10.0%.
- Served the tuned model with 4-bit weights at 24.3% accuracy, 26.3 s p50 latency and an estimated $0.34 per 1k questions on a T4.
<!-- BULLETS:END -->

</details>

## Research question

Can a small model that has been trained a little more match a model five times bigger, or the small model with a calculator, on Indian tax maths? And which option is cheapest to run?

<details>
<summary>Technical framing</summary>

Can a 1.5B model, post-trained with LoRA SFT and GRPO, match or beat **(a)** a ~7B base model and **(b)** the same small model given an exact calculator through MCP, on Indian financial and tax numerical reasoning? And what does each option cost to serve?

The bet is that most errors on this kind of task are rule errors (wrong slab, wrong threshold, intra- vs inter-state GST), not arithmetic errors. A tool fixes arithmetic; training can fix rules. The error taxonomy in the dashboard tests that directly.

</details>

## Architecture

Questions are generated and checked by code, sent to each model on free Kaggle GPUs, scored, and written to results files that feed this README and the dashboard.

<details>
<summary>Pipeline diagram</summary>

```mermaid
flowchart LR
  subgraph Data
    R[rules.py<br/>FY2025-26 rules + sources] --> T[25 templates]
    T --> G[generate.py<br/>seed 2025]
    H[40 handcrafted<br/>code-checked] --> V
    G --> V[validate_dataset.py]
  end
  V --> S1[01 baselines<br/>base_small, base_large, agent_small_mcp]
  F[FinQA traces] --> S2
  S1 -->|teacher traces| S2[02 LoRA SFT]
  S2 --> S3[03 GRPO<br/>correctness + format + length]
  S3 --> S4[04 serving<br/>fp16 vs 4-bit]
  M[MCP server<br/>calculator, gst_split] <--> S1
  S1 & S2 & S3 & S4 --> J[(results/*.json<br/>schema-checked)]
  J --> README[fill_readme.py + charts]
  J --> D[React dashboard<br/>GitHub Pages]
```

Training and evaluation run on Kaggle (T4 x2) as four chained notebooks pushed by `scripts/kaggle.py`. Everything else, including a mock-model smoke run of the whole pipeline, runs on a laptop CPU.

</details>

## IndiaFinBench overview

Eight kinds of question, from everyday GST bills to accounting standards. Each one has a step-by-step worked solution generated from the same code that computes its answer; the dashboard shows them.

<details>
<summary>Categories, sources and splits</summary>

| Category | What it tests | Source |
|---|---|---|
| GST | CGST/SGST vs IGST split, input tax credit, reverse charge | CBIC, Notification 9/2025-CT(Rate) |
| TDS | 194C, 194J, 194I, 194H, 194A thresholds and rates | Income Tax Department threshold table |
| Income tax | Old vs new regime, 87A rebate with marginal relief, cess | Finance Act 2025 slabs |
| Interest | EMI, total interest, compound interest, annuity FV | Formula |
| Depreciation | SLM, WDV, Income Tax block rates | IT Rules Appendix I |
| Ratios | Current, quick, D/E, ICR, NPM, ROE from tables | Formula |
| Ind AS | 116 leases, 115 allocation, 2 NRV, 109 EIR | MCA Ind AS |
| GSTR recon | GSTR-2B vs books, GSTR-1 vs 3B, late-payment interest | CGST Act s.50 |

Splits: train 250 / val 50 / test 100 (stratified, seed 2025) plus 40 handcrafted hard questions with worked solutions, all in test. `scripts/validate_dataset.py` recomputes every gold answer and checks schema, duplicates and train/test context leakage. Details in [DATASET_CARD.md](DATASET_CARD.md).

</details>

## Quickstart

```bash
git clone https://github.com/lowkey2556/FinReason.git && cd FinReason
python -m venv .venv && source .venv/bin/activate
make install          # pip install -e ".[dev,track,charts]"
make data             # regenerate + validate IndiaFinBench
make test lint        # pytest + ruff
make smoke            # whole pipeline on CPU with a mock model and a tiny random model
make dashboard        # copy results into the dashboard and build it
make dashboard-dev    # Vite dev server
```

Smoke outputs go to `results/smoke/` and are labelled **SMOKE TEST — mock model, not a real result** everywhere they appear.

<details>
<summary>Tech stack</summary>

- **Python**: transformers, TRL (SFT + GRPO), PEFT (LoRA), bitsandbytes, vLLM, official MCP Python SDK, jsonschema, W&B (offline) + Weave.
- **Dashboard**: React 19, TypeScript (strict), Vite, Tailwind CSS 4, shadcn-style components on Radix, Recharts, lucide-react, Framer Motion, Vitest, ESLint + Prettier. Deployed to GitHub Pages by `.github/workflows/pages.yml`.
- **Demo**: Gradio app in `demo/`, ready for Hugging Face Spaces.
- **CI**: ruff, pytest, dataset validation, dashboard lint/test/build.

</details>

## Reproduce on Kaggle

```bash
export KAGGLE_API_TOKEN=...      # never commit it
export KAGGLE_USER=<your-kaggle-username>
python scripts/kaggle.py dataset             # upload IndiaFinBench + the finreason wheel as a private dataset
python scripts/kaggle.py push 01             # then 02, 03, 04 once each finishes
python scripts/kaggle.py status 01
python scripts/kaggle.py output 01           # downloads, schema-checks and copies results/*.json
python scripts/fill_readme.py && python scripts/make_charts.py
```

| Notebook | Produces | Runs on |
|---|---|---|
| `01_baselines` | `base_small`, `base_large`, `agent_small_mcp`, teacher traces | Kaggle T4 x2 |
| `02_sft` | LoRA adapter, `sft_small` | Kaggle T4 x2 |
| `03_grpo` | GRPO adapter, reward/entropy curves, `grpo_small` | Kaggle T4 x2 |
| `04_serving` | `grpo_small_fp16_serving`, `grpo_small_int4` | Kaggle T4 x2 |

No `HF_TOKEN` or `WANDB_API_KEY` was available for the reference runs, so W&B logs offline (the run folders are in each notebook's output) and the Hugging Face push cell is skipped. Add either as a Kaggle secret and the notebooks use it.

## Repo structure

<details>
<summary>Tree</summary>

```
FinReason/
├── src/finreason/
│   ├── data/        rules.py, templates.py, generate.py, io.py
│   ├── evals/       scoring, metrics, prompts, backends (mock/HF/vLLM), run, results schema
│   ├── agent/       safe AST calculator, MCP server, tool-calling loop
│   └── train/       LoRA SFT, GRPO, rewards, FinQA loader
├── data/            train / val / test / handcrafted .jsonl
├── notebooks/       01_baselines … 04_serving (generated by scripts/build_notebooks.py)
├── results/         schema.json, real results, smoke/ (mock, labelled)
├── dashboard/       React + TypeScript dashboard
├── demo/            Gradio app for HF Spaces
├── scripts/         validate_dataset, kaggle, fill_readme, make_charts, secret_scan
├── tests/           pytest suite
└── assets/          banner, charts, dashboard screenshot
```

</details>

## Limitations & what failed

- Questions are templated. They test rule application and arithmetic on clean inputs, not reading messy invoices or legal ambiguity. The 40 handcrafted items are a partial check on that.
- Rules are frozen at 22 Sep 2025. Rules that could not be verified verbatim against an official source (for example the 2% TDS rate on technical services under 194J) were left out; see [DECISIONS.md](DECISIONS.md).
- Cost per 1k questions is an estimate: an assumed T4 hourly price times measured wall time, not a cloud bill.
- One run per system, no seeds sweep, so small differences between systems are within noise.
- Income tax is still the hardest topic. In v0.1 every model scored 0% because the questions did not state the FY 2025-26 slabs and models used older ones from memory; v0.2 states the slabs, rebate and cess in every income-tax question (see [DECISIONS.md](DECISIONS.md)). The 7B model now gets 11.8%; the 1.5B models still get 0%; for example, one answer taxed the whole income in the nil band and then added 4% of the income as cess.
- The calculator agent (10.0%) still does worse than the plain small model. After a one-time reminder, 96.4% of its replies end with a valid `ANSWER:` line (50.7% in v0.1), so the remaining misses are wrong rules or formulas (113 of 140), not format: the tool does exact arithmetic on whatever formula the small model picks.
- GRPO after SFT (32.1%) is not distinguishable from SFT alone (32.9%) on this test set; its gain is mainly cost: shorter answers, about half the SFT model's cost per 1,000 questions.
- Serving (notebook 04): the vLLM version on Kaggle no longer supports in-flight bitsandbytes 4-bit, so the 4-bit run fell back to transformers while fp16 ran on vLLM; the two serving rows use different engines. The like-for-like comparison is on transformers: fp16 `grpo_small` 32.1% at $0.160 per 1k vs 4-bit `grpo_small_int4` 24.3% at $0.341 (a significant 7.8-point drop) (bitsandbytes dequantisation made it slower, so 4-bit saved memory but not money on a T4). The same fp16 weights scored 40.7% on vLLM vs 32.1% on transformers (paired 95% CI of the gap +2.1 to +15.7 points). Both decode greedily, so the gap comes from the engines themselves (kernels, numerics, prompt templating); it was not investigated further, and the vLLM number is reported as its own system rather than as the GRPO model's score.
- Kaggle runs pushed from the CLI sometimes sat queued for hours; notebook 02 was started from the Kaggle web UI instead. Kernels pin the dataset version at push time, so a run pushed before a new dataset version finished processing used the old data; that run was discarded and re-pushed. The first 02 run failed on Kaggle's preinstalled torchao, which the notebooks now uninstall.
- What failed or was skipped during the reference runs is recorded in [DECISIONS.md](DECISIONS.md) and [CHANGELOG.md](CHANGELOG.md).

## Citation

```bibtex
@software{finreason2026,
  author  = {R Lok Pradeep},
  title   = {FinReason and IndiaFinBench: post-training small models for Indian financial reasoning},
  year    = {2026},
  version = {0.1.0},
  url     = {https://github.com/lowkey2556/FinReason}
}
```

## License

MIT, see [LICENSE](LICENSE). Rule texts belong to their publishers; the dataset cites each source URL.
