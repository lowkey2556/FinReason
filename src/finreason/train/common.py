"""Shared training helpers."""

from __future__ import annotations

from typing import Any

LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def make_config(cls: type, **kwargs: Any) -> Any:
    """Builds a TRL config, dropping keys this TRL version does not know (and saying so).

    TRL renames arguments between releases (e.g. ``max_seq_length`` -> ``max_length``); passing
    both spellings and filtering keeps the notebooks working across versions.
    """
    fields = cls.__dataclass_fields__
    dropped = sorted(k for k in kwargs if k not in fields)
    if dropped:
        print(f"{cls.__name__}: ignoring unsupported args {dropped}")
    return cls(**{k: v for k, v in kwargs.items() if k in fields})


def load_model(model_id: str, fp16: bool, adapter: str | None = None) -> Any:
    """Loads a causal LM (fp16 on GPU, fp32 on CPU), merging an optional LoRA adapter into it."""
    import torch
    from transformers import AutoModelForCausalLM

    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float16 if fp16 else torch.float32)
    if torch.cuda.is_available():
        model = model.to("cuda")
    if adapter:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, adapter).merge_and_unload()
    return model


def lora_config(r: int) -> Any:
    """LoRA on all attention and MLP projections."""
    from peft import LoraConfig

    return LoraConfig(r=r, lora_alpha=2 * r, lora_dropout=0.05, target_modules=LORA_TARGETS, task_type="CAUSAL_LM")
