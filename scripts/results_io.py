"""Shared helpers for scripts that read results files (real runs first, smoke as fallback)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = [
    "base_small",
    "base_large",
    "sft_small",
    "grpo_small",
    "agent_small_mcp",
    "grpo_small_int4",
    "grpo_small_fp16_serving",
]
# Validated categorical palette (light mode) from the FinReason design system.
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]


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
