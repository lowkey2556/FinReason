---
license: mit
base_model: Qwen/Qwen2.5-1.5B-Instruct
library_name: peft
tags: [lora, grpo, sft, trl, finance, tax, india]
datasets: [IndiaFinBench]
pipeline_tag: text-generation
---

# FinReason-1.5B (LoRA, SFT + GRPO)

LoRA adapters for Qwen2.5-1.5B-Instruct, trained to solve Indian financial and tax calculations and end with `ANSWER: <number>`.

> Status: the adapter has not been pushed to the Hugging Face Hub (no `HF_TOKEN` was available). Evaluation numbers live in `results/*.json` and the README table, which is generated from them. This card states no numbers of its own.

## Training

1. **SFT** (`notebooks/02_sft.ipynb`): LoRA r=16, alpha=32 on all attention and MLP projections. Data: up to 1,200 FinQA training programs turned into step-by-step traces, plus correct teacher traces from Qwen2.5-7B-Instruct on the IndiaFinBench train split. Completion-only loss.
2. **GRPO** (`notebooks/03_grpo.ipynb`): TRL `GRPOTrainer` on the train split, 8 generations per prompt, rewards = correctness (1.0 within tolerance) + format (0.2 for a parseable `ANSWER:` line) - length penalty (beyond ~400 tokens, capped at 0.2). No KL term (beta 0). Reward-hacking checks: answer entropy, constant-answer fraction and a sample table logged every 25 steps.

Hardware: Kaggle T4 x2, fp16.

## Evaluation

IndiaFinBench test (100) + handcrafted (40). Metrics: accuracy within tolerance, format-valid rate, by category and difficulty, output tokens, p50/p95 latency, estimated cost per 1k questions. See the README results table and the dashboard.

## Intended use

Research and education on small-model reasoning. Not tax, legal or investment advice; always check figures against current law.

## Limitations

Trained on templated questions with rules frozen at 22 Sep 2025. Expect failures on rules that changed after that date, on messy real documents, and on categories outside the eight covered.
