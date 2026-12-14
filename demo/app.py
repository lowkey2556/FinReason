"""FinReason demo: compare base_small and grpo_small side by side on IndiaFinBench questions.

Runs on CPU (Hugging Face Spaces free tier works, slowly). Configure with environment variables:
    BASE_MODEL         base model id (default Qwen/Qwen2.5-1.5B-Instruct)
    SFT_ADAPTER_REPO   Hub repo of the SFT LoRA adapter (merged into the base first)
    GRPO_ADAPTER_REPO  Hub repo of the GRPO LoRA adapter (applied on top of base+SFT)
    HF_TOKEN           only needed if the adapter repos are private
Without the adapter repos the app still runs and says the GRPO model is not configured.
"""

from __future__ import annotations

import os
import sys
from functools import cache
from pathlib import Path

import gradio as gr

HERE = Path(__file__).resolve().parent
for candidate in (HERE, HERE.parent / "src"):
    if (candidate / "finreason").is_dir():
        sys.path.insert(0, str(candidate))

from finreason.data.io import load_split  # noqa: E402
from finreason.evals.prompts import build_messages  # noqa: E402
from finreason.evals.scoring import is_correct, parse_answer  # noqa: E402

BASE_MODEL = os.environ.get("BASE_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
SFT_REPO = os.environ.get("SFT_ADAPTER_REPO")
GRPO_REPO = os.environ.get("GRPO_ADAPTER_REPO")
MAX_NEW_TOKENS = int(os.environ.get("MAX_NEW_TOKENS", "512"))
DATA_DIR = next((p for p in (HERE / "data", HERE.parent / "data") if (p / "test.jsonl").exists()), None)
ITEMS = load_split(DATA_DIR, "eval") if DATA_DIR else []
BY_LABEL = {f"{it['id']} · {it['question'][:70]}": it for it in ITEMS}


@cache
def load(which: str):
    """Loads ``base`` or ``grpo`` (base + merged SFT + GRPO adapter) on CPU, once."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(BASE_MODEL)
    model = AutoModelForCausalLM.from_pretrained(BASE_MODEL, dtype=torch.float32)
    if which == "grpo":
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, SFT_REPO).merge_and_unload()
        model = PeftModel.from_pretrained(model, GRPO_REPO).merge_and_unload()
    return tok, model.eval()


def generate(which: str, item: dict) -> str:
    """Greedy answer from one model."""
    import torch

    tok, model = load(which)
    prompt = tok.apply_chat_template(build_messages(item), add_generation_prompt=True, tokenize=False)
    enc = tok(prompt, return_tensors="pt")
    with torch.no_grad():
        out = model.generate(**enc, max_new_tokens=MAX_NEW_TOKENS, do_sample=False)
    return tok.decode(out[0, enc["input_ids"].shape[1] :], skip_special_tokens=True)


def verdict(text: str, item: dict) -> str:
    """One-line summary of the parsed answer against gold (when gold is known)."""
    pred, valid = parse_answer(text)
    if "gold_answer" not in item:
        return f"Parsed answer: {pred}" if valid else "No ANSWER line"
    ok = valid and is_correct(pred, item["gold_answer"], item["tolerance"])
    return f"{'✓ correct' if ok else '✗ wrong'} · parsed {pred if valid else 'none'} · gold {item['gold_answer']}"


def pick(label: str) -> tuple[str, str]:
    """Fills the question and context boxes from a benchmark item."""
    it = BY_LABEL.get(label)
    return (it["question"], it["context"]) if it else ("", "")


def run(label: str, question: str, context: str):
    """Runs both models on the selected or typed question."""
    it = BY_LABEL.get(label)
    item = dict(it) if it and it["question"] == question and it["context"] == context else {}
    item.update({"question": question, "context": context, "unit": item.get("unit", "as appropriate")})
    gold = f"Gold answer: {item['gold_answer']} {item['unit']}" if "gold_answer" in item else "Gold answer: unknown (custom question)"
    base = generate("base", item)
    if SFT_REPO and GRPO_REPO:
        grpo = generate("grpo", item)
        grpo_v = verdict(grpo, item)
    else:
        grpo, grpo_v = "", "GRPO model not configured: set SFT_ADAPTER_REPO and GRPO_ADAPTER_REPO."
    return gold, base, verdict(base, item), grpo, grpo_v


with gr.Blocks(title="FinReason demo") as demo:
    gr.Markdown("# FinReason\nCompare **base_small** and **grpo_small** on an IndiaFinBench question, or type your own.")
    choice = gr.Dropdown(list(BY_LABEL), label="IndiaFinBench question (eval set)")
    question = gr.Textbox(label="Question", lines=2)
    context = gr.Textbox(label="Context (figures and rules)", lines=6)
    go = gr.Button("Compare", variant="primary")
    gold = gr.Markdown()
    with gr.Row():
        with gr.Column():
            gr.Markdown("### base_small")
            base_out, base_v = gr.Textbox(label="Output", lines=14), gr.Markdown()
        with gr.Column():
            gr.Markdown("### grpo_small")
            grpo_out, grpo_v = gr.Textbox(label="Output", lines=14), gr.Markdown()
    choice.change(pick, choice, [question, context])
    go.click(run, [choice, question, context], [gold, base_out, base_v, grpo_out, grpo_v])

if __name__ == "__main__":
    demo.launch()
