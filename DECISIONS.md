# Decisions

Choices made while building FinReason without stopping to ask. Each row says what was picked and why.

| Decision | Options | Choice | Reason |
|---|---|---|---|
| Small model | Qwen2.5-1.5B-Instruct, Llama-3.2-1B, Gemma-3-1B | Qwen2.5-1.5B-Instruct | Strong maths for its size, native tool-calling chat template (needed for the MCP agent), permissive licence. |
| Large baseline | Qwen2.5-7B-Instruct, Llama-3.1-8B | Qwen2.5-7B-Instruct in 4-bit NF4 | Same family isolates the effect of scale; 4-bit fits one 16 GB T4. |
| Rule snapshot | FY 2025-26 (Act of 1961), FY 2026-27 (Income-tax Act 2025) | FY 2025-26, GST rates from 22 Sep 2025 | Every rate could be checked against official pages; the 2025 Act renumbers sections and was not modelled. |
| Rule verification | Include every rule, include verified only | Verified only | New-regime slabs, 87A, standard deductions and cess (Income Tax Dept tables); TDS thresholds and rates after Finance Act 2025; GST 5/18/40% slabs (CBIC Notification 9/2025-CT(Rate)). |
| Excluded rule: 194J technical services 2% | Include, exclude | Excluded | The 2% technical-services rate could not be confirmed verbatim on an official page during the build; only the 10% professional-fees rate is used. |
| Excluded rule: senior-citizen slabs and surcharge | Include, exclude | Excluded | Not verified in this build; templates keep income under Rs 50 lakh and age under 60. |
| Rates in question text | Implicit (model must know), explicit | Explicit rates and thresholds | Tests reasoning and rule application rather than memorised, date-sensitive rates; keeps gold answers unambiguous. |
| Gold answers | Hand-computed, programmatic | Programmatic from template parameters; handcrafted items checked by evaluating an expression | `validate_dataset.py` recomputes every gold answer. |
| Answer format and scoring | Exact match, relative tolerance | `ANSWER: <number>` with relative tolerance (0.2-1%) | Rounding differences in rupees should not fail an otherwise correct answer; strict format keeps parsing reliable. |
| Accuracy without an ANSWER line | Lenient (last number), strict | Strict | Format compliance is part of the task; the lenient number is still used for error tagging. |
| Error taxonomy | LLM judge only, heuristics only | Heuristic auto-tags, optional `--judge` re-tag | Deterministic and free by default; the judge is available but not run in the notebooks. |
| SFT data for IndiaFinBench | Hand-written rationales, template rationales, teacher traces | Rejection-sampled 7B teacher traces (correct only) + FinQA programs | Real reasoning text without writing 250 rationales; incorrect traces are dropped. |
| Training stack | Unsloth + TRL, plain TRL + PEFT | Plain TRL + PEFT + bitsandbytes | The Kaggle image ships transformers 5.x and TRL 1.20; the same versions were tested locally on a tiny model. Unsloth pins and patches would add a second failure mode for the 3-retry budget. |
| Precision on T4 | bf16, fp16, 4-bit QLoRA for 1.5B | fp16 base + fp32 LoRA for 1.5B; 4-bit only for 7B | T4 has no bf16; 1.5B fits in fp16 and 4-bit would cost accuracy. |
| Multi-GPU | DDP, DataParallel, one process per GPU | One process per GPU (`CUDA_VISIBLE_DEVICES`) | Avoids DataParallel quirks with gradient checkpointing; notebook 01 runs small and large models in parallel on the two T4s. |
| GRPO KL | beta > 0 with a reference model, beta = 0 | beta = 0 | TRL's current default; saves a model copy in T4 memory. Reward hacking is watched with entropy, constant-answer and sample probes instead. |
| Length penalty unit | Tokens, words | Words × 1.3 as a token proxy | Reward functions receive text; a tokenizer call per completion is not worth it for a soft penalty. |
| Serving quantization | AWQ, GPTQ, bitsandbytes | vLLM with in-flight bitsandbytes 4-bit, transformers fallback | No calibration step and no extra quantization library; the notebook records which backend actually ran. |
| Cost estimate | Cloud bill, assumed price × time | Assumed USD 0.35 per T4 GPU-hour × measured wall time | Kaggle is free; the assumption is stored in every results file and is configurable. |
| Experiment tracking | W&B online, offline | Offline when `WANDB_API_KEY` is missing | No key was provided; runs can be synced later with `wandb sync`. |
| HF Hub push | Push, skip | Skipped (no `HF_TOKEN`) | Adapters stay in the Kaggle notebook outputs; push cells run automatically when the secret exists. |
| MCP SDK | v1 FastMCP, v2 MCPServer | v2 (`mcp>=2.3`, `MCPServer`, `Client`) | Current official SDK; FastMCP was renamed in 2.x. |
| Agent batching | One question at a time, lockstep batches | Lockstep batches across questions | Same tool semantics, several times faster on a GPU. |
| HTML dashboard → React + TypeScript | Single-file HTML + Chart.js, React + Vite | React + TypeScript + Vite + Tailwind + shadcn-style components + Recharts | Production-grade UI, typed against the results schema, unit-tested loader and a live GitHub Pages deploy. |
| shadcn/ui components | shadcn CLI, hand-vendored | Hand-vendored (Card, Button, Badge, Select, Tabs on Radix) | The shadcn registry was not reachable from the build environment; the components follow shadcn's source pattern. |
| Heatmap library | ECharts, CSS grid | CSS grid table | Accessible (a real table with labels in every cell) and no extra 1 MB dependency. |
| Palette | Ad hoc, validated | Validated categorical palette (CVD ΔE ≥ 10 adjacent, both themes) | Checked with a palette validator; colour follows the system, never its rank. |
| Smoke results | Hide, show labelled | Show labelled and faded; real results replace them per system | The dashboard renders before GPU runs while never passing mock output off as real. |
| Kaggle username in scripts | Hard-coded, env var | `KAGGLE_USER` env var | No hard-coded accounts or secrets in the repo. |
| Typography | Inter only, Google Fonts at runtime, self-hosted families | Space Grotesk (display, KPIs, nav), Inter (text), JetBrains Mono (numbers, outputs, ticks) via `@fontsource`; scale 12/14/16/20/24/32/40 | One self-hosted type system across dashboard, Design System, banner SVG (embedded WOFF2) and matplotlib (bundled OFL TTFs in `assets/fonts`). |
| Colour palette | Original blue/orange set, Raghu's five base colours | Slate `#2a3f3f`, forest `#467750`, light green `#89c07e`, mist `#e0e8e2`, gold `#f0cd6e` + added series/error colours | Base colours fixed by the owner; added colours tuned until the dataviz validator passed CVD and normal-vision separation in both themes. Gold only for `grpo_small` and the headline KPI; light green and gold never as text on light backgrounds. Systems ordered grpo_small first everywhere. |
| Accuracy uncertainty | Point estimates only, bootstrap CI | 95% percentile bootstrap over questions (1,000 resamples, seed 2025), stored as `accuracy_ci95` | Shows whether a gap is real; overlapping intervals are labelled "not significant" in the dashboard. |
| Agent smoke run | Show oracle mock result, hide it | Hide: `make smoke` still runs it as a plumbing test but writes to `.cache/` | The mock agent backend knows the gold answers, so its 100% says nothing; the agent shows "Not run yet" until a real run. |
| Error colours | One 5-step ramp, two families | Terracotta for reasoning mistakes, grey-green for output problems (owner's shades; arithmetic-slip light shade and wrong-rule dark shade nudged within hue for colour-blind separation) | Grouped legend matches stack order. |
| Logo | Coloured square, owner's mark | Owner-supplied `assets/logo.svg` (slate square, forest "f", light-green "r", gold full stop), thicker `favicon.svg`, 32 px and 180 px PNGs | The gold full stop is the owner's one exception to "gold only for grpo_small and the headline KPI". |
| Names | Code names, plain names first | Plain names ("Small model, trained by trial and reward") with code names as secondary text, plus a glossary | Readable by non-experts; code names stay for reproducibility. |
| Surfaces | Green-tinted slate, neutral charcoal | Neutral charcoal (dark default `#131615`/`#1b1f1e`, light `#fafaf8`/`#fff`); greens and gold as accents only; base models muted grey-green | Owner found green-on-green too heavy. Headline and KPIs show real results only; with none, "Results pending: training runs in progress". |
