"""LoRA SFT on FinQA + IndiaFinBench teacher traces.

Example (one GPU):
    CUDA_VISIBLE_DEVICES=0 python -m finreason.train.sft --model Qwen/Qwen2.5-1.5B-Instruct \
        --data data --teacher results/teacher_train.json --finqa 1200 --out outputs/sft_adapter
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from finreason.data.io import load_split
from finreason.train.common import load_model, lora_config, make_config
from finreason.train.data import ifb_traces, load_finqa


def train_sft(
    model_id: str,
    records: list[dict[str, Any]],
    out_dir: Path,
    *,
    epochs: float = 2,
    lr: float = 2e-4,
    batch_size: int = 4,
    grad_accum: int = 4,
    max_length: int = 1024,
    lora_r: int = 16,
    max_steps: int = -1,
) -> list[dict[str, Any]]:
    """Trains a LoRA adapter on prompt/completion records and saves it to ``out_dir``.

    Args:
        model_id: Base model id or path.
        records: TRL conversational prompt/completion records.
        out_dir: Where the adapter and tokenizer are written.
        epochs: Training epochs.
        lr: Learning rate.
        batch_size: Per-device batch size.
        grad_accum: Gradient accumulation steps.
        max_length: Max tokens per example (longer ones are truncated).
        lora_r: LoRA rank (alpha = 2r).
        max_steps: Overrides epochs when > 0.

    Returns:
        The trainer's log history.
    """
    import torch
    from datasets import Dataset
    from transformers import AutoTokenizer
    from trl import SFTConfig, SFTTrainer

    gpu = torch.cuda.is_available()
    tok = AutoTokenizer.from_pretrained(model_id)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    cfg = make_config(
        SFTConfig,
        output_dir=str(out_dir),
        num_train_epochs=epochs,
        max_steps=max_steps,
        learning_rate=lr,
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=grad_accum,
        max_length=max_length,
        max_seq_length=max_length,
        gradient_checkpointing=gpu,
        fp16=gpu,
        bf16=False,
        logging_steps=5,
        save_strategy="no",
        report_to="none",
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        completion_only_loss=True,
        seed=0,
    )
    trainer = SFTTrainer(
        model=load_model(model_id, fp16=gpu),
        args=cfg,
        train_dataset=Dataset.from_list(records),
        processing_class=tok,
        peft_config=lora_config(lora_r),
    )
    trainer.train()
    trainer.save_model(str(out_dir))
    tok.save_pretrained(str(out_dir))
    return trainer.state.log_history


def main() -> None:
    """CLI entry point."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", type=Path, default=Path("data"))
    ap.add_argument("--teacher", type=Path, help="results file with teacher outputs on the train split")
    ap.add_argument("--finqa", type=int, default=1200, help="number of FinQA examples (0 to skip)")
    ap.add_argument("--epochs", type=float, default=2)
    ap.add_argument("--max-steps", type=int, default=-1)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=4)
    ap.add_argument("--max-length", type=int, default=1536)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    records = load_finqa(args.finqa) if args.finqa else []
    n_finqa = len(records)
    if args.teacher:
        teacher = json.loads(args.teacher.read_text())
        records += ifb_traces(load_split(args.data, "train"), teacher["predictions"])
    print(f"SFT records: {len(records)} ({n_finqa} FinQA, {len(records) - n_finqa} IndiaFinBench traces)")
    history = train_sft(
        args.model,
        records,
        args.out,
        epochs=args.epochs,
        lr=args.lr,
        batch_size=args.batch_size,
        grad_accum=args.grad_accum,
        max_length=args.max_length,
        max_steps=args.max_steps,
    )
    stats = {"n_records": len(records), "n_finqa": n_finqa, "n_ifb_traces": len(records) - n_finqa, "log_history": history}
    (args.out / "sft_stats.json").write_text(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
