"""GRPO from the SFT checkpoint with correctness, format and length rewards.

Writes reward curves plus reward-hacking probes (answer entropy, constant-answer share and a
table of sampled completions every N steps) to a curves JSON for the dashboard.

Example (one GPU):
    CUDA_VISIBLE_DEVICES=0 python -m finreason.train.grpo --model Qwen/Qwen2.5-1.5B-Instruct \
        --sft-adapter outputs/sft_adapter --data data --out outputs/grpo --curves results/grpo_curves.json
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from finreason.data.io import load_split
from finreason.evals.prompts import build_messages
from finreason.evals.results import REAL_LABEL, SMOKE_LABEL
from finreason.evals.scoring import is_correct, parse_answer
from finreason.train.common import load_model, lora_config, make_config
from finreason.train.data import grpo_records
from finreason.train.rewards import answer_stats, correctness_reward, format_reward, length_penalty

LOG_KEYS = ("reward", "reward_std", "loss", "kl", "entropy", "completions/mean_length", "frac_reward_zero_std", "learning_rate")


def make_curve_callback(tok: Any, probe_items: list[dict[str, Any]], every: int, path: Path, smoke: bool) -> Any:
    """Creates a TrainerCallback that records reward curves and probes the policy every ``every`` steps."""
    import torch
    from transformers import TrainerCallback

    class CurveCallback(TrainerCallback):
        def __init__(self) -> None:
            self.doc: dict[str, Any] = {
                "schema_version": "1.0",
                "system": "grpo_small",
                "is_smoke": smoke,
                "label": SMOKE_LABEL if smoke else REAL_LABEL,
                "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "steps": [],
                "probes": [],
            }

        def _save(self) -> None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(self.doc, indent=1, ensure_ascii=False))

        def on_log(self, args: Any, state: Any, control: Any, logs: dict[str, Any] | None = None, **kw: Any) -> None:
            if logs and "reward" in logs:
                row = {"step": state.global_step}
                row.update({k: v for k, v in logs.items() if (k in LOG_KEYS or k.startswith("rewards/")) and isinstance(v, (int, float))})
                self.doc["steps"].append(row)

        def probe(self, model: Any, step: int) -> None:
            was_training = model.training
            model.eval()
            texts = []
            with torch.no_grad():
                for i in range(0, len(probe_items), 8):
                    batch = probe_items[i : i + 8]
                    prompts = [tok.apply_chat_template(build_messages(it), add_generation_prompt=True, tokenize=False) for it in batch]
                    enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
                    out = model.generate(**enc, max_new_tokens=512, do_sample=False, pad_token_id=tok.pad_token_id, use_cache=True)
                    texts += tok.batch_decode(out[:, enc["input_ids"].shape[1] :], skip_special_tokens=True)
            if was_training:
                model.train()
            parsed = [parse_answer(t) for t in texts]
            correct = [v and is_correct(p, it["gold_answer"], it["tolerance"]) for (p, v), it in zip(parsed, probe_items, strict=True)]
            self.doc["probes"].append(
                {
                    "step": step,
                    "val_accuracy": sum(correct) / len(correct),
                    "format_rate": sum(v for _, v in parsed) / len(parsed),
                    **answer_stats([p for p, _ in parsed]),
                    "samples": [
                        {"id": it["id"], "completion": t[-1500:], "pred": p, "gold": it["gold_answer"], "correct": c}
                        for it, t, (p, _), c in list(zip(probe_items, texts, parsed, correct, strict=True))[:4]
                    ],
                }
            )
            self._save()

        def on_step_end(self, args: Any, state: Any, control: Any, model: Any = None, **kw: Any) -> None:
            if model is not None and (state.global_step == 1 or state.global_step % every == 0):
                self.probe(model, state.global_step)

        def on_train_end(self, args: Any, state: Any, control: Any, model: Any = None, **kw: Any) -> None:
            if model is not None and (not self.doc["probes"] or self.doc["probes"][-1]["step"] != state.global_step):
                self.probe(model, state.global_step)
            self._save()

    return CurveCallback()


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--sft-adapter")
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--max-steps", type=int, default=150)
    ap.add_argument("--num-generations", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=16, help="completions per step (multiple of num-generations)")
    ap.add_argument("--max-completion-length", type=int, default=512)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--beta", type=float, default=0.0, help="KL coefficient (0 = no reference model)")
    ap.add_argument("--temperature", type=float, default=0.9)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--probe-every", type=int, default=25)
    ap.add_argument("--probe-size", type=int, default=24)
    ap.add_argument("--smoke", action="store_true", help="label outputs as smoke (tiny/mock model)")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--curves", type=Path, required=True)
    args = ap.parse_args()

    import torch
    from datasets import Dataset
    from transformers import AutoTokenizer
    from trl import GRPOConfig, GRPOTrainer

    gpu = torch.cuda.is_available()
    tok = AutoTokenizer.from_pretrained(args.model, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = load_model(args.model, fp16=gpu, adapter=args.sft_adapter)
    cfg = make_config(
        GRPOConfig,
        output_dir=str(args.out),
        learning_rate=args.lr,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=1,
        num_generations=args.num_generations,
        max_completion_length=args.max_completion_length,
        max_prompt_length=1024,
        temperature=args.temperature,
        beta=args.beta,
        max_steps=args.max_steps,
        logging_steps=1,
        fp16=gpu,
        bf16=False,
        gradient_checkpointing=gpu,
        save_strategy="no",
        report_to="none",
        seed=0,
        reward_weights=[1.0, 1.0, 1.0],
        lr_scheduler_type="constant_with_warmup",
        warmup_steps=5,
    )
    callback = make_curve_callback(tok, load_split(args.data, "val")[: args.probe_size], args.probe_every, args.curves, args.smoke)
    trainer = GRPOTrainer(
        model=model,
        reward_funcs=[correctness_reward, format_reward, length_penalty],
        args=cfg,
        train_dataset=Dataset.from_list(grpo_records(load_split(args.data, "train"))),
        processing_class=tok,
        peft_config=lora_config(args.lora_r),
        callbacks=[callback],
    )
    trainer.train()
    trainer.save_model(str(args.out / "grpo_adapter"))
    merged = trainer.model.merge_and_unload()
    merged.save_pretrained(str(args.out / "merged"))
    tok.save_pretrained(str(args.out / "merged"))


if __name__ == "__main__":
    main()
