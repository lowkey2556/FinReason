---
title: FinReason
emoji: 🧮
colorFrom: blue
colorTo: orange
sdk: gradio
app_file: app.py
pinned: false
license: mit
---

# FinReason demo

Side-by-side `base_small` vs `grpo_small` on IndiaFinBench questions. Runs on CPU.

## Deploy to Hugging Face Spaces

1. Push the adapters from notebooks 02 and 03 (they push automatically when `HF_TOKEN` is set as a Kaggle secret).
2. Create a Gradio Space, then from the repo root:
   ```bash
   cp -r src/finreason demo/finreason && mkdir -p demo/data && cp data/test.jsonl data/handcrafted.jsonl demo/data/
   cd demo && git init && git remote add space https://huggingface.co/spaces/<user>/finreason
   git add . && git commit -m "Deploy FinReason demo" && git push space HEAD:main
   ```
3. In the Space settings add variables `SFT_ADAPTER_REPO` and `GRPO_ADAPTER_REPO` (and secret `HF_TOKEN` if the repos are private).
