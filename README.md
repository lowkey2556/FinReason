<div align="center">

<img src="assets/banner.svg" alt="FinReason: small models, exact rupees" width="100%">

[![Python](https://img.shields.io/badge/python-3.10%2B-257de0?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-00b894)](LICENSE)
[![CI](https://github.com/lowkey2556/FinReason/actions/workflows/ci.yml/badge.svg)](https://github.com/lowkey2556/FinReason/actions/workflows/ci.yml)
[![IndiaFinBench](https://img.shields.io/badge/IndiaFinBench-440%20questions-f47230)](DATASET_CARD.md)
[![HF model](https://img.shields.io/badge/%F0%9F%A4%97%20model-not%20pushed%20yet-lightgrey)](MODEL_CARD.md)
[![W&B](https://img.shields.io/badge/W%26B-offline%20runs-f2a600?logo=weightsandbiases&logoColor=white)](#reproduce-on-kaggle)

**[Live dashboard](https://lowkey2556.github.io/FinReason/)** · **Demo: HF Space (link added once deployed, see [`demo/`](demo/README.md))** · [Decisions](DECISIONS.md) · [Dataset card](DATASET_CARD.md) · [Model card](MODEL_CARD.md)

<img src="assets/dashboard.png" alt="FinReason results dashboard" width="90%">

</div>

## TL;DR

- **IndiaFinBench**: 440 Indian tax and finance word problems (GST, TDS, income tax old vs new regime, EMI and annuities, depreciation, ratio analysis, Ind AS, GSTR reconciliation). Every gold answer is computed by code from rules frozen to official sources as of 22 Sep 2025.
- **FinReason**: Qwen2.5-1.5B-Instruct post-trained with LoRA SFT, then GRPO with a verifiable correctness reward. Compared against a 7B model and against the same 1.5B model calling an MCP calculator tool.
- **Serving**: the best model is benchmarked in fp16 and 4-bit on a Kaggle T4, with accuracy, latency and cost per 1k questions side by side.
- All numbers below are filled in by `scripts/fill_readme.py` from `results/*.json`. A system with no real results file shows **Not run yet**. Nothing here is typed by hand.

## Key results

<!-- RESULTS:START -->
| System | Model | Accuracy | Format valid | Avg tokens | p50 latency | Cost / 1k Q |
|---|---|---|---|---|---|---|
| `base_small` | Qwen2.5-1.5B-Instruct (no tuning) | Not run yet | | | | |
| `base_large` | Qwen2.5-7B-Instruct, 4-bit | Not run yet | | | | |
| `sft_small` | 1.5B + LoRA SFT | Not run yet | | | | |
| `grpo_small` | 1.5B + SFT + GRPO | Not run yet | | | | |
| `agent_small_mcp` | 1.5B + MCP calculator tools | Not run yet | | | | |
| `grpo_small_int4` | GRPO model, 4-bit serving | Not run yet | | | | |
| `grpo_small_fp16_serving` | GRPO model, fp16 serving | Not run yet | | | | |

<sub>Eval set: 100 templated test questions + 40 handcrafted hard ones. Cost = assumed T4 price x measured wall time (see `pricing_assumption` in each results file).</sub>
<!-- RESULTS:END -->

<p align="center"><img src="assets/efficiency_frontier.png" alt="Accuracy vs cost per 1k questions" width="70%"></p>

<details>
<summary>Resume bullets (auto-filled; pending ones keep their placeholders)</summary>

<!-- BULLETS:START -->
- Built IndiaFinBench, a 440-question Indian tax and finance benchmark (GST, TDS, income tax, Ind AS) with programmatically verified gold answers and rules frozen to official CBIC and Income Tax Department sources.
- Post-trained Qwen2.5-1.5B with LoRA SFT + GRPO, lifting accuracy from {base_small_acc} to {grpo_small_acc} ({grpo_delta_pts} pts) versus {base_large_acc} for a 7B model. *(pending real results)*
- Compared post-training with tool use: the same 1.5B model calling an MCP calculator scored {agent_acc}. *(pending real results)*
- Served the tuned model with 4-bit weights at {int4_acc} accuracy, {int4_p50} p50 latency and an estimated {int4_cost} per 1k questions on a T4. *(pending real results)*
<!-- BULLETS:END -->

</details>

## Research question

Can a 1.5B model, post-trained with LoRA SFT and GRPO, match or beat **(a)** a ~7B base model and **(b)** the same small model given an exact calculator through MCP, on Indian financial and tax numerical reasoning? And what does each option cost to serve?

The bet is that most errors on this kind of task are rule errors (wrong slab, wrong threshold, intra- vs inter-state GST), not arithmetic errors. A tool fixes arithmetic; training can fix rules. The error taxonomy in the dashboard tests that directly.

## Architecture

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

## IndiaFinBench overview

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
