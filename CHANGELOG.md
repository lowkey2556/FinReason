# Changelog

## v0.2.0 (2026-12-14)

- IndiaFinBench: income-tax items now state the FY 2025-26 slab rules in the question (gold answers unchanged).
- Agent: one reminder turn when a tool-using reply ends without the `ANSWER:` line; stronger agent system prompt.
- All Kaggle notebooks re-run on the updated benchmark, including serving (04): 4-bit fell back to transformers because vLLM dropped bitsandbytes.
- Dashboard: "not significant" now comes from a paired bootstrap of the difference, not interval overlap.

## v0.1.0 (2026-12-14)

- IndiaFinBench: 440 questions (250/50/100 + 40 handcrafted), rules frozen at 22 Sep 2025, validation script.
- Evaluation harness: answer parsing, tolerance scoring, error taxonomy, metrics, JSON schema, W&B offline logging.
- MCP server with a safe calculator and GST split tool; batched tool-calling agent loop.
- LoRA SFT and GRPO training code with reward-hacking probes.
- Four Kaggle notebooks and an orchestration script.
- React + TypeScript dashboard with GitHub Pages deploy; Gradio demo for HF Spaces.
- CPU smoke pipeline with clearly labelled mock results.
