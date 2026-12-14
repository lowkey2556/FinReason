"""Shared helpers for scripts that read results files (real runs first, smoke as fallback)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = [
    "grpo_small",
    "sft_small",
    "agent_small_mcp",
    "grpo_small_int4",
    "grpo_small_fp16_serving",
    "base_small",
    "base_large",
]
# Validated categorical palette (light mode) from the FinReason design system.
# FinReason series (light), validated with the dataviz palette checker; gold is reserved for grpo_small.
COLORS = ["#f0cd6e", "#467750", "#1898b7", "#89c07e", "#008877", "#a3b0a9", "#6f7d77"]


# Plain-language names, shared by the README table and the charts (same as dashboard/src/lib/systems.ts).
FRIENDLY = {
    "grpo_small": "Small model, trained by trial and reward",
    "sft_small": "Small model, taught with examples",
    "agent_small_mcp": "Small model + calculator tool",
    "grpo_small_int4": "Trained model, compressed",
    "grpo_small_fp16_serving": "Trained model, full precision",
    "base_small": "Small model (untrained)",
    "base_large": "Large model (5x bigger)",
}


def load_results(include_smoke: bool) -> dict[str, dict[str, Any]]:
    """Maps system -> results doc; real runs in results/ win over results/smoke/."""
    out: dict[str, dict[str, Any]] = {}
    dirs = [ROOT / "results" / "smoke"] if include_smoke else []
    for d in [*dirs, ROOT / "results"]:
        for f in sorted(d.glob("*.json")):
            doc = json.loads(f.read_text())
            if doc.get("system") in SYSTEMS and "metrics" in doc and (include_smoke or not doc["is_smoke"]):
                out[doc["system"]] = doc
    return out
